# HARPY PQC — Architecture and Integration Plan

**Status:** architecture specification; no production PQC implementation is integrated into HARPY OS.  
**Target standards:** NIST FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), and FIPS 205 (SLH-DSA).  
**Target platform:** Debian 13 Trixie, amd64.  
**Release policy:** opt-in experiments only until the relevant provider, protocol, key-lifecycle, interoperability, recovery, and security gates pass.

## 1. Purpose and security boundary

HARPY PQC is the workstream for evaluating standardized post-quantum cryptography in selected key-establishment, identity, signing, and update-trust paths. The objective is to prepare specific communications and artifacts for migration against cryptographically relevant quantum-computing risks without breaking interoperability or weakening current trust controls.

PQC does not make an operating system, endpoint, network, or boot chain “quantum-proof”. Protection exists only on a path that actually negotiates and uses an appropriate standardized algorithm through a correctly configured, maintained, and validated implementation. Firmware, bootloaders, passwords, endpoints, classical cryptography, symmetric encryption, and operational procedures remain part of the threat model.

This document is an architecture plan, not evidence of a working integration, FIPS validation, certification, or release readiness.

## 2. Standards and algorithm roles

| Standard | Algorithm | HARPY role | Not its role |
|---|---|---|---|
| NIST FIPS 203 | ML-KEM | Key encapsulation to establish shared secret material with a peer. | It is not a bulk-encryption algorithm or a digital-signature algorithm. |
| NIST FIPS 204 | ML-DSA | Digital signatures for authenticity and integrity where supported by the relevant artifact or protocol. | It does not encrypt data or establish a shared secret. |
| NIST FIPS 205 | SLH-DSA | Hash-based digital signatures as a distinct signature family and possible alternative signing path. | It is not a KEM or a bulk-encryption algorithm. |

Use standardized algorithm identifiers and parameter sets only. Do not invent primitives, modify standardized parameters, silently substitute algorithms, or design a proprietary hybrid combiner.

ML-KEM output is key material. A protocol must derive and use traffic keys through its specified KDF and authenticated-encryption construction. For stored data, retain an appropriate symmetric authenticated-encryption and disk-encryption design; do not attempt to replace AES-based data encryption with ML-KEM.

## 3. Candidate integration boundaries

Potential integration points, in order of practical value, are:

1. **Release and update metadata:** evaluate standardized signatures for release manifests, repository metadata, and update metadata after the HPM repository trust model, signing roles, verifier compatibility, recovery, and key rotation are defined.
2. **Managed network services:** evaluate ML-KEM or a formally specified hybrid key-establishment mode only where the selected protocol and peer implementations support it.
3. **HORÚS service channels:** consider only after identifying the actual transport, peer compatibility, credential flow, provider boundary, data classification, and operator consent requirements.
4. **Kernel module signing research:** evaluate ML-DSA only where the exact upstream kernel version has a supported module-signing implementation. A signed module does not make firmware, shim, GRUB, the kernel image, initramfs, or the full Secure Boot chain post-quantum.

### Out of scope until separately specified and validated

- Replacing symmetric disk encryption or general-purpose bulk encryption with ML-KEM.
- Claiming that the kernel itself is encrypted with PQC.
- Replacing the existing Debian-compatible Secure Boot chain without support across firmware, signing formats, shim, bootloader, and recovery paths.
- Enabling PQC by default merely because a provider exposes an algorithm name.
- Creating HARPY-owned cryptographic primitives or proprietary protocol negotiation.

## 4. Layered architecture

1. **Policy and capability registry:** records allowed algorithms, parameter sets, protocol versions, peer capabilities, and migration state. Unsupported or ambiguous identifiers must fail closed.
2. **Provider adapter:** exposes narrow, typed operations for KEM and signatures. It delegates cryptographic primitives to a maintained provider; HARPY must not implement the primitives itself.
3. **Protocol integration:** calls the adapter only through a protocol standard or authoritative profile that defines negotiation, transcript binding, authentication, downgrade behavior, and fallback.
4. **Trust and key management:** separates KEM, signing, release, module-signing, and recovery key roles. Defines generation, storage, access, rotation, revocation, backup, recovery, and retirement.
5. **Audit and observability:** records provider/version, algorithm identifiers, key IDs, policy decisions, and failures without logging private keys, shared secrets, or sensitive plaintext.
6. **Validation and release controls:** verifies vectors, negative cases, interoperability, fuzzing, resource impact, provenance, SBOM inclusion, and release-specific enablement gates.

