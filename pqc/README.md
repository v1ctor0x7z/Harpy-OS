# HARPY PQC

HARPY's post-quantum cryptography workstream is specified in [docs/HARPY-PQC.md](../docs/HARPY-PQC.md). Its threat model and kernel/boot trust boundaries are documented in [docs/HARPY-PQC-THREAT-MODEL.md](../docs/HARPY-PQC-THREAT-MODEL.md).

## Commands

- harpy-pqc-doctor — read-only inventory of OpenSSL version and advertised default-provider algorithms.
- harpy-pqc-self-test — ephemeral ML-KEM-768, ML-DSA-65, SLH-DSA-SHA2-128s, and TLS 1.3 hybrid negotiation smoke tests.

The self-test requires OpenSSL 3.5 or newer and a real tmpfs at /dev/shm. It generates disposable test keys and certificates only there, checks KEM shared-secret agreement, verifies signatures, confirms altered messages are rejected, confirms X25519MLKEM768 negotiation, and confirms a strict hybrid-only client rejects a classical-only peer. It refuses to fall back to disk-backed temporary storage. This is not a secure-erasure guarantee, FIPS 140 validation, full NIST conformance suite, independent interoperability test, production TLS deployment, or persistent key-management service.

The initial profile targets NIST FIPS 203 ML-KEM-768, FIPS 204 ML-DSA-65, and FIPS 205 SLH-DSA-SHA2-128s. Full protocol integration remains gated on independent interoperability, key lifecycle, boot-chain research, and security review.
