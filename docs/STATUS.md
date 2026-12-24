# HARPY OS — Project Status

**Last updated:** 2026-12-24  
**Phase:** 3 — HDE integration and runtime acceptance preparation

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
- [x] Calamares LUKS keyfile ordering is regression-tested; crypttab keyscript and GRUB cryptodisk settings are asserted.
- [x] Explicit warning is enabled for encrypted root with an unencrypted `/boot`; that layout remains outside the automatic-keyfile supported profile.
- [x] Live package cleanup before initramfs generation.
- [x] Branded launcher, LightDM/XFCE live host, PolicyKit agent, and desktop shortcut source.
- [x] Installer documentation and disposable-VM test plan.
- [x] Calamares YAML, branding SVGs, package availability, and dependency simulation pass in combined CI.
- [x] Latest combined CORE/INSTALLER/HDE validation passed on commit c9551fdabef1d15b2b38691386f8db6c64718660.

## HPM initial source implemented
- [x] Read-only installed-package, update, search, and metadata commands through Debian APT/dpkg.
- [x] Install/remove/upgrade require APT simulation followed by exact operator confirmation and sudo authentication. Routine upgrade maps to non-removing `apt-get upgrade`; possible package removals require the explicit `full-upgrade` action and `FULL-UPGRADE` confirmation.
- [x] HPM source and image overlay are synchronized; tests cover conservative upgrade, full-upgrade confirmation, and rejection of package arguments in upgrade modes.
- [x] Strict package-name validation; arbitrary shell, URL, local package path, and repository input are not accepted.
- [x] Mocked tests cover simulation gating, cancellation, invalid package names, and source/overlay synchronization.
- [ ] Debian VM transaction tests, rollback strategy, graphical management, and signed HARPY repository bootstrap remain pending.

## ANTSPY initial source implemented
- [x] Opt-in local-only read-only endpoint inventory (uptime, memory, process count, interface state, socket counts).
- [x] Explicit JSON evidence snapshots with exclusive file creation, owner-only permissions, and SHA-256 sidecar verification.
- [x] Synthetic procfs/sysfs tests cover privacy boundaries, integrity verification, tamper detection, and no-overwrite behavior.
- [x] Bounded opt-in foreground monitoring with exact confirmation, 60–3600 s interval, 60–86400 s duration, 100-snapshot cap, and owner-only evidence directory.
- [ ] Debian VM runtime validation, signed chain-of-custody export, and retention policy remain pending.

## WINBRIDGE initial source implemented
- [x] Optional Wine launcher with a dedicated per-user prefix, explicit CREATE/RUN confirmations, fixed argv execution, and no shell.
- [x] Existing non-empty prefixes, symlinked prefixes, and invalid prefix path types are rejected.
- [x] Mocked tests cover prefix permissions, confirmation, executable validation, and source/overlay synchronization.
- [ ] Wine package installation and real application compatibility require disposable VM tests; Wine is not a sandbox and is not installed by default.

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
- [x] Read-only analysis interface: no shell execution or autonomous response actions.
- [x] Optional ChatGPT-plan provider using OAuth Authorization Code + PKCE, OIDC/JWKS validation, allowlisted Secret Service/KWallet keyring backends, direct-use scope checks, and non-stored Responses API streaming.
- [x] Bounded one-shot `horus ask` stdin interface for the embedded HDE chat panel; general-purpose mode is the default, with an explicit SOC mode and separate role prompts; cloud requests still require explicit `--allow-cloud` consent.
- [x] `horus analyze` explicitly selects SOC mode; invalid role values are rejected.
- [ ] Real interactive OAuth consent, account eligibility, unlocked Secret Service, and live inference smoke test remain pending.
- [ ] Debian Trixie package/dependency validation, build staging, and unit CI pass.
- [ ] Runtime integration with a local model runtime and verified model weights.
- [ ] Cloud provider credentials/configuration and privacy review.
- [ ] MITRE ATT&CK/Sigma retrieval index and SIEM event-source connectors.
- [ ] Multi-model council, policy broker, approval UI, audit trail, and SOC benchmark suite.

