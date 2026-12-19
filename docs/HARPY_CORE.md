# HARPY CORE — Engineering Specification

**Status:** source implementation in repository; runtime validation pending.  
**Base target:** Debian GNU/Linux 13 Trixie, amd64.  
**Image type:** Debian Live experimental image; installer integration is a separate workstream.

## 1. Responsibilities
HARPY CORE owns the operating-system foundation: boot image configuration, kernel and init integration, essential services, hardware support, network management, security defaults, logging, diagnostics, and the supported maintenance interface.

## 2. Source implementation

### Build and boot foundation
- Debian Live package manifest for Trixie amd64.
- GRUB BIOS + UEFI build configuration.
- Request for Debian's signed shim/GRUB Secure Boot chain through live-build.
- Firmware packages staged for both the chroot and binary image.
- Systemd selected as the init system.
- Executable post-package chroot hook to generate locale data and apply final base-image settings.
- Live ISO build script writes a SHA-256 sidecar and distinguishes new ISO output from stale files.

### Hardware and storage foundation
- Linux amd64 kernel meta-package.
- General firmware and Intel Wi-Fi, Realtek, Atheros, Broadcom firmware packages.
- PCI/USB, CPU, sensor, ACPI, NVMe, SMART, and block-device diagnostics.
- Filesystem and partitioning utilities for ext4, XFS, Btrfs, GPT, LVM.
- Cryptsetup packages are included as support infrastructure; no automatic disk encryption or partitioning is performed by CORE.

### Network foundation
- NetworkManager, Wi-Fi supplicant, rfkill, iproute2, DNS and network diagnostic tools.
- nftables default-deny inbound and forwarding policy.
- Loopback and established flows allowed.
- DHCP client replies and essential IPv4/IPv6 diagnostic and neighbor-discovery traffic allowed.
- Outbound traffic remains allowed by default to preserve updates and normal connectivity.

### Security and audit baseline
- AppArmor packages and service enablement.
- Linux Audit packages and editable watch rules for account, privilege, SSH, and core network identity configuration.
- Conservative sysctl settings for kernel information exposure, ptrace, ASLR, protected links/files, and network redirects/source routes.
- Audit rules intentionally remain editable; no immutable audit mode is imposed in the initial development image.

### Logs and health
- Persistent, compressed, size-bounded systemd journal configuration.
- Read-only health report service and six-hour systemd timer.
- Health service runs with systemd sandboxing directives and does not remediate or modify the system.

### HARPY CLI
The `harpyctl` interface is read-only:
- `harpyctl version`
- `harpyctl status`
- `harpyctl doctor`
- `harpyctl security`
- `harpyctl hardware`
- `harpyctl storage`
- `harpyctl network`
- `harpyctl updates`
- `harpyctl logs`

No CORE command formats disks, changes partitions, modifies accounts, changes firewall rules, or installs packages.

## 3. Regional defaults
The initial image defaults to Brazilian Portuguese UTF-8, Brazilian ABNT-style keyboard layout, and `America/Sao_Paulo`. The future installer must allow the user to select language, keyboard, and timezone rather than treating these defaults as immutable.

## 4. Build integration
`scripts/configure-live-build.sh`:
1. Validates the requested Debian codename and required source files.
2. Creates a fresh live-build configuration without purging downloaded caches or prior chroot data.
3. Selects systemd, BIOS + UEFI boot, firmware inclusion, and the signed Secure Boot bootloader option.
4. Copies package lists, chroot overlays, and chroot hooks into `build/config`.
5. Sets executable permissions for the HARPY CLI and enables baseline services in the staged system.

`scripts/build-iso.sh` checks the build workspace and free disk space, validates the saved live-build configuration, runs the build, and creates a SHA-256 sidecar for a newly generated ISO.

## 5. Security boundaries and caveats
- Default-deny inbound firewall policy can affect services that expect inbound connections. Such services need an explicit, reviewed allow rule.
- Outbound traffic is allowed.
- AppArmor and auditd are configured for activation, but enforcement and rule loading must be observed in runtime tests.
- Secure Boot is requested from live-build; this is not proof of a successful Secure Boot boot.
- The Live image is not an installable workstation OS yet. A graphical installer, disk workflow, persistent installation, recovery path, and first-boot wizard are not implemented.
- Firmware coverage is not universal and must be verified on supported devices.
- The package set is a starting foundation; build size and dependency behavior must be measured.

## 6. Validation gates
1. Debian Trixie package availability and dependency resolution CI pass.
2. nftables parser check passes.
3. Successful live-build configuration and full ISO build from a clean Debian environment.
4. SHA-256 verification of the generated ISO.
5. UEFI VM boot; separate Secure Boot test with Secure Boot explicitly enabled in virtual firmware.
6. Network runtime tests for DHCP, DNS, IPv4, IPv6, and default-deny inbound behavior.
7. AppArmor enforcement and profile checks.
8. auditd runtime and rule-loading checks.
9. Health timer activation and journald output.
10. Installation, first-boot, hardware, and recovery tests once installer work begins.

No ISO, installer, hardware compatibility, Secure Boot validation, or security certification is claimed by source code alone.
