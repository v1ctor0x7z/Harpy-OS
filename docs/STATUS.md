# HARPY OS — Project Status

**Last updated:** 2026-12-23  
**Phase:** HORÚS investigative SOC workflows and source hardening; full ISO and VM runtime acceptance remain open

## Repository foundation
- [x] Project overview, master architecture, staged roadmap, and security principles.
- [x] GitHub Actions shell syntax workflow.
- [x] HARPY CORE and INSTALLER static validation workflow.

## HARPY CORE source implemented
- [x] Debian 13 Trixie amd64 package manifest covering init, network, firmware, storage, hardware tools, audio/Bluetooth foundation, and security baseline.
- [x] Chroot overlay for release identity, console branding, Brazilian Portuguese locale, keyboard, and timezone defaults.
- [x] nftables firewall configuration with default-deny inbound/forward rules, DHCP responses, and IPv4/IPv6 control traffic.
- [x] Conservative kernel/network sysctl baseline.
- [x] Persistent, compressed, size-bounded systemd journal configuration.
- [x] Editable audit watch rules for identities, privilege configuration, and SSH configuration.
- [x] AppArmor and auditd package/service integration in the staged image.
- [x] Read-only harpyctl commands for version, status, doctor, security, hardware, storage, network, updates, logs, and recovery diagnostics.
- [x] Recovery guide for GRUB rescue/emergency boot, external live media, data preservation, and safe service diagnosis.
- [x] Periodic read-only systemd health report service and six-hour timer.
- [x] Live-build configuration stages package lists, overlays, executable chroot hooks, and the native HDE source tree.
- [x] Debian Trixie CI validates package availability/dependency resolution and nftables syntax.
- [x] Integrated source/configuration CI passed on commit `e1e40d1eeda1e826108fdb15a663f641925275d2` (run 50641947234): CORE, INSTALLER, HDE, Arsenal, HORÚS, Qt build/QML smoke, nftables, Calamares YAML, and `lb config --validate`.
- [ ] Full ISO generation, UEFI/BIOS VM boot, Secure Boot, runtime service/network tests, and physical hardware validation.

## HARPY INSTALLER source implemented
- [x] Debian Calamares package manifest in a separate installer package list.
- [x] Calamares workflow for welcome, locale, keyboard, partition, user, summary, install, and completion.
- [x] HARPY branding, custom SVG art, stylesheet, and slideshow.
- [x] Guided/manual partition configuration, ext4/Btrfs/XFS, GPT, and optional LUKS1 source configuration.
- [x] Live package cleanup before initramfs generation.
- [x] Branded launcher, LightDM/XFCE live host, PolicyKit agent, and desktop shortcut source.
- [x] Installer documentation and disposable-VM test plan.
- [x] Calamares YAML, branding SVGs, package availability, and dependency simulation pass in combined CI.
- [x] Latest combined CORE/INSTALLER/HDE validation passed on commit e1e40d1eeda1e826108fdb15a663f641925275d2 (run 50641947234).

## HARPY SECURITY ARSENAL initial source implemented
- [x] Curated Debian-native SOC/network visibility, DFIR/malware triage, host audit, and authorized AppSec package manifests.
- [x] Preinstalled `harpy-arsenal` CLI and desktop application entry.
- [x] SOC workflows for Suricata rule updates/config validation, packet analysis, local ClamAV scanning, and Lynis audit.
- [x] Package availability/dependency closure validation for all Arsenal manifests in Debian Trixie CI.
- [ ] Runtime validation of Suricata, PCAP capture permissions, ClamAV signatures, and DFIR workflow in disposable VM.
- [ ] Centralized SIEM/EDR enrollment integration and resource/retention testing.

