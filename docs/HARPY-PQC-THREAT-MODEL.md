# HARPY PQC Threat Model — Initial

**Status:** design baseline only. The current self-test is not a production protocol or a complete trusted boot chain.

## Assets

- Release artifacts, kernel images, module trees, initramfs images, and update metadata.
- Trust anchors and public-key fingerprints used to authenticate those artifacts.
- ML-DSA and SLH-DSA private signing keys.
- ML-KEM private decapsulation keys and derived symmetric secrets.
- Recovery media, rollback metadata, and operator authorization records.

## Adversaries and failure cases

- Network attacker replacing or replaying packages, manifests, or update metadata.
- Compromised build worker attempting to substitute artifacts or exfiltrate signing keys.
- Malicious or compromised mirror serving stale, modified, or downgraded releases.
- Compromised signing key, revoked trust anchor, or operator error during rotation.
- Parser ambiguity, non-canonical serialization, algorithm confusion, or downgrade to a weaker signature.
- Compromised earlier boot stage that bypasses a later PQC verifier.
- Denial of service through oversized signatures, malformed metadata, or expensive verification.
- Loss of recovery secrets or an unavailable trust-anchor update path.

## Trust boundaries

1. **Build boundary:** source, toolchain, build scripts, and dependencies must be pinned and independently attestable.
2. **Signing boundary:** private keys must be isolated from source control and ordinary build workers; key use must be authorized and audited.
3. **Distribution boundary:** all artifacts and metadata are untrusted until verified against an explicitly trusted key.
4. **Boot boundary:** every stage from firmware through bootloader, kernel, initramfs, modules, and root must be considered. A signature checked only after an earlier stage can replace the verifier is insufficient.
5. **Recovery boundary:** recovery must retain a safe, operator-controlled path while preventing silent rollback or trust downgrade.

## Required controls

- Domain-separated signature contexts and a versioned, canonical manifest encoding.
- Explicit algorithm identifiers and policy; no algorithm negotiation controlled solely by untrusted metadata.
- Verify artifact digests and signatures before installation or execution.
- Bind signatures to product identity, architecture, release version, artifact role, and anti-rollback sequence.
- Trust-anchor pinning, rotation, revocation, expiry, emergency recovery, and documented offline procedures.
- Private-key generation and custody in a protected signing environment, preferably hardware-backed where feasible.
- Independent review of implementation, parsers, provider behavior, and failure handling.
- Resource limits for untrusted manifests and signature verification.
- Preserve classical Secure Boot during migration; never claim PQC boot enforcement until every required stage enforces the policy.

## Algorithm-specific constraints

- **ML-KEM (FIPS 203):** key establishment only. The shared secret requires a specified KDF and AEAD protocol with transcript/context binding. It is not a signature and does not authenticate the sender by itself.
- **ML-DSA (FIPS 204):** digital signatures for manifests and artifacts when every relevant verifier supports and enforces the format.
- **SLH-DSA (FIPS 205):** alternative stateless hash-based signature family; evaluate signature size, verification cost, implementation support, and operational suitability before deployment.
- **Symmetric encryption:** continue to use a reviewed LUKS2/dm-crypt design for bulk disk encryption. A PQC KEM may eventually protect a volume-key envelope, but it does not replace the symmetric cipher.

## Current evidence and gaps

The automated disposable self-test in `tests/test-harpy-pqc.sh` checks ML-DSA-65 signing, verification, and tamper rejection, ML-KEM-768 encapsulation/decapsulation equality, and capability-detected SLH-DSA. It is being added to Debian Trixie CI. This is primitive-level validation only.

Not yet evidenced: production manifest canonicalization, signing service, key custody, trust-anchor rotation/revocation, package verifier, bootloader integration, kernel ML-DSA module signatures, measured boot, rollback prevention, recovery, or independent cryptographic audit.
