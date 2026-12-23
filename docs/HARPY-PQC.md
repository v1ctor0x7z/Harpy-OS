# HARPY PQC — Architecture and Foundation Plan

**Status:** architecture specified; an experimental OpenSSL EVP adapter and CI harness are implemented on a feature branch, not yet qualified or integrated into HARPY OS.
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

The repository adds Debian Trixie CI checks for OpenSSL's default-provider discovery and functional operation smoke tests. The lightweight command-line smoke harness exercises representative ML-KEM, ML-DSA and SLH-DSA operations, including equal-secret agreement, unrelated-recipient behavior, FIPS 203 implicit rejection, altered messages/signatures, unrelated public keys and context binding. The strict C adapter test harness exercises all three ML-KEM, all three ML-DSA and all 12 SLH-DSA parameter sets.

A second layer adds deterministic key-generation checks against 18 selected NIST ACVP test cases: ML-KEM-512/768/1024, ML-DSA-44/65/87, and all 12 SLH-DSA SHA2/SHAKE `s`/`f` parameter sets. A small C helper uses OpenSSL EVP seed parameters and compares exported public-key bytes exactly against pinned expected results. A further signature-verification layer pins 30 ACVP cases (one accepted and one rejected signature per each of three ML-DSA and 12 SLH-DSA SHA2/SHAKE parameter sets) and verifies them through the HARPY adapter's own EVP verification API; all 30 passed in GitHub Actions run 51209834441. The source fixture is pinned to `usnistgov/ACVP-Server` commit `3adf0837732eab0f801b387692b2db2166687208`, and records the upstream prompt/expected-result blob IDs. The fixture uses selected cases only; it is not the complete ACVP test corpus. These checks are not a complete ACVP session, CAVP validation, independent implementation interoperability, side-channel evaluation, FIPS 140 module validation, or production-readiness evidence. A CI pass is necessary but not sufficient for provider qualification.

OpenSSL 3.5's default provider is the current experimental backend for the adapter prototype, but it is not yet selected as a production provider. The source implementation lives in `include/harpy/pqc.h` and `src/pqc/pqc.c` on the isolated `feat/harpy-pqc-evp-adapter` branch. See [docs/HARPY-PQC-ADAPTER.md](HARPY-PQC-ADAPTER.md) for the precise API, memory ownership, implicit-rejection, interoperability and integration contract. It uses EVP APIs only; it does not implement cryptographic primitives or application protocols.

The prototype currently exposes:
- ML-KEM-512/768/1024 key generation, DER SubjectPublicKeyInfo import/export, encapsulation and decapsulation.
- ML-DSA-44/65/87 and all 12 FIPS 205 SLH-DSA parameter sets (SHA2/SHAKE, `s`/`f`, security categories 128/192/256) with key generation, DER public-key import/export, signing and verification with an optional context string.
- Output initialization on error, family/algorithm checks, bounds on DER/signature/ciphertext lengths, and cleansing of adapter-owned output buffers.
- C functional tests compiled with strict warnings in Debian Trixie CI, including round trips, tampering, wrong keys, malformed ciphertext length, invalid algorithm IDs and context validation.

**Important KEM rule:** the returned ML-KEM shared secret is raw key material, not a ready-to-use encryption key. Protocol code must derive purpose-specific keys with a specified KDF, then use an authenticated symmetric cipher; it must also authenticate the peer's public key. This low-level adapter does not implement that KDF, AEAD, peer authentication, replay protection, framing or negotiation.

The current prototype remains experimental and is not approved for application or release use. It has passed selected bidirectional interoperability tests and one bounded 20,000-execution DER-import fuzz campaign; broader operation/protocol fuzzing, target-device performance evaluation, side-channel assessment and external cryptographic review remain pending. The CI harness is necessary engineering evidence, not provider qualification, NIST CAVP validation or FIPS 140 module validation.

No provider is selected for production use. Before that decision, maintainers must verify:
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
- Adapter API/security contract: documented in docs/HARPY-PQC-ADAPTER.md.
- HPM update-trust profile: architecture documented in docs/HARPY-PQC-UPDATE-TRUST.md using TUF TAP 21 ML-DSA-65/1. An isolated OpenSSL-to-Go go-tuf signing/metadata proof is implemented on `feat/harpy-hpm-tap21-poc`; CI validation is pending and it is not integrated into release HPM.
- Experimental EVP adapter: implemented on `feat/harpy-pqc-evp-adapter`; not merged and not integrated into OS components.
- Provider: OpenSSL 3.5.10 default provider is the prototype backend only; production selection remains open.
- ML-KEM: EVP key generation, DER import/export, encapsulation and decapsulation implemented for all three parameter sets; selected ACVP key-generation cases and bidirectional OpenSSL/liboqs interoperability passed.
- ML-DSA: EVP key generation, DER import/export, signing and verification implemented for 44/65/87; selected ACVP key-generation and 6 signature-verification cases passed, plus bidirectional interoperability.
- SLH-DSA: EVP key generation, DER import/export, signing and verification implemented for all 12 FIPS 205 SHA2/SHAKE `s`/`f` parameter sets; 12 selected key-generation cases, 24 signature-verification cases, functional tests and bidirectional interoperability passed.
- CI: full Debian Trixie cryptographic workflow passed in GitHub Actions run [51212508576](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576), commit `aabe0d6f26beb206203c86f460d285bcb1db19ff`. It included provider discovery, operation smoke tests, 18 selected NIST ACVP key-generation cases, 30 selected NIST ACVP signature-verification cases, strict C build and functional tests for all 18 algorithm variants, ASan/UBSan, a 20,000-run DER import fuzz campaign, five-iteration benchmark, and bidirectional OpenSSL/liboqs interoperability for all 18 variants.
- Benchmark: five-iteration measurements for all 18 variants were uploaded as [latest CI artifact](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576/artifacts/17613520108). The detailed baseline table in docs/HARPY-PQC-BENCHMARK.md retains the earlier run 51209834441 for comparability. Results are GitHub-runner observations only; target-device measurements remain pending.
- Independent interoperability: all 18 variants passed bidirectional OpenSSL/liboqs tests with liboqs built using `OQS_USE_OPENSSL=OFF`.
- ASan/UBSan: the full 18-variant adapter regression suite passed with leak detection in run [51212508576](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576). The DER-import libFuzzer run passed 20,000 executions from 108 seeds at 435 MiB peak RSS, and a second signature-verification campaign passed 20,000 executions from 105 seeds at 379 MiB peak RSS; see docs/HARPY-PQC-FUZZING.md. KEM decapsulation and future HPM/TUF fuzzing plus side-channel evaluation remain pending.
- Provider qualification, NIST CAVP validation and FIPS 140 module validation: not established.
- Production key-management integration: not implemented.
- HPM production client/update integration: not implemented; the isolated TAP 21 proof only creates and verifies an ephemeral local repository.
- PQC-enabled release artifact: none.
## 11. References

- NIST FIPS 203 — Module-Lattice-Based Key-Encapsulation Mechanism Standard (ML-KEM): https://csrc.nist.gov/pubs/fips/203/final (check the current NIST errata before implementation)
- NIST FIPS 204 — Module-Lattice-Based Digital Signature Standard (ML-DSA): https://csrc.nist.gov/pubs/fips/204/final (check the current NIST errata before implementation)
- NIST FIPS 205 — Stateless Hash-Based Digital Signature Standard (SLH-DSA): https://csrc.nist.gov/pubs/fips/205/final

Re-check the authoritative standards, errata, provider documentation, and applicable protocol specifications at implementation time.