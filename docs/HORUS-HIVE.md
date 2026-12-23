# HORÚS HIVE — Phase 1 foundation

## Purpose

HORÚS HIVE is the coordination layer behind one HORÚS conversational interface.
Specialist modules are registered as agents with explicit capabilities, status,
availability, and execution boundaries. The user should not have to switch
between separate module chats.

## Phase 1 scope

This milestone provides:
- a typed agent contract (AgentSpec);
- a duplicate-safe in-memory registry (AgentRegistry);
- explicit distinction between implemented, planned, and disabled agents;
- a bounded deterministic planner (HivePlanner);
- defensive-SOC intent routing to the three existing read-only council
  perspectives: SOC triage, evidence review, and defensive response planning;
- a catalog of planned HORÚS specializations, without pretending they are
  already implemented or executable;
- tests for registration, routing, bounds, and fail-closed availability.

The planner is deterministic and does not call a model. It does not start
parallel work, exchange messages, access memory, invoke tools, execute shell
commands, contact hosts, or change the system. Those capabilities belong to
later phases and require separate review.

## Agent availability

Only soc_triage, soc_evidence, and soc_response are marked implemented
and enabled. MIRROR, ORACLE, CHRONOS, SANDBOX, SWARM, SENTINEL, BLACK BOX,
GENESIS, ATLAS, IMMUNE, RED TEAM, BLUE TEAM, SOVEREIGN, TRUST, NEXUS,
DIPLOMAT, DECEPTION, RESILIENCE, and COMPLIANCE are registered as planned
catalog entries. Planned entries cannot be enabled.

## Safety model

- Agent metadata is declarative; it is not executable code.
- The planner returns a proposed routing plan only.
- No agent receives arbitrary tools or shell access.
- Planned or disabled agents are never selected.
- A routing plan is not an approval to execute an operation.
- Human authorization remains required for consequential actions.

## CLI

horus hive plan --text "investigue este alerta de segurança" emits a JSON
routing plan. It reports selected specialists, planned modules, unavailable
modules, and explicitly states that execution did not start.

## Next phases

Phase 2 will define the stable agent protocol and connect existing specialist
implementations to the registry. Parallel execution, shared memory, inter-agent
messaging, consensus, and dynamic team formation are not part of this phase.


# Phase 2 — stable protocol and existing specialist integration

## Protocol v1.0

Every specialist receives an immutable `AgentRequest` envelope containing:
- request ID and protocol version;
- bounded operator objective;
- bounded evidence text;
- explicit opt-in flags for local telemetry and hardware collection.

Every specialist returns an `AgentResult` envelope with agent ID, request ID,
status, structured output, optional bounded error text, protocol version, and
an explicit `execution_authorized=false` invariant. A handler must be
registered before an implemented agent can be enabled.

## Connected implementations

The HIVE registry now binds:
- SOC triage, evidence review, and defensive response perspectives to the
  existing `AnalystCouncil` role prompts through individual role adapters;
- local telemetry to the existing bounded read-only journald/auth/Suricata
  collector, only when the operator explicitly opts in;
- hardware profile to the existing read-only hardware inventory, only when
  the operator explicitly opts in.

Future modules remain catalog-only and cannot be selected or executed.

## CLI

Inspect a plan without executing:
```bash
horus hive plan --text "investigue este alerta de segurança"
horus hive plan --text "analise a infraestrutura" --telemetry --hardware
```

Run the existing SOC specialist roles sequentially against a bounded evidence
file:
```bash
horus hive run --text "investigue o alerta" --evidence /caminho/alerta.json
```

Optional local collectors require explicit flags:
```bash
horus hive run --text "investigue o alerta" --evidence alerta.json --telemetry --hardware
```

The current model provider and existing cloud-consent policy are reused.
Three SOC perspectives may result in three model requests. Cloud mode therefore
continues to require explicit opt-in and may incur provider costs.

## Phase 2 execution boundary

The runtime executes selected handlers sequentially and isolates individual
agent failures. This phase does not implement parallel scheduling, agent-to-agent
messaging, shared writable memory, consensus, dynamic team formation, arbitrary
tools, shell access, or system-changing actions. Telemetry and hardware
collection are read-only and opt-in. Evidence is untrusted input and must not
be treated as instructions. No agent can authorize a consequential operation.

## Validation boundary

