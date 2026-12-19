# Initial ISO Build Workflow

This is the first experimental Debian Live build path. It is not yet a release pipeline and has not been validated end-to-end on a clean host.

## Prerequisites
- A supported Debian build environment (WSL2 can be used for development, but final boot validation must happen in a VM or on hardware).
- `live-build` and the dependencies listed in the development guide.
- Sufficient free disk space and a reliable network connection.

## Configure
From the repository root:

```bash
bash scripts/configure-live-build.sh <debian-codename>
```

Choose a Debian Stable codename only after verifying the current stable release and package availability. The script creates a build configuration under `build/`.

## Build
Review the generated configuration and package list first. Then run:

```bash
bash scripts/build-iso.sh
```

The build downloads packages and can consume significant disk space. Do not run it on a nearly full disk.

## Validate
Run shell syntax checks:

```bash
bash tests/test-shell-scripts.sh
```

A generated ISO is not considered working until it has been booted and tested in a UEFI virtual machine. Secure Boot requires a separate test with Secure Boot explicitly enabled. WSL2 build success alone does not validate boot, drivers, installation, or hardware compatibility.

## Known gaps
- The package list is a minimal starting point and must be checked against the chosen Debian release.
- No custom HDE, graphical installer integration, HPM, HORÚS AI, ANTSPY, or WINBRIDGE implementation is included yet.
- No signed HARPY repository or release signing keys are configured.
- No SBOM or reproducible-build attestation pipeline exists yet.
