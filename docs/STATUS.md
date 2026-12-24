# HARPY OS — Project Status

**Last updated:** 2026-12-23  
**Phase:** Parallel engineering — CORE/INSTALLER/HDE source validation and HARPY Native Kernel Phase 3 experimental build

## Repository foundation
- [x] Project overview, master architecture, staged roadmap, and security principles.
- [x] GitHub Actions shell syntax workflow.
- [x] HARPY CORE and INSTALLER static validation workflow.

## HARPY NATIVE KERNEL architecture foundation
- [x] Dual-track architecture: Debian kernel remains stable fallback; HARPY maintains a separately versioned upstream-LTS-derived kernel line.
- [x] PQC role separation: ML-DSA/SLH-DSA signatures, ML-KEM key establishment, symmetric disk encryption, and boot-chain verification are not conflated.
- [x] Read-only `harpy-kernel-doctor` inventory for Secure Boot visibility, lockdown, module-signature enforcement, selected config flags, and TPM device presence.
- [x] Fixture-based tests for diagnostic output and conservative PQC status reporting.
- [x] Complete Phase 2 baseline selection: freeze authenticated upstream Linux 6.18.69 source archive, stable commit, signer fingerprint, and SHA-256 for engineering builds; Debian Trixie amd64 6.12.122-1 remains fallback.
- [x] Verify official 6.18.69 archive signature in GitHub Actions against kernel.org's published Greg Kroah-Hartman primary fingerprint; compute and commit archive SHA-256.
- [x] Select Debian Trixie amd64 toolchain baseline: GCC/G++ 14.2.0-19, binutils 2.44-3; Clang 19.1.7-3+b1 as optional comparison.
- [x] Document Debian config extraction, Kconfig migration/diff procedure, and amd64 driver compatibility inventory.
- [x] Phase 3A pipeline executed successfully in GitHub Actions run 51319479605: authenticated Linux 6.18.69, migrated the Debian Trixie fallback config, compiled `bzImage` and modules, installed a matching `6.18.69-harpy-exp1` module tree, and uploaded build evidence. This older run did not yet test forced module-signature enforcement in QEMU.
- [ ] Phase 3B: pin immutable build-container digest and Debian snapshot, lock all dependency versions, review the actual Kconfig diff, and establish independent reproducibility.
- [x] Add safe Kconfig comparison utility and fixture tests; reproducible build, SBOM, and provenance pipeline remain pending.
- [x] Experimental classical module-signature enforcement profile: `CONFIG_MODULE_SIG_FORCE=y`, signed-module probe and unsigned-module rejection test are implemented in the current Phase 3 workflow; the updated full build/QEMU run is still in progress or queued.
- [ ] Kernel hardening config review, patch queue, KUnit/selftests, CVE backport ledger, and broader amd64 VM/hardware compatibility matrix.
- [ ] ML-DSA/PQC module-signature validation on the exact target kernel; the current CI signing probe uses an ephemeral classical RSA key and is not PQC.
- [x] Add disposable OpenSSL self-tests for ML-DSA-65 sign/verify/tamper rejection and ML-KEM-768 encapsulation/decapsulation; SLH-DSA is capability-detected. Debian Trixie CI passed on run 51336066601: ML-DSA-65, ML-KEM-768, SLH-DSA-SHA2-128s, manifest signature/hash verification, and rejection of tampered artifacts and unknown keys.
- [x] Add initial HARPY PQC integration contract and threat model.
- [x] Add experimental fixed-format ML-DSA-65 single-artifact manifest verifier; local positive, tamper, and wrong-key checks passed; Debian Trixie CI run 51336066601 also confirmed all three rejection/verification paths.
- [ ] End-to-end Secure Boot, initramfs, TPM measured boot, rollback, revocation, and recovery validation.
- [ ] Independent kernel and cryptographic security review.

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

## HPM initial source implemented
- [x] Read-only installed-package, update, search, and metadata commands through Debian APT/dpkg.
- [x] Install/remove/upgrade (APT dist-upgrade) require an APT simulation followed by an exact interactive approval phrase and sudo authentication.
- [x] Strict package-name validation; no arbitrary command, URL, local package path, or custom repository input.
- [x] Mocked tests for simulation gating, cancellation, invalid names, and source/overlay synchronization.
- [ ] Debian VM transaction tests, rollback strategy, repository-management UI, and signed HARPY repository bootstrap remain pending.

