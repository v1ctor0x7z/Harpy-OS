# HARPY CORE Runtime Test Plan

Run tests in disposable virtual machines first. Never use the main workstation disk as a partitioning target.

## Build and boot
- [ ] Configure against Debian 13 (trixie).
- [ ] Build an ISO from a clean workspace.
- [ ] Verify generated SHA-256 checksum.
- [ ] Boot BIOS mode if retained in the release target.
- [ ] Boot UEFI mode.
- [ ] Repeat with Secure Boot enabled and record the actual firmware state.

## Core services
- [ ] systemctl is-active NetworkManager nftables apparmor auditd
- [ ] systemctl is-enabled harpy-core-health.timer
- [ ] systemctl start harpy-core-health.service
- [ ] journalctl -u harpy-core-health.service --no-pager
- [ ] Inspect aa-status.
- [ ] Inspect auditctl -s and auditctl -l.

## Network
- [ ] Obtain DHCP lease.
- [ ] Resolve DNS.
- [ ] Test IPv4 and IPv6 outbound connectivity.
- [ ] Confirm unsolicited inbound connections are denied.
- [ ] Confirm loopback and established connections work.
- [ ] Confirm IPv6 router and neighbor discovery remains functional.

## Diagnostics
- [ ] Run harpyctl version, status, doctor, and security.
- [ ] Verify diagnostics do not change system configuration.
- [ ] Confirm non-root users receive sensible permission warnings.

## Evidence
Record VM hypervisor/version, guest firmware mode, Secure Boot state, CPU/RAM/disk allocation, ISO SHA-256, build log, test output, and known failures.
