# HARPY CORE — Recovery Guide

This guide is for recovery of the experimental Debian 13 Trixie HARPY image. Start with non-destructive diagnosis and protect user data before attempting repairs.

## Safety first
- Do not run filesystem repair against a mounted filesystem.
- Do not repartition, format, reinstall GRUB, or recreate encryption metadata as a first response.
- If user data matters, boot trusted rescue media and make a backup or disk image before repair.
- Use disposable VM disks for all installer and recovery exercises until the procedure has been validated.
- HARPY CORE does not perform automatic repair, rollback, partition changes, or key recovery.

## Read-only diagnosis from a working system
Run `harpyctl status`, `doctor`, `security`, `storage`, `network`, `logs`, and `recovery`.
The `recovery` command reports failed systemd units, current and previous boot errors (when retained), root mount details, block-device inventory, and UEFI boot entries when supported. It does not alter system state.

## Enter a temporary rescue shell from GRUB
1. Restart and open the GRUB menu.
2. Select the HARPY entry and press `e` to edit it.
3. Locate the Linux kernel command line.
4. Append `systemd.unit=rescue.target` for a single-user rescue environment, or `systemd.unit=emergency.target` for a minimal emergency shell.
5. Boot using the GRUB key shown on screen (commonly Ctrl+X or F10).
6. Diagnose the cause, preserve logs, and avoid write operations until the affected storage is understood.

The edit is temporary and is not saved to the bootloader configuration. Remove the parameter on the next normal boot.

## Recovery from external live media
1. Boot trusted Debian/HARPY-compatible rescue media.
2. Identify devices using `lsblk -f` and `blkid`; do not assume device names remain stable.
3. If the target uses LUKS, unlock it using the passphrase and documented mapping. Never overwrite LUKS headers or recreate a mapper to troubleshoot.
4. Mount filesystems read-only first where practical.
5. Copy critical data and collect logs before attempting repairs.
6. Use filesystem-specific checks only while the filesystem is unmounted and after a backup.
7. For bootloader repair, verify the EFI System Partition, root filesystem, firmware mode (UEFI/BIOS), and target disk before running any installation command.

## Common service diagnosis
Administrator-run examples, not automatic actions:
- Inspect a unit: `systemctl status NAME.service`
- Inspect this boot: `journalctl -b -u NAME.service --no-pager`
- Inspect previous boot: `journalctl -b -1 -p warning..alert --no-pager`
- Inspect firewall state: `sudo nft list ruleset`
- Inspect AppArmor: `sudo aa-status`
- Inspect audit state: `sudo auditctl -s`

Do not disable the firewall or AppArmor permanently to make a symptom disappear. If temporary isolation is necessary, record the change, obtain authorization, and restore the intended policy after diagnosis.

## Acceptance tests still required
- [ ] Enter rescue.target in a disposable UEFI VM.
- [ ] Enter emergency.target in a disposable UEFI VM.
- [ ] Recover from a deliberately disabled non-critical service.
- [ ] Recover from an intentionally broken network profile without touching the host.
- [ ] Validate read-only diagnostics as an unprivileged user and as root.
- [ ] Verify recovery procedure for an encrypted disposable VM and confirm data remains accessible.

This guide and the diagnostic command are recovery foundations, not proof that every recovery scenario has been tested.