## ANTSPY initial source implemented
- [x] Opt-in local-only read-only endpoint inventory (uptime, memory, process count, interface state, socket counts).
- [x] Explicit JSON evidence snapshots with exclusive file creation, owner-only permissions, and SHA-256 sidecar verification.
- [x] Synthetic procfs/sysfs tests for privacy boundaries, integrity verification, tamper detection, and no-overwrite behavior.
- [ ] Debian VM runtime validation, long-term evidence retention policy, signed chain-of-custody export, and operator review.
- [ ] Continuous monitoring/service mode remains intentionally unimplemented pending a documented privacy and resource policy.

## WINBRIDGE initial source implemented
- [x] Optional Wine CLI with dedicated per-user prefix, explicit CREATE/RUN confirmations, fixed argv execution, and no shell.
- [x] Existing non-empty prefixes and unsafe prefix path types are rejected.
- [x] Mocked tests cover prefix permissions, confirmation, extension/path validation, and source/overlay synchronization.
- [ ] Wine package/dependency installation and real application compatibility require disposable VM tests; Wine is not a sandbox and is not included in the default ISO.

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
- [ ] Debian Trixie package/dependency validation, build staging, and unit CI pass.
- [ ] Runtime integration with a local model runtime and verified model weights.
- [x] Optional local Sign in with ChatGPT plan bridge: OAuth/PKCE, OIDC/JWKS identity validation, explicit direct-use scope check, OS keyring storage, refresh-token serialization, model discovery, and streamed Responses requests with store=false.
- [x] ChatGPT plan bridge unit tests and live-build overlay staging.
- [ ] Interactive OAuth consent, eligible-account inference smoke test, and desktop keyring unlock validation.
- [ ] Cloud provider credentials/configuration and privacy review.
- [ ] MITRE ATT&CK/Sigma retrieval index and SIEM event-source connectors.
- [ ] Multi-model council, policy broker, approval UI, audit trail, and SOC benchmark suite.

## HARPY HDE initial source implemented
- [x] Qt 6 / QML / C++ shell source and CMake build definition.
- [x] Labwc Wayland session definition and desktop-shell autostart.
- [x] Local read-only CPU, memory, root storage, uptime, nftables, and AppArmor status bridge.
- [x] Allowlisted application launch interface; no arbitrary shell-command execution from QML.
- [x] HORÚS AI, ANTSPY, HPM, WINBRIDGE, and Security Arsenal launcher entries use fixed executable paths; QML cannot supply arbitrary commands.
- [x] Embedded HORÚS chat panel calls a bounded one-shot stdin interface asynchronously, with output caps and a five-minute timeout.
- [x] Explicit “Conectar ChatGPT” action opens the separate OAuth consent flow in the fixed terminal launcher.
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
- [x] HPM initial guarded APT frontend; signed HARPY repository management remains pending.
- [ ] Security Arsenal integration.
- [x] HORÚS AI initial orchestration and read-only SOC triage source.
- [ ] HORÚS AI runtime/model provisioning, retrieval connectors, and permission broker.
- [x] ANTSPY initial local read-only endpoint inventory and evidence integrity module; continuous monitoring and response actions remain pending.
- [x] WINBRIDGE initial optional Wine launcher; application compatibility and VM isolation tests remain pending.
- [ ] Post-quantum cryptography integration.
- [x] Experimental native kernel image and module-tree compile/package prototype; one earlier minimal QEMU boot succeeded, but the newest enforced-signature build and module-loader probe remain unverified.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

Automated source, package, firewall-parser, HDE build/QML smoke, live-build configuration, shell, and kernel diagnostic checks have passed on recent feature-branch commits. A native Linux 6.18.69 experimental image and matching modules have compiled; an earlier minimal QEMU boot passed. The latest workflow adds forced module-signature enforcement and a signed/unsigned module probe, but that newer end-to-end run has not yet produced a verified result. No full HARPY ISO build, disk installation, physical hardware validation, Secure Boot enforcement, PQC boot chain, or HDE Wayland VM session is claimed.

Latest kernel build evidence: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51319479605
Latest shell validation: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51334520908
See VALIDATION-REPORT.md and HARPY-NATIVE-KERNEL.md for verified scope and remaining runtime gates.
