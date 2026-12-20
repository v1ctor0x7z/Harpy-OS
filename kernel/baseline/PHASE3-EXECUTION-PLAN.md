# HARPY Native Kernel — Phase 3 execution plan

**Branch:** `feature/harpy-native-kernel-foundation`  
**Source:** authenticated Linux 6.18.69, stable commit `359caa91964a05083003897172d71d822cf93e98`  
**Fallback reference:** Debian Trixie amd64 `linux-image-6.12.122+deb13-amd64`, version `6.12.122-1`  
**Status:** pipeline prepared; execution evidence is pending until the GitHub Actions run completes.

## Phase 3A — Configuration migration and first experimental compile

The workflow `.github/workflows/harpy-native-kernel-phase3.yml` is scoped to the isolated native-kernel branch. It:

1. Installs the declared Debian Trixie compiler and kernel build dependencies.
2. Records installed package versions and checks the selected GCC/binutils versions.
3. Downloads the exact Debian fallback image package through APT and extracts its shipped `/boot/config-*`.
4. Verifies the upstream Linux 6.18.69 archive against the previously frozen SHA-256 and detached kernel.org signature.
5. Runs `make olddefconfig` on the Debian config against the authenticated upstream source.
6. Retains both config files and a complete informational Kconfig diff.
7. Compiles `bzImage` and modules as an experimental CI artifact, then records hashes.

The workflow does **not** install the kernel, package it for users, change boot defaults, integrate it into the ISO, or claim a successful boot.

## Reproducibility boundary

This is a first controlled bootstrap, not yet a fully reproducible build. The GitHub-hosted runner and `debian:trixie-slim` container tag are mutable. The workflow records the actual installed package versions and asserts the selected GCC/binutils versions, but it does not yet pin an immutable OCI image digest or a timestamped Debian snapshot.

Before calling the build reproducible, Phase 3B must:
- select and pin an immutable OCI image digest;
- select a Debian snapshot timestamp and verify its signed Release/InRelease metadata;
- pin every build dependency, including host tools;
- record locale, timezone, architecture, environment, build flags, source/config/patch hashes;
- run independent clean builds and compare outputs, accounting for known non-reproducible kernel build metadata.

## Configuration review gate

The generated config diff is evidence, not an approval. Review every added, removed, and changed symbol, especially:
- CPU mitigations, KASLR, memory protections, lockdown and module signing;
- initramfs, storage, NVMe, AHCI, USB and filesystem drivers;
- networking, Wi-Fi, Bluetooth, graphics, audio and firmware loading;
- ACPI, power management, virtualization, namespaces, BPF and debug interfaces.

Do not apply a generic “hardening fragment” blindly. The first migration preserves Debian's broad compatibility config; deliberate security-profile changes follow a reviewed diff and test plan.

## Phase 3 exit gates

- [ ] Workflow completes and the exact Debian config is extracted.
- [ ] The actual 6.18.69 Kconfig diff is reviewed and approved.
- [ ] The first experimental `bzImage` and modules compile successfully.
- [ ] Immutable OCI digest and Debian snapshot are pinned.
- [ ] Full dependency lock and build provenance are generated.
- [ ] Independent reproducibility comparison is run.
- [ ] Experimental Debian-compatible package format is designed without replacing Debian kernel packages.
- [ ] KUnit/selftests and disposable-VM boot/recovery tests are added.

## Explicit exclusions

No physical-hardware test is implied. No Secure Boot or PQC module-signature support is claimed. No private signing keys are created or stored. Debian remains the recovery kernel. No ISO, release, merge, or change to `main` is part of this phase.
