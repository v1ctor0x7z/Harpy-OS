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

### Provenance and downloadable metadata

The ISO build workflow passes the exact checked-out `GITHUB_SHA` and `GITHUB_REF` into the Debian build container as `HARPY_BUILD_COMMIT_SHA` and `HARPY_BUILD_REF`. The inspector validates the full 40-character Git SHA and records both values in the ISO's `.build.json` sidecar alongside its SHA-256, package count, timestamp, and El Torito catalog. A local build falls back to the Git checkout's `HEAD` and branch/ref when the workflow variables are absent; an absent or malformed source SHA is an error rather than an invented value.

The workflow publishes a separate, small `harpy-os-build-metadata-<commit>` artifact containing the SHA-256 sidecar, CycloneDX SBOM, and `.build.json`. This lets reviewers inspect package inventory and source provenance without downloading the large ISO artifact. The SBOM describes installed Debian package name, version, architecture and package URL; it is not a package-license clearance report.

## Source checks

\`\`\`bash
bash scripts/validate-core.sh
\`\`\`

The source suite covers the Core, installer, HDE, Security Arsenal, HORÚS, ANTSPY, HPM, shell syntax, fixture-based media inspection, and build staging. It does not replace a real build or VM test.

## Historical ISO and UEFI evidence

The repository contains a successful **historical experimental build**, produced on 2026-12-24 from the separate branch `release/horus-chat-panel-and-winbridge`, commit `f30c87b7b8c0fc0fa31ba5c6e554796f1f178f42`:

- Build workflow run: [51495892409](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51495892409).
- ISO artifact: [17732426563](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51495892409/artifacts/17732426563).
- ISO file: `live-image-amd64.hybrid.iso`, 1,917,876,224 bytes.
- SHA-256: `9b4d760ff46203b7158b8588fef5c9c4dd682208cea45146ba2950437daf9327`.

The matching [QEMU/OVMF UEFI smoke test run 51502222078](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51502222078) resolved that exact successful build run, downloaded its artifact, verified the ISO sidecar checksum, and recorded the Debian 6.12.122 kernel, systemd `basic.target`, and a `debian login:` prompt over serial.

This is valid historical evidence for that artifact and branch revision only. It is not evidence that the current `main` revision has been rebuilt, and it does not validate BIOS/SeaBIOS, Secure Boot, Calamares installation, LUKS unlock/recovery, or the HDE Wayland session. The newer mainline workflow must pass its own build and BIOS/UEFI/Secure Boot matrix before those states are marked complete.

## Diskless VM checks

\`\`\`bash
python3 scripts/test-boot.py build/HARPY_OS.iso bios
python3 scripts/test-boot.py build/HARPY_OS.iso uefi
python3 scripts/test-boot.py build/HARPY_OS.iso secure
\`\`\`

The QEMU host test requires `tesseract-ocr`: it captures the firmware/GRUB framebuffer through the private monitor socket, waits for the editor, and checks OCR output for Debian/GRUB identifiers before sending the remaining kernel-argument keys. Each mode saves `before-grub`, `grub-editor`, and `after-grub` PPM screenshots as well as serial and monitor logs; these are diagnostic artifacts, not by themselves a successful boot. A passing boot still requires the full in-guest HARPY CORE verification report.

Replace the example filename with the actual ISO output. BIOS mode uses QEMU's PC/SeaBIOS firmware and requires a legacy-or-unknown firmware report with Secure Boot unknown. UEFI modes use private OVMF variable copies; Secure Boot is accepted only when firmware reports it enabled. All modes use a read-only CD, restricted user networking, no target disk, and require a complete Core verification report over serial. The harness connects to a private QEMU monitor socket, uses loopback-only VNC, edits the default GRUB entry to append `console=ttyS0,115200`, and stores monitor interaction in a separate `boot-<mode>-monitor.log`, and captures PPM screens before GRUB editing, after the key sequence, and on timeout. If the Live health unit fails, the guest emits its unit status and journal to serial before marking the boot failed. A passing result still requires the complete guest report.



## Systemd health-service boot diagnostics

The disposable Live boot test records systemd unit properties and manager-socket visibility from its root context before starting `harpy-core-health.service`. The oneshot health service retains `DynamicUser`, an empty capability set, and its filesystem/kernel sandbox. Its unprivileged `harpyctl doctor` checks local state and deliberately avoids systemd-manager queries, because the service sandbox cannot use PID 1's private manager socket. The root-only `harpyctl verify` path performs unit/timer checks and the deeper firewall, audit, sysctl, journaling, and AppArmor checks. If the health service fails, the guest records its unit status, journal, AppArmor kernel flag, enforced-profile count, and root-context verification report to serial.

Debian Trixie's AppArmor unit has a Live-overlay condition that can intentionally skip `apparmor.service` when `/run/live/overlay/work` exists. Therefore the health contract checks the AppArmor LSM state in `/sys/module/apparmor/parameters/enabled` and validates loaded enforced profiles with `aa-status --enforced`; it does not treat the skipped service unit as proof that AppArmor is disabled. A passing boot still requires the full `HARPY_BOOT_REPORT`.

## Installer validation still required
Use disposable VM disks only. Test normal installation, first boot, optional LUKS, unlock, recovery, network, graphics, and fallback behavior. A successful Live boot is not proof that Calamares can install a working system. Do not test destructive disk operations on personal data.

## Current limitations
- A historical ISO build and UEFI smoke boot are recorded above, but they were produced from a separate release branch; a fresh build of current `main` is still required.
- Secure Boot is requested in the build configuration but remains unverified.
- Calamares disk operations and LUKS recovery require disposable-VM testing.
- HDE Wayland session needs runtime validation; XFCE remains the fallback.
- Hardware, update, audio, Bluetooth, IPv6, suspend, and multi-monitor support need a test matrix.


This privilege-separated probe correction is under review in PR #34. Its source and fixture tests do not establish runtime success: keep the BIOS, UEFI, Secure Boot, installer, LUKS, and HDE release gates pending until fresh artifacts provide the required guest and installation evidence.
