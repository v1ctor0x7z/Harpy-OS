# HORÚS AI — Local SOC telemetry collector

The first local telemetry connector milestone provides bounded, read-only collection from journald, authentication logs (`/var/log/auth.log` or `/var/log/secure`), and Suricata EVE (`/var/log/suricata/eve.json`).

Run `horus telemetry`, `horus telemetry --source journal --limit 100`, or `horus telemetry --source suricata`.

The collector never accepts a command, executable path, host, or arbitrary file path from the user. It does not invoke a shell, scan networks, change policy, or execute response actions. Missing sources and permission errors are reported. Output is bounded and common secret patterns are redacted best-effort.

This is a local snapshot collector, not continuous monitoring, a SIEM, EDR, or an incident-detection guarantee. Next milestones are authenticated source connectors, normalized timestamps/host identity, correlation and alerting, a supervised monitor service, and a separately reviewed approval-gated response executor. Cloud inference remains governed by existing opt-in.
