# HARPY PQC Update Trust Profile — TUF / HPM

**Status:** architecture decision record; not implemented in HPM and not a release security claim.  
**Scope:** authenticating HARPY package-repository metadata and updates.  
**Preferred foundation:** The Update Framework (TUF), with accepted TUF TAP 21 for ML-DSA.  
**Signature backend candidate:** the experimental OpenSSL EVP adapter in `include/harpy/pqc.h` and `src/pqc/pqc.c`.

## 1. Decision

HARPY HPM should use TUF metadata and its client-verification workflow rather than inventing a package-signature envelope, key-discovery protocol, rollback system or repository trust model.

For the first post-quantum repository-signing profile, evaluate **ML-DSA-65 using TUF TAP 21 version 1**. TAP 21 is an accepted TUF standardization proposal. It defines:
- TUF key type `ml-dsa`;
- scheme `ml-dsa-65/1` (also defines `ml-dsa-44/1` and `ml-dsa-87/1`);
- PEM-encoded DER SubjectPublicKeyInfo public keys;
- hex-encoded FIPS 204 signature bytes;
- canonical TUF metadata, SHA-512 application-level hashing, a TUF domain separator and a one-byte protocol version;
- pure ML-DSA signing with an empty context string.

The TUF specification allows adopters to define key types and signature schemes, while TAP 21 supplies a specific interoperable ML-DSA profile. Do not create a HARPY-specific spelling or different interpretation of TAP 21.

**SLH-DSA is not part of TAP 21.** The 12 SLH-DSA variants remain supported by the experimental primitive adapter, but HPM must not invent a `slh-dsa` TUF scheme and claim interoperability. A future SLH-DSA profile requires a separately reviewed, documented and interoperable standardization path.

## 2. TAP 21 ML-DSA signing input

For TAP 21 version 1, the signed byte string is:

```text
0x74 || 0x75 || 0x66 || 0x01 || SHA-512(CanonicalTUFMetadata)
```

The first three bytes are ASCII `tuf`; `0x01` is the version byte. Version 1 fixes SHA-512 and the TUF canonical JSON representation.

The adapter call is conceptually:

- algorithm: `HARPY_PQC_ML_DSA_65` (matching trusted TUF scheme `ml-dsa-65/1`);
- message: the complete TAP 21 pre-signing byte string above;
- context: empty (`NULL, 0`);
- signature: raw ML-DSA signature bytes, encoded as hex only at the TUF metadata boundary.

The verifier must reconstruct the canonical metadata and pre-signing bytes itself. It must not accept a caller-supplied digest or prefix as authoritative. It must read the scheme/version from trusted TUF metadata, reject unknown versions, reject mismatched key/scheme combinations, and never retry alternate hashing, context, or signature interpretations.

Do not pass the whole raw metadata together with a non-empty custom context, do not use HashML-DSA, and do not use an application-defined pre-hash format in place of TAP 21. TAP 21 v1 requires pure ML-DSA with an empty context.

## 3. Key and metadata representation

For TAP 21 v1, the TUF key object uses:
- `keytype: "ml-dsa"`;
- `scheme: "ml-dsa-65/1"` for the proposed primary profile;
- `keyval.public`: PEM encoding of the DER SubjectPublicKeyInfo structure specified for ML-DSA in RFC 9881.

Signatures use the FIPS 204 byte encoding and are hex-encoded in the TUF metadata signature object. Key IDs and metadata canonicalization must follow TUF; HPM must not derive a parallel HARPY key-ID format.

The experimental adapter already exports DER SubjectPublicKeyInfo, but that does **not** mean HPM's TUF encoder/decoder is implemented. A dedicated serialization/conformance layer must convert PEM/DER, TUF key objects and signature hex without changing key or signature bytes.

## 4. Repository roles and trust boundaries

HPM should retain TUF's role separation and client workflow:
- **Root:** offline or strongly controlled trust-root keys; defines role key IDs, signature thresholds and trusted metadata policy.
- **Targets / delegated targets:** signs package target descriptions and binds each package path to length and cryptographic hashes.
- **Snapshot:** binds a consistent set of metadata versions.
- **Timestamp:** short-lived freshness metadata to reduce freeze/replay risk.

