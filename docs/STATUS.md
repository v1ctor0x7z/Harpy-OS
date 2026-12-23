# HARPY OS — Project Status

**Last updated:** 2026-12-23  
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
- [x] Experimental OpenSSL EVP adapter implemented on `feat/harpy-pqc-evp-adapter`: 3 ML-KEM, 3 ML-DSA and all 12 FIPS 205 SLH-DSA SHA2/SHAKE `s`/`f` variants.
- [x] OpenSSL 3.5.10 Debian Trixie default-provider discovery and representative KEM/signature operation smoke tests passed.
- [x] 18 selected NIST ACVP deterministic key-generation cases passed, covering all ML-KEM, ML-DSA and SLH-DSA parameter sets.
- [x] 30 selected NIST ACVP signature-verification cases passed (one valid and one invalid signature for each of 3 ML-DSA and 12 SLH-DSA parameter sets).
- [x] Strict C build and functional/negative tests passed across all 18 exposed algorithm variants, including exact signature-length validation.
- [x] Bidirectional OpenSSL/liboqs interoperability passed for all 18 variants with liboqs built using `OQS_USE_OPENSSL=OFF`.
- [x] AddressSanitizer and UndefinedBehaviorSanitizer passed the 18-variant adapter functional suite with leak detection enabled: [PQC run 51210975883](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51210975883), commit `15a50b79667f881b1380cd00269d76b176830619`.
- [x] Five-iteration benchmark completed for all 18 variants; latest CSV uploaded as [GitHub Actions artifact](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576/artifacts/17613520108).
- [x] Dedicated Debian Trixie PQC workflow passed: [run 51209834441](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51209834441), commit `4717f627bfe7ca0cfc68bf743d205b2a1c004b48`.
- [x] HPM update-trust architecture documented in docs/HARPY-PQC-UPDATE-TRUST.md using accepted TUF TAP 21 ML-DSA-65/1 profile.
- [x] Isolated HPM proof-of-concept added on `feat/harpy-hpm-tap21-poc`: OpenSSL EVP ML-DSA-65 signer bridged to go-tuf v2.6.0, four separate ephemeral role keys, TUF root/targets/snapshot/timestamp metadata, target hashes, round-trip, tamper, wrong-key, scheme/version and threshold tests.
- [ ] Dedicated Go 1.27.5/OpenSSL TAP 21 CI run must pass before this proof is marked tested.
- [ ] Select and qualify a production provider and supported algorithm profile for the target Debian release.
- [x] Initial DER import fuzzing passed 20,000 libFuzzer executions from 108 seeds covering all 18 algorithm identifiers (435 MiB peak RSS, no crash or sanitizer finding): [PQC run 51212508576](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576).
- [x] Signature-verification libFuzzer campaign passed 20,000 executions from 105 seeds across all 15 signature algorithms (66 inline coverage counters / 81 features, 379 MiB peak RSS, no crash/sanitizer finding): [PQC run 51214176928](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51214176928).
- [ ] Complete signature fuzz review and extend coverage to ML-KEM decapsulation/ciphertexts and future HPM/TUF metadata parsing.
- [ ] Complete side-channel evaluation, external cryptographic review and target-device benchmarks.
- [ ] Implement protected key storage, role separation, rotation, revocation, backup and recovery procedures.
- [ ] Implement the production HPM TUF client, trusted bootstrap, root rotation, threshold policy, rollback/freeze/expiry handling, downgrade resistance and compatibility tests; the current branch is a local ephemeral signing proof only.
- [ ] Complete protocol threat modeling and operator approval controls before integration into any production workflow.
- [ ] No PQC implementation is merged into `main` or included in a HARPY OS release artifact; this adapter remains isolated on its feature branch.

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
- [ ] HARPY Package Manager (HPM) production client and signed repository (an isolated TAP 21 signing/metadata proof exists on `feat/harpy-hpm-tap21-poc`; no release integration).
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] HARPY PQC production integration, key management and protocol binding (experimental EVP adapter exists only on an unmerged feature branch).
- [ ] Native kernel research prototype.

## Status vocabulary
- **Planned:** design or selection only.
- **Specified:** architecture and interfaces documented; no implementation implied.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

Automated source, package, firewall-parser, HDE build/QML smoke, and live-build configuration checks do not prove a bootable ISO or a working graphical Wayland session. No full ISO build, successful disk install, reboot, Secure Boot validation, Calamares disk operation, or HDE Wayland VM session is claimed yet.

See VALIDATION-REPORT.md for the verified scope and remaining runtime gates.