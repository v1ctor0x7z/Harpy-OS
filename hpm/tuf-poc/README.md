# HARPY HPM — TUF TAP 21 ML-DSA-65 proof of concept

**Status:** isolated engineering proof of concept; not part of the HPM runtime, installer, ISO or package repository.
**Protocol:** TUF metadata with accepted TAP 21 version 1 (ml-dsa-65/1).
**Signer backend:** experimental HARPY OpenSSL 3.5 EVP adapter.
**Independent verifier:** Go standard-library crypto/mldsa through the pinned go-tuf implementation.

## Purpose

Prove that HARPY's OpenSSL-backed ML-DSA-65 signer can produce TUF metadata signatures accepted by go-tuf, and that a Go ML-DSA-65 signature can be verified by the HARPY EVP adapter.

The go-tuf implementation is pinned to upstream release v2.6.0 (commit 04f3122f8e27b8a2f73c521c6f3ae2282a7c043a). The release supports TAP 21 and Go 1.27. The CI uses the exact Go 1.27.5 linux/amd64 toolchain and verifies its SHA-256 before use.

## TAP 21 requirements implemented by the library

The TUF metadata signer receives canonical JSON for the signed object. For ML-DSA TAP 21 v1, go-tuf constructs:

```text
0x74 || 0x75 || 0x66 || 0x01 || SHA-512(CanonicalTUFMetadata)
```

That is the ASCII domain separator tuf, version byte 0x01, and SHA-512 digest. The signer bridge passes these bytes unchanged to the HARPY EVP adapter and uses the empty ML-DSA context required by TAP 21 v1. It does not hash the payload a second time, invent a wire format, or fall back to another scheme.

go-tuf derives the TUF key object and key ID from the ML-DSA public key, verifies each signature it creates before storing it, and checks the parameter-set match for ml-dsa-65/1.

## Key handling

The proof creates four independent ephemeral ML-DSA-65 keys, one per TUF top-level role: root, targets, snapshot and timestamp. Private EVP key objects remain in process memory and are freed after the repository is generated. This proof does not export or persist private keys, passwords, passphrases or a signing seed.

The root is self-signed only to bootstrap an isolated test repository. Its role thresholds are the go-tuf library defaults of one; that is a test configuration, not a recommendation for the production HARPY repository. A production trust design needs offline root custody, threshold policy, operator approval, key rotation/revocation, expiry, recovery and a trusted client bootstrap channel.

## What the proof verifies

- TUF root metadata is signed and verifies under its root role.
- Targets, snapshot and timestamp use distinct role keys and verify under their respective root delegations.
- The snapshot binds the exact targets metadata bytes by length and SHA-256; timestamp binds the exact snapshot metadata bytes.
- Targets metadata binds the target payload by length and hashes.
- JSON round-trips preserve valid signatures.
- Mutated signed metadata and a valid signature from a key not delegated to the role are rejected.
- OpenSSL-produced ML-DSA-65 signatures verify with Go's independent ML-DSA implementation through go-tuf.
- Go-produced ML-DSA-65 signatures verify with the HARPY OpenSSL EVP adapter.


## TUF client fetch prototype

The proof now includes `FetchVerifiedTarget()` and the `cmd/harpy-hpm` executable. The client:
- requires an operator-provided, out-of-band trusted `root.json`; it never downloads an initial root and treats it as trusted automatically;
- accepts only roots whose `root`, `timestamp`, `snapshot` and `targets` roles use distinct, canonical ML-DSA-65/1 keys with valid thresholds; it re-checks the root after TUF refresh so a validly signed root rotation cannot downgrade the profile to classical or alternate-parameter keys;
- validates every top-level and nested delegated-target metadata document before go-tuf accepts it, requiring delegated keys to use canonical ML-DSA-65/1 encodings, rejecting classical/alternate schemes, missing or duplicate keys, invalid thresholds and delegated-key reuse; it re-checks the trusted/cached delegated-target set after refresh and target lookup;
- requires HTTPS for non-local repositories; HTTP is allowed only when explicitly enabled and only for an IP-literal loopback address;
- limits target paths and root metadata size, rejects path traversal and URL credentials, and refuses all HTTP redirects so metadata/target requests cannot silently move to an unconfigured origin;
- stores metadata and downloaded targets in separate cache directories with owner-only permissions;
- uses the official go-tuf updater to refresh root, timestamp, snapshot and targets metadata, check signatures/versions/expiry and download targets;
- returns the verified target path and bytes only after the signed target length and hashes match.

Example:

```sh
go run ./cmd/harpy-hpm \
  --trusted-root /etc/harpy/trust/root.json \
  --metadata-url https://updates.example.invalid/metadata \
  --targets-url https://updates.example.invalid/targets \
  --target releases/harpy-os-amd64.deb
```

The command only downloads and authenticates the target. It intentionally does not install, execute or grant privileges to downloaded content. The loopback HTTP option is only for local development and should never be used for production repositories.

The test suite also exercises the updater against a local HTTP repository: it refreshes all top-level metadata, downloads the correctly signed target and rejects a response whose bytes have been altered after metadata signing.

## Explicit non-goals

This is not a production HPM release client or update installer. The current preview can fetch and authenticate one target using a pre-trusted root and the go-tuf updater, but it has not completed independent TUF conformance testing, root-rotation/rollback/freeze test campaigns, production root provisioning, package lifecycle policy, transaction-safe installation or OS recovery. It does not persist signing private keys, manage signing services, implement offline signing ceremonies, or modify the release repository. It does not make the experimental adapter production-ready and it is not a complete TUF conformance suite or FIPS 140 validation.

Do not use the generated ephemeral repository to distribute real packages. Keep this proof isolated until HPM client behavior, TUF conformance, root custody, recovery and the release threat model have been independently reviewed.
