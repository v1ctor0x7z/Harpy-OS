# Experimental HARPY CORE ISO Build

This is the first Debian Live build path for HARPY CORE. It is an experimental live image, not yet an installable workstation OS or a release candidate.

## Base and prerequisites
- Target base: Debian 13 Trixie, amd64.
- Recommended build host: Debian 13 or Debian 13 WSL2 environment.
- Required tools: `live-build`, `debootstrap`, `xorriso`, `squashfs-tools`, GRUB EFI/PC binaries, `dosfstools`, `mtools`, and supporting build tools.
- Keep at least 30 GiB free on the build filesystem. The build script refuses to start with less than this space.
- Use a reliable network connection.

## Configure
From the repository root:

```bash
bash scripts/configure-live-build.sh trixie
```

The script generates configuration under `build/config` and stages the tracked package list, root filesystem overlays, and post-package hooks. It requests BIOS + UEFI boot and Debian's signed Secure Boot chain when the required signed packages are available.

Review the generated files before building. This command does not create an ISO or change host disks.

## Build
After reviewing the configuration:

```bash
bash scripts/build-iso.sh
```

This invokes `lb config --validate` and `lb build`, stores a log under `logs/`, and writes a SHA-256 sidecar for the newly generated ISO. The process downloads packages and can consume substantial disk space.

## Source checks
```bash
bash tests/test-shell-scripts.sh
bash tests/test-harpy-core.sh
bash scripts/harpy-core-selftest.sh
```

## Runtime validation
A generated ISO is not considered operational until booted and tested in a UEFI virtual machine. Secure Boot requires a separate test with Secure Boot actually enabled in virtual firmware. WSL2 build success alone does not validate boot, firmware, hardware drivers, installation, or recovery.

## Current limitations
- The image is a Live environment; graphical installer and disk-install workflow are not yet implemented.
- No custom HDE, HPM, HORÚS AI, ANTSPY, or WINBRIDGE runtime is included yet.
- Security Arsenal packages require a separate per-tool compatibility, license, and redistribution review.
- No signed HARPY APT repository or release signing keys are configured.
- No SBOM or reproducible-build attestation pipeline exists yet.
