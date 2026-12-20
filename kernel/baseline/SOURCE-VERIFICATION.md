# HARPY Native Kernel — source verification record

**Candidate frozen for engineering:** Linux 6.18.69  
**Release date:** 2026-12-19  
**Stable-tree commit:** `359caa91964a05083003897172d71d822cf93e98`  
**Verification result:** <span>PASS — GitHub Actions run 50570610047</span>

## Verified source identity

| Field | Verified value |
|---|---|
| Upstream line | Linux 6.18.y LTS |
| Release | v6.18.69 |
| Stable branch commit | `359caa91964a05083003897172d71d822cf93e98` |
| Source archive | https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.xz |
| Detached signature | https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.sign |
| Primary signer | Greg Kroah-Hartman |
| Primary signer fingerprint | `647F28654894E3BD457199BE38DBBDC86092693E` |
| Archive SHA-256 | `c69bc4aeda5eb41d8b150b2a019b9fdddffb6286c772ff6631a88c1f42c93a04` |
| Signature verification | successful against uncompressed tar stream |
| XZ integrity check | passed |

The workflow downloaded the official archive and detached signature from kernel.org, checked XZ integrity, verified the detached OpenPGP signature over the decompressed tar stream, required the full pinned primary fingerprint, computed the compressed archive SHA-256, committed that digest to `linux-6.18.69.tar.xz.sha256`, and uploaded a verification artifact.

Evidence:
- Workflow: https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50570610047
- Digest lock: [linux-6.18.69.tar.xz.sha256](linux-6.18.69.tar.xz.sha256)
- Verifier: [verify-harpy-kernel-source.sh](../../scripts/verify-harpy-kernel-source.sh)
- Kernel.org signature procedure: https://www.kernel.org/signature.html

## Debian compatibility reference

- Distribution: Debian 13 Trixie.
- Architecture: amd64.
- Meta-package: `linux-image-amd64 6.12.122-1`.
- Resolved package: `linux-image-6.12.122+deb13-amd64`.
- Preserve this Debian line as fallback; do not replace or remove it.

Reference: https://packages.debian.org/trixie/amd64/linux-image-amd64

## Verification automation

Run:

```sh
scripts/verify-harpy-kernel-source.sh linux-6.18.69.tar.xz linux-6.18.69.tar.sign
sha256sum --check kernel/baseline/linux-6.18.69.tar.xz.sha256
```

The verifier checks the archive, verifies the detached signature over the decompressed tar stream, requires the exact primary signer fingerprint, and prints the SHA-256 digest.

## Remaining compatibility gates

- [x] Exact upstream release, stable commit, archive URL and signature URL identified.
- [x] Maintainer primary fingerprint pinned to kernel.org's published value.
- [x] Detached signature verified in GitHub Actions.
- [x] Archive SHA-256 calculated and committed.
- [x] Debian Trixie amd64 fallback package identified.
- [x] GCC/G++ and binutils baseline selected.
- [ ] Debian 6.12.122 config extracted from the exact signed package and provenance captured.
- [ ] 6.18.69 config migrated and compared by Kconfig symbol/subsystem.
- [ ] Required amd64 storage/network/graphics/firmware drivers mapped and tested.
- [ ] Immutable build container and full package-version lock.
- [ ] Distinct HARPY package/ABI naming reviewed.
- [ ] CVE and upstream stable-backport process defined.

The source is authenticated and frozen as an engineering input. This does not mean a kernel image has been compiled, booted, PQC-integrated, or validated on hardware.
