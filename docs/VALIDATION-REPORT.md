# HARPY OS — Validation Report

**Validation date:** 2026-12-20  
**Validated revision:** `e1e40d1eeda1e826108fdb15a663f641925275d2`  
**Platform under test:** GitHub Actions; Debian 13 Trixie amd64 integration container

## Final integrated source/configuration result

**PASS:** GitHub Actions run [50641947234](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50641947234) completed successfully for commit `e1e40d1eeda1e826108fdb15a663f641925275d2`.

Passed:
- Shell syntax and ISO build-path/documentation regression checks.
- HARPY CORE static tests, including recovery diagnostic tests.
- HARPY INSTALLER, HDE, SECURITY ARSENAL and HORÚS AI/HIVE source suites.
- Debian Trixie package availability and dependency simulation.
- Calamares YAML and nftables parser checks.
- Qt 6/CMake/Ninja build; both HDE and HORÚS desktop clients linked (40 build steps).
- Offscreen QML smoke test; no SVG image-decoder warnings after installing `qt6-svg-plugins`.
- Debian Live configuration generation and `lb config --validate`.

## HARPY CORE source/CI sign-off

The CORE source/configuration milestone is accepted:
- Debian Trixie amd64 package manifest and dependency closure.
- systemd init/service configuration.
- NetworkManager, firmware and storage tooling manifests.
- nftables syntax with default-deny inbound/forward policy and outbound allowance.
- Conservative sysctl, auditd, AppArmor, persistent journal and health timer configuration.
- Read-only `harpyctl` diagnostics.
- Read-only `harpyctl recovery` diagnostics and documented GRUB/external-media recovery procedure.
- Regression test for recovery diagnostics.

This is a source/CI sign-off, not runtime certification.

## Full ISO build attempt

Run [50641947763](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/50641947763) failed before the live-build process started. The Debian container installed its prerequisites, but the mounted checkout was not visible at `/workspace` when the build script queried its UID/GID. The workflow will be retried with an explicit Docker volume mount and a preflight check that verifies `README.md` is visible inside the container.

No ISO artifact or SHA-256 was produced by this attempt.

## Runtime validation still open

- Full `lb build` ISO generation and independent SHA-256 verification.
- BIOS/UEFI boot and Secure Boot in a disposable VM.
- Runtime NetworkManager, DHCP/DNS, IPv4/IPv6, firewall, AppArmor, auditd and health timer tests.
- Rescue/emergency target behavior.
- Calamares graphical installation, first boot and recovery.
- Optional LUKS installation/unlock/recovery.
- HDE Wayland/Labwc interactive session.
- Physical hardware compatibility.

Never use a real workstation disk as an installation test target.
