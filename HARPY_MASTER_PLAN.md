# HARPY OS — Master Engineering Plan

**Identity:** HARPY OS — Brazilian Cyber Defense Platform  
**Initial base:** Debian Stable (release codename and package availability must be verified at build time)  
**Target architecture:** amd64 initially  
**Release model:** one unified complete ISO edition  
**ISO size objective:** 12–20 GB (planning target, not a measured build)

## 1. Engineering rules
1. Separate planned, implemented, and tested status.
2. Do not import Kali or Arch repositories directly into Debian APT.
3. Review license, redistribution terms, dependencies, signatures, and maintenance status for every bundled tool.
4. Keep heavy services disabled until explicitly started.
5. Do not run unknown Windows executables automatically.
6. Require confirmation for sensitive system changes.
7. Never store secrets, signing private keys, tokens, or credentials in Git.
8. Produce checksums, an SBOM, and reproducible build records for releases.

## 2. Workstreams

| Workstream | Initial direction | Status |
|---|---|---|
| HARPY CORE | Debian base, Linux kernel, systemd, GRUB, networking, audit, recovery | Planned |
| Installer | Evaluate Calamares or another maintainable installer | Planned |
| HDE | Labwc Wayland session, Qt 6/QML/C++ shell, read-only system bridge; D-Bus/PipeWire/Polkit integration staged | Initial source implementation; VM validation pending |
| HPM | Frontend for APT/DPKG and signed HARPY repository | Planned |
| Security Arsenal | Curated defensive tools, each with licensing and compatibility review | Planned |
| WINBRIDGE | Wine prefixes; QEMU/KVM for full Windows guests | Planned |
| HORÚS AI | Local-first orchestrator; Ollama plus optional OpenAI/Anthropic/Gemini providers; SOC triage, deterministic math, explicit privacy and approval boundaries | Initial framework source; model weights/runtime and VM validation pending |
| ANTSPY | Endpoint, privacy, telemetry, and evidence-protection components | Planned |
| HARPY PQC | NIST ML-KEM, ML-DSA, SLH-DSA; hybrid TLS evaluation; signed artifacts and key lifecycle | Initial specification and read-only OpenSSL capability probe; protocol integration pending |
| Native kernel research | Separate research track; not required for first usable release | Research |
| Release engineering | ISO pipeline, signatures, SBOM, checksums, test matrix | Planned |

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

## 6. Security and cryptography
Use established implementations and standardized algorithms. HARPY PQC targets NIST FIPS 203 ML-KEM, FIPS 204 ML-DSA, and FIPS 205 SLH-DSA. Evaluate X25519 + ML-KEM-768 hybrid TLS 1.3 where supported, and ML-DSA/SLH-DSA for carefully planned signing use cases. The initial capability probe is read-only; no cryptographic operation or protocol is enabled by it. Do not invent cryptographic primitives, store private keys in Git, or claim the entire system is quantum-proof. See docs/HARPY-PQC.md.

## 7. Release gates
A component is not **tested** until there is a repeatable test, recorded environment, and observed result. A release candidate must pass:
- clean build from documented inputs;
- package and repository signature verification;
- boot tests in UEFI virtual machines;
- installation and first-boot tests;
- networking, storage, audio, and update tests;
- security baseline and permission review;
- SBOM generation and artifact checksums.

Secure Boot must be validated with Secure Boot actually enabled; a normal UEFI boot test is not sufficient.
