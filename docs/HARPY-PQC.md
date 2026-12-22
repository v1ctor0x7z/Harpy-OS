# HARPY PQC — Architecture and Foundation Plan

**Status:** architecture specification only; no cryptographic implementation is integrated.
**Target standards:** NIST FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA).
**Initial platform:** Debian 13 Trixie, amd64.

## 1. Purpose and security objective

HARPY PQC is the project workstream for introducing standardized post-quantum cryptography (PQC) into selected HARPY OS communication, identity, signing, and key-establishment paths. Its purpose is to reduce exposure to future cryptographically relevant quantum computers while preserving interoperability, auditability, and safe migration.

This plan does not claim that HARPY OS is quantum-proof. PQC protects only the protocol or artifact paths that actually negotiate and use a correctly implemented algorithm. The operating system, endpoints, firmware, symmetric encryption, credentials, and operational processes remain part of the threat model.

## 2. Standards and algorithm roles

| Standard | Algorithm | Role in HARPY |
|---|---|---|
| NIST FIPS 203 | ML-KEM | Key encapsulation: establish shared secret material over an untrusted channel. It is not an encryption or signature algorithm by itself. |
| NIST FIPS 204 | ML-DSA | Digital signatures for authenticity and integrity of supported artifacts, metadata, and protocol identities. |
| NIST FIPS 205 | SLH-DSA | Hash-based digital signatures as a distinct signature family and potential conservative/alternative signing option. |

Use standardized parameter sets and algorithm identifiers only. Do not design custom cryptographic primitives, alter standardized parameters, or silently substitute algorithms.

## 3. Scope boundaries

### Initial candidate integration points
- Authenticated key establishment for HARPY-managed network services, when the selected protocol stack and peers support standardized PQC or a formally specified hybrid mode.
- Signing and verification of HARPY repository metadata and package-release metadata, after the repository trust and key lifecycle design is approved.
- Signing of release manifests, update metadata, and build provenance, with explicit algorithm identifiers and verifier compatibility policy.
- HORÚS service-to-service channels only after transport libraries, peer compatibility, and data-flow requirements have been assessed.

### Explicitly out of scope for the first implementation
- Replacing the Linux kernel cryptographic subsystem or claiming that the kernel is encrypted with PQC.
- Replacing AES or other symmetric data-at-rest encryption with ML-KEM. ML-KEM establishes shared secrets; symmetric authenticated encryption remains responsible for bulk data encryption.
- Replacing existing system boot trust or Secure Boot signatures without a supported firmware/boot-chain ecosystem and a separately reviewed migration plan.
- Enabling PQC by default before interoperability, recovery, performance, and downgrade behavior have been tested.

## 4. Layered architecture

1. **Policy and capability layer:** records allowed algorithms, parameter sets, protocol versions, peer capabilities, and migration policy. It must fail closed for unsupported or ambiguous algorithm identifiers.
2. **Cryptographic provider adapter:** narrow interfaces for KEM encapsulation/decapsulation and signature key generation/signing/verification. The adapter calls a maintained, independently reviewed provider; HARPY must not implement the primitives itself.
3. **Protocol integration layer:** integrates the provider only through protocols and library APIs that explicitly support the required standardized algorithms or a documented hybrid construction.
4. **Key-management layer:** separates public keys, private keys, certificates/metadata, and trust anchors; defines generation, storage, access control, rotation, revocation, backup, recovery, and destruction.
5. **Audit and observability layer:** records algorithm identifiers, provider/version, key identifiers, policy decisions, failures, and migration events without logging private key material or shared secrets.
6. **Validation layer:** runs official known-answer vectors, negative and malformed-input tests, interoperability tests, fuzzing where appropriate, and performance/resource benchmarks.

## 5. Provider selection requirements

### Preliminary provider candidate (not yet qualified)

Debian 13 Trixie currently packages OpenSSL 3.5.x (the Debian package index reported 3.5.10-1~deb13u1 when this plan was prepared). OpenSSL 3.5 documentation lists ML-KEM-512/768/1024, ML-DSA-44/65/87, and SLH-DSA SHA2/SHAKE parameter sets in its default provider. This makes the distribution OpenSSL package the first candidate to evaluate, rather than immediately adding a separate cryptographic dependency. This is a documentation-based capability lead, not a completed runtime test, provider approval, FIPS module validation, or security certification.

The repository adds Debian Trixie CI checks for OpenSSL's default-provider discovery and functional operation smoke tests. The operation harness exercises ML-KEM-768 and ML-KEM-1024 encapsulation/decapsulation, equal-secret agreement, unrelated-recipient behavior, same-length ciphertext tampering (FIPS 203 implicit rejection) and invalid ciphertext length. It exercises ML-DSA-65 and ML-DSA-87 signing/verification, modified messages, modified signatures, unrelated public keys and ML-DSA context-string binding. It exercises SLH-DSA-SHA2-128s and SLH-DSA-SHA2-256s signing/verification, modified messages/signatures and unrelated public keys.

A second layer adds deterministic key-generation checks against nine selected NIST ACVP test cases: ML-KEM-512/768/1024, ML-DSA-44/65/87, and SLH-DSA-SHA2-128s/192s/256s. A small C helper uses OpenSSL EVP seed parameters and compares exported public-key bytes exactly against pinned expected results. The source fixture is pinned to `usnistgov/ACVP-Server` commit `3adf0837732eab0f801b387692b2db2166687208`, and records the upstream prompt/expected-result blob IDs. The fixture uses selected cases only; it is not the complete ACVP test corpus. These checks are not a complete ACVP session, CAVP validation, independent implementation interoperability, side-channel evaluation, FIPS 140 module validation, or production-readiness evidence. A CI pass is necessary but not sufficient for provider qualification.

