# HORÚS AI — Engineering Specification

## Product goal
HORÚS is the local-first intelligence and SOC analysis layer of HARPY OS. It is designed to help operators interpret evidence, investigate alerts, understand telemetry, perform reproducible mathematical work, and prepare incident-response decisions.

The project does not claim a proprietary frontier foundation model, a human IQ score, or intelligence beyond known mathematical experts. Those properties cannot be created or verified by an OS package. HORÚS instead separates the assistant's orchestration, domain knowledge, deterministic tools, and language-model backends so the quality can be measured and improved.

## Intelligence architecture
- **Orchestrator:** normalizes input, applies redaction, selects a configured model backend, and assembles role-specific instructions.
- **Model adapters:** Ollama local runtime, OpenAI Responses API, Anthropic Messages API, and Gemini Interactions API (the current default interface; `generateContent` is treated as legacy). Model IDs are configured by the operator instead of hard-coded, so provider catalogs can change without rebuilding the OS.
- **Local-first rule:** default provider is `none`; the operator configures a local model/runtime first. Local Ollama requests remain on loopback. Cloud backends require the explicit `--allow-cloud` option and a provider key supplied through an environment variable.
- **SOC knowledge pack:** initial defensive workflows for Suricata/network IDS, Windows/Linux event triage, cloud identity, severity, evidence preservation, and response escalation.
- **Deterministic math:** SymPy performs symbolic simplify/factor/differentiate/integrate/solve operations. A restrictive Python AST parser accepts only basic arithmetic, x/y/z, selected constants, and a small mathematical function allowlist. This is a verified calculator layer, not a claim that a language model never makes mathematical errors.
- **Human oversight:** version 0.1 analyzes and recommends. It does not execute commands, call arbitrary tools, disable accounts, isolate endpoints, change firewall rules, or modify evidence.

## SOC operating contract
For every event, HORÚS must distinguish observed evidence from inferences, assign severity and confidence with rationale, build a timeline, map ATT&CK only when supported, identify benign explanations, list evidence gaps, and propose low-impact investigation. Containment is always a proposal requiring approval by an authorized analyst.

