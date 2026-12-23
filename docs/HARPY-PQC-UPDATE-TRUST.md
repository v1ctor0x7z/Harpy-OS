# HARPY PQC Update Trust Profile — TUF / HPM

**Status:** isolated TAP 21 signing/metadata proof and single-target TUF fetch prototype implemented on `feat/harpy-hpm-tap21-poc`; the root, delegation and redirect hardening passed exact-commit Debian Trixie CI on `e20c1f8` (HPM run `51227075116`, PQC run `51227075376`, CORE/INSTALLER run `51227075349`). No release HPM integration or production trust claim.  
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

## 7. TUF implementation evaluation and proof-of-concept (2026-12-23)

### Pinned implementation: go-tuf/v2 v2.6.0

The selected proof-of-concept dependency is upstream `github.com/theupdateframework/go-tuf/v2 v2.6.0`, pinned to release commit `04f3122f8e27b8a2f73c521c6f3ae2282a7c043a`. The release:
- supports ML-DSA key type and schemes `ml-dsa-44/1`, `ml-dsa-65/1` and `ml-dsa-87/1`;
- uses Go `crypto/mldsa` public-key types and verifies that the key parameters match the declared scheme;
- implements TAP 21 v1's canonical-JSON SHA-512 digest and TUF domain separator/version byte;
- accepts an external `signature.Signer`, so private-key custody can remain outside go-tuf;
- verifies the generated signature against the derived public key before storing it in metadata.

The proof pins the release rather than a moving master branch. Its direct Go dependencies are go-tuf v2.6.0 and sigstore v1.11.3. Debian 13 Trixie's packaged Go 1.24 is too old for this release's Go 1.27 module declaration, so CI downloads the official Go 1.27.5 linux/amd64 toolchain and validates the exact archive SHA-256 before building.

### Implemented isolated bridge

Branch: `feat/harpy-hpm-tap21-poc`, based on the isolated experimental PQC adapter branch.

Source:
- `hpm/tuf-poc/bridge/signer.go`: cgo bridge from the HARPY C EVP adapter to Go's `crypto.Signer` and sigstore's `signature.Signer` interfaces.
- `hpm/tuf-poc/bridge/pqc_bridge.c`: compiles the existing HARPY EVP adapter into the Go proof; it adds no new cryptographic primitive.
- `hpm/tuf-poc/repository.go`: generates and verifies a small TUF repository.
- `hpm/tuf-poc/repository_test.go`: protocol, role, context, hash-chain and cross-implementation tests.
- `hpm/tuf-poc/cmd/harpy-tuf-poc`: command-line generator for an ephemeral public test repository.

The bridge parses the adapter's DER SubjectPublicKeyInfo with Go's `crypto/x509` and requires the public key to be ML-DSA-65. For TAP 21 v1, go-tuf supplies the canonicalized-and-prepared signing bytes; the bridge passes those bytes unchanged to the HARPY EVP adapter with an empty ML-DSA context. It rejects non-empty contexts, pre-hash signer modes, and extra sigstore signing options. It does not implement an alternate hash, domain separator, version or wire format.

The proof creates four distinct ephemeral ML-DSA-65 keys, one for each top-level TUF role. The OpenSSL private-key objects remain in process memory and are freed after metadata generation. No private-key export or disk persistence is present. go-tuf verifies each OpenSSL-produced signature using Go's independent ML-DSA verifier during its normal metadata signing path. The reverse test generates a Go ML-DSA-65 signature and asks the HARPY OpenSSL verifier to validate it.

The generated repository includes root, targets, snapshot and timestamp metadata plus one public test payload. Tests also check:
- role-specific key IDs and the `ml-dsa` / `ml-dsa-65/1` TUF key profile;
- signature verification for each top-level role;
- exact targets and snapshot length/hash relationships;
- target payload hashes and length;
- JSON round-trip preservation;
- rejection of altered signed metadata, altered repository content, an undelegated key, a substituted parameter set, an unsupported TAP version, an elevated role threshold and a non-empty ML-DSA context.