## HARPY HDE initial source implemented
- [x] Qt 6 / QML / C++ shell source and CMake build definition.
- [x] Labwc Wayland session definition and desktop-shell autostart.
- [x] Local read-only CPU, memory, root storage, uptime, nftables, and AppArmor status bridge.
- [x] Allowlisted application launch interface; HORÚS AI, ANTSPY, HPM, WINBRIDGE, and Security Arsenal fixed launch entries are integrated; no arbitrary shell-command execution from QML.
- [x] Embedded HORÚS chat panel uses an asynchronous fixed-path QProcess bridge, bounded input/output, a five-minute timeout, and a selectable Geral/SOC mode.
- [x] nftables and AppArmor service-state probes run asynchronously so slow `systemctl` calls do not block the HDE UI thread.
- [x] Separate ChatGPT OAuth connection action opens the authorization flow in the fixed terminal launcher.
- [x] Initial Brazilian harpy visual assets and dark graphite/neon-green UI.
- [x] Live-build source staging and in-chroot compile hook.
- [x] HDE source tests, Debian Qt build, installation, and offscreen QML smoke validation passed on commit c9551fdabef1d15b2b38691386f8db6c64718660.
- [x] Clean Debian Trixie live-build configuration and HDE source/hook staging pass with lb config --validate.
- [ ] HDE session launches and renders correctly in a disposable Wayland VM.
- [ ] Accessibility, scaling, keyboard navigation, multi-monitor, and fallback tested.

## Runtime validation completed and remaining
- [x] Full Debian 13 Trixie amd64 ISO build succeeds.
- [x] ISO and SHA-256 sidecar are transferred to the GitHub Actions artifact store.
- [x] Downloaded artifact passes `sha256sum -c` in an independent QEMU validation runner.
- [x] ISO boots through OVMF UEFI and the Debian GRUB live menu in QEMU.
- [x] Linux 6.12.122 kernel starts; systemd reaches `basic.target`; the live image reaches the serial `debian login:` prompt.
- [ ] Secure Boot works with firmware Secure Boot actually enabled.
- [ ] Live LightDM/XFCE graphical session is fully rendered and interactive; LightDM start was requested, but graphical acceptance is not yet claimed.
- [ ] Calamares graphical workflow and unencrypted installation to a disposable VM disk complete and boot.
- [ ] Optional encrypted root install, LUKS unlock, and recovery pass.
- [ ] HDE Wayland session starts and exits cleanly to the fallback.
- [ ] DHCP/DNS/IPv4/IPv6, AppArmor, auditd, and health timer pass at runtime.
- [ ] Physical hardware compatibility is recorded.

## QEMU UEFI smoke-test evidence — 2026-12-24
- ISO build run: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51495892409
- QEMU UEFI run: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51502222078
- The QEMU runner downloaded the uploaded ISO artifact and verified its SHA-256 sidecar before boot.
- OVMF UEFI loaded the Debian GRUB menu; the default live entry was booted with a temporary serial-console argument for observability.
- Serial evidence confirms Linux 6.12.122, the kernel command line, systemd `basic.target`, and the live serial login prompt.
- The test does not certify the graphical LightDM/XFCE session, Calamares installation, Secure Boot, or physical hardware.

## Not yet implemented
- [x] HPM initial guarded APT frontend; signed HARPY repository management remains pending.
- [x] Security Arsenal CLI and HDE launcher integration; runtime validation and complete tool dependency closure remain pending.
- [x] HORÚS AI initial orchestration and read-only SOC triage source.
- [ ] HORÚS AI runtime/model provisioning, retrieval connectors, permission broker, and runtime session validation.
- [x] ANTSPY initial local read-only inventory, evidence-integrity module, and bounded opt-in foreground monitoring; persistent service/daemon mode remains pending.
- [x] WINBRIDGE initial optional Wine launcher; file-association integration and real application compatibility remain pending.
- [ ] Post-quantum cryptography integration.
- [ ] Native kernel research prototype.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

The development branch has passed shell syntax and combined CORE/INSTALLER/HDE source validation on the latest relevant commits. The experimental ISO is now built and uploaded successfully, and its downloaded artifact passes SHA-256 verification in the QEMU workflow. The UEFI smoke test confirms the kernel and live userspace reach the serial login prompt. Graphical desktop, installation, Secure Boot, encrypted-root recovery, and physical hardware acceptance remain open gates. See VALIDATION-REPORT.md and INSTALLER-TEST-PLAN.md for the remaining acceptance work.
