# HARPY Native Kernel baseline evaluation

**Decision status:** Linux 6.18.69 source and archive digest authenticated and frozen for engineering builds; not production-approved  
**Target architecture:** amd64  
**Userspace compatibility target:** Debian 13 Trixie

## Candidate comparison

| Track | Baseline observed | Role |
|---|---|---|
| Debian fallback | Debian Trixie amd64 `linux-image-amd64 6.12.122-1` → `linux-image-6.12.122+deb13-amd64` | preserve as compatibility and recovery kernel |
| HARPY native candidate | upstream Linux 6.18.69, stable-tree commit `359caa91964a05083003897172d71d822cf93e98` | evaluate as separately packaged HARPY line |

Kernel.org lists Linux 6.18 as an LTS line with projected maintenance through December 2028. Linux 6.18.69 was published on 2026-12-19. Debian's current Trixie amd64 meta-package is `6.12.122-1`. Refresh both moving references before any future build lock.

Sources:
- https://www.kernel.org/releases.html
- https://www.kernel.org/
- https://kernel.googlesource.com/pub/scm/linux/kernel/git/stable/linux.git/+/refs/heads/linux-6.18.y
- https://packages.debian.org/trixie/amd64/linux-image-amd64

## Why 6.18.69 is only a candidate

The exact release is now identified for evaluation, but a version and commit reference alone are not sufficient evidence for production adoption. Before freezing it, record and review:

1. detached OpenPGP release-signature verification and trusted signer fingerprint;
2. SHA-256 archive digest obtained from the official checksum publication and independently checked;
3. exact source commit/tag relationship and source-tree identity;
4. Debian Trixie compiler, binutils, LLVM/Clang and packaging compatibility;
5. storage, network, graphics, audio, wireless, virtualization and firmware driver coverage;
6. Debian fallback ABI and out-of-tree module impact;
7. security maintenance horizon and CVE/backport process;
8. successful reproducible amd64 build and disposable-VM boot/recovery tests.

The upstream release signature is published separately from the compressed archive; follow kernel.org's documented verification method against the decompressed tar stream. A signature file being available is not the same as this project having verified it. See https://www.kernel.org/signature.html.

Until all gates pass, the Debian kernel remains the default and recovery option. The native line must have a distinct package/ABI identity and must not overwrite Debian kernel packages.

## Configuration comparison

Use `scripts/harpy-kernel-config-diff.sh` to compare two captured kernel `.config` files. It normalizes enabled and explicitly disabled Kconfig symbols, then reports added, removed and changed settings. It does not infer whether a setting is safe or appropriate.

Example:

```sh
scripts/harpy-kernel-config-diff.sh debian-amd64.config harpy-native.config
```

Capture the Debian config from the exact installed Debian kernel package/build and the HARPY config from the exact upstream source revision. Keep both files and their provenance in the engineering record; do not copy an arbitrary host's configuration into a release build.

## Freeze gate

The engineering source lock is complete. Do not compile release packages or make this kernel the default until the remaining configuration, driver, build-environment, reproducibility, VM, recovery, and security gates have evidence-backed approval. The detailed checklist is in [SOURCE-VERIFICATION.md](SOURCE-VERIFICATION.md).
