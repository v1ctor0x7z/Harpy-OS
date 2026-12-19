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
- [ ] Latest installer package and YAML CI checks pass
- [ ] Graphical installer launch in a Live VM
- [ ] Install to a disposable UEFI VM disk and boot the target
- [ ] Validate encrypted root install and recovery
- [ ] Validate BIOS install if retained as a supported target

## Phase 3 — HARPY desktop
- [ ] HDE shell prototype
- [ ] Session, panel, launcher, settings, notifications
- [ ] Accessibility and keyboard navigation
- [ ] Replace temporary XFCE session with HDE or retain tested fallback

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
