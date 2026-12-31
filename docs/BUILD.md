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

## Historical ISO and UEFI evidence

The repository contains a successful **historical experimental build**, produced on 2026-12-24 from the separate branch `release/horus-chat-panel-and-winbridge`, commit `f30c87b7b8c0fc0fa31ba5c6e554796f1f178f42`:

- Build workflow run: [51495892409](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51495892409).
- ISO artifact: [17732426563](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51495892409/artifacts/17732426563).
- ISO file: `live-image-amd64.hybrid.iso`, 1,917,876,224 bytes.
- SHA-256: `9b4d760ff46203b7158b8588fef5c9c4dd682208cea45146ba2950437daf9327`.

The matching [QEMU/OVMF UEFI smoke test run 51502222078](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51502222078) resolved that exact successful build run, downloaded its artifact, verified the ISO sidecar checksum, and recorded the Debian 6.12.122 kernel, systemd `basic.target`, and a `debian login:` prompt over serial.

## 2026-12-31 build-workspace validation (not a mainline release build)

The experimental workflow run [53025992948](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/53025992948), from temporary branch `ci/run-experimental-iso-2026-12-31` at source commit `c39829d6667c4824920984e9f3cac1f21672d352`, completed the Debian 13 Trixie amd64 live-build stage and the ISO inspection stage:

- ISO: `live-image-amd64.hybrid.iso`, 1,916,448,768 bytes.
- SHA-256: `0eedf377b852265f8723b247f621d396cab2e9e531f08e7bd6c286efb6191fb8`.
- [ISO artifact 18355042713](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/53025992948/artifacts/18355042713).
- Inspector reported 1,618 installed Debian packages and generated CycloneDX 1.5 SBOM and build metadata.
- The same build script, live-build configuration, QEMU boot harness, boot-test helper, boot service and package-list blobs were present on the then-current PR #28 branch. PR #28 has since been merged into `main` as `9c10d0a684fb0c0ec497f1463f40effd31740b3b`.

The workflow as a whole **failed**: BIOS, UEFI and Secure Boot VM jobs all timed out without a HARPY guest report. The small serial logs show no guest report; UEFI logs do show OVMF starting the virtual DVD boot entry. This proves that the build and static media inspection completed on the temporary branch; it does not prove a successful boot and is not an ISO built from the exact `main` commit.

The temporary branch's push trigger was removed after its artifacts were preserved. It remains an experimental branch and must not be merged.

This is valid historical evidence for that artifact and branch revision only. It is not evidence that the current `main` revision has been rebuilt, and it does not validate BIOS/SeaBIOS, Secure Boot, Calamares installation, LUKS unlock/recovery, or the HDE Wayland session. The newer mainline workflow must pass its own build and BIOS/UEFI/Secure Boot matrix before those states are marked complete.

## Diskless VM checks

\`\`\`bash
python3 scripts/test-boot.py build/HARPY_OS.iso bios
python3 scripts/test-boot.py build/HARPY_OS.iso uefi
python3 scripts/test-boot.py build/HARPY_OS.iso secure
\`\`\`

Replace the example filename with the actual ISO output. BIOS mode uses QEMU's PC/SeaBIOS firmware and requires a legacy-or-unknown firmware report with Secure Boot unknown. UEFI modes use private OVMF variable copies; Secure Boot is accepted only when firmware reports it enabled. All modes use a read-only CD, restricted user networking, no target disk, and require a complete Core verification report over serial. The harness connects to a private QEMU monitor socket, uses loopback-only VNC, edits the default GRUB entry to append `console=ttyS0,115200`, and stores monitor interaction in a separate `boot-<mode>-monitor.log`. This exposes kernel and guest-test output for diagnosis; a passing result still requires the complete guest report.

The QEMU harness uses a private Unix monitor socket and loopback-only VNC to edit the default GRUB entry and append `console=ttyS0,115200`. The in-guest boot test writes to that serial console. If the sandboxed `harpy-core-health.service` fails, it emits the unit status and recent journal entries before the failure marker so the VM artifact identifies the cause; a failure remains a failure and is never converted into a passing report.

## Installer validation still required
Use disposable VM disks only. Test normal installation, first boot, optional LUKS, unlock, recovery, network, graphics, and fallback behavior. A successful Live boot is not proof that Calamares can install a working system. Do not test destructive disk operations on personal data.

## Current limitations
- A historical ISO build and UEFI smoke boot are recorded above, but they were produced from a separate release branch; a fresh build of current `main` is still required.
- Secure Boot is requested in the build configuration but remains unverified.
- Calamares disk operations and LUKS recovery require disposable-VM testing.
- HDE Wayland session needs runtime validation; XFCE remains the fallback.
- Hardware, update, audio, Bluetooth, IPv6, suspend, and multi-monitor support need a test matrix.
