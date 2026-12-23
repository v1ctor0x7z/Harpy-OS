# HARPY PQC — CI Benchmark Baseline

**Status:** measured CI baseline; not a production performance qualification.  
**OpenSSL:** 3.5.10, Debian 13 Trixie.  
**Workflow:** [HARPY PQC validation run 51209834441](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51209834441).  
**Commit tested:** `4717f627bfe7ca0cfc68bf743d205b2a1c004b48`.  
**Raw CSV:** [download benchmark artifact](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51209834441/artifacts/17612050682).

## Method

The harness in `tests/pqc/benchmark.c` uses `CLOCK_MONOTONIC` and reports arithmetic mean latency from five repetitions per operation. It measured key generation, ML-KEM encapsulation/decapsulation, and signature generation/verification for all 18 supported parameter sets.

The GitHub-hosted runner CPU model was not pinned or recorded in this run. These values are useful for comparing the parameter sets under one controlled software environment, but they are not a substitute for measurements on the target Intel i5-1145G7 vPro or other supported hardware.

Latency values below are converted from microseconds to milliseconds and rounded to three decimal places. The raw CSV artifact contains the full precision.

## Results

| Algorithm | Key generation (ms) | Encapsulate (ms) | Decapsulate (ms) | Sign (ms) | Verify (ms) | Public SPKI DER (B) | Ciphertext / signature (B) |
|---|---:|---:|---:|---:|---:|---:|---:|
| ML-KEM-512 | 0.112 | 0.022 | 0.024 | — | — | 822 | CT 768 |
| ML-KEM-768 | 0.033 | 0.021 | 0.033 | — | — | 1,206 | CT 1,088 |
| ML-KEM-1024 | 0.048 | 0.029 | 0.042 | — | — | 1,590 | CT 1,568 |
| ML-DSA-44 | 0.077 | — | — | 0.403 | 0.081 | 1,334 | Sig 2,420 |
| ML-DSA-65 | 0.130 | — | — | 0.394 | 0.124 | 1,974 | Sig 3,309 |
| ML-DSA-87 | 0.178 | — | — | 0.721 | 0.195 | 2,614 | Sig 4,627 |
| SLH-DSA-SHA2-128s | 30.035 | — | — | 231.658 | 0.221 | 50 | Sig 7,856 |
| SLH-DSA-SHA2-192s | 44.462 | — | — | 473.973 | 0.405 | 66 | Sig 16,224 |
| SLH-DSA-SHA2-256s | 29.478 | — | — | 421.025 | 0.663 | 82 | Sig 29,792 |
| SLH-DSA-SHA2-128f | 0.501 | — | — | 11.453 | 0.683 | 50 | Sig 17,088 |
| SLH-DSA-SHA2-192f | 0.714 | — | — | 19.926 | 1.048 | 66 | Sig 35,664 |
| SLH-DSA-SHA2-256f | 1.901 | — | — | 40.986 | 1.114 | 82 | Sig 49,856 |
| SLH-DSA-SHAKE-128s | 82.204 | — | — | 627.887 | 0.593 | 50 | Sig 7,856 |
| SLH-DSA-SHAKE-192s | 119.526 | — | — | 1,078.920 | 0.879 | 66 | Sig 16,224 |
| SLH-DSA-SHAKE-256s | 78.260 | — | — | 934.186 | 1.338 | 82 | Sig 29,792 |
| SLH-DSA-SHAKE-128f | 1.297 | — | — | 29.928 | 1.817 | 50 | Sig 17,088 |
| SLH-DSA-SHAKE-192f | 1.891 | — | — | 48.060 | 2.662 | 66 | Sig 35,664 |
| SLH-DSA-SHAKE-256f | 4.829 | — | — | 98.212 | 2.588 | 82 | Sig 49,856 |

All ML-KEM variants returned a 32-byte shared secret. The ciphertext and signature lengths are checked against the parameter-specific standardized lengths by the adapter.

## Interpretation

- The three ML-KEM parameter sets completed encapsulation and decapsulation in tens of microseconds in this runner.
- ML-DSA signing and verification were sub-millisecond in this run. Larger parameter sets produce larger public keys and signatures and have higher measured operation costs.
- SLH-DSA `s` variants produce smaller signatures but have substantially higher signing latency than the corresponding `f` variants. The `f` variants sign much faster at the cost of larger signatures.
- In this OpenSSL 3.5.10 runner, SHA2 variants generally measured faster than corresponding SHAKE variants. This is an implementation and environment observation, not a claim that SHA2 is universally faster on all providers or CPUs.

No default SLH-DSA variant is selected from this benchmark alone. The target device, role (for example, frequent signing versus long-term verification), metadata size, and acceptable latency must all be considered.

## Next performance gate

Repeat the same harness on the target Intel i5-1145G7 vPro and other supported hardware. Record CPU model, firmware, power/performance mode, compiler, OpenSSL/provider build, and system load; increase repetitions and measure peak resident memory and cold/warm behavior. Keep target-device results separate from this GitHub-hosted baseline.

A newer five-iteration rerun was produced by full validation run [51212508576](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576); its raw CSV is available as [artifact 17613520108](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51212508576/artifacts/17613520108). The original table above remains the historical baseline for the first benchmark run; the newer CSV should be treated as a second runner observation rather than directly averaged with it.

These measurements do not establish constant-time behavior, side-channel resistance, provider certification, NIST CAVP validation, FIPS 140 module validation, or production security.