No provider or library is selected by this document. Before selection, maintainers must verify:
- upstream maintenance status and security-advisory process;
- exact Debian Trixie package version or a separately maintained, reproducible source build;
- support for the exact FIPS 203/204/205 parameter sets and current standard revisions;
- API stability, provider boundaries, and algorithm identifier handling;
- licensing, provenance, SBOM inclusion, and redistribution terms;
- constant-time and memory-safety claims supported by upstream documentation and independent review;
- availability of official test vectors and interoperability with another implementation;
- compatibility with the target protocols and peer implementations.

An optional provider such as OpenSSL or liboqs must not be assumed available or suitable until the exact package/version and feature support have been verified in the target build environment. Do not download arbitrary binaries or embed unreviewed cryptographic code.

## 6. Key lifecycle and operational controls

- Generate private keys using the selected provider's approved secure random source and documented APIs.
- Keep private keys out of Git, build logs, crash reports, telemetry, and ordinary application configuration.
- Prefer hardware-backed or OS-protected key storage where available; document the software-only fallback and its threat limitations.
- Assign stable key identifiers and explicit algorithm/parameter-set metadata.
- Define rotation, revocation, compromise response, backup, recovery, and retirement before production use.
- Do not reuse keys across unrelated purposes (for example, KEM and signing).
- Make key export an explicit privileged operation with operator confirmation and audit logging.
- Treat loss of private keys as an availability/recovery issue; define recovery before enabling mandatory PQC.

## 7. Hybrid migration and downgrade resistance

Where classical/PQC hybrid operation is required, use only a construction specified by the relevant protocol standard or authoritative protocol profile. Do not invent concatenation, combiner, negotiation, or fallback rules.

The protocol policy must authenticate negotiation, bind algorithm identifiers and transcript context, prevent silent downgrade, define behavior for peers without PQC support, and expose the negotiated mode to operators. A compatibility fallback must be explicit, bounded, logged, and removable according to a migration schedule.

## 8. Test and acceptance gates

### Gate A — provider qualification
- Record provider, exact version, source, license, build provenance, and supported algorithms.
- Verify FIPS 203/204/205 parameter-set support against authoritative documentation.
- Run applicable NIST known-answer/test vectors and negative cases.
- Confirm that malformed keys, signatures, ciphertexts, and parameter identifiers are rejected safely.

### Gate B — adapter correctness
- Test key generation, encapsulation/decapsulation, signing, and verification.
- Verify tamper detection and failure behavior.
- Test independent implementation interoperability where possible.
- Ensure secrets are not emitted in logs, exceptions, metrics, or crash output.

### Gate C — protocol integration
- Test authenticated negotiation, transcript binding, downgrade resistance, and peer incompatibility.
- Test reconnect, rotation, revocation, backup, and recovery paths.
- Capture CPU, memory, latency, and storage impact on supported hardware.

### Gate D — release readiness
- Add provider and algorithm metadata to the SBOM and release manifest.
- Document key migration and recovery procedures.
- Complete security review and threat-model sign-off.
- Keep PQC disabled or opt-in until all acceptance gates for the specific integration point pass.

## 9. Proposed implementation phases

1. **PQC-0 — Inventory and threat model:** identify current cryptographic use in boot, updates, package signing, TLS, VPN, HORÚS, and stored secrets; map data lifetime and harvest-now/decrypt-later exposure.
2. **PQC-1 — Provider qualification:** evaluate maintained Debian-compatible providers and exact FIPS algorithm support; document the selected provider and reproducible build path.
3. **PQC-2 — Core adapter:** implement narrow ML-KEM, ML-DSA, and SLH-DSA interfaces with explicit algorithm IDs, input validation, and tests.
4. **PQC-3 — Trust and key lifecycle:** implement key metadata, protected storage integration, rotation, revocation, backup, and recovery procedures.
5. **PQC-4 — First protocol integration:** select one bounded, high-value integration (candidate: signed repository/update metadata or a supported hybrid transport) and validate interoperability and downgrade behavior.
6. **PQC-5 — Expansion and release review:** add further integration points only after their individual threat models, tests, operational controls, and performance budgets pass.

## 10. Current implementation status

- Architecture specification: documented.
- Provider selected: no.
- ML-KEM implementation: not implemented.
- ML-DSA implementation: not implemented.
- SLH-DSA implementation: not implemented.
- Key-management integration: not implemented.
- Protocol integration: not implemented.
- PQC-enabled release artifact: none.

## 11. References

- NIST FIPS 203 — Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM): https://csrc.nist.gov/pubs/fips/203/final (check the current NIST errata before implementation)
- NIST FIPS 204 — Module-Lattice-Based Digital Signature Standard (ML-DSA): https://csrc.nist.gov/pubs/fips/204/final (check the current NIST errata before implementation)
- NIST FIPS 205 — Stateless Hash-Based Digital Signature Standard (SLH-DSA): https://csrc.nist.gov/pubs/fips/205/final

Re-check the authoritative standards, errata, provider documentation, and applicable protocol specifications at implementation time.