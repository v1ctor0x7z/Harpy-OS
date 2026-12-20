# HARPY OS — Validation Report

**Validation date:** 2026-12-20  
**Validated revision:** `32ff55cf4af81365f77f7287abcff0e02fcf006a`  
**Platform under test:** GitHub Actions; Debian 13 Trixie amd64 integration container

## Final integrated source/configuration result

**PASS:** GitHub Actions run [50641104395](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50641104395) completed successfully for commit `32ff55cf4af81365f77f7287abcff0e02fcf006a`.

Passed steps:
- Shell syntax validation.
- ISO build-path and documentation regression tests.
- HARPY CORE static tests.
- HARPY INSTALLER shell tests.
- HARPY HDE source tests.
- HARPY SECURITY ARSENAL source tests.
- HORÚS AI source tests.
- Debian Trixie package availability and dependency simulation.
- Calamares YAML validation.
- nftables parser validation with `nft --check`.
- Qt 6/CMake/Ninja build and offscreen QML smoke test.
- Debian Live configuration generation and `lb config --validate`.
- Verification that CORE, INSTALLER, HDE manifests, overlays, hooks, and HDE source are staged.

The Qt build compiled and linked both `harpy-hde` and `harpy-horus-chat` (40 build steps in the final run). The QML smoke test returned success. The log contained SVG image-decoder warnings in the CI smoke-test environment; the production HDE package manifest already includes `qt6-svg-plugins`. The CI environment is being aligned with the target package manifest by installing that runtime plugin before the smoke test.

## HARPY CORE sign-off

The CORE source/configuration milestone is accepted:
- Debian Trixie amd64 package manifest and dependency closure.
- systemd init/service configuration.
- NetworkManager, firmware and storage tooling manifests.
- nftables syntax with default-deny inbound/forward policy and outbound allowance.
- Conservative sysctl, auditd, AppArmor, persistent journal and health timer configuration.
- Read-only `harpyctl` diagnostics.
- Read-only recovery diagnostics and documented GRUB/external-media recovery procedure.

This is a source/CI sign-off, not runtime certification.

## Runtime validation still open

The following have **not** been claimed as passed:
- Full `lb build` ISO generation and independent SHA-256 verification.
- BIOS and UEFI boot in a disposable VM.
- Secure Boot with firmware Secure Boot actually enabled.
- Live-session service state, network/DHCP/DNS/IPv4/IPv6, firewall behavior, AppArmor enforcement and auditd rule loading.
- Recovery and emergency target behavior.
- Calamares graphical workflow, installation to disposable VM disk, first boot and recovery.
- Optional LUKS installation/unlock/recovery.
- HDE Wayland/Labwc login and interactive session.
- Physical hardware compatibility.

## Next controlled test

Build the experimental ISO in the isolated GitHub Actions Debian Trixie container. If generated, verify the SHA-256 sidecar and preserve the build log. Then boot only in a disposable VM with virtual disks. Never use a real workstation disk as an installation test target.
