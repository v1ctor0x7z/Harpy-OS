# HARPY OS Roadmap

Roadmap items are targets. A milestone is complete only when its acceptance checks are recorded.

## Phase 0 — Repository foundation
- [x] Project overview and architecture plan
- [x] Initial build scripts and package-list skeleton
- [x] Read-only environment diagnostic
- [x] GitHub Actions shell validation

## Phase 1 — HARPY CORE
- [x] Select Debian 13 Trixie as initial stable base
- [x] CORE package manifest and chroot overlays
- [x] Baseline firewall, AppArmor, audit, journald, sysctl, and diagnostics source
- [x] CORE static validation, Debian package/dependency checks, and nftables parser CI
- [ ] Build the first complete Live ISO
- [ ] Boot and validate UEFI/Secure Boot

## Phase 2 — HARPY INSTALLER
- [x] Select Calamares as the installer framework
- [x] HARPY branding, slideshow, and graphical launcher source
- [x] Guided/manual partition UI configuration and optional LUKS configuration source
- [x] LUKS keyfile/initramfs/GRUB module order and unencrypted-boot warning are regression-tested
- [x] Live LightDM/XFCE host and PolicyKit agent configuration
- [x] Combined CORE/INSTALLER/HDE package, Calamares YAML, and nftables CI checks pass on commit c9551fd
- [ ] Graphical installer launch in a Live VM
- [ ] Install to a disposable UEFI VM disk and boot the target
- [ ] Validate encrypted root install and recovery
- [ ] Validate BIOS install if retained as a supported target

## Phase 3 — HARPY desktop
- [x] Initial native Qt 6/QML/C++ HDE shell source
- [x] Labwc Wayland session and autostart source
- [x] Read-only system telemetry bridge and allowlisted app launcher
- [x] Original harpy mascot vector assets and approved dark/neon-green visual direction
- [x] Qt 6/C++ build, install, and offscreen QML smoke test pass in CI
- [x] Initial session, launcher, panel, and local telemetry source integrated
- [x] Embedded HORÚS chat supports general and SOC roles with context reset on role change
- [x] Security-service telemetry uses asynchronous probes, not blocking UI-thread calls
- [ ] Notifications and full settings system integrated
- [ ] Accessibility and keyboard navigation
- [x] Live-build configuration and HDE source/hook staging validation pass in Debian Trixie CI
- [ ] Wayland VM login, scaling, multi-monitor, suspend, and recovery testing
- [ ] Replace temporary XFCE default only after HDE runtime and fallback validation

## Phase 4 — Security platform
- [x] Initial preinstalled SECURITY ARSENAL profiles for SOC, DFIR, host auditing, and authorized AppSec
- [ ] Validate Arsenal package closure and runtime behavior in disposable VM
- [ ] Wazuh/OpenSearch-style centralized SIEM integration design, manager enrollment, and retention model
- [ ] Arsenal catalog with license and compatibility matrix
- [ ] Safe launch profiles and isolated labs
- [ ] ANTSPY prototype and audit/evidence model

## Phase 5 — Advanced modules
- [x] HPM guarded APT frontend with simulated transactions, explicit approval, conservative upgrade, and separately confirmed full-upgrade
- [ ] Signed HARPY repository and Debian VM transaction/rollback validation
- [ ] WINBRIDGE managed Wine prefixes and VM integration
- [x] Initial HORÚS model adapters, general-purpose conversation, selectable SOC mode, safe math, and read-only CLI framework
- [ ] Local model runtime/model-weight provisioning and hardware-aware model selection
- [ ] MITRE ATT&CK/Sigma knowledge retrieval and SIEM connectors
- [ ] Multi-model council, approval broker, audit trail, and benchmark suite
- [ ] PQC integrations

## Phase 6 — Release engineering
- [ ] SBOM, checksums, signing, reproducible build documentation
- [ ] Hardware compatibility matrix
- [ ] Security review and release candidate test report

## Parallel research
Native HARPY kernel research remains independent from the Debian-based first release.
