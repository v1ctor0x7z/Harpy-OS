# HARPY OS Security Model — Initial Baseline

This document defines project requirements, not implemented security guarantees.

## Trust boundaries
- The base operating system and signed Debian packages form the initial trusted computing base.
- Third-party tools are separately reviewed and must not silently gain elevated privileges.
- Files, websites, logs, terminal output, and AI-provided content are untrusted input.
- HORÚS AI actions must pass through a permission broker with least privilege.

## Privilege and confirmation
- Prefer unprivileged execution.
- Use Polkit or narrowly scoped privileged helpers for administrative actions.
- Require explicit confirmation for disk, boot, account, firewall, key, and evidence-affecting operations.
- Do not run downloaded executables automatically.

## Network and privacy
- Default-deny inbound firewall policy is a design goal; actual rules must be tested for usability.
- No silent telemetry or online AI uploads.
- Privacy features must not be marketed as anonymity or invisibility.

## Evidence handling
- Preserve original evidence and record hashes when forensic workflows require integrity.
- HARPY OBLIVION is intended to lock/isolate a session, not erase disks or destroy evidence.
- Logs must be access-controlled and protected against casual modification.

## Cryptography
- Use established libraries and standardized algorithms.
- Never implement custom cryptographic primitives.
- Evaluate post-quantum algorithms only in supported protocols and libraries; do not claim universal quantum resistance.

## Release security gates
- Verify package signatures.
- Generate an SBOM.
- Publish checksums for release artifacts.
- Test update and recovery paths.
- Document known vulnerabilities and unsupported hardware.