The adapter API must distinguish KEM operations from signature operations and carry explicit algorithm identifiers. It must validate input bounds and key/parameter compatibility, define ownership and cleansing of secret buffers, and expose errors without leaking secret material.

## 5. Provider qualification

No cryptographic provider is approved by this document. A provider candidate must be selected against the exact Debian Trixie package or pinned, reproducible source build used by the target image.

Before selection, record and verify:

- upstream maintenance status, security-advisory process, exact source revision, and build provenance;
- support for the exact FIPS 203, FIPS 204, and FIPS 205 parameter sets required by the design;
- API stability, algorithm identifiers, provider loading behavior, and failure semantics;
- supported CPU architectures and runtime dependencies;
- licensing, provenance, SBOM inclusion, and redistribution terms;
- official test-vector compatibility and interoperability with an independent implementation;
- memory-safety and constant-time claims, including what has and has not been independently reviewed;
- behavior when the provider is unavailable, misconfigured, or upgraded.

A capability probe or algorithm-name listing is only discovery evidence. It does not prove key generation, encapsulation, decapsulation, signature correctness, interoperability, side-channel resistance, FIPS module validation, or production qualification.

Do not download arbitrary binaries, embed unreviewed cryptographic code, or add a second provider solely to make a test pass.

## 6. Key lifecycle and operational controls

- Generate keys with the selected provider's documented secure random source and APIs.
- Keep production private keys out of Git, the ISO, source archives, ordinary CI artifacts, application configuration, telemetry, crash dumps, and build logs.
- Prefer hardware-backed or OS-protected key storage where the actual platform supports it; document the software-only threat model and limitations.
- Assign a stable key ID and explicit algorithm/parameter-set metadata to every public key and trust record.
- Separate keys by purpose. Do not reuse a KEM key as a signing key or use one key across unrelated trust domains.
- Define authorization, rotation, revocation, compromise response, backup, recovery, retirement, and destruction before mandatory use.
- Require explicit operator approval and audit logging for private-key export or trust-anchor changes.
- Test loss of a signing key and loss of a KEM identity key as distinct recovery cases.
- Use disposable test keys and public test vectors in CI only; never reuse those fixtures for release signing.

## 7. Hybrid migration and downgrade resistance

Hybrid classical/PQC operation may be used only when an applicable protocol standard or authoritative profile specifies the construction. HARPY must not concatenate secrets, invent a combiner, or create a fallback negotiation rule.

The selected protocol must authenticate negotiation, bind algorithm identifiers and transcript context, define peer capability behavior, prevent silent downgrade, and make the negotiated mode visible to operators. Any classical fallback must be explicit, bounded, logged, documented, and governed by a migration policy. An unsupported or ambiguous algorithm negotiation must fail safely.

Compatibility testing must include old peers, PQC-capable peers, peers with partial algorithm support, malformed negotiation, downgrade attempts, and provider failures.

## 8. Validation gates

### Gate PQC-0 — inventory and threat model
- Inventory current cryptographic use in boot, updates, package signing, TLS/VPN, HORÚS channels, and stored secrets.
- Map data lifetime, trust boundaries, peer population, operational constraints, and harvest-now/decrypt-later exposure.
- Select one bounded integration target and document why it has priority.

### Gate PQC-1 — provider qualification
- Pin provider and exact version/source; record license, provenance, and build environment.
- Confirm required algorithms and parameter sets against authoritative provider documentation and actual runtime capability.
- Run applicable official known-answer vectors and malformed/negative input cases.
- Record limitations; a passing capability probe alone does not close this gate.

### Gate PQC-2 — adapter correctness
- Test key generation, encapsulation/decapsulation, signing, and verification independently.
- Test wrong keys, malformed inputs, truncated buffers, altered ciphertexts, altered messages/signatures, wrong parameter sets, and boundary lengths.
- Confirm secret-buffer ownership, cleansing, and non-disclosure in logs and error paths.
- Run sanitizers and targeted fuzzing where supported.

