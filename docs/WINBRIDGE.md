# HARPY WINBRIDGE — optional Windows application compatibility

## Scope

WINBRIDGE v0.1 is a conservative launcher for Wine. It is optional and does not install Wine into the default ISO. Wine is not listed in any active `config/package-lists/*.list.chroot` manifest and is therefore excluded from the default ISO. The operator installs the Debian Wine package explicitly through HPM after reviewing APT's simulated transaction.

## Commands

```sh
harpy-winbridge status
hpm install wine
harpy-winbridge init
harpy-winbridge config
harpy-winbridge run "$HOME/Downloads/example.exe"
```

The first prefix is dedicated to HARPY WINBRIDGE under `~/.local/share/harpy/winbridge/default`, with owner-only directory permissions. Creating it requires typing `CREATE`. Running an executable requires typing `RUN`. Existing non-empty prefixes are never overwritten by `init`.

## Security boundaries

A dedicated Wine prefix separates Wine configuration, registry, and installed Windows application state from other Wine prefixes. **It is not a security sandbox.** Wine programs run as the current Linux user and may access that user's files, devices, and network. Do not run unknown executables or assume that a separate prefix makes malware safe. For untrusted applications, use a disposable virtual machine with restricted networking and no shared host folders.

WINBRIDGE never invokes a shell, never runs as root, and never executes a file without an explicit interactive confirmation. It accepts only existing `.exe` files. No Windows license, application, or proprietary runtime is bundled.

## Limitations

- Wine compatibility varies by application and hardware.
- Anti-cheat, kernel drivers, DRM, Microsoft Store apps, and some modern Windows applications may not work.
- This is not a replacement for Windows or a full Windows VM.
- Wine and optional winetricks dependencies are not installed by default; the user controls package installation.

## Validation

```sh
python3 tests/test-winbridge.py
```

Tests use a mocked process runner and synthetic files. They do not invoke Wine or execute Windows binaries. Real application compatibility must be tested individually in a disposable environment.
