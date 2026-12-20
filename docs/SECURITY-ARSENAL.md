# HARPY SECURITY ARSENAL

The initial HARPY SECURITY ARSENAL is a curated, preinstalled defensive toolkit for SOC operations, network visibility, incident response, digital forensics, malware triage, host auditing, and authorized application assessment.

It is built from Debian 13 Trixie packages. HARPY does not add Kali Linux or BlackArch repositories. This keeps APT dependency resolution inside the supported Debian base and avoids mixing distribution packages.

## Included profiles

### SOC and network visibility
- **Suricata + suricata-update:** network IDS engine and rule management.
- **Wireshark / TShark / tcpdump:** packet inspection, PCAP review, and capture.
- **netsniff-ng / ngrep / p0f / arpwatch:** network troubleshooting and visibility.
- **Nmap / fping / nfdump / whois:** asset inventory, reachability, flow review, and registration context.
- **rsyslog / logwatch:** local log collection and review.

Suricata is installed but sensor activation is not forced at boot. The correct capture interface, HOME_NET, ruleset, and operating mode depend on the network being monitored. Start and tune a sensor intentionally; inline IPS is not enabled by default.

### DFIR and malware/file triage
- **Sleuth Kit, EWF tools, dc3dd, Foremost, TestDisk:** evidence acquisition support, filesystem examination, and recovery workflows.
- **YARA:** pattern-based file and malware-family classification.
- **ClamAV + FreshClam:** file scanning and signature updates.
- **Binwalk / ExifTool:** firmware, binary, and metadata inspection.

Evidence is not automatically altered, quarantined, or deleted by the HARPY launcher. For forensic work, acquire a verified image, preserve the original, record hashes, and analyze a working copy. Do not run recovery or write-capable tools against original evidence media.

### Host hardening and audit
- **Lynis:** local security configuration audit.
- **AIDE / debsums:** file integrity and package-file verification.
- **rkhunter / chkrootkit:** rootkit indicator checks (not proof of compromise or cleanliness).
- **Debsecan / needrestart:** Debian security issue and restart-awareness checks.
- **Fail2ban:** service-level abuse mitigation; configure jails to match the host before relying on it.

### Authorized application assessment
- **Nikto, SQLMap, DIRB, WhatWeb:** web asset and application assessment.

These utilities are installed for controlled assessments of systems the operator owns or is explicitly authorized to test. They are not run automatically and must not be pointed at third-party targets without permission.

## User entry point

Open **HARPY Security Arsenal** from the desktop applications menu, or use:

```bash
harpy-arsenal
harpy-arsenal status
harpy-arsenal soc
harpy-arsenal scan-file /path/to/file-or-folder
harpy-arsenal audit-host
harpy-arsenal update-rules
harpy-arsenal suricata-test
```

The file scanner uses ClamAV without automatic deletion or quarantine. The host audit invokes Lynis with sudo. Rule update invokes `suricata-update`. Live packet capture remains a deliberate manual action because it can collect private data and use CPU/disk resources.

## SIEM / centralized SOC boundary

A local workstation with sensors and analysis tools is not, by itself, a complete centralized SOC. A production SOC also needs log ingestion, identity and access control, time synchronization, retention, detection content, alert routing, case management, backups, and a monitored server.

Wazuh agent, OpenSearch Security Analytics, and similar manager/collector stacks are not silently enabled as if a server were already present. They require a separately deployed manager/cluster, enrollment, trust material, storage sizing, and a data-retention policy. The future integration must use official vendor packages and signature/checksum validation, with explicit manager enrollment.

## Deliberately not in the default image

The supplied Kali/BlackArch catalog is a useful reference list, not an install manifest. The catalog includes duplicates, stale or platform-specific tools, heavy frameworks, tools with separate licensing requirements, credential collection utilities, phishing kits, exploit/payload frameworks, and command-and-control components.

Those are not appropriate as an always-on, preinstalled default. Future isolated lab profiles can be reviewed individually for purpose, provenance, licensing, compatibility, network isolation, and safe launch behavior. Commercial tools such as Burp Suite also require their own license and are not bundled.

## Validation gates

The package names and dependency closure are checked in Debian Trixie CI from every `*.list.chroot` manifest. Static tests also verify that the desktop entry and launcher are staged. This does not yet prove every tool's end-to-end behavior on physical hardware or that the SOC ruleset is tuned for a specific network.

A release candidate must also validate:
- Suricata configuration and rule refresh on a clean installed VM.
- PCAP opening and packet capture permissions.
- ClamAV database update and file-scan workflow.
- Forensic hashing and read-only analysis against test images.
- Lynis/AIDE baseline initialization and report handling.
- Resource use at idle and under sensor load.
