# HARPY NATIVE KERNEL

**Track:** parallel kernel engineering programme  
**Initial target:** amd64, Debian Trixie userspace  
**Status:** architecture baseline and read-only diagnostics; no custom kernel image is built or shipped yet.

## What “hybrid” means

HARPY will maintain two independently bootable kernel choices for the same Debian-based root filesystem:

1. **HARPY Debian Kernel** — distribution-supported Debian kernel, kept installable as the compatibility and recovery path.
2. **HARPY Native Kernel** — a separately versioned HARPY-maintained kernel line, initially based on an upstream Linux LTS tree with a small, reviewable HARPY patch series and a dedicated configuration.

This is a dual-track / dual-boot-entry design, not two kernels merged together or running as one kernel. The Debian kernel remains the default until the native candidate passes the release gates in `docs/HARPY-NATIVE-KERNEL.md`.

The first native line should be an upstream LTS derivative, not a from-scratch kernel. A genuinely new kernel architecture may be researched separately, but must not replace the Linux-based production path without years of driver, memory-safety, isolation, filesystem, networking, and security validation.

## Repository layout

- `config/`: future reproducible kernel configuration fragments; not yet applied to the live image.
- `patches/`: small HARPY patches, each with upstream status, rationale, author, license, and tests.
- `scripts/`: build, provenance, and test automation as those stages are approved.
- `artifacts/`: never commit private signing keys or unverified build outputs.

## PQC is mandatory in the design

- ML-DSA-65 (FIPS 204) is the primary post-quantum signature candidate for signed kernel packages, module signatures, and release manifests, where the exact verifier supports it.
- SLH-DSA (FIPS 205) is an independently based signature option for selected high-assurance manifests after format and verifier interoperability work.
- ML-KEM-768 (FIPS 203) is for key establishment / key wrapping workflows, not for signing a kernel and not as a bulk disk cipher.
- Keep conventional Secure Boot compatibility during migration. A PQC signature in a package does not magically make UEFI, shim, GRUB, or firmware PQC-capable.
- Keep LUKS/dm-crypt authenticated key-management design separate from boot signatures. Bulk storage encryption remains a reviewed symmetric AEAD/block-cipher construction; any KEM-derived wrapping key must pass through a standard KDF and AEAD.

See [the full security and engineering specification](../docs/HARPY-NATIVE-KERNEL.md).
