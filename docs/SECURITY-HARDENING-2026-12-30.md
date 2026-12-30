# HARPY OS — Security hardening intake (2026-12-30)

This change set is scoped to three independently reviewable hardening defects found in the current `main` source.

## Changes

### HORÚS configuration storage
- Writes the per-user provider configuration through a private temporary file and atomic rename.
- Applies mode `0600` to the resulting configuration even when a previous file had broader permissions.
- Applies mode `0700` to the configuration directory.
- Rejects symlinked path components and non-regular destinations; the implementation uses a directory file descriptor and does not follow a final-component symlink.

### HPM command deadlines
- Adds a 120-second default deadline for read-only commands.
- Bounds both APT simulation and approved transaction commands to 1,800 seconds.
- Passes the deadline to the subprocess runner and reports timeout with exit code `124`.

### nftables ownership
- Removes the global `flush ruleset`.
- Replaces only `table inet harpy_filter` using nftables' idempotent `destroy table` operation.
- Adds static regression checks against reintroducing a global flush.

## Regression coverage

The change adds tests for:
- HORÚS refusing file and directory symlinks without modifying their targets;
- HORÚS replacing an existing permissive config with a private `0600` file;
- HPM passing timeouts to subprocesses and mapping timeout expiration to exit code `124`;
- HPM applying the longer deadline to both simulation and approved transaction.

The existing test suite also compares source modules with their Live ISO overlay copies. Both pairs remain synchronized.

## Validation boundary

This document records intended changes and test coverage. GitHub Actions is the authoritative execution environment for Debian Trixie package resolution, nftables parsing, Qt compilation, HDE smoke testing, and Live-build staging. No successful ISO build, VM boot, Secure Boot run, disk installation, or LUKS recovery is claimed by this change set.
