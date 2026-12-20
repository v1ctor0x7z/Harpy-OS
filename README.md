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
- **HPM:** package and repository management.
- **SECURITY ARSENAL:** curated defensive security and research tools.
- **WINBRIDGE:** Windows application compatibility via Wine and optional virtual machines.
- **HORÚS AI:** local-first SOC analysis orchestrator with optional Ollama, OpenAI, Anthropic, and Gemini backends; offline symbolic math; explicit cloud opt-in; no autonomous system actions.
- **ANTSPY:** endpoint monitoring and privacy controls.
- **HARPY PQC:** standardized post-quantum cryptography foundation using the maintained Debian OpenSSL provider, with KEM/signature operation checks, local hybrid TLS negotiation tests, and a separate boot/key-custody security track.
- **NATIVE KERNEL RESEARCH:** parallel research track; not a release blocker.

## HARPY CORE source features
- Debian 13 Trixie amd64 Live build configuration.
- Baseline nftables firewall, AppArmor and Linux Audit package configuration.
- Conservative kernel/network sysctl defaults and bounded persistent journaling.
- Brazilian Portuguese locale, keyboard, and São Paulo timezone defaults.
- Hardware, storage, network, security, update, and log diagnostics through harpyctl.
- Periodic read-only system health report.
- OpenSSL 3.5 series and HARPY PQC capability / ephemeral operation diagnostics.

## HARPY PQC
See [docs/HARPY-PQC.md](docs/HARPY-PQC.md) and [docs/HARPY-PQC-THREAT-MODEL.md](docs/HARPY-PQC-THREAT-MODEL.md). The current self-test verifies ephemeral KEM/signature operations and a local TLS 1.3 X25519MLKEM768 handshake with strict classical-only downgrade rejection. It is not a production TLS policy or independent interoperability proof. Persistent key custody, signed updates, Secure Boot migration, and kernel integration are not yet enabled.

## HARPY INSTALLER source features
- Calamares configuration maintained separately under /etc/calamares.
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
- Strictly allowlisted application launching; no arbitrary command execution from the UI.
- Original dark graphite/green vector identity assets built around the Brazilian harpy eagle (Harpia harpyja): double crest, slate-grey head, facial disk, and dark plumage—not a bald eagle.
- XFCE is retained as a safe fallback while the new session is validated.

## Development status
See docs/STATUS.md, docs/VALIDATION-REPORT.md, docs/HARPY_CORE.md, docs/HARPY_INSTALLER.md, and docs/HDE.md.

## Safety
HARPY OS is not intended for unauthorized access, disruption, credential theft, or evasion. Security tools must be used only in owned environments or with explicit authorization. Disk operations are delegated to the interactive installer and require user review and confirmation.

## Contributing
The project is being developed incrementally. Every component must have documented dependencies, licensing review, build instructions, and repeatable tests before being considered release-ready.
