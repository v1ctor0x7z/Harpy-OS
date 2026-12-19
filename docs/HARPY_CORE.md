# HARPY CORE — Engineering Specification

**Status:** source implementation in repository; runtime validation pending.  
**Base target:** Debian GNU/Linux 13 Trixie, amd64.  
**Image type:** Debian Live experimental image, paired with HARPY INSTALLER.

## 1. Responsibilities
HARPY CORE owns the operating-system foundation: boot image configuration, kernel and init integration, essential services, hardware support, network management, security defaults, logging, diagnostics, and the supported maintenance interface.

## 2. Source implementation

### Build and boot foundation
- Debian Live package manifest for Trixie amd64.
- GRUB BIOS + UEFI build configuration.
- Request for Debian's signed shim/GRUB Secure Boot chain through live-build.
- Firmware packages staged for both chroot and binary image.
- Systemd selected as the init system.
- Executable post-package chroot hooks for locale, base-image, and installer-session setup.
- Live ISO build script writes a SHA-256 sidecar and distinguishes new ISO output from stale files.

### Hardware and storage foundation
- Linux amd64 kernel meta-package.
- General firmware and Intel Wi-Fi, Realtek, Atheros, Broadcom firmware.
- PCI/USB, CPU, sensor, ACPI, NVMe, SMART, and block-device diagnostics.
- Filesystem and partitioning utilities for ext4, XFS, Btrfs, GPT, and LVM.
- Cryptsetup packages support the optional installer encryption workflow; CORE itself does not partition or encrypt disks.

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

## 3. Installer relationship
HARPY INSTALLER consumes the Live filesystem built from CORE, then deploys it to the selected target disk using Calamares. See [HARPY INSTALLER](HARPY_INSTALLER.md) for its module sequence, encryption considerations, graphical host, and acceptance tests.

## 4. Regional defaults
The initial image defaults to Brazilian Portuguese UTF-8, Brazilian keyboard layout, and `America/Sao_Paulo`. The installer must allow the user to select language, keyboard, and timezone.

## 5. Security boundaries and caveats
- Default-deny inbound firewall policy can affect services that expect inbound connections. Such services need explicit, reviewed rules.
- Outbound traffic is allowed.
- AppArmor and auditd are configured for activation, but enforcement and rule loading must be observed in runtime tests.
- Secure Boot is requested from live-build; this is not proof of a successful Secure Boot boot.
- Firmware coverage is not universal.
- The installer configuration and optional LUKS flow are not yet runtime validated.
- The package set is a starting foundation; build size and dependency behavior must be measured.

## 6. Validation gates
1. Debian Trixie package availability and dependency resolution CI pass.
2. nftables parser check passes.
3. Successful live-build configuration and full ISO build from a clean Debian environment.
4. SHA-256 verification of the generated ISO.
5. UEFI VM boot; separate Secure Boot test with Secure Boot explicitly enabled.
6. Network tests for DHCP, DNS, IPv4, IPv6, and inbound filtering.
7. AppArmor enforcement, auditd rule loading, and health timer tests.
8. Calamares graphical launch and configuration tests.
9. Unencrypted disk installation to a disposable VM and first boot.
10. Optional encrypted installation and LUKS recovery tests.
11. Physical hardware compatibility and installation testing.

No ISO, install success, Secure Boot validation, or security certification is claimed by source code alone.