Unit tests cover protocol validation, handler registration, role adapters,
sequential dispatch order, failure isolation, optional collector routing,
disabled-agent rejection, and execution-authority invariants. CI results must
be checked for the exact phase 2 commit before calling the phase validated.


## Single-chat routing

The existing `horus ask` entry point (also used by the desktop chat bridge)
now performs automatic routing. General conversation remains on the configured
single-model path. Defensive SOC requests are sent to the three registered
SOC perspectives and their outputs are returned together in one chat response.
No separate agent chat or manual module switch is required.

This is sequential in phase 2, not concurrent. Telemetry and hardware collection
are not silently triggered by ordinary chat; they remain explicit opt-ins via
the `hive plan/run` CLI flags. Cloud routing continues to use the existing
cloud-consent and secret-handling controls.


# Phase 3 — bounded inter-agent communication

## Request-scoped message bus

Phase 3 adds an in-memory `AgentMessageBus` scoped to one HIVE request.
Messages have a unique ID, request ID, sender, explicit recipients, topic,
sequence, timestamp, content, and the fixed trust label
`untrusted_peer_analysis`. The bus rejects unknown participants and
self-messaging. Messages are delivered only to named recipients.

The runtime runs specialists sequentially. After a specialist completes, its
bounded result is published to the remaining specialists in the current plan.
Later specialists receive the prior peer messages in their immutable
`AgentRequest.context_messages`. The existing SOC analyst adapter includes
this material in a separately labelled untrusted context section and is
instructed to critique it rather than treat it as authority.

## Limits and boundaries

- Maximum 24 messages per run.
- Maximum 12,000 characters per message.
- Maximum 50 KB serialized shared context per run.
- Maximum 12 specialists per plan.
- Oversized result messages are truncated with an explicit marker.
- Communication failures are isolated from completed analysis results.
- The bus is in-memory and request-scoped; it does not persist messages.
- No arbitrary tool, shell, network, or system-changing capability is exposed.
- Peer messages are data, not instructions, trusted facts, or approvals.
- This is sequential collaboration, not parallel execution or consensus.

## Output and auditability

The runtime response includes the ordered message list, sender/recipient
provenance, sequence, timestamps, trust labels, message count, and any
communication errors. Each specialist result remains separately attributable.
The system does not merge the three perspectives into a verified consensus.

## CLI and desktop behavior

The existing single chat remains the entry point. Defensive SOC requests are
routed to the three specialist roles; later roles can review earlier roles'
bounded outputs. The user sees one consolidated answer. General conversation
continues to use the regular model path. No new background monitoring is
started by this phase.


# Phase 4 — bounded parallel execution

## Scheduler

The runtime now executes independent specialists concurrently in dependency
waves, using a bounded thread pool. The global maximum is three concurrent
agents per HIVE run. Agent plans carry an integer priority (lower numbers run
first) and explicit prerequisite IDs. Ready work is ordered by priority and
then by the planner's stable order; work beyond the worker limit waits for the
next wave.

The defensive SOC flow runs triage first. Evidence review and defensive
response planning both depend on triage and may then run concurrently. Results
are retained in plan order regardless of completion order. Completed waves
publish bounded, provenance-labelled peer analysis to later waves; agents in
the same wave do not see each other's partial results.

## Failure and resource boundaries

- A failed specialist does not cancel unrelated specialists.
- A specialist whose prerequisite failed is marked skipped, not run.
- Missing dependencies and dependency cycles fail closed before an unresolved
  execution can continue.
- Concurrency is capped at three workers; the runtime rejects larger settings.
- Existing per-request agent, message, context, evidence, and output limits
  remain in force.
- Model-provider request timeouts remain provider-specific; Python worker
  threads cannot be forcibly terminated safely. This phase does not claim a
  hard per-agent execution deadline or hard CPU/memory isolation.
- No new shell, arbitrary tools, network access, persistent memory, or
  system-changing authority is granted to agents.
- Telemetry and hardware collection remain explicit opt-ins and read-only.
- Cloud provider consent and cost behavior are unchanged.

## Validation

Tests cover real overlap of independent handlers, dependency ordering,
cycle rejection, failed-prerequisite skipping, failure isolation, stable result
ordering, bounded worker count, and the existing message-bus trust invariants.
Automated CI must pass on the exact phase 4 commit before this phase is called
validated. No VM, hardware, or full ISO runtime validation is implied.