The exact online/offline split, key custody and threshold values remain open design decisions. Candidate principles:
- keep root private keys offline or in a separately controlled signing service;
- use purpose-separated keys for roles rather than reusing one ML-DSA key for all repository functions;
- keep private-key material out of package build workers and ordinary HPM client devices;
- consider hardware-backed custody (HSM/PKCS#11/TPM-backed service) only after the chosen provider and device capabilities are verified;
- make revocation, expiry, rotation, backup, recovery and operator approval explicit procedures.

TUF target metadata should bind package length and digests. HPM must verify TUF metadata and the package bytes before installation; a package name, mirror URL or checksum obtained outside the verified metadata is not a trust anchor.

## 5. Migration and downgrade resistance

A repository that uses ML-DSA TAP 21 signatures requires clients that understand that key type and scheme. A client that does not support ML-DSA cannot validate those signatures.

Migration must therefore be staged and tested:
1. Ship HPM clients with TAP 21 verification support while they still consume the existing repository profile.
2. Establish a new trusted root/metadata policy using normal TUF root-rotation and threshold rules.
3. Publish transitional metadata only after compatibility behavior has been tested against every supported client generation. Do not assume that clients ignore an unknown key type or signature scheme safely.
4. Require ML-DSA signatures from the trusted root policy before treating the repository as PQC-protected.
5. Retire legacy-only signing only after the client support and recovery plan are proven.

The trusted root policy, not the untrusted mirror or metadata being evaluated, determines which schemes and thresholds are acceptable. Unknown scheme versions and unsupported key/scheme combinations must fail closed. There must be no fallback from ML-DSA to a classical-only signature after a verification failure.

A dual-signature transition is a policy choice, not automatic protection. Its threshold must explicitly require the intended classical and ML-DSA signers; simply including two signatures while allowing a threshold of one would permit either signer to authorize metadata alone.

## 6. Size and performance implications

ML-DSA-65 uses a 1952-byte raw public key and a 3309-byte raw signature. TUF metadata hex-encodes signatures, so a single ML-DSA-65 signature occupies roughly 6618 characters before JSON overhead. Root and target metadata may grow substantially when signatures and multiple keys are included.

The current five-iteration Debian Trixie/GitHub-hosted benchmark measured ML-DSA-65 at approximately:
- key generation: 130 microseconds;
- signing: 394 microseconds;
- verification: 124 microseconds.

These are runner-specific observations, not target-device guarantees. HPM decisions must use repeated measurements on the Intel i5-1145G7 vPro development device and on other supported hardware, plus realistic repository metadata sizes.

## 7. Implementation gates

Before HPM can claim TUF/ML-DSA update signing:
1. Pin the exact TUF specification and TAP 21 revision used by the repository implementation.
2. Select a TUF implementation with tested TAP 21 ML-DSA support; evaluate the documented go-tuf and securesystemslib implementations rather than assuming the experimental adapter alone supplies TUF support.
3. Implement and test TUF canonical JSON, TAP 21 v1 pre-signing bytes, SHA-512, empty-context pure ML-DSA, key serialization and signature hex encoding.
4. Verify official TAP 21/TUF conformance vectors and cross-verify signatures between the selected TUF implementation and the HARPY OpenSSL adapter.
5. Test wrong key, wrong role, wrong parameter set, wrong context, wrong version, altered metadata, malformed key/signature encodings and algorithm downgrade attempts.
6. Test Root rotation, threshold enforcement, expiry, version rollback, snapshot consistency and freeze/replay resistance.
7. Fuzz metadata parsing and the DER/PEM boundary; conduct code review and target-device performance measurements.
8. Complete key custody, operator approval, revocation and recovery design before production use.

The current CI evidence for the EVP adapter is necessary groundwork, not TUF conformance, repository integration or a production-readiness decision.

## 8. Explicit non-goals

This profile does not:
- encrypt the Linux kernel or replace disk encryption;
- use ML-KEM as a bulk-data cipher;
- define a new HARPY network protocol or package-signature wire format;
- make the experimental OpenSSL adapter a validated FIPS 140 module;
- treat SLH-DSA as a TUF TAP 21 scheme;
- allow package installation based only on a detached signature or mirror-provided checksum.

## 9. References

- The Update Framework Specification: https://theupdateframework.github.io/specification/latest/
- TUF TAP 21, “ML-DSA signing scheme for TUF metadata” (accepted; version 1): https://github.com/theupdateframework/taps/blob/master/tap21.md
- RFC 9881, “Algorithm Identifiers for the Module-Lattice-Based Digital Signature Algorithm (ML-DSA)”: https://www.rfc-editor.org/rfc/rfc9881.html
- FIPS 204, “Module-Lattice-Based Digital Signature Standard”: https://csrc.nist.gov/pubs/fips/204/final
