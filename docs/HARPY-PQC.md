# HARPY PQC — Post-Quantum Cryptography Architecture

**Status:** foundation specification and read-only capability probe  
**Target:** Debian 13 Trixie amd64 / HARPY OS  
**Standards baseline:** NIST FIPS 203, FIPS 204, and FIPS 205

## Mission

HARPY PQC is the operating-system cryptography workstream for a controlled migration to standardized post-quantum cryptography (PQC). It complements, rather than replaces, established symmetric cryptography and existing protocols.

This document is an engineering plan. A listed algorithm is not considered deployed, validated, or FIPS-module-certified merely because its name appears in an OpenSSL capability listing.

## Standardized algorithms

| Algorithm | Standard | Purpose | HARPY direction |
|---|---|---|---|
| ML-KEM-768 | FIPS 203 | Key encapsulation / shared-secret establishment | Preferred PQC KEM profile for initial evaluation |
| ML-DSA-65 | FIPS 204 | Digital signatures | Primary PQC signature profile for initial evaluation |
| SLH-DSA | FIPS 205 | Stateless hash-based digital signatures | Alternative signature family for selected long-lived trust use cases |

Use the final NIST names and parameter sets. Do not label pre-standardization Kyber, Dilithium, or SPHINCS+ implementations as interchangeable with the final FIPS algorithms without checking exact compatibility.

## Protocol and data design

### Key establishment

- Evaluate TLS 1.3 hybrid key establishment using X25519 + ML-KEM-768 (commonly exposed as `X25519MLKEM768`) where the selected TLS library, peer, and protocol configuration support it.
- A hybrid group combines classical and post-quantum contributions; it is not equivalent to enabling ML-KEM in an unrelated application.
- Do not claim hybrid TLS is active based only on a local algorithm listing. Verify negotiated groups in an end-to-end test against a controlled test endpoint.
- ML-KEM establishes shared secret material. It is not a bulk file-encryption algorithm and is not a digital-signature algorithm.

### Signatures and software supply chain

- Evaluate ML-DSA-65 for signing release metadata, manifests, and artifacts where all verifiers and tooling support the selected encoding and certificate profile.
- Evaluate SLH-DSA as a distinct hash-based signature option where its larger signatures and performance profile are acceptable.
- Plan key lifecycle, rotation, revocation, backup, recovery, trust-anchor distribution, and migration of existing signatures before enabling signing in production.
- Do not replace Debian archive trust, Secure Boot trust, package signatures, or HARPY release signing until verification paths and recovery procedures are implemented and tested.

### Symmetric cryptography

PQC does not make symmetric cryptography obsolete. Continue using well-reviewed symmetric primitives and authenticated encryption for data at rest and in transit. KEM output must be passed through an approved key-derivation construction and used with an AEAD mode; never use a raw KEM shared secret directly as an encryption key.

The existing LUKS/dm-crypt disk-encryption design remains a separate concern. Do not describe a LUKS volume as post-quantum merely because the OS also supports ML-KEM.

## OpenSSL strategy

Prefer a maintained distribution-provided OpenSSL build with native support for the final NIST algorithms when available. The initial implementation includes a read-only diagnostic command:

`harpy-pqc-doctor`

It reports the OpenSSL version and whether the default provider advertises ML-KEM-768, ML-DSA-65, and SLH-DSA. This is a capability inventory only; it does not perform cryptographic operations, conformance tests, certificate validation, TLS negotiation, or FIPS 140 validation.

Do not add an alternate provider or third-party cryptographic library to the base image until its provenance, maintenance, licensing, API compatibility, and security review are documented. Do not implement cryptographic primitives in HARPY code.

## HORÚS AI relationship

HORÚS may use HARPY PQC services for secure transport, signed model manifests, signed knowledge-pack metadata, and audit-record integrity after those services are implemented and reviewed. HORÚS must not invent or privately roll its own cryptographic protocol. Key operations must be delegated to established system libraries and policy-controlled services.

## Release and migration gates

1. Inventory OpenSSL version, providers, and algorithm availability on each supported image.
2. Verify algorithm interoperability with independent implementations and published test vectors.
3. Test TLS 1.3 hybrid negotiation against controlled peers; record the negotiated group.
4. Define key storage and access controls; private keys must never enter Git, logs, model prompts, or ordinary configuration files.
5. Define certificate, package, boot, and artifact-signing formats and a migration/rollback plan.
6. Add reproducible tests, SBOM entries, provenance, and release documentation.
7. Conduct an independent cryptographic review before production enablement.

## Security statements

- “Post-quantum” describes algorithm design goals, not an absolute guarantee against every future attack.
- Algorithm availability is not proof of correct configuration or protocol negotiation.
- NIST standardization is not the same as a particular binary module having FIPS 140 validation.
- HARPY OS must not claim that the whole operating system is “quantum-proof.”
- Never invent algorithms, parameter sets, protocol combinations, or security claims.

## References

- NIST FIPS 203 — Module-Lattice-Based Key-Encapsulation Mechanism (ML-KEM).
- NIST FIPS 204 — Module-Lattice-Based Digital Signature Standard (ML-DSA).
- NIST FIPS 205 — Stateless Hash-Based Digital Signature Standard (SLH-DSA).
- NIST Post-Quantum Cryptography project: https://csrc.nist.gov/projects/post-quantum-cryptography