## HORÚS AI initial framework implemented
- [x] Local-first orchestrator source with Ollama, OpenAI Responses, Anthropic Messages, and Gemini API adapters.
- [x] Online backends require explicit opt-in; provider API keys are environment-only and are not stored in config.
- [x] Defensive SOC triage prompt and local SOC knowledge pack for IDS, Windows/Linux events, cloud identity, severity, and evidence handling.
- [x] Evidence size cap and best-effort redaction for common secret patterns.
- [x] SymPy deterministic math interface behind a restricted AST parser; arbitrary Python execution is not permitted.
- [x] Read-only analysis interface: no shell execution or autonomous response actions.
- [x] Opt-in four-tier local memory substrate (working, episodic, semantic, procedural), JSONL storage, redaction, bounded files, and audit events.
- [x] HORÚS CLI memory management commands; memory disabled by default and stored locally only.
- [x] Debian Trixie package/dependency validation and complete HORÚS source CI pass for the latest council integration (run 50641947234).
- [ ] Runtime integration with a local model runtime and verified model weights; end-to-end desktop chat runtime validation.
- [ ] Cloud provider credentials/configuration and privacy review.
- [ ] MITRE ATT&CK/Sigma retrieval index and SIEM event-source connectors.
- [x] Local read-only SOC telemetry collector source for journald, auth logs, and Suricata EVE; bounded, redacted, fixed-source, no shell execution.
- [x] Non-executing local approval broker foundation: digest-bound proposals, explicit operator confirmation, expiry, duplicate-decision rejection, owner-only ledger, and tests.
- [ ] Approval UI, authenticated operator identity, privileged executor (separate design/review), signed audit events, independent multi-model council, streaming chat, persistent conversation management, and SOC benchmark suite.

## HORÚS HIVE phase 1, phase 2, and phase 3 source implemented
- [x] Phase 1: typed agent contract, duplicate-safe registry, planned/implemented states, and bounded routing planner.
- [x] Phase 2: versioned AgentRequest/AgentResult protocol with bounded objective/evidence fields.
- [x] Phase 2: existing SOC triage, evidence-review, and defensive-response roles connected as individual registered handlers.
- [x] Phase 2: existing local telemetry and hardware-profile collectors connected as opt-in read-only specialists.
- [x] Phase 2: sequential dispatcher, per-agent failure isolation, request correlation, and execution-authority invariant.
- [x] Phase 2: CLI plan/run commands and image-overlay synchronization.
- [x] Phase 2: existing single chat entry point automatically routes defensive-SOC requests through the HIVE and returns one consolidated chat response; general chat retains its normal path.
- [x] Phase 3: request-scoped in-memory AgentMessageBus with explicit recipients, sender provenance, timestamps, and trust labels.
- [x] Phase 3: sequential specialist-to-specialist result sharing through bounded immutable request context.
- [x] Phase 3: SOC prompts explicitly treat peer analyses as untrusted data and critically review them.
- [x] Phase 3: message/context/result size budgets, recipient validation, and communication-failure isolation.
- [x] Phase 3 source implementation complete; latest phase 3 CI failure was traced to and fixed in the HDE QML model syntax.
- [x] HORÚS HIVE phase 1–6 source tests passed in integrated CI run 50641947234.
- [x] Phase 5 exact-commit source CI validation passed in run 50641947234.

- [x] HORÚS HIVE Phase 6: structured observed facts, hypotheses, and inferences with bounded source-line and analyst reference validation; human review and no-execution invariants retained.
- [x] Phase 6 exact-commit source CI validation passed in run 50641947234; source-reference checks remain structural and do not independently verify semantic support.
- [x] Phase 2 exact-commit source CI validation passed in run 50641947234.
- [x] Phase 4: bounded parallel dependency-wave scheduler with priority ordering and a maximum of three concurrent specialists.
- [x] Phase 4: failed-prerequisite skipping, unrelated-agent failure isolation, and deterministic result ordering.
- [x] Phase 5: structured critical synthesis across completed SOC specialist analyses, preserving agreement, dissent, evidence gaps, and uncertainty.
- [x] Phase 5: strict JSON schema validation; synthesis failure is isolated from specialist results; human review remains mandatory.
- [ ] Hard per-agent execution deadlines, process-level CPU/memory isolation, persistent memory, dynamic teams, and agent tool access remain future phases.

## HORÚS HIVE phase 4 source implemented
- [x] Independent specialists run concurrently in bounded waves (maximum three workers).
- [x] Explicit priority and prerequisite metadata; SOC triage precedes evidence and response specialists, which may then run concurrently.
- [x] Failed prerequisites skip dependent work; unrelated specialists remain isolated.
- [x] Runtime synchronized into the live image overlay.
- [x] Exact phase 4 source CI validation passed in run 50641947234.

## HORÚS advanced SOC / DFIR workflows implemented

