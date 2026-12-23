# HARPY PQC EVP Adapter — API and Security Contract

**Status:** experimental implementation; not approved for release or application integration.
**Backend:** OpenSSL 3.5+ default provider.
**Code:** `include/harpy/pqc.h`, `src/pqc/pqc.c`.
**Tests:** `tests/pqc/test_adapter.c`, `tests/test-harpy-pqc-adapter.sh`.

## 1. Purpose

This is a narrow EVP wrapper for standardized PQC operations. It deliberately contains no cryptographic primitive implementation, network protocol, serialization protocol, key store, KDF, AEAD, certificate authority, trust policy or key lifecycle manager.

It is a backend integration prototype, not a complete HARPY PQC product capability. A successful call proves only that the selected OpenSSL provider performed that operation; it does not establish provider certification, algorithm validation, interoperability or system-level security.

## 2. Algorithms exposed

| Enum | OpenSSL name | Standard | Role |
|---|---|---|---|
| `HARPY_PQC_ML_KEM_512` | `ML-KEM-512` | FIPS 203 | Key encapsulation |
| `HARPY_PQC_ML_KEM_768` | `ML-KEM-768` | FIPS 203 | Key encapsulation |
| `HARPY_PQC_ML_KEM_1024` | `ML-KEM-1024` | FIPS 203 | Key encapsulation |
| `HARPY_PQC_ML_DSA_44` | `ML-DSA-44` | FIPS 204 | Digital signature |
| `HARPY_PQC_ML_DSA_65` | `ML-DSA-65` | FIPS 204 | Digital signature |
| `HARPY_PQC_ML_DSA_87` | `ML-DSA-87` | FIPS 204 | Digital signature |
| `HARPY_PQC_SLH_DSA_SHA2_128S` | `SLH-DSA-SHA2-128s` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHA2_192S` | `SLH-DSA-SHA2-192s` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHA2_256S` | `SLH-DSA-SHA2-256s` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHA2_128F` | `SLH-DSA-SHA2-128f` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHA2_192F` | `SLH-DSA-SHA2-192f` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHA2_256F` | `SLH-DSA-SHA2-256f` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHAKE_128S` | `SLH-DSA-SHAKE-128s` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHAKE_192S` | `SLH-DSA-SHAKE-192s` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHAKE_256S` | `SLH-DSA-SHAKE-256s` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHAKE_128F` | `SLH-DSA-SHAKE-128f` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHAKE_192F` | `SLH-DSA-SHAKE-192f` | FIPS 205 | Hash-based signature |
| `HARPY_PQC_SLH_DSA_SHAKE_256F` | `SLH-DSA-SHAKE-256f` | FIPS 205 | Hash-based signature |

The prototype exposes all 12 FIPS 205 parameter sets: SHA2 and SHAKE, each at security categories 128/192/256 and both small-signature (`s`) and fast (`f`) variants. The `s` variants prioritize smaller signatures; the `f` variants prioritize signing speed. No default SLH-DSA profile is selected until target-device measurements and interoperability checks are complete.

## 3. API contract

### Provider capability

Call `harpy_pqc_provider_check()` before enabling any PQC-dependent feature. It requires OpenSSL 3.5 or newer and confirms that all 18 listed key-management algorithms can be fetched from the default provider. It does not inspect FIPS indicators or validate the module.

### Key generation

`harpy_pqc_keygen()` creates a provider-managed key pair. The caller owns the resulting `EVP_PKEY *` and must release it with `EVP_PKEY_free()`. This API does not persist or export private keys.

Do not treat keys generated in CI or test fixtures as production credentials.

### Public-key serialization

`harpy_pqc_public_key_export()` and `harpy_pqc_public_key_import()` use DER SubjectPublicKeyInfo. Import requires the caller to specify the expected algorithm enum; the parsed key must match that algorithm exactly. DER input/output is limited to 8192 bytes.

This is serialization only. It does not authenticate who owns the public key. A protocol must bind the key to an authenticated identity, certificate/trust anchor or another reviewed trust mechanism.

### ML-KEM encapsulation and decapsulation

The provider returns the encapsulated ciphertext and a 32-byte shared secret. The adapter checks the standardized ciphertext lengths:

- ML-KEM-512: 768 bytes.
- ML-KEM-768: 1088 bytes.
- ML-KEM-1024: 1568 bytes.

The caller owns returned buffers and must release them with `harpy_pqc_buffer_free()`. That function uses OpenSSL clear-free semantics to cleanse the complete allocation before freeing it.

