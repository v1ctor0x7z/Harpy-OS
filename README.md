# HARPY OS
### Brazilian Cyber Defense Platform

HARPY OS is a Debian-based platform under active development for defensive security operations, SOC workflows, privacy, digital forensics, security research, and authorized security testing.

> **Current stage:** HARPY CORE source foundation. The repository contains build configuration, system policy files, diagnostics, and automated source checks. A bootable ISO and installed operating system have not yet been produced or validated.

## Principles
- Defensive and authorized use; test only systems and networks you own or are explicitly authorized to assess.
- Reproducible builds, signed packages, transparent provenance, and documented tests.
- Minimal services by default; heavyweight services start only when requested.
- No claims of anonymity, universal malware detection, or universal Windows application compatibility.
- No custom cryptographic algorithms; use established, standardized implementations.
- Explicit confirmation for sensitive or destructive operations.

## Architecture
- **HARPY CORE:** Debian base, boot, services, networking, hardware support, security baseline, diagnostics, recovery.
- **HARPY INSTALLER:** graphical installation, partitioning, disk encryption, first-boot setup.
- **HDE:** HARPY desktop environment and shell.
- **HPM:** package and repository management.
- **SECURITY ARSENAL:** curated defensive security and research tools.
- **WINBRIDGE:** Windows application compatibility via Wine and optional virtual machines.
- **HORÚS AI:** local-first assistant with optional, explicitly enabled online providers.
- **ANTSPY:** endpoint monitoring and privacy controls.
- **HARPY PQC:** integration of standardized post-quantum cryptography.
- **NATIVE KERNEL RESEARCH:** parallel research track; not a release blocker.

## HARPY CORE source features
- Debian 13 Trixie amd64 Live build configuration.
- Baseline nftables firewall, AppArmor and Linux Audit package configuration.
- Conservative kernel/network sysctl defaults and bounded persistent journaling.
- Brazilian Portuguese locale, keyboard, and São Paulo timezone defaults.
- Hardware, storage, network, security, update, and log diagnostics through `harpyctl`.
- Periodic read-only system health report.
- Static tests and GitHub Actions checks for shell syntax, package availability, package dependency resolution, and firewall syntax.

## Development status
See [docs/STATUS.md](docs/STATUS.md), [docs/HARPY_CORE.md](docs/HARPY_CORE.md), and [HARPY_MASTER_PLAN.md](HARPY_MASTER_PLAN.md).

## Safety
HARPY OS is not intended for unauthorized access, disruption, credential theft, or evasion. Security tools must be used only in owned environments or with explicit authorization. Diagnostics are read-only; disk partitioning, formatting, and installer actions are not part of the current CORE command interface.

## Contributing
The project is being developed incrementally. Every component must have documented dependencies, licensing review, build instructions, and repeatable tests before being considered release-ready.
