# HARPY PQC — Security Model and Threat Boundaries

**Classification:** critical security foundation  
**Status:** design baseline; implementation and independent review required  
**Platform baseline:** Debian 13 Trixie amd64

## Security objectives

1. Preserve confidentiality of long-lived data against future cryptographically relevant quantum computers by migrating key establishment to standardized post-quantum mechanisms where peers and protocols support them.
2. Preserve authenticity and integrity of software, boot artifacts, configuration, and signed metadata through a carefully managed signature migration.
3. Keep private keys under explicit ownership, access control, lifecycle, and recovery policy.
4. Avoid introducing a new cryptographic implementation or an unaudited provider into the trusted computing base.
5. Make the actual negotiated algorithm, trust chain, and validation state observable without exposing secrets.

## Threats considered

- Store-now/decrypt-later collection of encrypted network traffic.
- Forged software or update artifacts after a future break of legacy public-key signatures.
- Theft, accidental disclosure, unauthorized use, or rollback of private keys.
- Downgrade to a classical-only protocol when policy requires hybrid negotiation.
- Malicious or misconfigured OpenSSL providers and runtime configuration.
- Compromise of boot components, kernel images, modules, initramfs, or update metadata.
- False assurance caused by confusing algorithm availability with actual protocol use or validated cryptographic modules.

## Trust boundaries

- **Cryptographic implementation:** maintained distribution OpenSSL and its default provider are the initial implementation boundary. HARPY must not implement ML-KEM, ML-DSA, SLH-DSA, HKDF, or random-number generation itself.
- **Policy layer:** HARPY may select approved algorithms and reject disallowed downgrade paths, but must delegate cryptographic operations to established libraries.
- **Key custody:** key material must not enter Git, logs, shell history, model prompts, ordinary config files, or telemetry. Persistent private-key operations are blocked until a key-custody design and recovery plan are reviewed.
- **Boot trust:** Secure Boot, bootloader verification, initramfs, kernel, modules, and signed updates form a separate trust chain. PQC support in OpenSSL does not automatically change firmware or bootloader signature support.
- **Hardware trust:** TPM 2.0 can protect or measure selected boot and key-release flows, but it is not a substitute for correct boot policy, firmware trust, or recovery design.

## Algorithm profile

- ML-KEM-768 (FIPS 203) is the initial KEM interoperability target.
- ML-DSA-65 (FIPS 204) is the initial general signature interoperability target.
- SLH-DSA-SHA2-128s (FIPS 205) is an alternative hash-based signature test target. Its operational profile, signature size, performance, and lifecycle need separate evaluation before production use.
- Hybrid TLS 1.3 key establishment such as X25519MLKEM768 is a protocol-level target. It must be confirmed by observing the negotiated group against a controlled peer; local algorithm enumeration is not proof.
- Symmetric encryption remains necessary. KEM output must be processed through an appropriate standardized key-derivation and authenticated-encryption construction; raw shared secrets must never be used directly as bulk-encryption keys.

## Kernel and boot protection

“Encrypting the kernel” is not a single security property. A kernel image must be readable by the boot chain to load and execute it. Encrypting the stored image can protect confidentiality at rest only when a trusted pre-boot component can unlock it; it does not by itself prove authenticity or protect a running kernel.

HARPY therefore separates:
1. Confidentiality at rest for storage volumes and sensitive files.
2. Authenticity of firmware, bootloader, kernel, initramfs, modules, and update metadata.
3. Measurement and policy enforcement using Secure Boot and TPM-backed measured boot where supported.
4. Runtime kernel integrity and access controls.
5. PQC migration of signing formats only after every verifier in the boot chain supports the selected standard and a recovery path exists.

No claim of PQC-protected Secure Boot or kernel signatures is permitted until the complete verifier chain is implemented and tested on actual supported firmware and bootloader combinations.

## Key lifecycle gates

Before persistent key generation or use is enabled, specify and review:
- Key purpose, owner, algorithm, parameter set, and allowed operations.
- Hardware-backed storage or a documented software fallback with strict permissions.
- PIN/passphrase and user-presence requirements where applicable.
- Rotation, expiry, revocation, compromise response, backup, escrow (if any), and recovery.
- Secure enrollment and distribution of public keys and trust anchors.
- Atomic updates and rollback protection for trust metadata.
- Audit events that identify key handles and operations without recording key material.
- Destruction semantics that account for SSD wear leveling, snapshots, swap, backups, and hardware key stores.

## Implementation gates

1. Read-only inventory of installed OpenSSL and provider capabilities.
2. Ephemeral operation tests for KEM round-trip and signature sign/verify/tamper rejection.
3. Independent interoperability tests against a second implementation and published NIST test vectors.
4. Controlled TLS 1.3 hybrid negotiation tests with negotiated-group evidence and downgrade tests.
5. Key-custody design and threat review before persistent keys.
6. Signed artifact format, trust-anchor bootstrap, revocation, rollback, and recovery design.
7. Boot-chain compatibility research before modifying Secure Boot, bootloader, initramfs, kernel, or module signing.
8. Independent cryptographic and platform security review before production enablement.

## Current implementation boundary

The initial harpy-pqc-self-test creates disposable test keys only in a tmpfs directory, verifies ML-KEM-768 shared-secret agreement, verifies ML-DSA-65 and SLH-DSA signatures, and checks rejection of altered messages. It also starts a temporary TLS 1.3 server bound exclusively to loopback, forces X25519MLKEM768, checks the actual negotiated group, and confirms a hybrid-only client rejects a classical-only server. The temporary RSA certificate authenticates only the local test server; it is not a PQC signature. This is a smoke test, not a conformance suite, certification, independent peer interoperability, production TLS policy, key vault, or kernel integration.

The temporary test files are removed on exit. This is not a cryptographic erasure guarantee: tmpfs may be swapped, snapshotted, or captured by privileged host instrumentation. The command refuses to fall back to an ordinary disk-backed temporary directory.

## Release policy

HARPY PQC remains **experimental** until every applicable gate above is satisfied. Do not advertise the operating system as “quantum-proof”, “FIPS certified”, or as having PQC Secure Boot based on the current foundation.
