# HARPY OS Roadmap

Roadmap items are targets. A milestone is complete only when its acceptance checks are recorded.

## Phase 0 — Repository foundation
- [x] Project overview and architecture plan
- [x] Initial build scripts and package-list skeleton
- [x] Read-only environment diagnostic
- [ ] CI shell checks pass on GitHub Actions

## Phase 1 — Bootable Debian base
- [x] Select Debian 13.8 Trixie as initial stable base
- [ ] Validate live-build configuration on a clean Debian host
- [ ] Build minimal ISO
- [ ] Boot in UEFI virtual machine
- [ ] Record logs, checksums, and test environment

## Phase 2 — Installable system
- [ ] Select installer and validate licensing/maintenance
- [ ] Partitioning and encryption flows tested in disposable VMs
- [ ] First boot, user creation, updates, recovery

## Phase 3 — HARPY desktop foundation
- [ ] HDE shell prototype
- [ ] Session, panel, launcher, settings, notifications
- [ ] Accessibility and keyboard navigation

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
