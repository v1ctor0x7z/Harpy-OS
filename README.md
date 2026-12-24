# HARPY OS
### Brazilian Cyber Defense Platform

HARPY OS is a Debian-based platform under active development for defensive security operations, SOC workflows, privacy, digital forensics, security research, and authorized security testing.

> **Current stage:** HARPY CORE and HARPY INSTALLER source foundations are in place; the first HARPY HDE prototype now compiles and passes an offscreen QML smoke test. The full ISO, Wayland session, and disk installation are not yet runtime-validated.

## Principles
- Defensive and authorized use; test only systems and networks you own or are explicitly authorized to assess.
- Reproducible builds, signed packages, transparent provenance, and documented tests.
- Minimal services by default; heavyweight services start only when requested.
- No claims of anonymity, universal malware detection, or universal Windows application compatibility.
- No custom cryptographic algorithms; use established, standardized implementations.
- Explicit confirmation for sensitive or destructive operations.

## Architecture
- **HARPY CORE:** Debian base, boot, services, networking, hardware support, security baseline, diagnostics, recovery.
- **HARPY INSTALLER:** Calamares-based graphical installation, guided/manual partitioning, optional disk encryption, user and boot setup.
- **HDE:** Native Wayland desktop shell based on Labwc, Qt 6, QML, and C++; XFCE remains the temporary recovery/live fallback until HDE passes VM tests.
- **HPM:** guarded Debian APT frontend with read-only queries, simulated transactions, and explicit operator approval; custom signed repository management remains pending. See [docs/HPM.md](docs/HPM.md).
- **SECURITY ARSENAL:** curated defensive security and research tools.
- **WINBRIDGE:** Windows application compatibility via Wine and optional virtual machines.
- **HORÚS AI:** local-first SOC analysis orchestrator with optional Ollama, OpenAI, Anthropic, and Gemini backends; offline symbolic math; explicit cloud opt-in; no autonomous system actions.
- **ANTSPY:** opt-in local-only endpoint inventory and SHA-256 evidence snapshots; no daemon or remote telemetry in v0.1. See [docs/ANTSPY.md](docs/ANTSPY.md).
- **HARPY PQC:** integration of standardized post-quantum cryptography.
- **NATIVE KERNEL RESEARCH:** parallel research track; not a release blocker.

## HARPY CORE source features
- Debian 13 Trixie amd64 Live build configuration.
- Baseline nftables firewall, AppArmor and Linux Audit package configuration.
- Conservative kernel/network sysctl defaults and bounded persistent journaling.
- Brazilian Portuguese locale, keyboard, and São Paulo timezone defaults.
- Hardware, storage, network, security, update, and log diagnostics through `harpyctl`.
- Periodic read-only system health report.

## HARPY INSTALLER source features
- Calamares configuration maintained separately under `/etc/calamares`.
- HARPY dark graphite/green branding, custom SVG artwork, and installation slideshow.
- Language, keyboard, partition, user, summary, and finished pages.
- Guided and manual partitioning, ext4/Btrfs/XFS, GPT, and optional LUKS1 flow.
- Branded launcher, LightDM live session, PolicyKit agent, and temporary XFCE graphical host.
- Final installation confirmation; no custom background disk wipe or automatic physical-disk selection.

## HORÚS AI initial source features
- SOC-focused evidence triage with severity/confidence rationale, event timelines, false-positive checks, and conservative ATT&CK mapping.
- Local-first model adapter architecture for Ollama and optional OpenAI, Anthropic, and Gemini APIs.
- Cloud analysis is opt-in; API credentials come from environment variables and are never stored in the repository/config.
- SymPy symbolic math through a restricted expression parser; no arbitrary Python execution.
- No command execution or autonomous containment in the initial release.
- See [docs/HORUS-AI.md](docs/HORUS-AI.md) for configuration and current limitations.

## HARPY HDE initial source features
- Custom Qt 6/QML desktop shell with a Portuguese launcher, dock, and system panel.
- Labwc Wayland session source and a staged in-chroot compile hook.
- Read-only CPU, RAM, root storage, uptime, nftables, and AppArmor indicators.
- Strictly allowlisted application launching; HORÚS AI, ANTSPY, HPM, and Security Arsenal have fixed desktop launch entries; no arbitrary command execution from the UI.
- Original dark graphite/green vector identity assets built around the Brazilian harpy eagle (Harpia harpyja): double crest, slate-grey head, facial disk, and dark plumage—not a bald eagle.
- XFCE is retained as a safe fallback while the new session is validated.

## Development status
See [docs/STATUS.md](docs/STATUS.md), [docs/VALIDATION-REPORT.md](docs/VALIDATION-REPORT.md), [docs/HARPY_CORE.md](docs/HARPY_CORE.md), [docs/HARPY_INSTALLER.md](docs/HARPY_INSTALLER.md), and [docs/HDE.md](docs/HDE.md).

## Safety
HARPY OS is not intended for unauthorized access, disruption, credential theft, or evasion. Security tools must be used only in owned environments or with explicit authorization. Disk operations are delegated to the interactive installer and require user review and confirmation.

## Licensing

The project applies **Apache License 2.0** to original HARPY OS-authored contributions only where the relevant copyright holders have the rights to grant that license. The license does not relicense Debian packages, upstream projects, libraries, fonts, icons, artwork, model weights, firmware, datasets, or other third-party materials. Those remain under their own terms.

- Read [LICENSE](LICENSE) for the Apache License 2.0 text.
- Read [docs/LICENSING.md](docs/LICENSING.md) for project scope and licensing policy.
- Read [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for the initial third-party inventory and items awaiting verification.
- Read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting code, assets, models, documentation, or other contributions.

The third-party inventory is **in progress**. A listed dependency is not cleared for redistribution merely because it appears here; exact versions, package metadata, notices, source licenses, and asset/model terms must be checked before a release or combined ISO is redistributed. The HARPY OS name, logo, and branding are not licensed for use as third-party trademarks by the Apache license.

## Contributing
The project is being developed incrementally. Every component must have documented dependencies, licensing review, build instructions, and repeatable tests before being considered release-ready. See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution and provenance requirements.