### Gate PQC-3 — independent interoperability
- Exchange keys or signatures with a separately built implementation.
- Test serialization, algorithm identifiers, parameter mismatch, invalid peer material, and protocol-level failure behavior.
- Record exact provider versions, inputs, outputs, and reproducible commands.

### Gate PQC-4 — protocol and key lifecycle
- Test authenticated negotiation, transcript binding, downgrade resistance, compatibility fallback, rotation, revocation, backup, and recovery.
- Confirm that secrets are not exposed to HORÚS prompts, logs, telemetry, or unauthorized tools.
- Measure latency, CPU, memory, storage, and impact on supported hardware.

### Gate PQC-5 — release qualification
- Include provider and algorithm metadata in the SBOM and release manifest.
- Complete a threat-model review, licensing/provenance review, recovery drill, and independent security review.
- Keep the integration disabled or explicitly opt-in until all gates for that particular integration point pass.
- Document which paths are PQC-enabled and which remain classical; never describe the whole OS as quantum-proof.

## 9. Kernel and Secure Boot boundary

Debian's signed kernel and supported boot components remain the release and recovery baseline while the Live ISO, installer, and boot chain are being validated.

An experimental kernel track may evaluate upstream ML-DSA module-signing support only after authenticating and pinning the exact upstream source, confirming that the chosen kernel version supports the required certificate and signing path, and testing actual module loading. Acceptance requires successful loading of a trusted signed test module and rejection of unsigned, altered, unknown-key, and malformed modules with enforcement enabled.

Module-signature verification protects the authenticity/integrity of modules at load time. It does not convert UEFI firmware, EFI executables, shim, GRUB, the kernel image, initramfs, or root filesystem into a PQC-secured boot chain. Do not remove the Debian fallback kernel or claim PQC Secure Boot without firmware and bootloader support plus VM and physical-platform evidence.

The Native Kernel remains a separate research track. It must not replace the Debian release kernel merely because an experimental kernel compiles.

## 10. Proposed implementation order

1. **PQC-0 — inventory:** map existing cryptographic paths, threat model, data lifetime, and first bounded integration candidate.
2. **PQC-1 — provider:** evaluate and pin a maintained provider, exact parameter sets, package/source provenance, and runtime capability.
3. **PQC-2 — adapter:** implement narrow ML-KEM, ML-DSA, and/or SLH-DSA interfaces only as required by the selected use case.
4. **PQC-3 — trust:** establish key roles, protected storage, rotation, revocation, backup, and recovery.
5. **PQC-4 — first integration:** integrate one protocol or artifact path using a specified construction and independently test interoperability and downgrade behavior.
6. **PQC-5 — expansion:** consider additional paths only after separate threat models, tests, operational procedures, and performance budgets pass.

## 11. Current implementation status on main

- Architecture and integration plan: documented by this file.
- Provider selected and qualified: **not completed**.
- HARPY-owned ML-KEM implementation/adapter: **not integrated**.
- HARPY-owned ML-DSA implementation/adapter: **not integrated**.
- HARPY-owned SLH-DSA implementation/adapter: **not integrated**.
- Production key-management integration: **not implemented**.
- HPM repository/package-signing integration: **not implemented**.
- HORÚS protocol integration: **not implemented**.
- PQC kernel module-signing integration: **not implemented**.
- PQC-enabled ISO or release artifact: **none**.

Experimental work on separate branches is not equivalent to integration into `main` or a production-qualified release.

## 12. References

- NIST FIPS 203 — ML-KEM: https://csrc.nist.gov/pubs/fips/203/final
- NIST FIPS 204 — ML-DSA: https://csrc.nist.gov/pubs/fips/204/final
- NIST FIPS 205 — SLH-DSA: https://csrc.nist.gov/pubs/fips/205/final
- HARPY Native Kernel and module-signing research must be tracked separately from the release boot-chain validation and reviewed against the exact upstream kernel version selected for an experiment.

Re-check authoritative standards, errata, provider documentation, package versions, and protocol specifications at implementation time.
