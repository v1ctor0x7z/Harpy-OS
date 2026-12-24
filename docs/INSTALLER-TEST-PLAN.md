# HARPY INSTALLER Runtime Test Plan

**Important:** use disposable VM disks only. Never use the main workstation disk or a disk containing personal data.

## Source and CI checks
- [ ] Shell syntax validation passes.
- [ ] HARPY CORE static tests pass.
- [ ] HARPY INSTALLER static tests pass.
- [ ] All Debian Trixie packages from both manifests resolve.
- [ ] Complete APT dependency simulation succeeds.
- [ ] Calamares YAML and SVG assets parse.

## Live desktop
- [ ] Boot the HARPY Live ISO in UEFI.
- [ ] LightDM starts and displays the live `user` session.
- [ ] XFCE starts and PolicyKit agent is active.
- [ ] Installer appears in Applications > System.
- [ ] Desktop shortcut opens the branded installer.
- [ ] Calamares loads HARPY branding and configured modules.
- [ ] Installer refuses to start if the expected Live squashfs is missing.

## Installation without encryption
- [ ] Use a blank disposable qcow2 disk.
- [ ] Verify disk model, capacity, and identity shown by Calamares.
- [ ] Choose guided partitioning and inspect the summary before confirming.
- [ ] Install and record the complete Calamares log.
- [ ] Verify EFI System Partition and root filesystem.
- [ ] Reboot into the installed system.
- [ ] Verify user login, network, core services, and GRUB.

## Manual partitioning
- [ ] Test an existing GPT layout on a disposable disk.
- [ ] Create EFI, root, and optional swap partitions.
- [ ] Confirm partitions not selected for formatting remain unchanged.
- [ ] Verify resulting /etc/fstab.

## Optional LUKS
- [ ] Test encrypted root on a new disposable VM disk.
- [ ] Confirm encryption was not pre-selected.
- [ ] Confirm user is prompted for a passphrase only after selecting encryption.
- [ ] Verify crypttab options, keyfile permissions, and initramfs.
- [ ] Verify `/boot` remains inside the encrypted root; only the EFI System Partition may be unencrypted for the automatic-keyfile profile.
- [ ] Verify the generated keyfile is not recoverable from any unencrypted partition or image artifact.
- [ ] Confirm Calamares displays the unencrypted-boot warning when root encryption is selected with a separate unencrypted `/boot`; verify operators cannot mistake the warning for successful protection.
- [ ] Keep separate unencrypted `/boot` layouts outside the supported automated-keyfile profile unless an enforcement check or passphrase-only path is implemented.
- [ ] Verify GRUB cryptodisk configuration.
- [ ] Reboot and confirm the installed system unlocks correctly.
- [ ] Confirm recovery behavior after an incorrect passphrase.

## Secure Boot
- [ ] Boot the Live ISO with Secure Boot enabled.
- [ ] Install to a disposable UEFI disk.
- [ ] Confirm firmware Secure Boot remains enabled after reboot.
- [ ] Confirm signed shim/GRUB load successfully.

## Evidence
Record VM hypervisor/version, guest firmware mode, Secure Boot state, CPU/RAM/disk allocation, ISO SHA-256, target-disk details, Calamares logs, screenshots of the partition summary, resulting partition table, and pass/fail results.