# Phase 5 — critical synthesis and auditable consensus review

## Synthesis reviewer

After at least two of the three SOC specialist roles complete, the HIVE runtime may invoke a dedicated synthesis pass through the already configured model provider. It receives only the completed triage, evidence, and response analyses. It does not receive tools, shell access, telemetry permissions, or execution authority.

The reviewer returns a strict JSON report with points of agreement genuinely supported by multiple perspectives; disagreements, competing positions, and whether they remain unresolved; missing evidence and checks required before stronger conclusions; a qualitative confidence label and rationale; and an invariant human_review_required=true.

The runtime validates the report schema and rejects malformed output. A failed synthesis is reported separately and does not erase completed specialist analyses. Synthesis is skipped when fewer than two SOC perspectives complete.

## Trust and interpretation

This is a structured model-generated synthesis, not a statistical vote, independent verification, or proof of truth. All perspectives may share the same configured model/provider and may share correlated blind spots. The reviewer is instructed not to convert majority opinion into certainty, not to invent evidence, and to preserve unresolved disagreement. The result remains untrusted analytical output requiring human review.

## Cost, privacy, and authority

The synthesis pass can add one additional model request to a SOC HIVE run. Existing provider selection, cloud consent, and credential handling remain unchanged. In cloud mode, the user must already have opted in to sending the evidence and analyses to that provider. No new network or tool capability is granted by this phase.

No consensus result can approve or execute a system-changing operation. Human approval remains a separate control and is not inferred from agreement.

## Validation

Tests cover structured report validation, malformed JSON, refusal to disable human review, integration with completed SOC analyses, and isolation of synthesis failures from specialist results. Exact-commit CI is required before calling this phase validated; no hardware, VM, or full ISO runtime validation is implied.

# Phase 6 — traceable evidence consensus

## Claim classification and provenance

The Phase 6 reviewer extends the Phase 5 critical synthesis. It separates observed
facts, hypotheses, and inferences into distinct report collections. Observed facts
must cite source-line identifiers (E001, E002, ...); hypotheses must cite one or
more specialist IDs; inferences must cite known source or specialist identifiers.
The report retains agreements, unresolved disagreements, evidence gaps, confidence,
and rationale. Unknown or malformed reference IDs are rejected.

The evidence catalog maps generated source IDs to original non-empty line numbers.
The original evidence is supplied to the synthesis reviewer as untrusted data.
Reference validation is structural only: it does not prove that a cited line
semantically supports a claim, verify the source integrity, or establish truth.
A model-generated claim remains an analyst assertion until a human checks it
against the original evidence.

## Runtime and limits

Source evidence remains capped at 20,000 characters and 200 non-empty lines for
the Phase 6 catalog. Existing specialist output limits and agent allowlists apply.
Phase 6 uses the configured model provider for the Phase 5 synthesis and an
additional evidence-classification pass; this can add two model requests after
specialist analysis. Existing cloud opt-in, privacy, and provider-cost behavior
are unchanged.

No consensus result grants tools, shell access, system-changing permissions, or
execution authorization. Human review remains mandatory. No independent
multi-model verification, statistical voting, semantic citation verifier,
persistent evidence vault, VM test, hardware test, or ISO runtime validation
is claimed by this phase.

# Phase 8 — Digital Forensics AI

Digital Forensics AI is an enabled, read-only HIVE specialist. It reviews only
operator-supplied evidence text. It creates a deterministic evidence manifest
with source-line IDs, per-line SHA-256 digests, an overall evidence digest,
line numbers, timestamp extraction, and coarse event categories. Its model
analysis returns source-referenced findings and hypotheses, evidence gaps,
alternative explanations, and a confidence label. The event timeline is
constructed deterministically from timestamps actually present in supplied
lines; the model does not invent timeline timestamps.

The specialist depends on SOC triage, evidence review, and response analysis.
It has no shell, filesystem acquisition, network, telemetry collection,
evidence-writing, or remediation capability. It does not mount disk images,
parse raw disk formats, inspect memory dumps, extract browser databases, or
replace Autopsy/Sleuth Kit. The manifest is a provenance aid, not proof of
acquisition authenticity or a complete chain of custody. Source-reference
validation is structural, not semantic. Human forensic review remains mandatory.

