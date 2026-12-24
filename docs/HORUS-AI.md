# HORÚS AI — Engineering Specification

## Product goal
HORÚS is the local-first intelligence and SOC analysis layer of HARPY OS. It is designed to help operators interpret evidence, investigate alerts, understand telemetry, perform reproducible mathematical work, and prepare incident-response decisions.

The project does not claim a proprietary frontier foundation model, a human IQ score, or intelligence beyond known mathematical experts. Those properties cannot be created or verified by an OS package. HORÚS instead separates the assistant's orchestration, domain knowledge, deterministic tools, and language-model backends so the quality can be measured and improved.

## General assistant and specialized SOC modes

- **General mode:** the default for `horus chat`, `horus ask`, and the embedded HDE panel. It supports broad conversation, engineering, software development, mathematics, science, Linux, defensive cybersecurity, research, and learning without forcing a SOC-report template.
- **SOC mode:** selected with `horus chat --mode soc`, `horus ask --mode soc`, or the HDE mode selector. It loads the dedicated defensive SOC prompt and local playbook. The `horus analyze` command always uses SOC mode.
- Changing the HDE mode clears its in-memory conversation context so general and incident-analysis instructions are not mixed. Both modes retain the same operator-approval and no-autonomous-execution boundaries.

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

## Embedded HDE chat interface

The HDE chat panel invokes the bounded one-shot command `horus ask` through a fixed executable path and stdin. It keeps a short conversation context in desktop memory only, caps input/output, and enforces a five-minute process timeout. The “Conectar ChatGPT” button starts the separate browser OAuth flow in a terminal; authorization remains explicit. This UI does not expose model tool execution or privileged OS actions.

## Current commands
```bash
horus status
horus chat
horus chat --mode soc
printf 'Explain a Linux namespace' | horus ask
printf 'Analyze this alert' | horus ask --mode soc
horus configure --provider ollama --model MODEL_ID
horus configure --provider openai --model MODEL_ID --allow-cloud
horus configure --provider anthropic --model MODEL_ID --allow-cloud
horus configure --provider gemini --model MODEL_ID --allow-cloud
horus analyze /path/to/alert-or-log.json
cat alert.json | horus analyze -
# Para PCAP: exporte primeiro os metadados em texto/JSON com TShark.
tshark -r captura.pcap -T json > captura.json
horus analyze captura.json
horus soc
horus math simplify "(x**2 - 1)/(x - 1)"
horus math diff "x^3 + sin(x)" --variable x
horus math integrate "x^2" --variable x
horus math solve "x^2 - 4" --variable x
```

Set a cloud provider key in the user's shell or a managed secret facility; do not place it in `horus.toml`. The provider's current model ID should be copied from its official account/API documentation.

## Sign in with ChatGPT plan usage

HORÚS includes an optional local open-source Sign in with ChatGPT bridge. It
uses the user's explicit OAuth authorization for eligible Responses API
requests, independently of the OpenAI API-key provider. It requires the
separate `chatgpt.tokens.use.direct` grant and a secure OS keyring. No tokens
are written to the HORÚS TOML file or source control.

Commands and protocol details are documented in
[CHATGPT-PLAN-INTEGRATION.md](CHATGPT-PLAN-INTEGRATION.md). The feature is
local-only, does not expose a remote proxy, and does not pool subscription
allowances. A real interactive OAuth and inference test remains necessary
before calling the integration production-validated.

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
5. Add multi-model council and task routing, configurable by cost, privacy, latency, and evaluation score.
6. Build independent SOC/math evals and regression tests before expanding autonomy.

## Release status
The initial framework is source implemented and statically tested. It is not a trained foundation model, bundled model-weight distribution, complete SIEM, or autonomous response platform. Local inference requires a separately installed runtime and downloaded model; online inference requires a provider account, opt-in, and secret key.
