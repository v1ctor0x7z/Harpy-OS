# HARPY OS — Project Status

**Current stage:** Core source hardening and release-test preparation. Status labels below distinguish code from runtime evidence.

## HARPY CORE
- [x] Debian 13 Trixie amd64 build configuration and package lists.
- [x] Baseline nftables, AppArmor, auditd, sysctl, and persistent journaling configuration.
- [x] Read-only \`harpyctl\` and restricted periodic health service.
- [x] Firmware-state inspection and recovery documentation.
- [x] Media inspection, checksum, installed-package SBOM, and build metadata tooling.
- [x] Diskless QEMU evidence harness for BIOS/SeaBIOS, UEFI, and Secure Boot, with monitor-driven GRUB serial console and guest-side health diagnostics (runtime ISO boot still pending).
- [x] Historical experimental ISO built on 2026-12-24 from release branch commit `f30c87b7b8c0fc0fa31ba5c6e554796f1f178f42`; artifact SHA-256 is recorded in `docs/BUILD.md` (not current `main`).
- [x] Historical OVMF UEFI smoke test for that exact artifact reached the Debian kernel, systemd `basic.target`, and Live login prompt (run `51502222078`; not current `main`).
- [ ] Rebuild the current `main` revision after the build-workspace guard correction.
- [ ] Boot the current-main image under BIOS/SeaBIOS, normal UEFI, and Secure Boot.
- [ ] Validate the privilege-separated CORE health model and actual AppArmor LSM/profile enforcement in fresh BIOS/UEFI/Secure Boot ISO boots. The latest candidate exposed blocked systemd-manager queries in the DynamicUser sandbox and an AppArmor Live-overlay unit condition; neither is runtime-resolved yet.
- [ ] Validate networking, services, update, storage, and recovery on a running image.

## HARPY INSTALLER
- [x] Calamares package manifest, configuration, branding, and launcher source.
- [x] Guided/manual partition flow and optional LUKS source configuration.
- [ ] Launch Calamares in a Live VM.
- [ ] Install to a disposable VM disk and boot the installed system.
- [ ] Validate encrypted-root unlock and recovery.

## HDE
- [x] Initial Qt 6 / QML / C++ shell source and Labwc session.
- [x] Read-only system telemetry and allowlisted application launching.
- [x] Live-build source staging and compile hook.
- [ ] Validate the current source revision in a Wayland VM.
- [ ] Accessibility, keyboard navigation, scaling, multi-monitor, suspend, and fallback tests.

## HPM, HORÚS, ANTSPY, and SECURITY ARSENAL
- [x] HPM read-only APT queries, simulated transactions, and explicit confirmation.
- [x] HORÚS read-only SOC analysis source and optional model-provider adapters.
- [x] ANTSPY opt-in local inventory and integrity-protected evidence snapshots.
- [x] Initial defensive package manifests and SECURITY ARSENAL CLI.
- [ ] Runtime integration and resource testing in a disposable Debian VM.
- [ ] Signed HARPY repository and package provenance workflow.
- [ ] HORÚS permission broker, human approval interface, SIEM connectors, and benchmark suite.
- [ ] ANTSPY continuous monitoring, retention policy, and audited response controls.
- [ ] Security Arsenal license and redistribution review for every package.

## HARPY PQC
- [x] Architecture and validation plan for NIST FIPS 203 ML-KEM, FIPS 204 ML-DSA, and FIPS 205 SLH-DSA documented in `docs/HARPY-PQC.md`.
- [ ] Select and qualify a maintained provider against the exact Debian Trixie package/source build.
- [ ] Implement and validate a narrowly scoped cryptographic adapter with official vectors and negative tests.
- [ ] Complete key lifecycle, protocol integration, independent interoperability, downgrade, recovery, and security-review gates.
- [ ] No PQC implementation is integrated into the release image or production paths.

## Advanced research
- [ ] WINBRIDGE managed Wine prefixes and Windows VM integration.
- [ ] Native kernel research prototype.
- [ ] HRP-PRY integration with the main OS.

## Licensing and provenance
- [x] Initial Apache-2.0 scope, contribution, and third-party provenance policy documented.
- [ ] Exact package, transitive dependency, firmware, asset, and model-weight license review for the actual ISO.
- [ ] Release redistribution clearance and required notice inclusion.

## Release gates
- [ ] Reproducible build and dependency closure.
- [ ] Signed packages, checksums, and SBOM review.
- [ ] BIOS/SeaBIOS boot, UEFI boot, and Secure Boot boot tests.
- [ ] Installer, first boot, LUKS unlock, and recovery tests.
- [ ] Hardware compatibility and security review.
- [ ] Release-candidate report with evidence.

Historical CI results apply only to their recorded commits. Static and fixture-based tests do not prove an operational desktop, bootable ISO, installable system, or security certification.