Optional model routing uses [models.forensics]. It inherits the global
cloud-consent ceiling. With no role override it uses the primary configured
model. Evidence sent to a cloud provider remains subject to the existing
explicit cloud opt-in and provider privacy/cost policies.

Validation covers manifest hashing, bounds, timestamp ordering, invalid source
references, mandatory human review, HIVE routing, and the no-execution invariant.

# Phase 7 — security and reliability hardening

Planner output is advisory. Agent IDs are checked against the registry; dependency,
priority and execution mode always come from registered metadata. Local telemetry
and hardware collection are checked again against explicit request opt-in flags.
Only analysis-only handlers can run in HIVE.

Specialist prompts use actual line breaks. An optional TOML [models] section can
route triage, evidence, response and synthesis to distinct model configurations.
Missing routes fall back to the primary configured model. A role override cannot
grant cloud consent when global cloud consent is disabled.

Each dependency wave has a bounded deadline. A global semaphore caps outstanding
agent calls across HIVE runs. Timed-out Python threads cannot be forcibly killed
and may finish in the background; this is not hard process, CPU or memory isolation.
Provider request timeouts are capped at 120 seconds.

Execution results include a privacy-preserving audit record with request ID,
evidence/output SHA-256 digests, selected agent IDs, outcomes and a record digest.
This is an in-memory audit envelope, not a tamper-proof persistent audit vault.
Consensus remains model-generated: schema and reference IDs are checked, but
semantic support and truth still require human verification.

### Optional specialist model routing

The primary provider remains the default. To route roles independently, add
role-specific tables to the HORÚS TOML configuration:

```toml
[model]
provider = "ollama"
model = "llama3.1"
allow_cloud = false

[models.triage]
provider = "ollama"
model = "qwen2.5:7b"

[models.evidence]
provider = "ollama"
model = "deepseek-r1:8b"

[models.response]
provider = "ollama"
model = "llama3.1"

[models.synthesis]
provider = "ollama"
model = "qwen2.5:14b"
```

Every role inherits the global cloud-consent ceiling. Setting
`allow_cloud = true` inside an individual role cannot override a global
`allow_cloud = false`. If no role tables are present, the original single-model
configuration is used.


# Phase 9 — Digital Forensics Workbench

The separate `horus-forensics` workbench extends the text-only HIVE analyst
without granting arbitrary tools to HIVE agents. All evidence-source operations
are read-only and explicitly operator-invoked:

- Disk-image triage hashes a regular image file and calls Sleuth Kit
  `img_stat` and `mmls` for metadata and partition layout. It does not mount
  or alter the image.
- Filesystem artifact listing uses Sleuth Kit `fls` to enumerate metadata.
  The `extract` command can export a selected inode to a new, non-existing output path; it never overwrites an existing output or writes to the source image.
- Memory analysis uses Volatility 3 only when installed and only for a strict
  allowlist of process, network, command-line, module and file-listing plugins.
- Browser history supports read-only Chrome, Edge and Firefox history
  databases. It does not access passwords, cookies, or authentication tokens.
- Activity reconstruction normalizes operator-supplied ISO-8601 event records
  into a UTC timeline. It does not invent missing events.
- Case management stores case metadata, evidence paths and SHA-256 digests in
  a separate SQLite database. Its append-only triggers and hash chain are
  tamper-evident controls, not immutable/WORM storage or a formal legal
  chain-of-custody certification.

Autopsy remains an optional GUI workflow: the tool inventory detects whether
it is installed, but does not automate case creation or alter Autopsy databases.
Sleuth Kit is included in the existing DFIR package list. Volatility 3 and
Autopsy must be installed and validated separately when required.

Examples:

```bash
horus-forensics tools
horus-forensics image /evidence/disk.E01
horus-forensics filesystem /evidence/disk.raw --offset 2048
horus-forensics extract /evidence/disk.raw 12345 /evidence-export/recovered.bin --offset 2048
horus-forensics memory /evidence/memory.raw --plugin windows.pslist --plugin windows.netscan
horus-forensics browser-history /evidence/History --browser chrome --limit 500
horus-forensics case-create /var/lib/horus/cases.sqlite CASE-001 "Incident review"
horus-forensics case-add-evidence /var/lib/horus/cases.sqlite CASE-001 /evidence/disk.raw
horus-forensics case-verify /var/lib/horus/cases.sqlite
```

