# Experimental HARPY OS Live ISO Build

This is the experimental Debian Live build path for HARPY CORE and HARPY INSTALLER. It is not yet a release image or a runtime-validated installable system.

## Base and prerequisites
- Target base: Debian 13 Trixie, amd64.
- Recommended build host: Debian 13 or Debian 13 WSL2 environment.
- Required tools: `live-build`, `debootstrap`, `xorriso`, `squashfs-tools`, GRUB EFI/PC binaries, `dosfstools`, `mtools`, and supporting build tools.
- Keep at least 30 GiB free on the build filesystem.
- Use a reliable network connection.
- Run the build as a normal user with `sudo` configured; the live-build image-generation stage requires elevated privileges.

## Configure
From the repository root:

```bash
bash scripts/configure-live-build.sh trixie
```

The script generates configuration under `build/config` and stages all tracked package lists, chroot overlays, and post-package hooks. The validation workflow exercises this configuration step in a writable Debian Trixie workspace, runs `lb config --validate`, and verifies the HDE source and hooks are staged. This is a configuration check, not a full ISO build. The image requests BIOS + UEFI boot and Debian's signed Secure Boot chain when required signed packages are available.

The package manifests are separated by concern:
- `config/package-lists/harpy-core.list.chroot`
- `config/package-lists/harpy-installer.list.chroot`
- `config/package-lists/harpy-hde.list.chroot`

The installer manifest adds Calamares, LightDM, a temporary XFCE live desktop, PolicyKit, storage tools, and target bootloader support. The HDE manifest adds Labwc, Qt 6/QML runtime modules, and desktop utilities. Its temporary CMake/compiler toolchain is used by the 0300 HDE chroot hook to compile the native shell, then purged from the image.

Review generated settings before building. Configuration does not create an ISO or modify host disks.

## Build
After reviewing the configuration:

```bash
bash scripts/build-iso.sh
```

The script validates the saved live-build configuration, runs `sudo lb build`, stores a build log under `logs/`, restores ownership of the generated workspace to the invoking user, and writes a SHA-256 sidecar using a relative ISO filename so the checksum remains valid after Docker transfer and artifact download. The process downloads packages and can consume substantial disk space. The GitHub Actions workflow creates an isolated, privileged Debian Trixie container, transfers a source archive that excludes `.git` using `docker cp`, builds without a host bind mount, then copies logs with `docker cp` and transfers the ISO and checksum sidecar as individual regular files. Copying the entire live-build workspace output directory can encounter filesystem metadata permission errors on the hosted runner. This prevents runner checkout credentials from entering the build container and avoids workspace mount lifecycle issues. The workflow uploads the ISO plus checksum as a 14-day artifact when successful.

## Source checks
```bash
bash tests/test-shell-scripts.sh
bash tests/test-harpy-core.sh
bash tests/test-harpy-installer.sh
bash tests/test-harpy-hde.sh
bash tests/test-harpy-build.sh
bash scripts/harpy-core-selftest.sh
```

## Installer behavior
The live image is configured to start LightDM with a temporary XFCE session. The live user receives a desktop shortcut for HARPY INSTALLER. Calamares loads its configuration from `/etc/calamares/settings.conf` and uses the HARPY branding directory.

The installer offers guided/manual partitioning, creates the selected layout, extracts the Live squashfs, configures the target, and installs the bootloader. Optional encryption is not pre-selected. All storage behavior must be validated on disposable VM disks before use with real data.

## Runtime validation
A generated ISO is not considered operational until booted and tested in a UEFI virtual machine. Secure Boot requires a separate test with Secure Boot actually enabled in virtual firmware. WSL2 build success alone does not validate boot, firmware, drivers, installation, or recovery.

## Current limitations
- The initial Qt 6/QML/C++ HDE source prototype and Labwc session are included, but the Wayland session has not yet passed runtime validation; XFCE remains the temporary default and recovery fallback.
- Calamares configuration and launcher are source-level integration; no graphical install/reboot test has been completed.
- HDE source is compiled during the live-build chroot stage; the desktop session still requires Wayland VM login, scaling, input, and recovery tests.
- Optional LUKS must pass encrypted-root reboot/unlock testing before it can be advertised as supported.
- HPM and ANTSPY initial CLI modules are included: HPM delegates to Debian APT with explicit transaction approval; ANTSPY provides local read-only inventory, evidence hashes, and bounded opt-in foreground monitoring.
- HORÚS AI core and the embedded HDE chat/provider bridge are included by the current development integration, but real OAuth consent, account eligibility, keyring unlock, live inference, and SOC connector validation remain pending.
- WINBRIDGE provides an optional Wine launcher and dedicated user prefix; Wine itself is not installed by default and is not a security sandbox.
- No signed HARPY package repository or automated repository bootstrap is included yet.
- Security Arsenal packages require separate license, compatibility, and redistribution review.
- No SBOM or reproducible-build attestation pipeline exists yet.


## Reproducible ISO artifact discovery

The build script discovers the generated ISO by its presence and non-zero size, not by modification time. `SOURCE_DATE_EPOCH` can normalize a newly generated image to a timestamp older than a per-run marker; mtime-based discovery can therefore reject a successful build. The script requires exactly one non-empty top-level `*.iso` artifact and then writes and checks its SHA-256 sidecar. This is artifact validation only; UEFI boot, installation and Secure Boot still require VM acceptance tests.


## CI concurrency and build triggers

The expensive ISO workflow runs on pushes to `main` and `release/**` branches only when the pushed commit changes packaged configuration, desktop, HORÚS, ANTSPY, HPM, WINBRIDGE, build scripts, or the workflow itself. It deliberately does not run on the aggregate `pull_request` diff: source-validation workflows still run on every PR update, while an ISO build is tied to the exact source commit pushed to the release branch. Documentation-only and test-only pushes do not rebuild the image. GitHub Actions concurrency groups cancel obsolete ISO runs for the same branch, leaving the newest source revision as the active build candidate.
