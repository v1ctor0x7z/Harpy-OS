# HARPY OS — Project Status

**Last updated:** 2026-12-19  
**Phase:** 2 — HARPY INSTALLER source implementation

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
- [x] Live-build configuration stages package lists, overlays, and executable chroot hooks.
- [x] CORE static tests and Debian package/dependency/nftables CI; earlier complete CORE run succeeded.

## HARPY INSTALLER source implemented
- [x] Debian Calamares package manifest in a separate installer package list.
- [x] Calamares workflow for welcome, locale, keyboard, partition, user, summary, install, and completion.
- [x] HARPY branding, custom SVG art, stylesheet, and slideshow.
- [x] Guided/manual partition configuration, ext4/Btrfs/XFS, GPT, and optional LUKS1 source configuration.
- [x] Live package cleanup before initramfs generation.
- [x] Branded launcher, LightDM/XFCE live host, PolicyKit agent, and desktop shortcut source.
- [x] Installer documentation and disposable-VM test plan.
- [x] Static YAML, SVG, launcher, and hook tests added.
- [ ] Latest installer package and YAML CI run passes.

## Runtime validation still required
- [ ] Clean Debian Trixie live-build configuration succeeds.
- [ ] Full ISO build succeeds.
- [ ] Generated ISO SHA-256 is verified independently.
- [ ] ISO boots in a UEFI virtual machine.
- [ ] Secure Boot works with firmware Secure Boot actually enabled.
- [ ] Live LightDM/XFCE session and Calamares launch work.
- [ ] Unencrypted install to a disposable VM disk completes and boots.
- [ ] Optional encrypted root install, LUKS unlock, and recovery pass.
- [ ] DHCP/DNS/IPv4/IPv6, AppArmor, auditd, and health timer pass at runtime.
- [ ] Physical hardware compatibility is recorded.

## Not yet implemented
- [ ] HARPY desktop environment (HDE); XFCE remains temporary fallback.
- [ ] HARPY Package Manager (HPM) and signed repository.
- [ ] Security Arsenal integration.
- [ ] HORÚS AI runtime and permission broker.
- [ ] ANTSPY endpoint components.
- [ ] WINBRIDGE integration.
- [ ] Post-quantum cryptography integration.
- [ ] Native kernel research prototype.

## Next milestone
Pass the combined CORE/INSTALLER CI checks, build the first experimental Live ISO, then validate graphical installation on disposable UEFI VM storage.

## Status vocabulary
- **Planned:** design or selection only.
- **Implemented:** source or configuration has been added to the repository.
- **Tested:** a documented test was executed and its result recorded.
- **Blocked:** progress depends on an unresolved issue.

GitHub upload or static CI is not evidence of a working installer. No ISO, successful disk install, reboot, Secure Boot validation, or hardware compatibility is claimed yet.
