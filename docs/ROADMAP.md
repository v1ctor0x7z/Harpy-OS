# HARPY OS Roadmap

## Phase 0 — Repository and engineering foundation
- [x] Project architecture, contribution boundaries, and security principles.
- [x] CI shell syntax and static source checks.
- [x] Separate implemented/tested/release-ready status.

- [x] Initial Apache-2.0 scope and third-party provenance documentation.
- [ ] Complete artifact-specific package, firmware, asset, and model licensing audit.

## Phase 1 — HARPY CORE
- [x] Debian 13 Trixie amd64 manifests, overlays, services, and baseline configuration.
- [x] Read-only diagnostics, health checks, firmware-state inspection, and recovery guidance.
- [x] Media inspector, SHA-256 sidecar, installed-package SBOM, and build metadata.
- [x] Diskless QEMU BIOS/SeaBIOS, UEFI, and Secure Boot evidence harness with monitor-driven GRUB serial output and guest health diagnostics (real ISO boots pending).
- [x] Historical experimental ISO build and checksum verification on the separate release branch (2026-12-24; exact artifact and provenance in `docs/BUILD.md`).
- [x] Historical OVMF UEFI smoke test reached the Debian Live login prompt for that artifact; it does not validate current `main`.
- [ ] Build a fresh ISO from current `main` after the workspace-guard fix.
- [ ] Resolve the CORE health-service/systemd probe mismatch observed after all three firmware modes reach the Live login.
- [ ] Validate BIOS/SeaBIOS, normal UEFI, and Secure Boot boots with a complete HARPY CORE report.

## Phase 2 — HARPY INSTALLER
- [x] Calamares configuration, branding, and graphical launcher.
- [x] Guided/manual partition and optional LUKS source flow.
- [ ] Install to disposable VM disk and boot the installed system.
- [ ] Validate encrypted-root unlock, recovery, and rollback.

## Phase 3 — HARPY HDE
- [x] Initial Qt 6/QML/C++ shell and Labwc session source.
- [x] Read-only telemetry and allowlisted application launcher.
- [ ] Current revision Wayland VM login, scaling, keyboard, multi-monitor, suspend, and recovery.
- [ ] Complete notifications and settings.

## Phase 4 — Defensive security platform
- [x] Initial Security Arsenal SOC, DFIR, auditing, and AppSec profiles.
- [x] ANTSPY local read-only inventory and evidence-integrity prototype.
- [ ] Runtime package closure, license review, and defensive workflow validation.
- [ ] Continuous monitoring and controlled incident-response integration.

## Phase 5 — HORÚS and advanced modules
- [x] Initial HORÚS read-only SOC orchestrator, provider adapters, and restricted symbolic math.
- [x] HPM guarded APT frontend with simulated transactions and confirmation.
- [ ] Local model runtime, retrieval, SIEM connectors, approval broker, and benchmarks.
- [ ] WINBRIDGE integration.
- [x] HARPY PQC architecture, algorithm roles, integration boundaries, and validation gates documented.
- [ ] Provider qualification, adapter implementation, official vectors, interoperability, key lifecycle, and first protocol integration.
- [ ] Native kernel research prototype and HRP-PRY integration.

## Phase 6 — Release engineering
- [x] Source validation and CI build/boot workflow definitions.
- [x] Checksum, package inventory, and diskless VM test tooling.
- [ ] Full build, boot/install test matrix, signatures, and reproducibility evidence.
- [ ] Hardware compatibility, independent security review, and release candidate.