**Critical:** the ML-KEM shared secret is raw key material. Never use it directly as an encryption key, password, nonce, identifier or transmitted value. A protocol must use a specified KDF (for example, HKDF with a protocol-specific salt and context/info) to derive independent purpose-specific keys, then protect application data with an authenticated symmetric cipher. The protocol must also authenticate the peer/public key and define transcript binding, replay handling, failure behavior and key rotation. None of those features are implemented here.

FIPS 203 uses implicit rejection for decapsulation of certain malformed-but-correct-length ciphertexts. Therefore a same-length altered ciphertext may correctly result in a successful decapsulation call that returns a different secret. The caller must authenticate the subsequent protected data and treat authentication failure as the protocol failure signal. The adapter rejects a ciphertext with a wrong encoded length before calling the provider.

### ML-DSA and SLH-DSA signatures

`harpy_pqc_sign()` and `harpy_pqc_verify()` use OpenSSL's one-shot pure-message signing/verification API. They pass the optional context string as an octet string with a maximum length of 255 bytes. Choose a stable, protocol-specific context string for domain separation and use exactly the same context for verification.

The adapter does not implement pre-hash signing modes, custom encodings or bespoke signature envelopes. Do not hash the message externally and then pass the digest as if it were the original message unless a protocol explicitly specifies a matching supported mode.

The adapter enforces the exact standardized signature length for each parameter set before verification (ML-DSA-44/65/87: 2420/3309/4627 bytes; SLH-DSA `128s`/`128f`/`192s`/`192f`/`256s`/`256f`: 7856/17088/16224/35664/29792/49856 bytes for both SHA2 and SHAKE). Shorter or longer signatures are rejected as `HARPY_PQC_VERIFY_FAILED` before reaching the provider. Signing also checks that the provider returns the exact expected size. All signatures are additionally bounded to 65536 bytes. A valid signature does not itself establish identity unless the public key is authenticated by the surrounding trust system.

## 4. Memory and ownership rules

- The caller owns every non-null `EVP_PKEY *` returned by key generation/import and must call `EVP_PKEY_free()`.
- The caller owns every non-null byte buffer returned by the adapter and must call `harpy_pqc_buffer_free(buffer, length)` using the actual returned allocation length.
- Shared secrets, signatures and public-key encodings must not be written to logs, metrics, telemetry or exception messages. Treat shared secrets as sensitive.
- Output pointers and lengths are initialized to null/zero before argument validation where possible.
- Temporary internal buffers are cleansed on cleanup. Provider-owned private-key memory is released through `EVP_PKEY_free()`.
- Never reuse one key for both KEM and signing, or across unrelated application purposes.

Cleansing ordinary process memory is a useful hygiene measure, not proof against compiler/runtime copies, swap, hibernation, core dumps, malicious code, cold-boot attacks or privileged memory inspection. The production design still needs OS-level memory/key-storage policy.

## 5. Error results

| Result | Meaning |
|---|---|
| `HARPY_PQC_OK` | Operation completed successfully. For KEM decapsulation, this does not mean the peer's ciphertext was authentic; protocol authentication must follow. |
| `HARPY_PQC_INVALID_ARGUMENT` | Null pointer, invalid enum/context, length outside the adapter contract or malformed input length. |
| `HARPY_PQC_UNSUPPORTED` | Required OpenSSL version/provider algorithm is unavailable in the capability check. |
| `HARPY_PQC_INVALID_KEY` | Key is not one of the supported PQC types or does not match the requested algorithm. |
| `HARPY_PQC_CRYPTO_FAILURE` | Provider/API operation failed. |
| `HARPY_PQC_VERIFY_FAILED` | Signature verification returned a definitive invalid-signature result, including a signature whose length does not match the selected standardized parameter set. |

The prototype does not expose raw OpenSSL error text as a stable public API. Diagnostic logging, if added, must never include key bytes, plaintext secrets, or signature inputs that are confidential.

## 6. Current validation

The adapter test executable covers all 18 exposed algorithm types (three ML-KEM, three ML-DSA, and all 12 SLH-DSA variants). The strict Debian Trixie build and all functional/negative cases passed in GitHub Actions run [51209834441](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51209834441), commit `4717f627bfe7ca0cfc68bf743d205b2a1c004b48`. A second run [51210975883](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51210975883), commit `15a50b79667f881b1380cd00269d76b176830619`, also passed the same suite under AddressSanitizer and UndefinedBehaviorSanitizer with leak detection enabled:

