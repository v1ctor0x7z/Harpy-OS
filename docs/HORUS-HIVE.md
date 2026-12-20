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
