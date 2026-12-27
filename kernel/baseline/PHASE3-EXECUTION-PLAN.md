# HARPY Native Kernel — Phase 3 execution plan

**Branch:** `feature/harpy-native-kernel-foundation`  
**Source:** authenticated Linux 6.18.69, stable commit `359caa91964a05083003897172d71d822cf93e98`  
**Fallback reference:** Debian Trixie amd64 `linux-image-6.12.122+deb13-amd64`, version `6.12.122-1`  
**Status:** Run 52025847531 built Linux 6.18.69, passed classical signed/unsigned module enforcement, verified and extracted the checksummed tar.zst, booted the extracted kernel in QEMU, and uploaded the archive. A separate consumer run that downloads the uploaded GitHub artifact remains pending.

## Phase 3A — Configuration migration and first experimental compile

The workflow `.github/workflows/harpy-native-kernel-phase3.yml` is scoped to the isolated native-kernel branch. It:

1. Installs the declared Debian Trixie compiler and kernel build dependencies.
2. Records installed package versions and checks the selected GCC/binutils versions.
3. Downloads the exact Debian fallback image package through APT and extracts its shipped `/boot/config-*`.
4. Verifies the upstream Linux 6.18.69 archive against the previously frozen SHA-256 and detached kernel.org signature.
5. Runs `make olddefconfig` on the Debian config against the authenticated upstream source.
6. Retains both config files and a complete informational Kconfig diff.
7. Compiles `bzImage` and modules as an experimental CI artifact, then records hashes.

The workflow does **not** install the kernel, package it for users, change boot defaults, or integrate it into the ISO. Run 51336019670 booted the exact experimental build in QEMU and checked enforced module-signature behavior; this is not a full distribution boot, Secure Boot test, or production validation.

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

- [x] Workflow completed and the exact Debian config was extracted in run 51336019670.
- [ ] The actual 6.18.69 Kconfig diff is reviewed and approved.
- [x] The first experimental `bzImage` and modules compiled successfully in run 51336019670.
- [x] QEMU loaded the ephemeral-key signed probe and rejected its unsigned copy in run 51336019670.
- [x] The checksummed tar.zst survives in-job creation, checksum verification and extraction; its full module tree is hashed, and the exact extracted kernel passes the signed/unsigned QEMU test in run 52025847531.
- [ ] Independently download the uploaded GitHub artifact and validate it through the separate QEMU consumer workflow.
- [ ] Immutable OCI digest and Debian snapshot are pinned.
- [ ] Full dependency lock and build provenance are generated.
- [ ] Independent reproducibility comparison is run.
- [ ] Experimental Debian-compatible package format is designed without replacing Debian kernel packages.
- [ ] KUnit/selftests and disposable-VM boot/recovery tests are added.

## Explicit exclusions

No physical-hardware test is implied. No Secure Boot or PQC module-signature support is claimed. No private signing keys are created or stored. Debian remains the recovery kernel. No ISO, release, merge, or change to `main` is part of this phase.


## First compile failure and constrained retry

The first Phase 3A compile reached the full kernel/module build and failed because
the hosted runner filesystem filled while GCC/binutils wrote temporary
assembly and DWARF sections (the log reports `No space left on device` under
`/tmp`). Source authentication, Debian config extraction, Kconfig migration,
and diff generation had already passed.

The retry preserves the broad Debian driver/module configuration but selects
`CONFIG_DEBUG_INFO_NONE=y` for this compile-only bootstrap and asserts that
DWARF/BTF generation is disabled. The Linux Kconfig help explicitly describes
this setting as producing a faster, smaller build. It is a resource-bounded
engineering profile, not the final HARPY kernel configuration and not a release
recommendation. The original Debian config remains preserved as a separate
artifact. Disk capacity is recorded before compilation.

The full debug-symbol policy must be revisited when the build moves to a pinned,
larger build environment and the crash-dump/debugging requirements are reviewed.
