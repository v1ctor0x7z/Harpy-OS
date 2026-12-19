# HARPY OS Roadmap

Roadmap items are targets. A milestone is complete only when its acceptance checks are recorded.

## Phase 0 — Repository foundation
- [x] Project overview and architecture plan
- [x] Initial build scripts and package-list skeleton
- [x] Read-only environment diagnostic
- [x] GitHub Actions shell validation

## Phase 1 — HARPY CORE
- [x] Select Debian 13 Trixie as initial stable base
- [x] CORE package manifest and chroot overlays
- [x] Baseline firewall, AppArmor, audit, journald, sysctl, and diagnostics source
- [x] CORE static validation and Debian package/nftables CI at earlier commits
- [ ] Build the first complete Live ISO
- [ ] Boot and validate UEFI/Secure Boot

## Phase 2 — HARPY INSTALLER
- [x] Select Calamares as the installer framework
- [x] HARPY branding, slideshow, and graphical launcher source
- [x] Guided/manual partition UI configuration and optional LUKS configuration source
- [x] Live LightDM/XFCE host and PolicyKit agent configuration
- [x] Combined CORE/INSTALLER package and YAML CI checks pass on commit 9d1b832
- [ ] Graphical installer launch in a Live VM
- [ ] Install to a disposable UEFI VM disk and boot the target
- [ ] Validate encrypted root install and recovery
- [ ] Validate BIOS install if retained as a supported target

## Phase 3 — HARPY desktop
- [x] Initial native Qt 6/QML/C++ HDE shell source
- [x] Labwc Wayland session and autostart source
- [x] Read-only system telemetry bridge and allowlisted app launcher
- [x] Original harpy mascot vector assets and approved dark/neon-green visual direction
- [ ] Qt build/package CI passes on the HDE commit
- [ ] Session, panel, launcher, notifications, and settings fully integrated
- [ ] Accessibility and keyboard navigation
- [ ] Wayland VM login, scaling, multi-monitor, suspend, and recovery testing
- [ ] Replace temporary XFCE default only after HDE runtime and fallback validation

## Phase 4 — Security platform
- [ ] Arsenal catalog with license and compatibility matrix
- [ ] Safe launch profiles and isolated labs
- [ ] ANTSPY prototype and audit/evidence model

## Phase 5 — Advanced modules
- [ ] HPM frontend and signed repository
- [ ] WINBRIDGE managed Wine prefixes and VM integration
- [ ] HORÚS AI local runtime and permission broker
- [ ] PQC integrations

## Phase 6 — Release engineering
- [ ] SBOM, checksums, signing, reproducible build documentation
- [ ] Hardware compatibility matrix
- [ ] Security review and release candidate test report

## Parallel research
Native HARPY kernel research remains independent from the Debian-based first release.
