# HARPY Native Kernel baseline evaluation

**Decision status:** Linux 6.18.69 source and archive digest authenticated and frozen for engineering builds; not production-approved  
**Target architecture:** amd64  
**Userspace compatibility target:** Debian 13 Trixie

## Frozen engineering source

| Field | Value |
|---|---|
| Upstream release | Linux 6.18.69 LTS |
| Stable-tree commit | `359caa91964a05083003897172d71d822cf93e98` |
| Official archive | https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.xz |
| Detached signature | https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.sign |
| Primary signer fingerprint | `647F28654894E3BD457199BE38DBBDC86092693E` |
| Archive SHA-256 | `c69bc4aeda5eb41d8b150b2a019b9fdddffb6286c772ff6631a88c1f42c93a04` |
| Verification | GitHub Actions run 50570610047 — success |

The release signature was verified over the uncompressed tar stream, the primary signer fingerprint was checked, and the compressed archive SHA-256 was committed in [linux-6.18.69.tar.xz.sha256](linux-6.18.69.tar.xz.sha256). See [SOURCE-VERIFICATION.md](SOURCE-VERIFICATION.md).

## Debian fallback and compatibility target

| Track | Baseline | Role |
|---|---|---|
| Debian fallback | Debian Trixie amd64 `linux-image-amd64 6.12.122-1` → `linux-image-6.12.122+deb13-amd64` | compatibility and recovery kernel |
| HARPY native | upstream Linux 6.18.69 | separately versioned HARPY kernel line |

Kernel.org lists 6.18 as an LTS line with projected maintenance through December 2028. Debian's current Trixie amd64 meta-package is `6.12.122-1`.

Sources:
- https://www.kernel.org/releases.html
- https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux.git/+/refs/heads/linux-6.18.y
- https://packages.debian.org/trixie/amd64/linux-image-amd64

## Toolchain baseline

- Debian Trixie amd64.
- GCC/G++ 14.2.0-19.
- GNU binutils 2.44-3.
- Optional compiler comparison: Clang 19.1.7-3+b1.

The immutable container digest, Debian snapshot timestamp, and exact versions of all build dependencies are Phase 3 requirements; see [TOOLCHAIN-DECISION.md](TOOLCHAIN-DECISION.md).

## Configuration comparison

Use `scripts/harpy-kernel-config-diff.sh` to compare captured kernel `.config` files. It normalizes enabled and explicitly disabled Kconfig symbols, then reports added, removed and changed settings. It does not infer whether a setting is safe or appropriate.

The exact Debian reference config must come from the `/boot/config-*` file inside the Debian 6.12.122 signed kernel package. The migration and actual config diff against 6.18.69 are prepared in [CONFIG-DRIVER-BASELINE.md](CONFIG-DRIVER-BASELINE.md) and executed in Phase 3.

## Freeze boundary

The engineering source lock and initial compiler/linker selection are complete. This is not a production source approval. Do not compile release packages, change the boot default, integrate into an ISO, or remove the Debian fallback until the remaining configuration, driver, build-environment, reproducibility, VM, recovery, PQC, and security gates have evidence-backed approval.

## Phase 3 compile evidence — experimental, not release-approved

The first Debian-config migration builds have completed in GitHub Actions:

| Run | Build target | Result |
|---|---|---|
| [51227868752](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51227868752) | Linux 6.18.69 `bzImage` and modules | PASS |
| [51232235702](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51232235702) | Linux 6.18.69 `bzImage` and modules | PASS |
| [51232527806](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51232527806) | Linux 6.18.69 `bzImage` only | PASS |

The full-build log for run 51232235702 records 4,201 linked `.ko` module outputs. The original artifact upload did not include the installed module tree; it contained the kernel image, `System.map`, configuration and build evidence only. The successful compile therefore did not, by itself, produce a deployable kernel-plus-modules set.

The current Phase 3 workflow closes that packaging gap. It derives the exact `6.18.69-harpy-exp1` release string, builds `bzImage` and modules, runs `modules_install` into the artifact tree, generates module dependency metadata with `depmod`, checks `modules.dep` and `modules.alias`, and verifies that a sample module's `vermagic` matches the kernel release. It also records a sorted module manifest, a module summary and SHA-256 checksums.

The first matching-module-tree packaging run (`51319479605`) completed successfully and uploaded an 873 MB artifact. Its upload log exposed case-insensitive path-collision warnings caused by the `build` and `source` development symlinks created by `modules_install` pointing back into the source tree. The revised workflow removes those two symlinks from the staged module tree (they are not needed to load modules), rejects unexpected non-symlink entries at those paths, and the test suite guards this behavior. The manual artifact-verification workflow also recalculates every packaged module checksum and verifies the manifest and checksum counts agree. The revised compact-artifact workflow has not yet completed a new full build; its artifact size and upload warnings still need confirmation.