The proof uses go-tuf's default role threshold of one and a self-signed root for an isolated bootstrap fixture. These are test choices only; they are not approved production trust policy.

**Current status:** the signer bridge, local repository fixture, TUF updater fetch prototype, CLI and HARPY-specific root/delegation policy are committed on `feat/harpy-hpm-tap21-poc`. The exact revision `e20c1f82b3cf38aa5f6a63a53765ad5b9c4e294a` passed the dedicated Debian Trixie HPM client workflow (run `51227075116`), PQC validation (run `51227075376`) and CORE/INSTALLER source/configuration checks (run `51227075349`). These runs include `go vet`, race-enabled Go tests, metadata fuzzing, root/delegation downgrade tests, and OpenSSL/Go TAP 21 interop. This is source/CI evidence for the prototype, not independent TUF conformance, production HPM, FIPS 140 validation or release integration.

### Single-target TUF fetch prototype

The same isolated branch includes `FetchVerifiedTarget()` and a small `harpy-hpm` command. It requires an operator-provisioned out-of-band root, uses the pinned go-tuf updater to refresh top-level metadata and download one target, and streams the target to a private temporary file before checking the exact signed length and SHA-256/SHA-512 digests. It supports consistent-snapshot target names, rejects path traversal and unsafe cache directories, requires HTTPS outside explicitly enabled IP-literal loopback tests, and refuses all HTTP redirects. It does not install or execute downloaded bytes.

HARPY's additional trust-policy layer requires every top-level role (root, timestamp, snapshot and targets) to use distinct, canonical ML-DSA-65/1 keys with valid thresholds. It checks both the out-of-band starting root and each numbered root metadata object before go-tuf accepts a rotation; a cryptographically valid TUF root rotation that changes to a classical or alternate-parameter key profile is therefore rejected before it can become trusted. The policy fetcher also validates top-level and nested delegated-target metadata before go-tuf processes it, rejecting classical or alternate delegated keys, noncanonical key IDs, missing or duplicate keys, invalid thresholds, and delegated-key reuse across roles. After refresh and target lookup, the client rechecks the trusted cached delegated-target set as a defence against cached metadata and delegated-role loading paths.

### Explicit limitations

This is still an isolated prototype, not the production HPM runtime or update installer. It does not yet:
- provision or authenticate the initial root through an approved release bootstrap ceremony;
- define production role thresholds, offline root custody, signing-service policy, operator approvals or multiple-person recovery;
- implement private-key backup, recovery, rotation, revocation or hardware-backed custody;
- install packages, enforce package transaction policy, or integrate into the release image;
- complete independent TUF/TAP 21 conformance vectors or validate with a second independent TUF client;
- complete extensive root-rotation, rollback/freeze, trusted-time and downgrade campaigns across supported client versions;
- complete external cryptographic review, side-channel review or target-device performance qualification.

Keep it on its feature branch until the enhanced-policy CI passes and the remaining bootstrap, conformance, key custody, compatibility, recovery and threat-model gates are independently reviewed.

## 8. Implementation gates

Before HPM can claim TUF/ML-DSA update signing:
1. Pin the exact TUF specification, TAP 21 revision, go-tuf version and module checksums used by the repository implementation.
2. Pass official TAP 21/TUF conformance vectors and cross-verify signatures between OpenSSL, Go ML-DSA, liboqs and an independent TUF implementation.
3. Test wrong key, wrong role, wrong parameter set, wrong context, wrong version, altered metadata, malformed key/signature encodings and algorithm downgrade attempts.
4. Test Root rotation, threshold enforcement, expiry, version rollback, snapshot consistency and freeze/replay resistance.
5. Fuzz metadata parsing and the DER/PEM boundary; conduct code review and target-device performance measurements.
6. Complete key custody, operator approval, revocation and recovery design before production use.

The PQC adapter's successful CI is necessary groundwork, not TUF conformance, repository integration or a production-readiness decision.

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
