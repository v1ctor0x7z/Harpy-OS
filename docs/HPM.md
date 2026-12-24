# HPM — HARPY Package Manager (initial frontend)

## Design boundary

HPM v0.1 is a conservative frontend for Debian's native APT and dpkg ecosystem. It does not create a new package format, add third-party repositories, import signing keys, or implement cryptography. Package authenticity and repository trust remain the responsibility of Debian APT's configured signature verification.

## Read-only commands

```sh
hpm installed
hpm updates
hpm search "network monitor"
hpm info suricata
```

## Package transactions

```sh
hpm install htop
hpm remove htop
hpm upgrade
hpm full-upgrade
``

Every transaction first runs an APT simulation. HPM then displays the requested operation and requires an exact interactive confirmation word (`INSTALL`, `REMOVE`, or `UPGRADE`). The `hpm upgrade` action maps to the conservative APT `apt-get upgrade` command, which does not remove packages to resolve dependencies; packages that cannot be upgraded safely remain held back. The separate `hpm full-upgrade` action maps to `apt-get dist-upgrade`, is explicitly described as potentially removing packages, and requires the distinct confirmation word `FULL-UPGRADE`. The real operation runs through `sudo apt-get`, which may request authentication and can present APT's own confirmation prompt. HPM never accepts arbitrary shell fragments, URLs, local package paths, repository definitions, or command-line options as package names. A transaction is not run from a background service.

## Safety and limitations

- Only Debian package names matching a strict allowlist are accepted for install/remove/info.
- A maximum of 32 package names is accepted per install/remove request.
- Routine `upgrade` never invokes `dist-upgrade`; full dependency transitions require the separate `full-upgrade` command and confirmation.
- The user must review the APT simulation before authorizing.
- APT can run maintainer scripts and alter the operating system; only install trusted packages from repositories whose signing keys and sources have been independently reviewed.
- No custom HARPY repository or signing-key bootstrap is included in this release.
- HPM does not bypass APT signature checks or use `--allow-unauthenticated`.
- Automated unattended updates, rollback, package pinning UI, repository management, and graphical integration are not implemented.

## Validation

```sh
python3 tests/test-hpm.py
```

Tests use a mocked subprocess runner; they never invoke sudo or change installed packages. Runtime validation is still required on a disposable Debian Trixie VM.
