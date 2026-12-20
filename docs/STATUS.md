# HARPY OS — Project Status

**Last updated:** 2026-12-19  
**Phase:** 3 — HARPY HDE initial source implementation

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
- [x] Read-only harpyctl commands for version, status, doctor, security, hardware, storage, network, updates, and logs.
- [x] Periodic read-only systemd health report service and six-hour timer.
- [x] Live-build configuration stages package lists, overlays, executable chroot hooks, and the native HDE source tree.
- [x] Debian Trixie CI validates package availability/dependency resolution and nftables syntax.

## HARPY INSTALLER source implemented
- [x] Debian Calamares package manifest in a separate installer package list.
- [x] Calamares workflow for welcome, locale, keyboard, partition, user, summary, install, and completion.
- [x] HARPY branding, custom SVG art, stylesheet, and slideshow.
- [x] Guided/manual partition configuration, ext4/Btrfs/XFS, GPT, and optional LUKS1 source configuration.
- [x] Live package cleanup before initramfs generation.
- [x] Branded launcher, LightDM/XFCE live host, PolicyKit agent, and desktop shortcut source.
- [x] Installer documentation and disposable-VM test plan.
- [x] Calamares YAML, branding SVGs, package availability, and dependency simulation pass in combined CI.
- [x] Latest combined CORE/INSTALLER/HDE validation passed on commit c9551fdabef1d15b2b38691386f8db6c64718660.

## HARPY SECURITY ARSENAL initial source implemented
- [x] Curated Debian-native SOC/network visibility, DFIR/malware triage, host audit, and authorized AppSec package manifests.
- [x] Preinstalled `harpy-arsenal` CLI and desktop application entry.
- [x] SOC workflows for Suricata rule updates/config validation, packet analysis, local ClamAV scanning, and Lynis audit.
- [ ] Package availability/dependency closure validation for all Arsenal manifests in Debian Trixie CI.
- [ ] Runtime validation of Suricata, PCAP capture permissions, ClamAV signatures, and DFIR workflow in disposable VM.
- [ ] Centralized SIEM/EDR enrollment integration and resource/retention testing.

## HORÚS AI initial framework implemented
- [x] Local-first orchestrator source with Ollama, OpenAI Responses, Anthropic Messages, and Gemini API adapters.
- [x] Online backends require explicit opt-in; provider API keys are environment-only and are not stored in config.
- [x] Defensive SOC triage prompt and local SOC knowledge pack for IDS, Windows/Linux events, cloud identity, severity, and evidence handling.
- [x] Evidence size cap and best-effort redaction for common secret patterns.
- [x] SymPy deterministic math interface behind a restricted AST parser; arbitrary Python execution is not permitted.
- [x] Read-only analysis interface: no shell execution or autonomous response actions.\n- [x] Opt-in four-tier local memory substrate (working, episodic, semantic, procedural), JSONL storage, redaction, bounded files, and audit events.\n- [x] HORÚS CLI memory management commands; memory disabled by default and stored locally only.
- [ ] Debian Trixie package/dependency validation, build staging, and unit CI pass (hardware and memory tests added; CI execution pending).
- [ ] Runtime integration with a local model runtime and verified model weights.
- [ ] Cloud provider credentials/configuration and privacy review.
- [ ] MITRE ATT&CK/Sigma retrieval index and SIEM event-source connectors.
- [ ] Multi-model council, policy broker, approval UI, audit trail, and SOC benchmark suite.

## WINBRIDGE Windows compatibility foundation implemented
- [x] Wine-first runtime discovery and CLI foundation.
- [x] Read-only PE candidate inspection with SHA-256; no malware verdicts.
- [x] Per-application Wine prefix creation with user-only directory permissions.
- [x] Explicit confirmation required before launching a Windows executable.
- [x] Debian package manifest for Wine/Wine64/Winetricks and image-staged CLI.
- [x] Unit and image integration tests added to CI.
- [ ] Debian Trixie package/dependency closure and CI validation pass.
- [ ] HDE file-manager association, right-click actions, install wizard, and application launchers.
- [ ] Reviewed Winetricks recipes and dependency workflow.
- [ ] Optional QEMU/KVM VM profiles and Windows guest provisioning.
- [ ] Runtime tests in disposable VM and physical hardware.

## ANTSPY endpoint visibility foundation implemented
- [x] Local read-only process inventory without command-line argument collection.
- [x] Read-only socket metadata through iproute2/ss; no remote probes or connection attempts.
- [x] Telemetry service candidates labeled as candidates, not malware verdicts.
- [x] Local event store with restrictive permissions and SHA-256 hash-chained event/audit ledgers.
- [x] Explicit retention cleanup for ANTSPY-owned event records only; system logs and external evidence are untouched.
- [x] Cleanup requires typed confirmation and writes an separate hash-chained audit record to the separate audit ledger.
- [x] Terminal dashboard, Zenity graphical panel with dedicated “Limpar logs” confirmation button, CLI wrapper, desktop launcher, image overlay, and unit/integration tests.
- [ ] HORÚS AI triage integration and file-integrity monitoring.
- [ ] Runtime/resource validation in a disposable Debian Trixie VM.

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
- [ ] Security Arsenal integration.
- [x] HORÚS AI initial orchestration and read-only SOC triage source.
- [ ] HORÚS AI runtime/model provisioning, retrieval connectors, and permission broker.
- [x] ANTSPY endpoint visibility/privacy foundation (0.1.0); response automation and deeper telemetry analysis remain planned.
- [x] WINBRIDGE Wine-first compatibility foundation; HDE and QEMU/KVM integration remain planned.
- [ ] Post-quantum cryptography integration.
- [ ] Native kernel research prototype.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

Automated source, package, firewall-parser, HDE build/QML smoke, and live-build configuration checks are green. These do not prove a bootable ISO or a working graphical Wayland session. No full ISO build, successful disk install, reboot, Secure Boot validation, Calamares disk operation, or HDE Wayland VM session is claimed yet.

Latest combined validation: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50554288262
See VALIDATION-REPORT.md for the verified scope and remaining runtime gates.
