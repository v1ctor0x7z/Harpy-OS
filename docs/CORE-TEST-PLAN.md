# HARPY CORE Runtime Test Plan

Run tests in disposable virtual machines first. Never use the main workstation disk as a partitioning target.

## Source and CI checks
- [ ] Shell syntax workflow passes.
- [ ] HARPY CORE static tests pass.
- [ ] Every Debian Trixie package name is available.
- [ ] APT dependency simulation resolves the complete CORE manifest.
- [ ] nftables parser accepts the firewall configuration.

## Build and boot
- [ ] Configure against Debian 13 Trixie.
- [ ] Build an ISO from a clean workspace.
- [ ] Verify generated SHA-256 checksum.
- [ ] Boot UEFI mode.
- [ ] Repeat with Secure Boot enabled and record the actual firmware state.
- [ ] Record ISO size and build environment details.

## Core services
- [ ] `systemctl is-active NetworkManager nftables apparmor auditd systemd-timesyncd`
- [ ] `systemctl is-enabled harpy-core-health.timer`
- [ ] `systemctl start harpy-core-health.service`
- [ ] `journalctl -u harpy-core-health.service --no-pager`
- [ ] Inspect `aa-status`.
- [ ] Inspect `auditctl -s` and `auditctl -l`.

## Network
- [ ] Obtain DHCPv4 lease.
- [ ] Obtain IPv6 address/router advertisement where network supports it.
- [ ] Resolve DNS.
- [ ] Test IPv4 and IPv6 outbound connectivity.
- [ ] Confirm unsolicited inbound connections are denied.
- [ ] Confirm loopback and established connections work.
- [ ] Confirm DHCP replies and ICMPv6 neighbor discovery remain functional.

## Hardware and storage
- [ ] Validate CPU, memory, PCI, USB, sensors, and Wi-Fi inventory.
- [ ] Test Intel, Realtek, Atheros, and Broadcom firmware only on representative devices that use them.
- [ ] Verify NVMe and SATA storage visibility.
- [ ] Verify filesystem tools and cryptsetup availability without modifying a physical disk.

## Diagnostics
- [ ] Run `harpyctl version`, `status`, `doctor`, `security`, `hardware`, `storage`, `network`, `updates`, and `logs`.
- [ ] Verify diagnostics do not change system configuration.
- [ ] Confirm non-root users receive sensible permission warnings.

## Evidence
Record VM hypervisor/version, guest firmware mode, Secure Boot state, CPU/RAM/disk allocation, ISO SHA-256, build log, test output, network topology, hardware IDs, and known failures.
