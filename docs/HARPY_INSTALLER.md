# HARPY INSTALLER — Engineering Specification

**Status:** source implementation in repository; graphical and disk-runtime validation pending.  
**Target:** Debian GNU/Linux 13 Trixie, amd64.  
**Installer framework:** Calamares 3.3.x from Debian.

## 1. Goal
HARPY INSTALLER provides a graphical path to install the HARPY Live system onto a selected computer. It is separate from HARPY CORE and uses distribution-owned Calamares configuration under `/etc/calamares`.

## 2. User experience
- Branded HARPY welcome page and installation slideshow.
- Language, locale, keyboard, disk layout, user and summary pages.
- Guided erase/replace/alongside flows where supported by Calamares, plus manual partitioning.
- Final confirmation prompt before the execution phase.
- Installation progress and completion screen.
- Branded launcher in the live desktop menu and the live user's Desktop folder.

## 3. Storage and encryption
- ext4 is the default filesystem; ext4, Btrfs, and XFS are offered.
- GPT is the default partition-table type.
- EFI System Partition mounts at `/boot/efi`.
- Optional swap choices are available.
- Optional automated LUKS is supported by the Calamares partition module but is not pre-selected.
- Current profile selects LUKS1 for GRUB keyfile-unlock compatibility. LUKS2/Argon2 is not enabled until the bootloader path is proven.
- The sequence includes the Calamares LUKS keyfile, Debian initramfs-tools configuration, crypttab options, and GRUB cryptodisk settings. The `luksbootkeyfile` module runs before `fstab`, then `initramfscfg`/`initramfs` prepare the encrypted-root boot path, and `grubcfg` runs before `bootloader`.
- Live-only packages are removed before initramfs generation.

**Keyfile-at-rest constraint:** Calamares places the generated LUKS keyfile inside the initramfs. This design is only acceptable when that initramfs is itself stored on an encrypted partition. The supported encrypted-root profile keeps `/boot` within the encrypted root volume (with only the EFI System Partition outside it). A separate, unencrypted `/boot` would expose the initramfs and the embedded keyfile. Calamares is explicitly configured to show its warning for an unencrypted boot partition; this is a warning, not an enforcement check, so the layout remains outside the supported profile and the operator must not proceed with it. A future release needs an enforced layout check or a separately designed passphrase-only initramfs path before such a layout can be supported.

Encryption is an integration target, not a validated security guarantee. It must be tested in a disposable VM, including confirming that no unencrypted separate `/boot` can expose the keyfile-bearing initramfs. Test unencrypted and encrypted-root installs, confirm reboot/unlock and recovery behavior, then decide whether to enable encryption in a public release.

## 4. Boot and firmware
The live image requests BIOS + UEFI boot and the signed Debian UEFI boot chain. The installer manifest includes GRUB EFI packages and BIOS platform binaries for amd64.

This configuration does not prove Secure Boot is active or functional. A separate test must boot the image and installed target with Secure Boot explicitly enabled in VM firmware.

## 5. Live desktop
XFCE + LightDM is a temporary graphical host for the installer, until HDE is implemented. The XFCE fallback remains in the first installed system for now and is expected to be replaced or integrated with HDE later.

## 6. Safety
- The installer does not select a physical disk in a custom script.
- Partitioning and formatting are delegated to Calamares' interactive partition module.
- The user must inspect the selected disk and partition layout.
- `prompt-install: true` enables final installation confirmation.
- The launcher checks for the Live filesystem and starts Calamares via PolicyKit; it does not run partitioning commands.
- No background wipe, automatic physical-disk selection, secure erase, or silent partition operation is included.

## 7. Known limitations
- The installer has not yet been run in a graphical Live session.
- The expected Live squashfs path is `/run/live/medium/live/filesystem.squashfs`; verify it in the generated image.
- LightDM/XFCE session startup and PolicyKit authentication require testing.
- Static CI validates YAML and SVGs, but no full installation or reboot test has been completed.
- Calamares supplies partition UI and jobs; HARPY does not implement its own storage engine.

## 8. Acceptance gates
1. Installer package manifest resolves on Debian Trixie.
2. Calamares settings, module files, and branding parse successfully.
3. Referenced modules exist in the Debian Calamares package.
4. Live session boots to XFCE and launches HARPY INSTALLER.
5. User can select language, keyboard, account, and target disk.
6. Final summary accurately shows disk operations.
7. Install to a disposable UEFI VM disk and boot the installed system.
8. Repeat with encrypted root and verify LUKS unlock and initramfs/GRUB behavior.
9. Test BIOS mode if retained as a supported target.
10. Test recovery behavior and document failures.
