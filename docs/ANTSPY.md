# ANTSPY — Local Endpoint Visibility (initial implementation)

## Scope

ANTSPY v0.1 is an **opt-in, local-only, read-only** endpoint inventory for HARPY OS. It provides a small foundation for system visibility and evidence handling without running a persistent background agent.

It currently records:
- hostname, kernel release, and architecture;
- uptime, load average, memory totals/availability, and process count;
- network interface names and operational state (not MAC or IP addresses);
- counts of listening TCP sockets and bound UDP sockets (not endpoints or payloads).

It deliberately does **not** collect process command lines, file contents, credentials, packet payloads, browser data, or user activity. It does not transmit telemetry, contact a remote service, run scans, kill processes, quarantine files, change firewall rules, or modify system configuration.

## Bounded foreground monitoring

```sh
antspy monitor --interval 60 --duration 3600
```

Monitoring runs only in the foreground after the exact `MONITOR` confirmation. It is bounded to a maximum duration of 24 hours and at most 100 snapshots in the selected evidence directory, stores evidence under the user's local state directory with owner-only permissions, and can be stopped with Ctrl+C. When the directory reaches its cap, ANTSPY refuses new sessions instead of silently deleting evidence; the operator must archive or remove old snapshots explicitly. It does not install a daemon, enable a timer, or transmit telemetry.

## Commands

```sh
antspy status
antspy monitor --interval 60 --duration 3600
antspy snapshot --output "$HOME/antspy-evidence-$(date -u +%Y%m%dT%H%M%SZ).json"
antspy verify "$HOME/antspy-evidence-YYYYMMDDTHHMMSSZ.json"
```

A snapshot is created only when the operator explicitly requests it. The JSON file and its `.sha256` sidecar are created with owner-only permissions and exclusive creation; an existing path is never overwritten. Verification fails closed if the file or sidecar is absent, malformed, too large, or modified.

The SHA-256 sidecar detects accidental or unauthorized changes relative to the stored digest. It is **not** a digital signature, does not establish who created the file, and does not protect against an attacker who can replace both files. For stronger chain of custody, export evidence to independently controlled, access-restricted storage and sign it with a separately managed key.

## Security and privacy boundaries

- No daemon or timer is enabled by this module.
- No root privileges are required for the current inventory.
- Evidence remains on the path selected by the operator.
- Collection is intentionally low-detail; it is not an EDR, antivirus, SIEM, or forensic acquisition suite.
- The operator must obtain authorization before collecting or retaining telemetry from systems or users they do not own or administer.

## Validation

Run:

```sh
python3 tests/test-antspy.py
```

Tests use synthetic `/proc` and `/sys` fixtures and do not inspect the developer host. Runtime validation on a disposable Debian Trixie VM remains required.
