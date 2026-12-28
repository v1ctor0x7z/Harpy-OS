# HARPY CORE — Engineering Specification

HARPY CORE is the Debian-based operating-system foundation: boot image configuration, essential services, hardware and network support, security defaults, logging, diagnostics, and recovery.

## Implemented source
- Debian 13 Trixie amd64 live-build configuration.
- nftables default-deny inbound/forward policy with outbound connectivity.
- AppArmor and Linux Audit package/service integration.
- Conservative kernel/network sysctl defaults and bounded persistent journaling.
- Portuguese locale, Brazilian keyboard, and São Paulo timezone defaults.
- Read-only \`harpyctl\` diagnostics and periodic health reporting.
- UEFI firmware-state detection, recovery guidance, media inspection, SHA-256, and installed-package SBOM generation.

## CLI boundary
\`harpyctl\` is read-only. It must not install packages, change firewall policy, create users, partition disks, or alter evidence. Available source commands include:

- \`harpyctl version\`
- \`harpyctl status\`
- \`harpyctl doctor [--json]\`
- \`harpyctl verify [--json]\` (privileged full check)
- \`harpyctl boot [--json]\`
- \`harpyctl security\`, \`hardware\`, \`storage\`, \`network\`, \`updates\`, and \`logs\`
- \`harpyctl recovery\`

## Health and verification
The scheduled health unit runs without capabilities using a dynamic unprivileged identity and a hardened read-only filesystem view. The verification command checks configured firewall policies, AppArmor enforcement, audit state/watches, sysctl values, persistent journal presence, service state, required tools, free storage, and IPv4 default-route presence. Firmware state is reported separately.

Reports are observations, not attestation. They can be incomplete when the system is offline, when optional services are intentionally disabled, or when the caller lacks access to firmware variables.

## Validation gates
Source tests and static checks are repeatable, but the Core is not considered release-tested until a clean Debian 13 build produces an ISO, SHA-256 is independently checked, and the same image passes UEFI and Secure Boot VM tests. Installer, first boot, LUKS recovery, hardware, network, and update tests remain separate gates.

No ISO boot success, Secure Boot validation, successful installation, or security certification is claimed from source code alone.
