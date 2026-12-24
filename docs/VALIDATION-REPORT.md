# HARPY OS — Validation Report

**Validation date:** 2026-12-19
**Validated revision:** c9551fdabef1d15b2b38691386f8db6c64718660
**Platform under test:** Debian 13 Trixie, amd64, GitHub Actions container

## Result

The latest combined automated validation passed:

- Combined CORE / INSTALLER / HDE validation: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50554288262
- Shell syntax checks: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50554288267

This is a source, build, and configuration validation result. It is not a release certification and does not prove that a complete ISO boots or that installation works on a real computer.

## Checks that passed

### HARPY CORE
- Shell syntax and CORE source tests.
- All package names in the CORE, INSTALLER, and HDE package manifests are available in the configured Debian Trixie archive components.
- APT dependency installation simulation for the combined package set.
- nft --check parser validation of the HARPY nftables ruleset.
- Core configuration files, service units, health-check script, locale defaults, and live-build hook structure.

### HARPY INSTALLER
- Calamares YAML parses successfully.
- Branding SVG files parse.
- Installer workflow, partition options, optional LUKS settings, package-removal configuration, launcher, and live-session hook pass the repository's static tests.
- Debian package availability and dependency simulation pass.

These checks do not exercise Calamares against a real block device or validate an install/reboot cycle.

### HARPY HDE
- HDE static source and configuration tests pass.
- CMake configures successfully against Qt 6 in Debian Trixie.
- Ninja compiles and links the application (20/20 build steps).
- CMake installs the executable, harpy artwork, Wayland session entry, Labwc configuration, and session launcher into the expected paths.
- The actual QML scene loads in Qt's offscreen platform using the software renderer and exits through the dedicated smoke-test mode.
- QML labels distinguish root filesystem usage from whole-disk usage and describe nftables/AppArmor as service states, not a security certification.
- Application launching remains restricted to the explicit allowlist; the UI does not accept arbitrary shell commands.

The offscreen smoke test is not a Wayland compositor or desktop-session test.

### Debian Live configuration
- The configuration script runs in a clean writable Debian Trixie workspace.
- lb config --validate completes successfully.
- CORE, INSTALLER, and HDE package manifests are staged.
- Chroot overlays and live-build hooks are staged.
- HDE source is copied into the generated chroot overlay.
- The HDE build hook is executable.
- The expected systemd service symlink is staged.

The configuration check does not run lb build and does not produce an ISO.

## Corrections made during validation

1. Replaced unsupported QByteArray::section() usage in the HDE uptime parser with checked field parsing.
2. Corrected a QML Text property from bare letterSpacing to font.letterSpacing; added a regression check.
3. Changed the HDE storage gauge label from DISCO to RAIZ because the measured value is for the root filesystem.
4. Changed the security panel wording to report service state rather than implying a full security assessment.
5. Normalized the live-build configuration options to the Debian Trixie lb config interface and added static checks to prevent obsolete spellings.

## Runtime tests still required

The following are intentionally not marked as passed:

- Full lb build of the HARPY Live ISO and independent SHA-256 verification.
- BIOS and UEFI boot in a disposable virtual machine.
- Secure Boot with Secure Boot actually enabled in virtual firmware.
- Live LightDM/XFCE session and HARPY INSTALLER launch.
- Calamares graphical workflow and unencrypted installation to a disposable VM disk.
- Installed-system first boot and recovery.
- Optional LUKS1 encrypted installation, reboot/unlock, and recovery.
- HDE login through Labwc/Wayland, application launch, keyboard/input, display scaling, multi-monitor, session exit, and XFCE fallback.
- Runtime DHCP/DNS/IPv4/IPv6 and inbound firewall behavior.
- AppArmor profile enforcement, auditd rule loading, and health timer execution.
- Physical hardware compatibility.

## Safe next milestone

Build the experimental ISO in a Debian 13 Trixie or Debian WSL2 environment with at least 30 GiB free, then boot it in QEMU using disposable virtual disks. Validate the live session first, install to a disposable VM disk, verify first boot, and only then test optional LUKS. Do not use a physical disk for installation testing.


## Runtime validation addendum — 2026-12-24

### Experimental ISO artifact
- ISO build and artifact upload completed successfully: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51495892409
- The ISO artifact is approximately 1.91 GB (1,917,876,224 bytes before artifact packaging).
- The SHA-256 sidecar was transferred with the ISO. A separate QEMU workflow downloaded the artifact and completed `sha256sum -c` successfully before boot.

### QEMU UEFI boot
- UEFI smoke-test run: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51502222078
- QEMU used OVMF UEFI, a Q35 machine, TCG emulation, 4 GiB RAM, and two virtual CPUs.
- The firmware loaded the Debian GRUB live menu. The default live entry was then booted with a temporary serial-console argument for observable evidence.
- Captured serial output confirms Linux 6.12.122+deb13-amd64, the kernel command line, systemd reaching `basic.target`, and the live system reaching the `debian login:` prompt.
- LightDM startup was requested, but the graphical LightDM/XFCE desktop was not independently confirmed as rendered or interactive. This remains a separate acceptance test.

### Remaining acceptance gates
- Secure Boot with firmware Secure Boot actually enabled.
- Graphical LightDM/XFCE session, input, display scaling, and desktop usability.
- Calamares installation to a disposable VM disk, first boot, and recovery.
- Optional LUKS installation, unlock, and recovery.
- Firewall, AppArmor, auditd, network, and physical-hardware runtime validation.