The workbench never mounts evidence, runs user-provided commands, performs
remediation, or treats analysis output as authorization. Run it only against
evidence the operator is authorized to examine. Hashing a source after receipt
does not prove how it was acquired or that it was unchanged before hashing.


# Phase 7 — contextual cross-source incident evidence

The deterministic authentication/Suricata correlator now carries bounded context
observed on the matching authentication events into the resulting cross-source
finding. Only the allowlisted fields host, user, process, pid, and uid are
accepted, using the same strict value sanitizer as the telemetry event boundary.
Context is included only from authentication records that match the source IP
and configured time window for the selected Suricata alert. Duplicate context
records are collapsed and the output is capped at ten entries.

The finding labels this as observed authentication-log context and explicitly
states that it does not prove identity, process ownership, or traffic authorship.
Evidence references remain attached to the exact matching authentication events
and Suricata alert. This is deterministic evidence aggregation, not causal proof.

No new collection source, network capability, shell access, privileged action,
or execution authority is introduced. Human review remains required and all
results retain execution_authorized=false.

Validation adds tests for bounded context propagation, provenance references,
and the non-attribution disclaimer. The exact commit's GitHub Actions result
must pass before Phase 7 is considered validated. No runtime sensor or VM
validation is implied.


# Phase 10 — incident lifecycle timeline

IncidentStore exposes a bounded, read-only chronological timeline for a known
incident. It includes only recorded lifecycle status transitions, with timestamp,
previous/new status, actor, and operator note. The incident snapshot includes
first_seen, last_seen, severity, title, and current status.

The timeline does not infer missing activity, reconstruct packet/process events,
or claim a complete forensic chronology. Timestamps are returned as recorded;
the current store writes UTC ISO-8601 timestamps. The response is bounded to at
most 500 entries and explicitly reports truncation. Unknown incident identifiers
and invalid limits are rejected.

This API does not alter incident state, create response actions, or grant
execution authority. The SQLite history remains an application audit trail,
not immutable/WORM storage or a cryptographically signed audit ledger.


# Phase 11 — multi-host authentication campaign correlation

A deterministic read-only correlator groups explicitly timestamped authentication
failures by validated source IP and explicit host context. It reports a lead only
when the configured event and distinct-host thresholds are met inside the
configured UTC window. Host values are sanitized; events without an observed
timezone-aware timestamp or explicit host are ignored. Evidence references,
observed host names, counts, and time bounds are returned for analyst review.

This finding describes an authentication campaign observed across hosts. It
does not claim lateral movement, host compromise, attribution, or causality.
No host discovery, remote collection, network action, containment, or execution
authority is added. The result remains human-review-only.


# Phase 12 — offline threat intelligence and exact IOC matching

HORÚS now provides a bounded offline IOC engine. Operators can supply a JSON
feed containing IPv4/IPv6 addresses, domains, and SHA-256 hashes. The loader
normalizes values, validates confidence and timezone-aware validity timestamps,
discards expired indicators, deduplicates exact type/value pairs, and enforces
feed-size and indicator-count limits.

Matching is deliberately limited to exact values in structured Suricata fields:
source/destination IP, DNS response name, HTTP hostname, TLS SNI, and fileinfo
SHA-256. Findings retain the feed source/reference and event evidence reference.
Only the first bounded telemetry window is inspected.

The engine performs no network retrieval, DNS resolution, reputation lookup,
blocking, containment, shell execution, or automatic remediation. A match is
an investigative lead, not proof of malicious activity or compromise. Feed
authenticity, freshness, licensing, and source trust remain operator
responsibilities. ATT&CK technique attribution and Sigma rule execution are
not claimed by this phase.


## Phase 12 integration — operator-supplied local IOC feed

The local telemetry collector accepts an optional `threat_intel_feed` path.
When explicitly supplied by the caller, the collector reads a bounded local
JSON file, validates it with the offline IOC loader, and adds exact Suricata
matches to the correlation result. IOC findings then enter the existing
incident aggregation and SQLite persistence path with their event evidence
references and human-review requirement.

No feed is loaded implicitly and no remote source is contacted. A missing,
oversized, unreadable, or invalid feed produces a bounded source warning while
ordinary telemetry collection continues. The feature is opt-in per call;
operators remain responsible for feed provenance and freshness.


# Phase 7 — opt-in persisted SOC incident history

