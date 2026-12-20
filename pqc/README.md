# HARPY PQC

HARPY's post-quantum cryptography workstream is specified in [docs/HARPY-PQC.md](../docs/HARPY-PQC.md).

The first code deliverable is the read-only `harpy-pqc-doctor` capability inventory, installed in the live system at `/usr/bin/harpy-pqc-doctor`. It inspects the distribution OpenSSL default provider; it does not generate keys, sign files, negotiate TLS, or change system cryptographic policy.

Run:

```bash
harpy-pqc-doctor
```

The current algorithm targets are NIST FIPS 203 ML-KEM-768, FIPS 204 ML-DSA-65, and FIPS 205 SLH-DSA. Full protocol integration remains a separate milestone and must pass interoperability and security review.
