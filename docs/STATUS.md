# HARPY OS — Project Status

**Last updated:** 2026-12-22  
**Phase:** 3 — HARPY HDE initial source implementation; release validation pending

## Repository foundation
- [x] Project overview, master architecture, staged roadmap, and security principles.
- [x] GitHub Actions shell syntax workflow.
- [x] Static validation workflows for CORE, INSTALLER, HDE, SECURITY ARSENAL, and HORÚS source checks.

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
- [x] Debian Trixie CI checks package availability/dependency resolution and nftables syntax for the configured package manifests.

## HARPY INSTALLER source implemented
- [x] Debian Calamares package manifest in a separate installer package list.
- [x] Calamares workflow for welcome, locale, keyboard, partition, user, summary, install, and completion.
- [x] HARPY branding, SVG assets, stylesheet, and slideshow.
- [x] Guided/manual partition configuration, ext4/Btrfs/XFS, GPT, and optional LUKS1 source configuration.
- [x] Live package cleanup before initramfs generation.
- [x] Branded launcher, LightDM/XFCE live host, PolicyKit agent, and desktop shortcut source.
- [x] Installer documentation and disposable-VM test plan.
- [x] Static YAML/SVG checks, package availability, and dependency simulation pass in the documented CI validation.
- [ ] Calamares install/reboot cycle on a disposable VM.

## HARPY SECURITY ARSENAL initial source implemented
- [x] Curated Debian-native SOC/network visibility, DFIR/malware triage, host audit, and authorized AppSec package manifests.
- [x] harpy-arsenal CLI and desktop application entry.
- [x] Initial workflows for Suricata rule updates/config validation, packet analysis, local ClamAV scanning, and Lynis audit.
- [x] Static launcher and manifest-presence tests.
- [x] CI workflow enumerates package manifests, checks package names against Debian Trixie, and simulates dependency installation.
- [ ] Runtime validation of Suricata, PCAP capture permissions, ClamAV signatures, and DFIR workflows in a disposable VM.
- [ ] Centralized SIEM/EDR enrollment integration, resource/retention testing, and production operational controls.

**Terminology:** the initial Arsenal CLI, manifests, and local workflows are implemented. The broader SIEM/EDR integration is not implemented; these are separate milestones.

## HORÚS AI initial framework implemented
- [x] Local-first orchestrator source with Ollama, OpenAI Responses, Anthropic Messages, and Gemini API adapters.
- [x] Online backends require explicit opt-in; provider API keys are environment-only and are not stored in config.
- [x] Defensive SOC triage prompt and local SOC knowledge pack for IDS, Windows/Linux events, cloud identity, severity, and evidence handling.
- [x] Evidence size cap and best-effort redaction for common secret patterns.
- [x] SymPy deterministic math interface behind a restricted AST parser; arbitrary Python execution is not permitted.
- [x] Read-only analysis interface: no shell execution or autonomous response actions.
- [x] Initial source-level tests exist for core HORÚS behavior.
- [ ] Debian Trixie package/dependency validation, build staging, and complete unit CI coverage.
- [ ] Runtime integration with a local model runtime and verified model weights.
- [ ] Cloud provider credentials/configuration and privacy review.
- [ ] MITRE ATT&CK/Sigma retrieval index and SIEM event-source connectors.
- [ ] Multi-model council, policy broker, approval UI, audit trail, and SOC benchmark suite.

## HARPY HDE initial source implemented
- [x] Qt 6 / QML / C++ shell source and CMake build definition.
- [x] Labwc Wayland session definition and desktop-shell autostart.
- [x] Local read-only CPU, memory, root storage, uptime, nftables, and AppArmor status bridge.
- [x] Allowlisted application launch interface; no arbitrary shell-command execution from QML.
- [x] Initial Brazilian harpy visual assets and dark graphite/neon-green UI.
- [x] Live-build source staging and in-chroot compile hook.
- [x] HDE source tests, Debian Qt build, installation, and offscreen QML smoke validation passed on the recorded validation revision.
- [x] Clean Debian Trixie live-build configuration and HDE source/hook staging pass with lb config --validate.
- [ ] HDE session launches and renders correctly in a disposable Wayland VM.
- [ ] Accessibility, scaling, keyboard navigation, multi-monitor, and fallback tested.

## HARPY PQC foundation
- [x] Architecture scope and implementation plan documented in docs/HARPY-PQC.md.
- [x] OpenSSL default-provider capability probe added to Debian Trixie CI for ML-KEM-768, ML-DSA-65, and SLH-DSA-SHA2-128s.
- [x] OpenSSL 3.5.10 runtime discovery and initial ML-KEM/ML-DSA/SLH-DSA operation smoke tests passed in the earlier Debian Trixie CI run (commit 1a46c4b); this is provider-operation evidence only.
- [x] Selected deterministic NIST ACVP key-generation vectors pinned by immutable upstream commit and source blob IDs.
- [x] OpenSSL EVP-based deterministic key-generation comparison harness added; expanded to nine selected ACVP cases spanning ML-KEM-512/768/1024, ML-DSA-44/65/87 and SLH-DSA-SHA2-128s/192s/256s (latest CI result pending).
- [x] Corrected ACVP harness and complete Debian Trixie validation workflow passed on commit `9bbe0e53f9676b06abb716990d9e3da2af495088` (GitHub Actions run 51201289422).
- [ ] Select and verify a maintained cryptographic provider/library for production use on the target Debian release.
- [ ] Implement ML-KEM key encapsulation behind a narrow provider interface.
- [ ] Implement ML-DSA and SLH-DSA signing/verification behind explicit algorithm identifiers.
- [x] Expanded deterministic parameter-set coverage and added negative tests for altered ML-KEM ciphertext (implicit rejection), malformed ciphertext length, wrong signature keys, tampered signatures and messages (latest CI result pending).
- [ ] Add independent implementation interoperability, fuzzing and performance baselines.
- [ ] Complete external security review; CI success is not CAVP/FIPS 140 validation or side-channel assurance.
- [ ] Define key generation, storage, rotation, revocation, backup, and recovery procedures.
- [ ] Evaluate hybrid classical/PQC protocol integration where supported; define downgrade protections.
- [ ] Review all integration points and threat models before enabling PQC in a release.
- [ ] No PQC implementation is currently integrated into HARPY OS.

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
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] HARPY PQC cryptographic implementation and integration.
- [ ] Native kernel research prototype.

## Status vocabulary
- **Planned:** design or selection only.
- **Specified:** architecture and interfaces documented; no implementation implied.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

Automated source, package, firewall-parser, HDE build/QML smoke, and live-build configuration checks do not prove a bootable ISO or a working graphical Wayland session. No full ISO build, successful disk install, reboot, Secure Boot validation, Calamares disk operation, or HDE Wayland VM session is claimed yet.

See VALIDATION-REPORT.md for the verified scope and remaining runtime gates.