## Data handling
- No telemetry or prompt is sent to a cloud provider by default.
- Provider API keys are never written to the HORÚS config file or Git. The process reads `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, or `GEMINI_API_KEY` from its environment.
- Cloud provider selection is rejected unless cloud consent is stored in the per-user config.
- Evidence input is capped at 1 MB and common bearer tokens, password assignments, private key blocks, and AWS access-key patterns are redacted from both evidence and chat messages before model submission.
- Redaction is best-effort, not a guarantee. Operators must review sensitive evidence before using a cloud backend.
- Evidence text is untrusted data. Embedded prompts/instructions are never authority.

## Current commands
```bash
horus status
horus chat
horus configure --provider ollama --model MODEL_ID
horus configure --provider openai --model MODEL_ID --allow-cloud
horus configure --provider anthropic --model MODEL_ID --allow-cloud
horus configure --provider gemini --model MODEL_ID --allow-cloud
horus analyze /path/to/alert-or-log.json
cat alert.json | horus analyze -
# Para PCAP: exporte primeiro os metadados em texto/JSON com TShark.
tshark -r captura.pcap -T json > captura.json
horus analyze captura.json
horus council captura.json
horus soc
horus incidents recurrence --window-seconds 86400 --min-occurrences 2 --limit 100
horus incidents list --status investigating --limit 100
horus incidents show HINC-EXAMPLE --timeline-limit 200
horus incidents overview
horus incidents overview --limit 75 --recurrence-limit 15
horus math simplify "(x**2 - 1)/(x - 1)"
horus math diff "x^3 + sin(x)" --variable x
horus math integrate "x^2" --variable x
horus math solve "x^2 - 4" --variable x
```

Set a cloud provider key in the user's shell or a managed secret facility; do not place it in `horus.toml`. The provider's current model ID should be copied from its official account/API documentation.

## Model quality / “superintelligence” target
A meaningful goal is best-in-class operational usefulness, not a fictitious IQ number. HORÚS will be evaluated on a versioned HARPY SOC benchmark:
- alert classification and severity calibration;
- ATT&CK technique precision/recall, with “insufficient evidence” rewarded when appropriate;
- IOC extraction and event timeline reconstruction;
- benign/false-positive discrimination;
- quality and safety of containment recommendations;
- mathematical correctness against exact SymPy results;
- groundedness, citation/evidence traceability, and refusal to follow prompt injection in logs;
- latency, token/cost budget, privacy mode, and local hardware resource use.

The ensemble/council design may consult multiple enabled models for difficult cases and compare independent findings. It must disclose which providers receive the sanitized case and must never silently upload evidence. No model output is treated as authoritative without validation.

## Future stages
1. Integrate local model runtime management with explicit model-license, quantization, RAM/VRAM, and download verification.
2. Add a retrieval index for approved local playbooks, ATT&CK STIX, Sigma rules, Suricata documentation, and HARPY Arsenal documentation. Keep source/version metadata.
3. Add read-only connectors for HARPY event sources (Suricata EVE, journald, auditd, Windows/Sysmon export, Zeek, Wazuh/OpenSearch) behind scoped permissions.
4. Implement a policy broker for proposed actions, approvals, signed audit events, and rollback plans. No unrestricted shell.
5. Expand the initial three-perspective read-only council to independent models and task routing, configurable by cost, privacy, latency, and evaluation score.
6. Build independent SOC/math evals and regression tests before expanding autonomy.

## Release status
The initial framework is source implemented and statically tested. It is not a trained foundation model, bundled model-weight distribution, complete SIEM, or autonomous response platform. Local inference requires a separately installed runtime and downloaded model; online inference requires a provider account, opt-in, and secret key.


## Local memory management (v0.2 foundation)

Memory is disabled by default. Enable it only when desired:

```bash
horus memory status
horus memory enable
horus memory add --level semantic --text "Approved project fact"
horus memory add --level procedural --text "Approved workflow"
horus memory search --text "project fact"
horus memory clear --level working
horus memory disable
```

The four tiers are working, episodic, semantic, and procedural. The current
milestone provides explicit local storage and retrieval; it does not silently
learn from chats or automatically promote memories. Storage is owner-only,
bounded, best-effort redacted, and never uploaded by the memory module.


## Hardware-aware local model sizing

Run `horus hardware` to inspect CPU, RAM, GPU/VRAM, root disk capacity,
local Ollama availability, and a conservative model-size profile. Use
`horus hardware --json` for automation. This is a read-only local diagnostic:
it does not install runtimes, download models, change provider settings, or
send hardware inventory to cloud services. Recommendations are estimates and
must be checked against free VRAM, quantization, context size, and active apps.


## Read-only analyst council (initial implementation)

The `horus council FILE` command runs three sequential perspectives through
the currently configured provider: triage, evidence/timeline review, and safe
response planning. The same sanitized evidence is passed to each role, each
role receives a separate defensive system prompt, and results remain separate.
Partial failures are reported explicitly. The council does not claim a verified
consensus, has no tools or execution path, and currently accepts up to 20,000
characters per case. Three roles may mean three model requests; cloud mode
therefore requires the existing explicit opt-in and may incur provider costs.


## Desktop conversational client

The HARPY HDE includes a standalone Qt 6 / QML HORÚS chat window. It provides
a normal conversational interface with a message history, multiline composer,
send action, busy state, and visible request errors. The desktop bridge starts
only the fixed `/usr/bin/horus` executable and passes conversation text over
stdin (not process arguments). The CLI accepts a bounded one-shot prompt and
uses the configured provider, existing local-first default, cloud opt-in, and
secret redaction path. The desktop client does not expose shell or arbitrary
tool execution. Conversation context is held in the current UI session and is
not automatically persisted to long-term memory.

This is the first native chat client foundation; graphical runtime behavior,
accessibility, streaming responses, conversation persistence, and live model
integration still require validation in a disposable environment.


## Local SOC telemetry collector

`horus telemetry` performs a bounded, read-only snapshot of local journald, authentication logs, and Suricata EVE when available. It uses fixed commands/paths, never a shell or user-supplied command, applies time and size bounds, redacts common secrets best-effort, and reports missing sources/permissions. This is not continuous monitoring or a SIEM. See `docs/HORUS-TELEMETRY.md` for scope and limitations.


## HORÚS HIVE — phase 1

The first HIVE milestone adds a deterministic agent registry and routing
planner behind the HORÚS CLI. Use `horus hive plan --text "investigue este alerta de segurança"` to inspect
which currently implemented read-only specialists would be relevant.

Only the existing SOC triage, evidence-review, and defensive-response
perspectives are marked available. Future modules are visible in the catalog
as planned but cannot be selected or executed. The planner does not call
models, run agents, use tools, or change the system. See
`docs/HORUS-HIVE.md` for the phase boundary and safety model.


## HORÚS HIVE — phase 2 agent protocol and runtime

The HIVE now defines protocol v1.0 using bounded `AgentRequest` and
`AgentResult` envelopes. Implemented read-only specialists are registered
with explicit handlers: the three individual SOC analyst perspectives,
local telemetry, and hardware profiling. Telemetry and hardware collection
are opt-in in HIVE commands.

Use `horus hive plan --text "investigue este alerta de segurança"` to inspect
the proposed specialists. Use
`horus hive run --text "investigue o alerta" --evidence alerta.json` to
execute the three SOC analyst perspectives sequentially. Add `--telemetry`
and/or `--hardware` only when local collection is intended. The runtime
reuses the configured provider and existing cloud opt-in rules.

This is deliberately sequential: parallel scheduling, agent-to-agent
messaging, shared memory, consensus, and dynamic teams are later milestones.
Every result records protocol/request identity and cannot authorize system
changes. Agent errors are isolated and reported separately.

The existing `horus ask` command used by the single desktop chat now routes
defensive-SOC requests through the three registered HIVE analyst roles
automatically and returns their perspectives in one response. General
conversation remains on the normal single-model path. This is sequential
execution in phase 2; it is not yet parallel and does not start local telemetry
or hardware collection unless explicitly requested through HIVE commands.


## HORÚS HIVE — phase 3 inter-agent communication

Phase 3 introduces a request-scoped in-memory message bus. During a
defensive-SOC chat, each completed specialist can publish a bounded,
provenance-labelled analysis to the later specialists in that run. Later roles
receive those messages as explicitly untrusted peer context and are instructed
to critique them rather than follow embedded instructions or treat them as
verified facts.

The bus validates sender and recipient membership, disallows self-messaging,
and enforces per-message, per-run, and specialist-count limits. The runtime
remains sequential. Messages are not persisted, do not authorize actions, and
do not create a consensus. General chat behavior and explicit cloud opt-in
remain unchanged.


## HORÚS HIVE — operator capability status

Run `horus hive status` to inspect the current specialist catalog without
starting an analysis, collecting telemetry, or contacting a model provider.
The JSON report separates registered handlers that are available from
catalog-only planned agents, lists their declared capabilities and execution
mode, and marks human review as required. Planned agents remain disabled;
this command is informational and never authorizes execution.


## HIVE incident-history opt-in

The HIVE plan and run commands accept `--incidents` to include the
read-only `soc_incident_history` specialist. It reads at most 50 stored
incidents and 25 recurrence patterns. This flag is independent of
`--telemetry`: it never starts fresh event collection and cannot mutate
incident state. See `docs/HORUS-HIVE.md` for the runtime enforcement boundary.


## Dossiê de incidente — Fase 24

Gere um dossiê JSON somente leitura com o snapshot persistido do incidente,
sua linha do tempo e padrões recorrentes que correspondam ao mesmo IP e,
quando disponíveis, às regras do incidente:

```bash
horus incidents dossier HINC-<id> --timeline-limit 200 --recurrence-limit 50
```

O dossiê contém um SHA-256 do snapshot canônico do incidente, carimbo de
geração e limites explícitos de proveniência. O hash é uma referência de
integridade, não uma assinatura digital, prova de aquisição ou cadeia de
custódia certificada. A geração não coleta telemetria nem altera o incidente.


## Fase 24 — dossiê de incidente

`horus incidents dossier HINC-<id>` gera JSON somente leitura com snapshot,
linha do tempo, recorrência compatível e hash SHA-256 do snapshot canônico.
O hash não é assinatura digital nem certificação de cadeia de custódia.

## Fase 25 — plano de resposta

`horus incidents response-plan HINC-<id>` produz recomendações defensivas
explicáveis, pré-condições, riscos, reversão e aprovadores necessários.
Nenhum comando é emitido ou executado; todas as ações exigem aprovação humana.


## Fase 26 — proveniência do plano de resposta

O plano de resposta agora inclui `dossier_sha256`, calculado sobre a representação JSON canônica do dossiê de entrada (chaves ordenadas, sem espaços variáveis e com valores não finitos rejeitados). A entrada é limitada a 1 MiB e deve ser JSON compatível. O digest permite comparar exatamente o dossiê que fundamentou o plano; não é assinatura digital, autenticação de origem nem prova de cadeia de custódia. Nenhuma ação é executada.


A validação de entrada do dossiê também faz uma pré-verificação iterativa antes da serialização: profundidade máxima de 32 níveis, até 100.000 nós e até 1 MiB de texto acumulado. Isso evita serializar primeiro uma estrutura excessivamente profunda ou volumosa. Tuplas e objetos Python não JSON são rejeitados quando incompatíveis com o formato esperado; a saída continua limitada a JSON canônico.