- KEM generation, public-key DER round-trip, encapsulation/decapsulation, shared-secret equality, wrong-recipient implicit rejection, same-length ciphertext tampering, malformed length rejection and API family separation.
- Signature generation, public-key DER round-trip, signature verification, wrong key, modified message, modified signature, context mismatch, empty message, and invalid context length.
- Invalid algorithm IDs, mismatched algorithm identifiers during key import, output reset on errors, oversized DER and provider availability.
- Thirty selected NIST ACVP signature-verification cases are pinned in `tests/vectors/pqc/acvp-signature-verification.json`: one valid and one invalid signature for each of the three ML-DSA parameter sets and all 12 SLH-DSA SHA2/SHAKE parameter sets. The runner imports each raw ACVP public key through OpenSSL EVP and calls the HARPY adapter's own verification API with the exact message and context bytes. The fixture is pinned to immutable `usnistgov/ACVP-Server` commit `3adf0837732eab0f801b387692b2db2166687208`; all 30 selected cases passed in run 51209834441.

CI builds with `-Wall -Wextra -Wpedantic -Werror -Wconversion -Wshadow -Wformat=2`, stack protector and `_FORTIFY_SOURCE` in Debian Trixie. The test script builds in a private temporary directory and removes the binary when it exits.
The sanitizer runner uses `-fsanitize=address,undefined`, `-fno-sanitize-recover=all`, frame pointers, ASan leak detection, and UBSan halt-on-error. All 18 parameter-set functional suites passed with no AddressSanitizer, LeakSanitizer or UBSan diagnostic in the workflow log. This is dynamic instrumentation evidence for the exercised paths; it is not a proof of memory safety or a replacement for coverage-guided fuzzing. The latest full workflow [51212508576](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576) also passed the bounded DER import fuzz campaign and re-ran the five-iteration benchmark; its CSV is [here](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576/artifacts/17613520108).

The five-iteration benchmark ran for all 18 exposed parameter sets in run 51209834441 (OpenSSL 3.5.10 on a GitHub-hosted runner). Times below are average microseconds per operation; sizes are bytes. The CSV was uploaded as artifact [harpy-pqc-benchmark](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51209834441/artifacts/17612050682).

| Algorithm | Public SPKI DER | Signature / ciphertext | Keygen µs | Encaps µs | Decaps µs | Sign µs | Verify µs |
|---|---:|---:|---:|---:|---:|---:|---:|
| ML-KEM-512 | 822 | CT 768 | 112.389 | 21.713 | 24.044 | — | — |
| ML-KEM-768 | 1206 | CT 1088 | 33.007 | 21.460 | 33.494 | — | — |
| ML-KEM-1024 | 1590 | CT 1568 | 47.903 | 28.701 | 41.976 | — | — |
| ML-DSA-44 | 1334 | SIG 2420 | 76.717 | — | — | 403.168 | 81.105 |
| ML-DSA-65 | 1974 | SIG 3309 | 129.666 | — | — | 394.183 | 124.408 |
| ML-DSA-87 | 2614 | SIG 4627 | 177.539 | — | — | 720.684 | 194.719 |
| SLH-DSA-SHA2-128s | 50 | SIG 7856 | 30034.767 | — | — | 231658.441 | 220.854 |
| SLH-DSA-SHA2-192s | 66 | SIG 16224 | 44462.124 | — | — | 473972.714 | 405.454 |
| SLH-DSA-SHA2-256s | 82 | SIG 29792 | 29478.382 | — | — | 421024.822 | 662.858 |
| SLH-DSA-SHA2-128f | 50 | SIG 17088 | 501.253 | — | — | 11452.830 | 682.738 |
| SLH-DSA-SHA2-192f | 66 | SIG 35664 | 713.656 | — | — | 19925.706 | 1048.142 |
| SLH-DSA-SHA2-256f | 82 | SIG 49856 | 1901.081 | — | — | 40985.920 | 1113.976 |
| SLH-DSA-SHAKE-128s | 50 | SIG 7856 | 82203.944 | — | — | 627887.317 | 593.058 |
| SLH-DSA-SHAKE-192s | 66 | SIG 16224 | 119525.601 | — | — | 1078919.893 | 879.157 |
| SLH-DSA-SHAKE-256s | 82 | SIG 29792 | 78259.803 | — | — | 934185.814 | 1338.088 |
| SLH-DSA-SHAKE-128f | 50 | SIG 17088 | 1296.800 | — | — | 29928.220 | 1817.453 |
| SLH-DSA-SHAKE-192f | 66 | SIG 35664 | 1890.794 | — | — | 48059.939 | 2662.245 |
| SLH-DSA-SHAKE-256f | 82 | SIG 49856 | 4829.416 | — | — | 98211.646 | 2587.805 |