This is still a compile-and-package experiment. It is not a Debian kernel package, does not change the bootloader, and has not passed VM boot, hardware, Secure Boot, PQC boot-chain, rollback or recovery validation. The Debian fallback kernel remains required.
### Module-signing identity and reproducibility boundary

The Debian baseline enables `CONFIG_MODULE_SIG_ALL=y` and uses `certs/signing_key.pem`. The clean CI build logs show that the kernel build generates this key and its X.509 certificate afresh for each run. This means the image bytes are not currently bit-for-bit reproducible even when the captured `.config`, toolchain inventory and `System.map` match.

| Run | `bzImage` SHA-256 | `System.map` SHA-256 |
|---|---|---|
| 51227868752 | `522e9924ecd3e46cf20b058a11acb30a6ca8af33fcfc42eb48bdfbbabf6c9349` | `0591d37e35a404a9014587a54f95fa3d211be6c1d9bfddbb54e957b002982b16` |
| 51232235702 | `ea1e5a29d7bcea257622caad3a8ff5030ae045f4d02e3a5891d3cef47fed5c8c` | `0591d37e35a404a9014587a54f95fa3d211be6c1d9bfddbb54e957b002982b16` |
| 51232527806 | `4d6fd3d60470f4189a481a554172b1329487fdd7cec25ac2b5836a85ea187c98` | `0591d37e35a404a9014587a54f95fa3d211be6c1d9bfddbb54e957b002982b16` |

The revised workflow preserves the public X.509 certificate and fingerprint, records the signer reported by `modinfo`, and calculates SHA-256 hashes for every installed module. The corresponding private `signing_key.pem` remains inside the ephemeral build workspace and is deliberately excluded from the artifact. A production release must use a separately managed signing key with controlled custody; a publicly reproducible private key is not an acceptable shortcut.
## Phase 3 virtual boot evidence

A separate QEMU TCG smoke workflow successfully booted the experimental `bzImage` from run [51232527806](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51232527806). The boot test used an emulated `qemu64` CPU, two virtual CPUs, 1 GiB RAM, a minimal BusyBox static initramfs, and a serial console.

Successful run: [51322368549](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51322368549). The job verified the artifact SHA-256 before boot and the guest printed:

```text
Linux version 6.18.69-harpy-exp1
HARPY_KERNEL_QEMU_RELEASE=6.18.69-harpy-exp1
HARPY_KERNEL_QEMU_BOOT_OK
HARPY_KERNEL_QEMU_SMOKE=PASS
```

This is a minimal virtual boot proof only. It does not validate hardware devices, module loading, a full root filesystem, the installer, Secure Boot, the PQC boot chain, rollback, or physical hardware. The smoke workflow itself is protected by static assertions in `tests/test-harpy-kernel.sh`.

## Module signature enforcement — experimental profile

The current Phase 3 config migration explicitly enables `CONFIG_MODULE_SIG_FORCE=y` in addition to `CONFIG_MODULE_SIG=y` and `CONFIG_MODULE_SIG_ALL=y`. The build therefore signs its modules and the kernel is expected to reject unsigned or untrusted modules when they are loaded. The QEMU smoke test checks the runtime `/sys/module/module/parameters/sig_enforce` value and requires it to be active before recording a boot pass.

The current CI key is an ephemeral RSA key generated by the kernel build. Only the public X.509 certificate, its fingerprint and module hashes are intended for the artifact; the private PEM file is excluded. This confirms signature enforcement for the experimental self-signed build, **not** a production key-management design, Secure Boot enrollment, PQC module signing, or FIPS certification. Production needs a protected signing-key lifecycle and a reviewed trust-enrollment/recovery path.


The current Phase 3 workflow now runs the QEMU TCG boot smoke **against the image it just built**, before uploading the artifact. The guest must report both the expected kernel release and `sig_enforce=Y`. This avoids treating a boot of an older artifact as proof for a newer build. The separate QEMU workflow is manual and accepts the exact artifact run ID; it also checks that the matching module tree, dependency metadata, public certificate and per-module hashes are present.


### Runtime module-signature probe

The Phase 3 QEMU initramfs also compiles a small out-of-tree HARPY probe module using the exact kernel build tree. The workflow creates an unsigned copy, signs the other copy with the same ephemeral per-run key used by the kernel, then asks the guest to load the signed copy and reject the unsigned copy while `sig_enforce` is active. Both outcomes must be visible in the serial log before the build artifact is uploaded.

This tests the kernel's actual module-loader enforcement in the QEMU guest. It is still a CI-only self-signed proof; it does not establish a production signing-key ceremony or PQC module-signature support.
