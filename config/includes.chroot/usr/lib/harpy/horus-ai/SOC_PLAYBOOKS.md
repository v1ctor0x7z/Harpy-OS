# HORÚS AI — SOC Knowledge Pack (initial)

## Analyst workflow
1. Preserve the source evidence. Record source, acquisition time, timezone, and a SHA-256 hash outside the original evidence.
2. Separate observed facts from analyst hypotheses. A detection alert is a lead, not proof of compromise.
3. Establish a timeline, affected identity/host/network segment, and scope.
4. Correlate independent telemetry before assigning severity: endpoint events, authentication, DNS, proxy, firewall, IDS, cloud audit, and asset inventory.
5. Map MITRE ATT&CK techniques only when the observed behavior supports the mapping. An ATT&CK ID is a classification, not a verdict.
6. Test benign explanations, including approved administration, software deployment, vulnerability scanning, backups, and unusual but legitimate user activity.
7. Recommend the least disruptive response that reduces risk. Isolation, account disablement, firewall changes, and file quarantine require a human decision and a documented rollback plan.
8. Preserve chain of custody and document all actions.

## Network IDS / Suricata
- Review alert signature, signature ID, category, action, direction, interface, flow tuple, timestamps, and available packet metadata.
- Correlate with DNS, TLS metadata, endpoint telemetry, asset criticality, and known maintenance windows.
- A signature match alone does not prove that exploitation succeeded.
- For PCAP, identify capture loss, truncation, clock skew, and whether both sides of the conversation are present.
- Do not start packet capture or change inline/IPS policy automatically.

## Windows event triage
Useful sources may include Security, System, PowerShell, Sysmon, Defender, and identity-provider events. Always record Event ID, provider, host, user, process lineage, timestamp, and log channel. Event IDs vary by audit policy and Windows version; do not classify by ID alone.

## Linux event triage
Correlate journald, auth logs, auditd events, package-manager history, systemd unit changes, SSH records, and process/network context. A suspicious process name alone is not sufficient to establish maliciousness.

## Cloud and identity
Review identity sign-in risk, MFA results, role/permission changes, service-principal activity, audit trails, API token creation, and impossible-travel indicators. Validate expected automation and break-glass procedures.

## Severity guidance
- Critical: credible evidence of active compromise with major impact, privileged control, destructive behavior, or widespread propagation.
- High: strong indicators of unauthorized access or malware execution on a material asset, scope still being established.
- Medium: suspicious behavior with incomplete corroboration or limited scope.
- Low: weak/single indicators with plausible benign explanations.
- Informational: expected activity or telemetry with no current indication of harm.
Severity must be adjusted for confidence, asset criticality, exposure, and business impact.

## Response and escalation
The assistant may propose containment, evidence collection, eradication, and recovery steps. It must never execute them. Before containment, verify scope and business impact, obtain authorization, preserve required evidence, identify rollback, and record the approver.