These five-iteration GitHub-runner measurements are preliminary, environment-specific comparisons, not target-device performance guarantees or a parameter-set recommendation. Repeat measurements on the Intel i5-1145G7 vPro and other supported devices before choosing a production profile.

A bounded libFuzzer target for DER SubjectPublicKeyInfo import passed in run [51212508576](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576): 108 corpus seeds across the 18 algorithm identifiers, 20,000 executions, 32 inline coverage counters / 45 features, 435 MiB peak RSS, and no crash or sanitizer finding. The target checks exact algorithm binding and canonical export/import round-trips. A second target for signature verification across all 15 signature algorithms passed in run [51214176928](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51214176928): 105 seeds, 20,000 executions, 66 inline coverage counters / 81 features, 379 MiB peak RSS, and no crash or sanitizer finding. See [HARPY-PQC-FUZZING.md](HARPY-PQC-FUZZING.md) for the input grammar and limits. See [HARPY-PQC-FUZZING.md](HARPY-PQC-FUZZING.md) for both targets' input formats and limitations. ML-KEM decapsulation and HPM/TUF parsing fuzz targets remain to be added.

These tests are functional regression and interoperability checks. They are not:
- a complete NIST ACVP session or CAVP validation (the repository uses only selected key-generation and signature-verification cases);
- FIPS 140 module validation;
- formal cryptographic security evaluation;
- exhaustive fuzzing or a formal memory-safety proof;
- timing/side-channel or fault-injection evaluation;
- independent cryptographic code review;
- evidence that HARPY OS uses PQC in boot, package management, TLS, disk encryption, kernel or HORÚS.

## 7. Independent implementation interoperability

A separate CI harness, `tests/pqc/test_liboqs_interop.c`, cross-checks the adapter against the Open Quantum Safe liboqs C implementation.

- Source pin: liboqs 0.17.0 commit `53cad902c0e2b9104de2497c0cf2c86d1f6a2b83`.
- The upstream commit is reported as GitHub-verified; the CI script pins the immutable commit SHA rather than using a moving release branch.
- The test build sets `OQS_USE_OPENSSL=OFF` and checks the installed config header, so liboqs does not route its algorithms through OpenSSL.
- Only the 18 HARPY parameter sets are enabled in the temporary liboqs build.
- For each ML-KEM parameter set, the test executes both directions: OpenSSL encapsulates to a liboqs-generated public key and liboqs decapsulates; then liboqs encapsulates to an OpenSSL-generated public key and OpenSSL decapsulates.
- For each ML-DSA and SLH-DSA parameter set, the test executes both directions: liboqs signs and OpenSSL verifies, then OpenSSL signs and liboqs verifies. It also checks that both implementations reject signatures under a mismatched context string.
- All independent-library source, build products and executables are confined to a temporary CI directory and are deleted on exit. liboqs is not added to the HARPY package lists, ISO, or runtime dependencies.

All 18 OpenSSL/liboqs bidirectional interop cases passed in run 51209834441: all three ML-KEM sets, all three ML-DSA sets and all 12 SLH-DSA variants. liboqs is an independent prototyping/test oracle only, not a production dependency or certification authority. These results are not a formal security evaluation, full ACVP/CAVP validation, FIPS 140 module validation, side-channel assessment, or independent human audit.

## 8. Next gates before integration

1. Preserve the passing strict build, 18-variant functional suite, selected ACVP checks and bidirectional liboqs interoperability in future revisions.
2. Complete and extend signature-verification fuzzing, then add ML-KEM ciphertext/decapsulation and future HPM/TUF parsing targets.
3. Repeat performance, memory and size measurements on the target Intel i5-1145G7 vPro and other supported devices.
4. Review OpenSSL provider version, security advisories, FIPS indicators/module properties and Debian package provenance.
5. Define a separate key store and lifecycle architecture, including rotation, revocation, backup and recovery.
6. Implement the HPM repository trust profile in [HARPY-PQC-UPDATE-TRUST.md](HARPY-PQC-UPDATE-TRUST.md), based on TUF TAP 21; this is currently an architecture document only.
7. Complete independent cryptographic review and protocol threat modeling.
8. Integrate only into bounded features after authentication, KDF/AEAD construction, downgrade policy and operational approval controls are tested.

Until those gates pass, keep the adapter isolated on its feature branch and do not use it to sign production artifacts or establish real application sessions.
