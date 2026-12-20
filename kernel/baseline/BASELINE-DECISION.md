# Baseline decision record

- Decision: select upstream Linux 6.18.y as the HARPY Native Kernel evaluation line.
- Candidate release: Linux 6.18.69 (published 2026-12-19).
- Candidate source commit: `359caa91964a05083003897172d71d822cf93e98` (stable-tree linux-6.18.y head observed for the 6.18.69 release).
- Candidate archive: `https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.xz`.
- Detached release signature: `https://cdn.kernel.org/pub/linux/kernel/v6.x/linux-6.18.69.tar.sign`.
- Status: candidate selected for compatibility/provenance evaluation; **not yet source-locked or approved for production builds**.
- Debian fallback: Debian 13 Trixie amd64 `linux-image-amd64 6.12.122-1`, which depends on `linux-image-6.12.122+deb13-amd64`.
- Target: amd64 first; Debian 13 Trixie userspace.
- Rationale: 6.18 is an upstream LTS line with projected maintenance through December 2028. Debian Trixie stable currently tracks the 6.12.122 kernel package line.
- Not approved yet: verified release-signature result, recorded SHA-256 digest, complete signer-key fingerprint/trust validation, toolchain lock, kernel configuration, patch queue, package ABI, or default-boot status.
- Required evidence: signature and checksum verification, source provenance record, Debian driver/config comparison, reproducible amd64 build, VM boot/recovery tests, CVE process, and independent review.
- Review date: 2026-12-19.

This record identifies the exact candidate to investigate. It is not a production source lock. Do not build or distribute release packages from this candidate until the source-verification and compatibility gates are completed.
