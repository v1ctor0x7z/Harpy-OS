# HARPY OS
### Brazilian Cyber Defense Platform

HARPY OS is a planned, Debian-based platform for defensive security operations, SOC workflows, privacy, digital forensics, security research, and authorized security testing.

> **Project status:** early foundation. This repository is a starting point, not a working operating-system image. Components are marked as planned, implemented, or tested as evidence becomes available.

## Principles
- Defensive and authorized use; testing only on systems and networks with permission.
- Reproducible builds, signed packages, transparent provenance, and documented tests.
- Minimal services by default; heavyweight services start only when requested.
- No claims of anonymity, universal malware detection, or universal Windows application compatibility.
- No custom cryptographic algorithms; use established, standardized implementations.
- User confirmation for sensitive or destructive operations.

## Initial architecture
- **HARPY CORE:** Debian base, boot, services, networking, updates, recovery.
- **HARPY INSTALLER:** graphical installation and disk setup.
- **HDE:** HARPY desktop environment and shell.
- **HPM:** package and repository management.
- **SECURITY ARSENAL:** curated defensive security and research tools.
- **WINBRIDGE:** Windows application compatibility via Wine and optional virtual machines.
- **HORÚS AI:** local-first assistant with optional, explicitly enabled online providers.
- **ANTSPY:** endpoint monitoring and privacy controls.
- **HARPY PQC:** integration of standardized post-quantum cryptography.
- **NATIVE KERNEL RESEARCH:** parallel research track; not a release blocker.

## Development status
See [docs/STATUS.md](docs/STATUS.md) and [HARPY_MASTER_PLAN.md](HARPY_MASTER_PLAN.md).

## Safety
HARPY OS is not intended for unauthorized access, disruption, credential theft, or evasion. Security tools must be used only in owned environments or with explicit authorization.

## Contributing
The project is being developed incrementally. Every component must have documented dependencies, licensing review, build instructions, and tests before being considered release-ready.
