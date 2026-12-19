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
| HORÚS AI | Local inference first; optional online adapters with user consent | Planned |
| ANTSPY | Endpoint, privacy, telemetry, and evidence-protection components | Planned |
| HARPY PQC | Standardized ML-KEM, ML-DSA, SLH-DSA integrations where appropriate | Planned |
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

## 5. Security and cryptography
Use established implementations and standardized algorithms. Evaluate ML-KEM, ML-DSA, and SLH-DSA for suitable use cases; do not invent cryptographic primitives or claim the entire system is quantum-proof.

## 6. Release gates
A component is not **tested** until there is a repeatable test, recorded environment, and observed result. A release candidate must pass:
- clean build from documented inputs;
- package and repository signature verification;
- boot tests in UEFI virtual machines;
- installation and first-boot tests;
- networking, storage, audio, and update tests;
- security baseline and permission review;
- SBOM generation and artifact checksums.

Secure Boot must be validated with Secure Boot actually enabled; a normal UEFI boot test is not sufficient.
