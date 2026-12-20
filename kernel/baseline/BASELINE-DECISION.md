# Baseline decision record

- Decision: evaluate upstream Linux 6.18.y for HARPY Native Kernel.
- Status: provisional candidate only.
- Debian fallback: Debian 13 Trixie Linux 6.12 line.
- Target: amd64 first.
- Rationale: 6.18 is an upstream LTS line with projected maintenance through December 2028; Debian Trixie currently packages the 6.12 line.
- Not approved yet: exact point release, source commit, source digest, toolchain, kernel configuration, patch queue, package ABI, or default-boot status.
- Required evidence: source signature/checksum verification, build reproducibility, Debian driver/config comparison, VM boot matrix, rollback and recovery tests, CVE process, and independent review.
- Review date: 2026-12-19.

This record is an evaluation decision, not a production source pin.
