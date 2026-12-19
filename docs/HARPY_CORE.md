# HARPY CORE — Engineering Specification

**Status:** first source implementation; runtime validation pending.  
**Base target:** Debian GNU/Linux 13.8 (trixie), amd64.

## Responsibilities
HARPY CORE owns the operating-system foundation: boot image configuration, kernel and init integration, core services, network management, security defaults, logging, diagnostics, and the supported maintenance interface.

## Implemented source components
- Debian Live package manifest for the initial amd64 base.
- Release identity under /etc/harpy/release.
- Console identity in /etc/issue and /etc/motd.
- nftables baseline: deny unsolicited inbound/forward traffic, allow loopback and established flows, preserve essential ICMPv6 neighbor discovery, and keep outbound traffic available.
- Conservative sysctl profile. IPv6 and user namespaces are not globally disabled.
- Audit rules focused on identity and privilege configuration. Audit configuration remains editable; no immutable -e 2 rule is used.
- Persistent, size-bounded system journal configuration.
- harpyctl read-only interface: version, status, doctor, security, help.
- Periodic read-only health report through systemd.

## Build integration
scripts/configure-live-build.sh generates live-build settings, copies tracked package lists and chroot overlays, sets the harpyctl executable bit in the build tree, and creates systemd wants links for baseline services.

The live image is configured for GRUB BIOS + UEFI, with Secure Boot support requested from live-build. This is a build configuration request, not evidence that Secure Boot has been validated on hardware.

## Security boundaries
- The firewall's default inbound-deny policy can affect services that expect inbound connections. Such services need a reviewed rule.
- Outbound traffic is allowed for updates and normal network operation.
- AppArmor and auditd are included and enabled in the image configuration; enforcement and rule loading must be observed in tests.
- The periodic health check does not remediate or modify the host.
- harpyctl is diagnostic only. It intentionally has no subcommand for disk formatting, account management, firewall mutation, or package installation.

## Validation required before calling CORE operational
1. Debian Trixie package availability check.
2. Successful live-build configuration and full ISO build.
3. nftables parser validation and runtime ruleset inspection.
4. AppArmor enabled and expected profiles loaded.
5. auditd active and baseline rules loaded without errors.
6. systemd health timer starts and its service writes a journal entry.
7. UEFI boot on a VM; separate Secure Boot test with Secure Boot actually enabled.
8. Networking test covering DHCP, DNS, IPv4, IPv6, and outbound connectivity.
9. Repeat on at least one physical device.

No ISO, installer, hardware compatibility, or security certification is claimed by this source implementation.
