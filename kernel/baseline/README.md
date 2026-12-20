# HARPY Native Kernel baseline evaluation

**Decision status:** provisional candidate; not frozen for production  
**Target architecture:** amd64  
**Userspace compatibility target:** Debian 13 Trixie

## Candidate comparison

| Track | Baseline observed | Role |
|---|---|---|
| Debian fallback | Linux 6.12; Debian package index currently reports `linux-image-amd64 6.12.122-1` | preserve as the compatibility and recovery kernel |
| HARPY native candidate | upstream Linux 6.18.y LTS | evaluate as the separately packaged HARPY line |

Kernel.org lists Linux 6.18 as an LTS line with projected maintenance through December 2028. Debian Trixie's current amd64 meta-package is based on 6.12.122-1 in the package index snapshot used for this evaluation. These are moving upstream/package references: refresh them before pinning any build input.

Sources:
- https://www.kernel.org/releases.html
- https://packages.debian.org/trixie/amd64/linux-image-amd64

## Why 6.18.y is only a candidate

The newer LTS line is a reasonable evaluation target, but a higher version number is not sufficient evidence for adoption. Before freezing it, record and review:

1. exact upstream stable tag and commit;
2. verified source archive checksum and signature/provenance;
3. Debian Trixie compiler, binutils, LLVM/Clang and packaging compatibility;
4. storage, network, graphics, audio, wireless, virtualization and firmware driver coverage;
5. Debian fallback ABI and out-of-tree module impact;
6. security maintenance horizon and CVE/backport process;
7. successful reproducible amd64 build and disposable-VM boot/recovery tests.

Until all gates pass, the Debian kernel remains the default and recovery option. The native line must have a distinct package/ABI identity and must not replace Debian kernel packages.

## Configuration comparison

Use `scripts/harpy-kernel-config-diff.sh` to compare two captured kernel `.config` files. It normalizes enabled and explicitly disabled Kconfig symbols, then reports added, removed and changed settings. It does not infer whether a setting is safe or appropriate.

Example:

```sh
scripts/harpy-kernel-config-diff.sh debian-amd64.config harpy-native.config
```

Capture the Debian config from the exact installed Debian kernel package/build and the HARPY config from the exact upstream source revision. Keep both files and their provenance in the engineering record; do not copy an arbitrary host's configuration into a release build.

## Freeze gate

Do not populate a production source lock, compile release packages, or make this kernel the default until the compatibility and provenance checklist above has an evidence-backed approval record.
