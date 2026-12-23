# ANTSPY — endpoint visibility and privacy

ANTSPY is the local-first monitoring and privacy component of HARPY OS.

## Initial foundation (0.1.0)

- Read-only process inventory from `/proc`; command-line arguments are deliberately not collected.
- Read-only socket metadata via `ss -tunap`; ANTSPY does not probe remote hosts or open connections.
- Telemetry service candidates are labeled as candidates, never as proof of malicious activity.
- Local snapshots are stored under `~/.local/state/antspy` with restrictive directory/file permissions.
- Event records and the separate audit ledger use SHA-256 hash chains.
- The terminal dashboard and Zenity graphical panel provide process, network, telemetry, and integrity views.
- The desktop launcher opens a graphical menu; the cleanup confirmation has a dedicated **“Limpar logs”** button.

## Log retention and the “Limpar logs” control

The dashboard's cleanup control applies only to ANTSPY's own event store (`events.jsonl`), and only to records older than the selected retention period. It does not modify systemd journal, auditd, authentication logs, application logs, third-party security logs, or user evidence files.

Cleanup requires the operator to type `LIMPAR`. The action is recorded in a separate hash-chained audit ledger (`audit.jsonl`), which this cleanup feature never purges. The ledger records the retention period, number of removed/remaining ANTSPY event records, and confirms that system logs were not touched.

Examples:

```bash
antspy dashboard
antspy-gui
antspy status
antspy processes
antspy network
antspy telemetry
antspy collect
antspy verify all
antspy purge --older-than-days 90 --confirm
```

## Security boundaries

- No remote telemetry upload; no cloud dependency.
- No automatic process termination, firewall changes, file quarantine, or host isolation.
- No collection of process command-line arguments or environment variables.
- No modification/deletion of system logs or external evidence.
- Process and service names are context only; findings require human validation.
- ANTSPY is a visibility foundation, not yet a complete EDR or SIEM.

## Planned next increments

1. Privacy inventory and explicit per-source collection policy.
2. File integrity monitoring with baseline management.
3. Structured alert scoring and HORÚS AI read-only triage integration.
4. Human-approved response actions with pre-action audit and rollback guidance.
5. Resource limits, rotation, and tests in a disposable Debian Trixie VM.


## Validation record — 2026-12-23

The repaired endpoint-integration check and Debian package-list formatting
passed on commit `247b6a5be98ac6bd85a0574cff407f3de97043ab`:
[HARPY CORE and INSTALLER workflow 51227560518](https://github.com/v1ctor0x7z/Harpy-OS/actions/runs/51227560518).
The same run passed shell syntax, CORE, INSTALLER, HDE, Security Arsenal,
HORÚS source tests, ANTSPY endpoint tests, Debian Trixie package/dependency
validation, Calamares YAML and nftables checks.

This confirms source and package-manifest integration only. Process/network
visibility, retention cleanup and the event/audit store still require runtime
validation in a disposable Debian VM, resource/retention testing, and review
before any EDR/SIEM or automated-response claim.
