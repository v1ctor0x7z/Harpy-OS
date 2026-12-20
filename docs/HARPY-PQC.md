# HARPY PQC — Post-Quantum Cryptography Architecture

**Status:** architecture specification, read-only capability probe, and ephemeral operation smoke-test source  
**Target:** Debian 13 Trixie amd64 / HARPY OS  
**Standards baseline:** NIST FIPS 203, FIPS 204, and FIPS 205

## Mission

HARPY PQC is the operating-system cryptography workstream for a controlled migration to standardized post-quantum cryptography (PQC). It complements, rather than replaces, established symmetric cryptography and existing protocols.

This document is an engineering plan. A listed algorithm is not considered deployed, validated, or FIPS-module-certified merely because its name appears in an OpenSSL capability listing or a local smoke test succeeds.

## Standardized algorithms

| Algorithm | Standard | Purpose | HARPY direction |
|---|---|---|---|
| ML-KEM-768 | FIPS 203 | Key encapsulation / shared-secret establishment | Initial KEM interoperability target |
| ML-DSA-65 | FIPS 204 | Digital signatures | Initial general signature target |
| SLH-DSA-SHA2-128s | FIPS 205 | Stateless hash-based digital signatures | Alternative signature family for selected trust use cases |

Use final NIST names and parameter sets. Do not label pre-standardization Kyber, Dilithium, or SPHINCS+ implementations as interchangeable with final FIPS algorithms without checking exact compatibility.

## Protocol and data design

### Key establishment

- Evaluate TLS 1.3 hybrid key establishment using X25519 + ML-KEM-768 (commonly exposed as X25519MLKEM768) where the selected TLS library, peer, and protocol configuration support it.
- A hybrid group combines classical and post-quantum contributions; it is not equivalent to enabling ML-KEM in an unrelated application.
- Do not claim hybrid TLS is active based only on a local algorithm listing. Verify negotiated groups in an end-to-end test against a controlled test endpoint.
- ML-KEM establishes shared secret material. It is not a bulk file-encryption algorithm and is not a digital-signature algorithm.

### Signatures and software supply chain

- Evaluate ML-DSA-65 for signing release metadata, manifests, and artifacts where all verifiers and tooling support the selected encoding and certificate profile.
- Evaluate SLH-DSA as a distinct hash-based signature option where its larger signatures and performance profile are acceptable.
- Plan key lifecycle, rotation, revocation, backup, recovery, trust-anchor distribution, and migration of existing signatures before enabling signing in production.
- Do not replace Debian archive trust, Secure Boot trust, package signatures, or HARPY release signing until verification paths and recovery procedures are implemented and tested.

### Symmetric cryptography

PQC does not make symmetric cryptography obsolete. Continue using well-reviewed symmetric primitives and authenticated encryption for data at rest and in transit. KEM output must be passed through an appropriate standardized key-derivation construction and used with an AEAD mode; never use a raw KEM shared secret directly as an encryption key.

The existing LUKS/dm-crypt disk-encryption design remains a separate concern. Do not describe a LUKS volume as post-quantum merely because the OS also supports ML-KEM.

## OpenSSL strategy

Prefer a maintained distribution-provided OpenSSL build with native support for final NIST algorithms. Debian Trixie provides the OpenSSL 3.5 series; HARPY must still test the exact package and provider in the image.

- harpy-pqc-doctor inventories OpenSSL version and advertised default-provider algorithms. It is read-only and does not prove operations work.
- harpy-pqc-self-test performs ephemeral ML-KEM-768 encapsulation/decapsulation and ML-DSA-65 / SLH-DSA-SHA2-128s signature tests, including rejection of altered messages.
- The self-test also performs a local TLS 1.3 handshake forcing X25519MLKEM768 and confirms a strict hybrid-only client rejects a classical-only peer. It binds only to loopback; the temporary RSA certificate is classical and only authenticates the test endpoint.
- Test keys and certificates are confined to tmpfs and removed on exit. This is a smoke test, not a conformance suite, FIPS 140 validation, independent interoperability test, production TLS policy, key vault, or kernel integration.

Do not add an alternate provider or third-party cryptographic library to the base image until its provenance, maintenance, licensing, API compatibility, and security review are documented. Do not implement cryptographic primitives in HARPY code.

## HORÚS AI relationship

HORÚS may use HARPY PQC services for secure transport, signed model manifests, signed knowledge-pack metadata, and audit-record integrity after those services are implemented and reviewed. HORÚS must not invent or privately roll its own cryptographic protocol. Key operations must be delegated to established system libraries and policy-controlled services.

## Kernel and boot boundary

Kernel confidentiality, kernel authenticity, and runtime kernel integrity are separate properties. A kernel image must be readable by a trusted boot component to load it. Encrypting its stored bytes does not authenticate the image or protect a running kernel. Secure Boot and measured boot currently depend on the algorithms supported by every verifier in the chain. PQC boot signing remains research until firmware, bootloader, shim, kernel, module, initramfs, update, and recovery compatibility are demonstrated together.

See docs/HARPY-PQC-THREAT-MODEL.md for the threat model and release gates.

## Release and migration gates

1. Inventory OpenSSL version, providers, and algorithm availability on each supported image.
2. Run ephemeral KEM, signature, hybrid TLS, and strict downgrade-rejection smoke tests in Debian Trixie CI.
3. Verify interoperability with an independent implementation and published NIST test vectors.
4. Test TLS 1.3 hybrid negotiation against independent controlled peers; record the negotiated group and test downgrade behavior.
5. Define key storage and access controls; private keys must never enter Git, logs, model prompts, or ordinary configuration files.
6. Define certificate, package, boot, and artifact-signing formats and a migration/rollback plan.
7. Add reproducible tests, SBOM entries, provenance, and release documentation.
8. Conduct an independent cryptographic and platform security review before production enablement.

## Security statements

- “Post-quantum” describes algorithm design goals, not an absolute guarantee against every future attack.
- Algorithm availability is not proof of correct configuration or protocol negotiation.
- A smoke test is not full conformance testing.
- NIST standardization is not the same as a particular binary module having FIPS 140 validation.
- HARPY OS must not claim that the whole operating system is “quantum-proof.”
- Never invent algorithms, parameter sets, protocol combinations, or security claims.

## References

- NIST FIPS 203 — Module-Lattice-Based Key-Encapsulation Mechanism (ML-KEM).
- NIST FIPS 204 — Module-Lattice-Based Digital Signature Standard (ML-DSA).
- NIST FIPS 205 — Stateless Hash-Based Digital Signature Standard (SLH-DSA).
- NIST Post-Quantum Cryptography project: https://csrc.nist.gov/projects/post-quantum-cryptography
