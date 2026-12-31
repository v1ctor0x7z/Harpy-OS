# HARPY OS
### Brazilian Cyber Defense Platform

HARPY OS is a Debian 13 (Trixie) based operating-system project for defensive security operations, SOC workflows, privacy, digital forensics, security research, and authorized testing. It remains experimental and is not a release-ready distribution.

**Current focus:** finish and validate HARPY CORE, build a real Live ISO, and verify UEFI, Secure Boot, installation, and recovery before declaring a usable release.

## Principles
- Defensive and authorized use only.
- Planned, implemented, and tested status are tracked separately.
- Reproducible builds, provenance, checksums, and software inventory.
- Minimal services by default; sensitive operations require explicit approval.
- No custom cryptographic primitives or claims of universal quantum resistance.
- No automatic execution of unknown Windows programs or unrestricted AI shell access.

## Components
- **HARPY CORE:** Debian base, boot, services, networking, security defaults, diagnostics, and recovery.
- **HARPY INSTALLER:** Calamares-based graphical installation and optional disk encryption.
- **HARPY HDE:** Labwc Wayland desktop shell using Qt 6, QML, and C++; XFCE remains a temporary fallback.
- **HPM:** guarded APT frontend with simulation and operator confirmation.
- **SECURITY ARSENAL:** curated defensive tools for SOC, DFIR, auditing, and authorized AppSec.
- **HORÚS AI:** read-only SOC analysis orchestrator with local and optional online model adapters.
- **ANTSPY:** opt-in local inventory and integrity-protected evidence snapshots.
- **WINBRIDGE:** planned Wine and VM compatibility layer.
- **HARPY PQC:** architecture and validation plan for standardized post-quantum algorithms; provider qualification and production integration remain pending.
- **Native kernel research:** independent long-term research track; not required for the first usable release.

## Core implementation in this revision
- Debian 13 Trixie amd64 live-build configuration.
- nftables baseline, AppArmor, auditd, conservative sysctl, and bounded persistent journaling.
- Brazilian Portuguese locale and keyboard defaults, São Paulo timezone.
- Read-only \`harpyctl\` diagnostics and periodic restricted health report.
- Firmware state detection, recovery guidance, media inspector, SHA-256 and CycloneDX package SBOM generation.
- Diskless QEMU boot-evidence harness for BIOS/SeaBIOS, UEFI, and Secure Boot. The harness and CI matrix are implemented but have not yet booted a real generated image.

## Licensing and provenance

The root `LICENSE` contains the Apache License 2.0 text for original HARPY OS-authored material only to the extent that the relevant rights holders can grant those rights. Debian packages, the Linux kernel, firmware, upstream tools, libraries, fonts, icons, artwork, datasets, model runtimes, model weights, and external services retain their own terms.

- Read [docs/LICENSING.md](docs/LICENSING.md) for project scope and contribution policy.
- Read [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the preliminary source inventory and outstanding verification.
- Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting code, documentation, assets, models, or other material.

The inventory is not release clearance. Exact package versions, transitive dependencies, notices, firmware, assets, and model redistribution terms must be reviewed against the actual release artifact before redistribution.

## Validate source
\`\`\`bash
bash scripts/validate-core.sh
\`\`\`

See [Portuguese setup guide](LEIA-ME.md), [build instructions](docs/BUILD.md), [current status](docs/STATUS.md), [HARPY PQC architecture](docs/HARPY-PQC.md), [Core validation report](docs/CORE-VALIDACAO.md), and [master engineering plan](HARPY_MASTER_PLAN.md).

## Release gate
No ISO build, successful UEFI boot, Secure Boot boot, disk installation, encrypted-root recovery, or physical-hardware compatibility is claimed until repeatable tests are completed and their evidence is recorded.
