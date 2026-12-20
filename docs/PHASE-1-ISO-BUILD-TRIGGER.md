# Phase 1 ISO build trigger

This marker intentionally triggers the isolated Debian Trixie ISO build workflow from the development branch. It does not grant the workflow access to host disks.

After the build starts, this file is changed only when a deliberate rebuild is required. The resulting ISO remains experimental until it passes disposable-VM boot and runtime tests.

Trigger revision: HARPY CORE source/CI sign-off after commit 32ff55cf4af81365f77f7287abcff0e02fcf006a.
