# HARPY OS — Project Status

**Last updated:** 2026-12-27  
**Phase:** Parallel engineering — CORE/INSTALLER/HDE source validation and HARPY Native Kernel Phase 3 experimental build; archived signed-module QEMU smoke passed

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
- [x] Phase 3 build run 52025847531 authenticated Linux 6.18.69, migrated the Debian Trixie fallback config, compiled `bzImage` and matching modules, and booted the exact extracted tar.zst contents in QEMU with forced module-signature enforcement. The signed probe loaded and the unsigned copy was rejected; checksums passed and the artifact uploaded.
- [ ] Phase 3B: pin immutable build-container digest and Debian snapshot, lock all dependency versions, review the actual Kconfig diff, and establish independent reproducibility.
- [x] Add safe Kconfig comparison utility and fixture tests; reproducible build, SBOM, and provenance pipeline remain pending.
- [x] Experimental classical RSA module-signature enforcement: run 52025847531 observed `sig_enforce=Y`, loaded a module signed by the build's ephemeral key, and rejected the unsigned copy in QEMU, including from the extracted archive.
- [x] Avoid GitHub artifact path collisions by shipping the complete module tree inside a checksummed tar.zst archive; the build verifies the archive and internal/module checksums, extracts it, and boots that exact kernel in QEMU in run 52025847531.
- [ ] Independently download the uploaded GitHub artifact and run the separate QEMU consumer workflow.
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
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] Post-quantum cryptography integration.
- [x] Experimental native kernel image and module-tree compile/package prototype; run 52025847531 compiled the kernel, enforced classical module signatures, booted signed and unsigned probes, round-tripped the checksummed archive, and uploaded the artifact. The native kernel remains experimental.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

Automated source, package, firewall-parser, HDE build/QML smoke, live-build configuration, shell, and kernel diagnostic checks have passed on recent feature-branch commits. Run 52025847531 built the experimental Linux 6.18.69 image and full matching module tree, forced classical module-signature enforcement, accepted the signed probe, rejected its unsigned copy, verified all internal/module checksums, extracted the checksummed tar.zst, repeated the QEMU probe using the extracted kernel and modules, and uploaded the archive. The separate consumer workflow that downloads the GitHub artifact remains pending. Phase 3B reproducible-build inputs, PQC module signing, Secure Boot, full ISO boot/install, physical hardware, and HDE Wayland VM validation remain open.

Latest complete kernel build, archive round-trip and signed/unsigned QEMU probe: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/52025847531
Latest branch shell and source checks: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51336687296 and https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51336687279
See VALIDATION-REPORT.md and HARPY-NATIVE-KERNEL.md for verified scope and remaining runtime gates.