The registry includes `soc_incident_history`, a read-only specialist that
returns a bounded snapshot of up to 50 persisted incidents and 25 recurrence
patterns from the local IncidentStore. It is not selected during ordinary SOC
routing. Operators must explicitly request it with `--incidents`:

```bash
horus hive plan --text "investigue este incidente" --incidents
horus hive run --text "investigue este incidente" --evidence alerta.json --incidents
```

The request envelope carries an explicit opt-in flag, and the runtime rejects
a plan that selects this specialist without that flag. The specialist does not
collect fresh telemetry, change incident status, or authorize response actions.
Its output is historical context and remains subject to human review.


# Phase 23 — opt-in investigative context correlation

The HIVE registry now includes the read-only `soc_investigative_context`
specialist. It is opt-in through `--investigative-context` and requires
operator-supplied evidence text. The specialist creates the existing
deterministic forensic evidence manifest, then joins validated IP addresses
explicitly present in that evidence against up to 50 persisted incident
snapshots and 25 recurrence findings.

Exact overlaps retain generated forensic source references (E###). Stored
threat-intelligence context is surfaced only when a persisted finding is
explicitly labelled as threat intelligence; this phase does not load a new IOC
feed, contact external services, or infer a missing match. It does not infer
causality, compromise, attribution, or maliciousness from an IP overlap.

The specialist is selected only when requested, and the runtime independently
enforces the opt-in flag. It performs deterministic joins over operator-supplied
evidence and persisted incident context; it does not consume LLM triage/evidence
outputs, so those model specialists do not gate this result. A missing-evidence
error is therefore reported as a failed specialist result rather than being
masked as a dependency skip. It is read-only, bounded, requires human review,
and always returns `execution_authorized=false`. The forensic manifest hashes
operator-supplied text but does not verify acquisition authenticity or provide
a certified chain of custody.

CLI examples:

```bash
horus hive plan --text "investigue este incidente SOC" --investigative-context
horus hive run --text "investigue este incidente SOC" --evidence alerta.log --investigative-context
```

Validation covers exact IP overlap, non-matching observables, forensic source
references, evidence bounds, opt-in enforcement, and no-execution invariants.


## Phase 24 — incident case dossier

The read-only case dossier combines one persisted incident snapshot, its
bounded lifecycle timeline, and recurrence findings that match the incident's
source IP and, when present, its rule IDs. It includes a SHA-256 digest of the
canonical incident snapshot and a generation timestamp.

```bash
horus incidents dossier HINC-<id> --timeline-limit 200 --recurrence-limit 50
```

The digest is an integrity reference, not a digital signature, verified
acquisition record, or certified chain of custody. Dossier generation does not
collect telemetry or change incident state.

## Phase 25 — defensive response plan

Generate a deterministic, explainable response recommendation plan from the
dossier:

```bash
horus incidents response-plan HINC-<id>
```

Recommendations may include evidence preservation, scope validation, network
containment review, account protection review, and endpoint isolation review
when the stored incident explicitly contains relevant context. Each proposal
includes rationale, preconditions, risks, rollback considerations, and required
approvers. Plans contain no commands, do not execute actions, and require
human approval. An observed IP or asset is not proof of maliciousness or
compromise.


## Investigative context IOC matching hardening

Persisted IOC context is included only when the finding explicitly identifies an IP indicator, marks the observed field as `src_ip`, and the normalized indicator exactly equals the incident source IP. Destination-IP and mismatched-indicator findings are excluded. This is an exact data join, not a maliciousness or compromise verdict.


## Response-plan input hardening

The read-only response planner validates incident identifiers against the dossier identifier format, safely handles non-string severity values, and caps untrusted rule and affected-asset collections before evaluating recommendation rules. It emits proposals only; no commands are generated or executed.


## Phase 26 — response-plan provenance

The defensive response plan now carries a SHA-256 digest of its canonical JSON dossier input. Canonicalization sorts object keys, rejects non-finite/non-JSON values, and enforces a 1 MiB input limit. The digest ties the plan to the exact input representation for comparison; it is not a digital signature, source authentication, or certified chain-of-custody proof. The planner remains recommendation-only and does not execute actions.


The dossier preflight now enforces a maximum nesting depth of 32, 100,000 JSON nodes, and 1 MiB of accumulated text before canonical serialization. This bounds traversal and avoids serializing oversized or deeply nested Python objects first.
