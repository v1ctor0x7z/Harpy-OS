# HARPY OS — Project Status

**Last updated:** 2026-12-19  
**Phase:** 1 — HARPY CORE source implementation

## Repository foundation
- [x] Project overview, master architecture, staged roadmap, and security principles.
- [x] GitHub Actions shell syntax workflow.
- [x] HARPY CORE validation workflow.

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
- [x] Live-build configuration stages package lists, overlays, and executable chroot hook.
- [x] Post-package hook generates locales and applies regional defaults.
- [x] ISO build script validates saved configuration, guards for disk space, captures logs, and checksums only a newly created ISO.
- [x] Static tests and CI workflows for shell syntax, CORE structure, Debian package availability, dependency simulation, and nftables syntax.

## Automated validation
- [x] Shell syntax checks passed in GitHub Actions at earlier commits.
- [ ] Latest HARPY CORE validation run passes all package, dependency, and nftables checks.
- [ ] Latest source checks pass after the final CORE changes.

## Runtime validation still required
- [ ] Clean Debian Trixie live-build configuration succeeds.
- [ ] Full ISO build succeeds.
- [ ] Generated ISO SHA-256 is verified independently.
- [ ] ISO boots in a UEFI virtual machine.
- [ ] Secure Boot boots with firmware Secure Boot actually enabled.
- [ ] DHCP/DNS/IPv4/IPv6 networking and firewall runtime behavior pass.
- [ ] AppArmor is enforcing and expected profiles are loaded.
- [ ] auditd loads the baseline rules without errors.
- [ ] Health timer runs and writes to journald.
- [ ] Physical hardware compatibility is recorded.

## Not yet implemented
- [ ] Graphical installer and safe disk-install workflow.
- [ ] HARPY desktop environment (HDE).
- [ ] HARPY Package Manager (HPM) and signed repository.
- [ ] Security Arsenal integration.
- [ ] HORÚS AI runtime and permission broker.
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] Post-quantum cryptography integration.
- [ ] Native kernel research prototype.

## Next milestone
Pass current CORE CI checks, then configure and build the first experimental Live ISO from a clean Debian Trixie environment.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

GitHub upload is not evidence of a working OS. No ISO, successful boot, installation, Secure Boot validation, or hardware certification is claimed yet.
