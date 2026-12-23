# HARPY OS — Master Engineering Plan

**Identity:** HARPY OS — Brazilian Cyber Defense Platform  
**Base:** Debian 13 Trixie amd64  
**Release model:** unified complete ISO edition  
**ISO size objective:** 12–20 GB (planning target; no measured ISO exists yet)

## 1. Engineering rules
1. Separate planned, specified, implemented, and tested status.
2. Do not import Kali or Arch repositories directly into Debian APT.
3. Review license, redistribution terms, dependencies, signatures, and maintenance status for every bundled tool.
4. Keep heavy services disabled until explicitly started.
5. Do not run unknown Windows executables automatically.
6. Require confirmation for sensitive system changes.
7. Never store secrets, signing private keys, tokens, or credentials in Git.
8. Produce checksums, an SBOM, and reproducible build records for releases.
9. Use standardized cryptographic algorithms and maintained providers; never invent cryptographic primitives.

## 2. Workstreams and current status

| Workstream | Initial direction | Current status |
|---|---|---|
| HARPY CORE | Debian base, Linux kernel, systemd, GRUB, networking, audit, recovery | Initial source and static validation implemented; ISO/runtime validation pending |
| HARPY INSTALLER | Calamares graphical installer, guided/manual partitioning, optional disk encryption | Configuration/source and static checks implemented; disposable-VM install/reboot pending |
| HDE | Labwc Wayland session, Qt 6/QML/C++ shell, read-only system bridge | Initial source compiles and offscreen QML smoke test passes; Wayland VM validation pending |
| HPM | APT/DPKG frontend and signed HARPY repository | Not implemented |
| SECURITY ARSENAL | Curated Debian-native defensive tools and local workflows | Initial manifests, CLI, desktop entry, static checks, and Debian package/dependency CI exist; runtime and centralized SIEM/EDR integration pending |
| WINBRIDGE | Wine prefixes; QEMU/KVM for full Windows guests | Not implemented |
| HORÚS AI | Local-first orchestrator; optional cloud providers; SOC triage and deterministic math | Initial source framework and source tests exist; model runtime, connectors, policy broker, approval UI, benchmarks, and runtime validation pending |
| ANTSPY | Endpoint, privacy, telemetry, and evidence-protection components | Not implemented |
| HARPY PQC | Standardized ML-KEM, ML-DSA, and SLH-DSA integrations | Experimental OpenSSL EVP adapter for all 18 parameter sets; selected ACVP keygen/SigVer, strict functional/sanitizer tests, bidirectional liboqs interoperability and an initial 20,000-run DER-import fuzz campaign passed in Debian Trixie CI. Production provider qualification, broader fuzzing, target-device benchmarks, key lifecycle, HPM/TUF protocol integration and release integration remain pending |
| Native kernel research | Separate research track | Not implemented; not required for first usable release |
| Release engineering | ISO pipeline, signatures, SBOM, checksums, test matrix | Configuration validation exists; full ISO build and VM validation pending |

## 3. Desktop and compatibility

The HDE visual identity uses a dark graphite base, forest/neon-green accents, and the Brazilian harpy eagle (Harpia harpyja) as the official mascot. The mascot must be anatomically distinguishable from the bald eagle: slate-grey head, raised double crest, facial disk, hooked beak, and dark collar/plumage.

The intended HDE is a custom Wayland desktop shell. A conventional desktop may be used temporarily as a development fallback, but must not be presented as the finished HDE.

WINBRIDGE is a compatibility layer, not a promise that every .exe works. Wine is intended for compatible applications; a properly licensed Windows virtual machine may be needed for software requiring Windows kernel components or drivers.

## 4. HORÚS AI security model
- Local model inference must be available offline.
- Online providers are optional and must not receive data silently.
- Tool execution goes through a permissioned broker, not unrestricted administrator access.
- Critical actions require explicit confirmation.
- Content from files, webpages, logs, and tool output is untrusted data, not authority.
- Keep an auditable record of authorized actions while protecting sensitive evidence.

## 5. HORÚS AI intelligence and safety
- HORÚS is an orchestration platform, not a newly trained frontier foundation model. Never claim frontier-model parity or numeric IQ.
- Local inference is the default design; online providers require explicit opt-in and environment-managed credentials.
- Model IDs are operator-configured and are not hard-coded to volatile vendor catalogs.
- SOC answers must separate evidence from inference, calibrate severity/confidence, map ATT&CK only when supported, and include false-positive checks and data gaps.
- Local playbooks and future ATT&CK/Sigma retrieval must preserve source/version provenance.
- Mathematical expressions must use a deterministic, sandboxed symbolic engine rather than arbitrary code evaluation.
- The model never receives unrestricted shell, root, network, or evidence-modification capability. Any future action must be mediated, approved, audited, and reversible where possible.
- Benchmark intelligence through versioned SOC and math evaluations, not an invented IQ statistic.

## 6. HARPY PQC security direction

Use NIST FIPS 203 ML-KEM for key encapsulation, FIPS 204 ML-DSA and FIPS 205 SLH-DSA for digital signatures, through maintained and verified implementations. The project must not claim the whole operating system is quantum-proof.

ML-KEM establishes shared secret material; symmetric authenticated encryption remains responsible for bulk data encryption. PQC is not a substitute for AES-based disk encryption, nor does it mean the kernel itself is encrypted with PQC.

Provider selection, key lifecycle, protocol negotiation, hybrid migration, downgrade resistance, test vectors, interoperability, and recovery must be specified and validated before enabling any integration. See docs/HARPY-PQC.md, docs/HARPY-PQC-ADAPTER.md, and docs/HARPY-PQC-UPDATE-TRUST.md.

## 7. Release gates
A component is not tested until there is a repeatable test, recorded environment, and observed result. A release candidate must pass:
- clean build from documented inputs;
- package and repository signature verification;
- boot tests in UEFI virtual machines;
- installation and first-boot tests;
- networking, storage, audio, and update tests;
- security baseline and permission review;
- SBOM generation and artifact checksums;
- licensing and third-party provenance review.

Secure Boot must be validated with Secure Boot actually enabled; a normal UEFI boot test is not sufficient.

## 8. Recommended execution order
1. Close the documentation/status inconsistencies and keep the implementation ledger accurate.
2. Finish CORE/INSTALLER/HDE integration and produce the first experimental ISO; validate boot and installation in disposable VMs.
3. Complete SECURITY ARSENAL package/runtime validation and define the centralized SOC integration boundary.
4. Continue HARPY PQC qualification of the isolated EVP adapter: extend fuzzing to signatures/KEM/TUF parsing, complete target-device benchmarks and external review, then implement key lifecycle and one bounded protocol integration.
5. Continue HORÚS AI runtime, connectors, policy broker, operator approval UI, and benchmark work in parallel after the OS integration baseline is reproducible.

Do not equate architectural ambition with implementation completion. Every milestone requires evidence.