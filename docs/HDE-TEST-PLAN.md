# HARPY HDE — Test Plan

## Automated source checks

Run:

    bash tests/test-harpy-hde.sh

The combined GitHub Actions workflow checks HDE source and dependencies in Debian Trixie, compiles and installs the Qt 6 application, opens the QML scene with Qt's offscreen platform plugin, runs the short smoke-test mode, and validates live-build configuration staging (including HDE sources and hooks).

## Build and installation checks

1. Run: bash scripts/configure-live-build.sh trixie
2. Confirm build/config/includes.chroot/usr/src/harpy-hde contains the complete HDE source tree.
3. Run a clean live-build build in a disposable Debian 13 environment.
4. Confirm the 0300-harpy-hde-build.hook.chroot compiles and installs /usr/bin/harpy-hde.
5. Confirm temporary CMake/compiler development packages are removed while Qt runtime, QML, Wayland, Labwc, and application packages remain available.

## Wayland VM checks

- Boot a generated ISO in a disposable UEFI VM.
- Keep the XFCE recovery session available.
- Select the HARPY HDE session only after the display manager exposes it.
- Confirm Labwc starts and launches the HDE shell.
- Verify correct rendering at 1280x720, 1920x1080, and a scaled HiDPI mode.
- Verify keyboard focus, launcher search, dock controls, tooltips, and window/session recovery.
- Launch Foot, Thunar, htop, NetworkManager editor, and the HARPY status/security views.
- Confirm each failed or missing application produces a visible message rather than executing a fallback shell command.

## Telemetry checks

- Compare CPU, RAM, disk, and uptime with independent system tools.
- Stop nftables/AppArmor in a disposable VM only, then confirm the matching state indicator changes to inactive; re-enable them afterwards.
- Confirm the UI never labels a service as protected merely because the HDE is open.
- Confirm no metric is represented as live until it is sourced from the running system.

## Release gate

The HDE must not become the default desktop until clean ISO build, Wayland login, fallback login, display and input testing, and a complete VM session test are recorded. A successful compile or static CI pass is not evidence of a working desktop session.
