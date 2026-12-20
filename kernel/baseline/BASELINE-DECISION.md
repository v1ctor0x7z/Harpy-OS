# Baseline decision record

- Decision: **freeze upstream Linux 6.18.69 as the HARPY Native Kernel engineering source baseline**.
- Upstream line: Linux 6.18.y LTS; kernel.org projects maintenance through December 2028.
- Release: `v6.18.69`, published 2026-12-19.
- Stable-tree commit: `359caa91964a05083003897172d71d822cf93e98`.
- Source archive: `https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.xz`.
- Detached signature: `https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.sign`.
- Verified archive SHA-256: `c69bc4aeda5eb41d8b150b2a019b9fdddffb6286c772ff6631a88c1f42c93a04`.
- Verified primary signer fingerprint: `647F28654894E3BD457199BE38DBBDC86092693E` (Greg Kroah-Hartman, published by kernel.org).
- Verification: GitHub Actions run 50570610047 completed successfully; official archive downloaded, XZ integrity checked, detached OpenPGP signature verified against the uncompressed tar stream, full primary fingerprint matched, and archive SHA-256 recorded.
- Debian fallback: Debian 13 Trixie amd64 `linux-image-amd64 6.12.122-1`, resolving to `linux-image-6.12.122+deb13-amd64`.
- Target: amd64 first; Debian 13 Trixie userspace.
- Toolchain baseline: GCC/G++ 14.2.0-19 and binutils 2.44-3; Clang 19.1.7-3+b1 reserved as an optional comparison compiler.
- Status: **source identity and archive digest frozen for engineering builds**. This is not a production kernel approval.

## Still outside this freeze

The exact Debian config must be extracted from the signed Debian kernel package and migrated through `make olddefconfig` against the pinned 6.18.69 source. The resulting config diff, exact build-container digest, Debian snapshot metadata, full build-dependency lock, driver compatibility matrix, patch queue, and package ABI are Phase 3 gates. No production build, installation, boot-default change, ISO integration, or release is authorized by this record.
