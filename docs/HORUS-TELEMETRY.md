# HORÚS AI — Local SOC telemetry and incident aggregation

The local telemetry connector provides bounded, read-only collection from journald, authentication logs (`/var/log/auth.log` or `/var/log/secure`), and Suricata EVE (`/var/log/suricata/eve.json`).

Run `horus telemetry`, `horus telemetry --source journal --limit 100`, or `horus telemetry --source suricata`.

The collector never accepts a command, executable path, host, or arbitrary file path from the user. It does not invoke a shell, scan networks, change policy, or execute response actions. Missing sources and permission errors are reported. Output is bounded and common secret patterns are redacted best-effort.

## Deterministic correlation

The collector attaches leads for repeated authentication failures: at least five failed logins from one validated source IP within ten minutes produces a medium-severity finding; ten or more is high, and twenty or more is critical. A second rule correlates at least three observed authentication failures with a Suricata alert sharing the source IP inside a fifteen-minute window. Findings include evidence references, rationale, severity, confidence, and false-positive checks. These are investigative leads, not proof of brute force, causality, or compromise.

Only explicitly observed, timezone-aware ISO timestamps are eligible for time correlation. Collector-generated fallback timestamps are excluded. Traditional syslog auth.log lines without a year and timezone remain available as evidence but are not used for time correlation. ISO-prefixed auth records can participate in cross-source correlation.

## Incident aggregation

The incident aggregator combines findings only when they share a validated source-IP field and at least one evidence reference. It produces a deterministic incident identifier, preserves the source findings and evidence references, selects the highest input severity, and requires human review. It does not infer attribution, create response authorization, persist incident state, or execute containment. Its output is a snapshot for downstream display and analyst review.

This is a local snapshot collector, not continuous monitoring, a SIEM, EDR, or an incident-detection guarantee. Continuous monitoring, durable incident lifecycle, authenticated source connectors, normalized host identity, and a separately reviewed approval-gated response executor remain future milestones. Cloud inference remains governed by existing opt-in.
