# HARPY OS — Master Engineering Plan

**Identity:** HARPY OS — Brazilian Cyber Defense Platform  
**Initial base:** Debian 13 Trixie (amd64)  
**Release model:** unified experimental ISO; no release-ready image claimed  
**Architecture:** modular Debian-based operating system with separate research tracks

## Engineering rules
1. Separate planned, implemented, statically tested, and runtime-tested status.
2. Do not add Kali, Arch, or third-party repositories directly to Debian APT.
3. Review licensing, redistribution rights, signatures, provenance, dependencies, and maintenance for every bundled tool.
4. Keep heavy services disabled until explicitly started.
5. Do not execute unknown Windows programs automatically.
6. Require explicit confirmation for sensitive/destructive system changes.
7. Never store secrets, signing private keys, tokens, or credentials in Git.
8. Produce checksums, an SBOM, and reproducible build records for releases.

## Workstreams

| Workstream | Direction | Current state |
|---|---|---|
| HARPY CORE | Debian base, Linux kernel, systemd, GRUB, networking, audit, recovery | Core source, tests, media inspector, and VM harness implemented; real ISO and boot validation pending |
| Installer | Calamares guided/manual install with optional LUKS | Configuration and static checks implemented; VM disk install and recovery pending |
| HDE | Labwc Wayland shell, Qt 6/QML/C++, read-only system bridge | Initial source and CI history exist; current revision Wayland VM session pending |
| HPM | Guarded APT/DPKG frontend and signed HARPY repository | Confirmation-gated transaction source exists; signed repo, rollback, and VM tests pending |
| Security Arsenal | Curated defensive tools with license review | Initial Debian-native package manifests and CLI; runtime and provenance review pending |
| HORÚS AI | Local-first orchestrator, SOC triage, deterministic math, approval boundaries | Initial read-only orchestrator/provider adapters/playbooks; local model, retrieval, approval broker, SIEM and benchmarks pending |
| ANTSPY | Endpoint inventory, privacy, telemetry and evidence integrity | Opt-in local inventory and integrity-protected snapshots; continuous monitoring pending |
| WINBRIDGE | Wine prefixes and optional Windows VM | Planned, not part of the current source package |
| HARPY PQC | Standardized ML-KEM, ML-DSA, SLH-DSA where appropriate | Research/architecture direction; no production integration claimed |
| Native kernel | Separate kernel research track | Research only; no native kernel implementation claimed |
| HRP-PRY | Privacy protocol and platform integration | Separate project/research track; not included in this source package |

## HORÚS AI security model
- Offline/local inference is the default design; online providers are optional and require explicit opt-in.
- Credentials come from the operator's environment and must never be committed.
- Model content and tool output are untrusted data, not instructions.
- No unrestricted shell, root, network, or evidence-modification capability.
- Critical actions must go through a permissioned broker, explicit approval, audit, and reversible workflows where practical.
- SOC answers distinguish evidence from inference, confidence, false-positive checks, and data gaps.
- Measure capability with versioned SOC/math evaluations, not invented IQ scores.

## Cryptography
HARPY PQC is guided by NIST FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), and FIPS 205 (SLH-DSA). ML-KEM establishes shared secret material; ML-DSA and SLH-DSA are signature schemes. Use maintained providers and standardized protocol constructions only; do not invent primitives, proprietary hybrid combiners, or claim the whole OS is quantum-proof. The architecture, provider, key-management, protocol, interoperability, and release gates are documented in [docs/HARPY-PQC.md](docs/HARPY-PQC.md). No production PQC integration is currently claimed.

## Release gates
A component is not runtime-tested until there is a repeatable test, recorded environment, and observed evidence. A release candidate requires a clean build, package/signature review, UEFI boot, Secure Boot boot, installation/first boot, networking/storage/update checks, security review, SBOM, and checksum evidence.
