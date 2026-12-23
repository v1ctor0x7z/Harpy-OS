# HARPY PQC — Initial Integration Contract

**Status:** ML-DSA/ML-KEM/SLH-DSA primitive self-tests passed in Debian Trixie CI; an experimental single-artifact ML-DSA manifest verifier is implemented. Debian Trixie CI run 51335430627 passed ML-DSA, ML-KEM, SLH-DSA, manifest verification, and artifact-tamper rejection; local positive/tamper/unknown-key cases passed; Debian Trixie CI run 51336066601 also passed manifest verification, artifact-tamper rejection, and unknown-key rejection. No production key service, package integration, boot-chain verifier, or system-wide PQC claim.

## Standards and roles

| Standard | HARPY role | Initial validation |
|---|---|---|
| FIPS 203 — ML-KEM-768 | Establish a shared secret for a future, separately specified key-wrapping protocol | Encapsulation/decapsulation round trip in disposable CI |
| FIPS 204 — ML-DSA-65 | Authenticate release manifests and software artifacts where the verifier can enforce the signature | Sign/verify manifest and reject modified input in disposable CI |
| FIPS 205 — SLH-DSA-SHA2-128s | Independent signature-family evaluation for selected high-assurance metadata | Capability-detected self-test; absence is reported, never silently treated as a pass |

OpenSSL 3.5 documents built-in ML-DSA and ML-KEM command-line operations. HARPY's Debian Trixie validation uses the distribution's OpenSSL package and checks actual runtime availability rather than assuming support from a version string alone. SLH-DSA availability is recorded separately because provider and distribution support must be confirmed.

## Current self-test

Run:

```sh
bash tests/test-harpy-pqc.sh
```

The script:
1. Requires OpenSSL 3.5 or newer.
2. Generates a temporary ML-DSA-65 key pair, signs a fixture release manifest using the context `HARPY-RELEASE-MANIFEST-v1`, verifies it, and requires a modified manifest to fail verification.
3. Generates a temporary ML-KEM-768 key pair, encapsulates to the public key, decapsulates with the private key, and compares the shared secrets.
4. Attempts an SLH-DSA-SHA2-128s sign/verify round trip and reports `NOT_AVAILABLE` if the installed provider does not expose it.
5. Exercises `scripts/harpy-pqc-verify-manifest.sh` with a fixed-order seven-line v1 manifest, checks the signed artifact digest, and requires modified artifacts and an unrelated ML-DSA key to be rejected.
6. Deletes all temporary private keys and test material on exit.

All private keys are ephemeral test fixtures. They are never stored in the repository or CI artifacts.

## Non-goals and security boundary

The experimental verifier accepts a caller-supplied ML-DSA-65 public key, checks the fixed-order manifest fields, verifies the exact signed bytes using the `HARPY-RELEASE-MANIFEST-v1` context, and checks the named artifact SHA-256. The caller remains responsible for obtaining that public key from an independently trusted source.

This self-test and verifier prove only primitive operations and a narrow local verification path. They do not prove:
- that HARPY package installation, GRUB, shim, UEFI firmware, initramfs, or kernel module loader enforces ML-DSA;
- that the experimental v1 manifest format is a production standard, or that trust-anchor distribution, revocation, expiry, or rollback protection exists;
- that ML-KEM output is a directly usable encryption key;
- that any disk, kernel image, or running memory is encrypted with PQC;
- FIPS 140 validation, independent cryptographic review, side-channel resistance, or production key custody.

ML-KEM output must be passed through an approved KDF and used in a defined authenticated-encryption protocol. It must not be used directly as an AEAD key. The KDF, AEAD, context binding, transcript format, and key lifecycle require a separate design and review.

## Next gates

1. Review and freeze the experimental v1 manifest schema, canonical serialization, and versioning rules.
2. Add a protected trust-anchor configuration and anti-rollback state; the current verifier intentionally does not manage either.
3. Define public-key fingerprint pinning, trust-anchor rotation, revocation, recovery, and offline update procedures.
4. Integrate dual classical/PQC release signatures without weakening current Secure Boot.
5. Validate exact ML-DSA kernel module support separately from the userspace OpenSSL self-test.
6. Evaluate SLH-DSA size/performance and operational tradeoffs before selecting any production role.

## References

- NIST FIPS 203: https://csrc.nist.gov/pubs/fips/203/final
- NIST FIPS 204: https://csrc.nist.gov/pubs/fips/204/final
- NIST FIPS 205: https://csrc.nist.gov/pubs/fips/205/final
- OpenSSL 3.5 `pkeyutl`: https://docs.openssl.org/3.5/man1/openssl-pkeyutl/
- OpenSSL 3.5 `genpkey`: https://docs.openssl.org/3.5/man1/openssl-genpkey/