- [x] Digital Forensics AI specialist: operator-supplied evidence only, deterministic source manifest, bounded timeline and human-review invariant.
- [x] Separate read-only Digital Forensics Workbench foundations for disk-image triage, filesystem artifact listing, selected memory-analysis plugins, browser-history review, timeline normalization and case metadata.
- [x] Cross-source incident context and bounded persisted incident history, with opt-in runtime enforcement.
- [x] Incident lifecycle timeline and multi-host authentication campaign correlation using explicit observed host, user, process and timestamp context.
- [x] Offline IOC feed validation and exact structured Suricata field matching; no network lookup or automatic blocking.
- [x] Opt-in investigative-context specialist joining operator evidence to persisted incidents and recurrence findings by exact normalized IP.
- [x] Read-only incident case dossier with bounded lifecycle timeline, recurrence context and input digest.
- [x] Deterministic defensive response plans with preconditions, risks, rollback considerations and required approvers; no commands or execution.
- [x] Response-plan provenance digest and bounded JSON depth/node/text validation.
- [x] Investigative-context scheduling correction: deterministic joins no longer depend on unrelated model-based triage/evidence handlers; missing evidence is reported as a failed specialist result, not hidden as a dependency skip.
- [x] Source and packaged HORÚS runtime copies synchronized.
- [x] Exact-commit HORÚS/CORE/INSTALLER source and Debian Trixie validation passed on commit `3f69018953d86592cc87eca1983b8f801bbbd18e` (run [51222492507](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51222492507)); Shell Checks passed in [51222492509](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51222492509).
- [ ] Semantic verification that each AI claim is actually supported by cited evidence; structural source-reference checks alone do not prove semantic support.
- [ ] Persistent tamper-resistant audit vault, independently authenticated operator identity, hard process-level CPU/memory isolation, and privileged response executor remain separate future milestones.

## HARPY HDE initial source implemented
- [x] Qt 6 / QML / C++ shell source and CMake build definition.
- [x] Labwc Wayland session definition and desktop-shell autostart.
- [x] Local read-only CPU, memory, root storage, uptime, nftables, and AppArmor status bridge.
- [x] Allowlisted application launch interface; no arbitrary shell-command execution from QML.
- [x] Initial Brazilian harpy visual assets and dark graphite/neon-green UI.
- [x] Live-build source staging and in-chroot compile hook.
- [x] HDE source tests, Debian Qt build, installation, and offscreen QML smoke validation passed on commit c9551fdabef1d15b2b38691386f8db6c64718660.
- [x] Clean Debian Trixie live-build configuration and HDE source/hook staging pass with lb config --validate.
- [ ] HDE session launches and renders correctly in a disposable Wayland VM.
- [ ] Accessibility, scaling, keyboard navigation, multi-monitor, and fallback tested.

## Runtime validation still required
- [ ] Full ISO build succeeds.
- [ ] Generated ISO SHA-256 is verified independently.
- [ ] ISO boots in a UEFI virtual machine.
- [ ] Secure Boot works with firmware Secure Boot actually enabled.
- [ ] Live LightDM/XFCE session and Calamares launch work.
- [ ] Unencrypted install to a disposable VM disk completes and boots.
- [ ] Optional encrypted root install, LUKS unlock, and recovery pass.
- [ ] HDE Wayland session starts and exits cleanly to the fallback.
- [ ] DHCP/DNS/IPv4/IPv6, AppArmor, auditd, and health timer pass at runtime.
- [ ] Physical hardware compatibility is recorded.

## Not yet implemented
- [ ] HARPY Package Manager (HPM) and signed repository.
- [ ] Security Arsenal runtime validation and broader SIEM/EDR integration.
- [x] HORÚS AI initial orchestration and read-only SOC triage source.
- [ ] HORÚS AI runtime/model provisioning and retrieval connectors.
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] Post-quantum cryptography integration.
- [ ] Native kernel research prototype.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

The final integrated source/configuration validation passed on commit `e1e40d1eeda1e826108fdb15a663f641925275d2`: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50641947234. This verifies recovery diagnostics and regression tests, source suites, Debian package/dependency checks, nftables parsing, Qt compilation/QML smoke test, Calamares YAML, and `lb config --validate`. Two ISO attempts (50641947763 and 50642502402) failed because the container workspace disappeared after package installation. The next retry removes shared mounts entirely and copies the source into the container. No ISO or VM installation is claimed yet.
See VALIDATION-REPORT.md for the verified scope and remaining runtime gates.
