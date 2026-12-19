# HARPY OS — Project Status

**Last updated:** 2026-12-19  
**Phase:** 1 — HARPY CORE source implementation

## Repository foundation
- [x] Project overview and master architecture.
- [x] Staged roadmap and initial security principles.
- [x] GitHub Actions shell syntax checks.

## HARPY CORE source implemented
- [x] Debian Trixie amd64 package manifest.
- [x] Chroot overlay for release identity, firewall, sysctl, journald, and audit rules.
- [x] Read-only harpyctl commands (version, status, doctor, security).
- [x] Periodic systemd health report service and timer.
- [x] Live-build configuration stages package lists and chroot overlay.
- [x] Build script validates saved configuration and writes a SHA-256 sidecar.
- [x] Static core tests and Debian package/firewall CI workflow.

## Not yet validated
- [ ] Current HARPY CORE CI run passes all package and nftables checks.
- [ ] Clean Debian Trixie live-build configuration succeeds.
- [ ] Full ISO build succeeds.
- [ ] ISO boots in a UEFI virtual machine.
- [ ] Secure Boot boots with firmware Secure Boot actually enabled.
- [ ] Firewall runtime behavior and DHCP/DNS/IPv4/IPv6 networking pass.
- [ ] AppArmor is enforcing and expected profiles are loaded.
- [ ] auditd loads the baseline rules without errors.
- [ ] Health timer runs and writes to journald.
- [ ] Physical hardware compatibility is recorded.

## Not yet implemented
- [ ] Graphical installer.
- [ ] HARPY desktop environment (HDE).
- [ ] HARPY Package Manager (HPM) and signed repository.
- [ ] Security Arsenal integration.
- [ ] HORÚS AI runtime and permission broker.
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] Post-quantum cryptography integration.
- [ ] Native kernel research prototype.

## Next milestone
Pass the Debian Trixie package/firewall CI workflow, then configure and build an ISO from a clean Debian environment.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

GitHub upload is not evidence of a working OS. No ISO, successful boot, installation, Secure Boot validation, or hardware certification is claimed yet.
