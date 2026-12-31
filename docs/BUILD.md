# Experimental HARPY OS Live ISO Build

This is the Debian Live build path for HARPY CORE and HARPY INSTALLER. It is an experimental engineering build, not a release image.

## Target and prerequisites
- Debian 13 Trixie, amd64.
- Build from a normal user account with \`sudo\`.
- \`live-build\`, \`debootstrap\`, \`xorriso\`, \`squashfs-tools\`, GRUB BIOS/EFI packages, \`dosfstools\`, \`mtools\`, Python 3, and supporting build tools.
- At least 30 GiB free; media inspection needs additional temporary space.
- For VM checks: \`qemu-system-x86\` and OVMF firmware files.
- Do not run the full build inside an important workstation environment. Prefer a disposable Debian 13 VM or runner.

## Configure
From the repository root:

\`\`\`bash
bash scripts/configure-live-build.sh trixie
\`\`\`

The script stages tracked package lists, chroot overlays, live-build hooks, HORÚS source, and the native HDE source under \`build/config\`. It validates the generated configuration with \`lb config --validate\`. This does not build an ISO.

## Build and inspect
After reviewing the generated configuration:

\`\`\`bash
bash scripts/build-iso.sh
\`\`\`

The script requires a clean build workspace, runs \`sudo lb build\`, saves a log under \`logs/\`, requires exactly one new ISO, writes and verifies its SHA-256 sidecar, then inspects the SquashFS and package database. The inspector writes a CycloneDX package inventory and build metadata. These artifacts do not prove that the image boots or that every bundled component is licensed for redistribution.

## Source checks

\`\`\`bash
bash scripts/validate-core.sh
\`\`\`

The source suite covers the Core, installer, HDE, Security Arsenal, HORÚS, ANTSPY, HPM, shell syntax, fixture-based media inspection, and build staging. It does not replace a real build or VM test.

## Diskless VM checks

\`\`\`bash
python3 scripts/test-boot.py build/HARPY_OS.iso bios
python3 scripts/test-boot.py build/HARPY_OS.iso uefi
python3 scripts/test-boot.py build/HARPY_OS.iso secure
\`\`\`

Replace the example filename with the actual ISO output. BIOS mode uses QEMU's PC/SeaBIOS firmware and requires a legacy-or-unknown firmware report with Secure Boot unknown. UEFI modes use private OVMF variable copies; Secure Boot is accepted only when firmware reports it enabled. All modes use a read-only CD, restricted user networking, no target disk, and require a complete Core verification report over serial.

## Installer validation still required
Use disposable VM disks only. Test normal installation, first boot, optional LUKS, unlock, recovery, network, graphics, and fallback behavior. A successful Live boot is not proof that Calamares can install a working system. Do not test destructive disk operations on personal data.

## Current limitations
- No complete ISO build or real QEMU boot is claimed in the current review.
- Secure Boot is requested in the build configuration but remains unverified.
- Calamares disk operations and LUKS recovery require disposable-VM testing.
- HDE Wayland session needs runtime validation; XFCE remains the fallback.
- Hardware, update, audio, Bluetooth, IPv6, suspend, and multi-monitor support need a test matrix.
