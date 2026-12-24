# HARPY CORE

This image contains the first experimental HARPY CORE baseline.

## Included functions
- Debian Live boot environment and standard systemd services.
- NetworkManager, nftables, AppArmor, and auditd package baseline.
- Conservative sysctl and audit policy files.
- Persistent, size-bounded journald configuration.
- Read-only `harpyctl` diagnostics.
- Periodic read-only system health report through a systemd timer, isolated with a transient DynamicUser, strict read-only filesystem protection, private devices, no Linux capabilities, and AF_UNIX-only access.

## Commands
- `harpyctl version`
- `harpyctl status`
- `harpyctl doctor`
- `harpyctl security`

These commands inspect the system. They do not change firewall rules, install updates, modify accounts, or partition disks.

## Firewall policy
The initial nftables profile denies unsolicited inbound and forwarded traffic, allows established connections, loopback, essential ICMP/ICMPv6, and allows outbound traffic. It is intentionally conservative. Services that need inbound access require an explicit, reviewed rule.

## Important limitations
This is an early engineering baseline, not a certified security product. Service activation, firewall parsing, audit rule loading, AppArmor enforcement, boot behavior, and hardware compatibility still require validation on Debian 13.8 in a VM and on physical hardware.
