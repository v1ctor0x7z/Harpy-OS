# WINBRIDGE — Windows application compatibility

## Goal

WINBRIDGE provides a controlled path for using Windows applications on HARPY OS.
Wine is the primary compatibility runtime. QEMU/KVM is the optional route for
applications that require a complete Windows guest. The project does not promise
universal compatibility.

## Initial foundation

- Read-only PE candidate inspection using the MZ signature and SHA-256 digest.
- Per-application Wine prefix directories with restrictive user-only permissions.
- Runtime discovery for Wine, wineboot, Winetricks, QEMU and /dev/kvm.
- Explicit confirmation required before launching an executable.
- Process invocation uses argument arrays, never a shell command string.
- No automatic download or execution of installers, DLLs, scripts or dependencies.

## Security and isolation boundaries

A Wine prefix separates application configuration and registry state. It is NOT a
security sandbox: Wine processes run with the user's host permissions and may access
host files and devices. Do not run unknown executables on a sensitive host. A future
sandbox integration must use a separately reviewed confinement mechanism and must
not describe prefix isolation as containment.

Inspection is metadata only. An MZ signature is not proof that a file is benign,
valid, signed, or even a complete PE image. WINBRIDGE does not claim malware detection.
Users must review the source and consent to execution.

## Planned phases

1. **Foundation:** CLI, PE metadata/hash inspection, Wine runtime discovery, per-app
   prefixes, explicit execution confirmation, and automated tests.
2. **Desktop integration:** HDE file-manager association, right-click actions, install
   wizard, application metadata and launchers.
3. **Dependency management:** curated Debian packages and documented Winetricks
   recipes; no silent dependency downloads.
4. **Advanced compatibility:** optional QEMU/KVM Windows VM profiles for software
   that Wine cannot support, with user-supplied Windows installation media and license.
5. **Validation:** package/dependency closure in Debian Trixie, disposable-VM runtime
   tests, HDE interaction, graphics/audio/USB checks and resource measurements.

## Current limitations

- No HDE/file-manager integration yet.
- No automatic installer workflow or application catalog.
- No Winetricks automation or third-party DLL acquisition.
- No QEMU VM creation or Windows guest provisioning yet.
- No sandbox claim and no malware verdict.
- Runtime behavior has not been validated on a built HARPY OS ISO or physical hardware.

## CLI

- `winbridge status`
- `winbridge inspect /path/to/program.exe`
- `winbridge prefix-create /path/to/program.exe`
- `winbridge run /path/to/program.exe --confirm-run`

The run command must only be used after the user has reviewed the file and accepts
the risk of running it under their own account.


## Validation record — 2026-12-23

The WINBRIDGE compatibility source tests and its shared ANTSPY dependency
checks passed on commit `92638cbf78a01164ea5286dc9774ff605f89dca6`:
[HARPY CORE and INSTALLER workflow 51227567083](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51227567083).
The run passed shell syntax, CORE, INSTALLER, HDE, Security Arsenal, HORÚS,
ANTSPY, WINBRIDGE, Debian Trixie package/dependency validation,
Calamares YAML and nftables checks.

This is source/configuration validation, not proof that Windows programs run
correctly. Wine prefix lifecycle, actual application compatibility, user
permissions, host-file exposure, graphics/audio/USB behavior, HDE integration,
and QEMU/KVM guest workflows remain unvalidated in a disposable VM.
