#!/usr/bin/python3
"""Bounded deterministic joins for HORUS investigative context."""
from __future__ import annotations

import ipaddress
import re

MAX_INCIDENTS = 50
MAX_MATCHES = 100
IP_TOKEN = re.compile(r"(?<![A-Za-z0-9_.:])(?:[0-9]{1,3}(?:\.[0-9]{1,3}){3}|[0-9A-Fa-f:]{3,39})(?![A-Za-z0-9_.:])")


def _observed_ips(text: str, entries: list[dict]) -> list[dict]:
    found = {}
    lines = text.splitlines()
    for entry in entries:
        line_number = entry.get("line_number")
        source_id = entry.get("source_id")
        if not isinstance(line_number, int) or not 1 <= line_number <= len(lines):
            continue
        line = lines[line_number - 1]
        if not isinstance(source_id, str) or not re.fullmatch(r"E[0-9]{3}", source_id):
            continue
        for match in IP_TOKEN.finditer(line):
            try:
                value = str(ipaddress.ip_address(match.group(0)))
            except ValueError:
                continue
            found.setdefault(value, set()).add(source_id)
    return [{"observable_type": "ip", "value": value,
             "evidence_refs": sorted(refs)}
            for value, refs in sorted(found.items())][:MAX_MATCHES]


def build_investigative_context(evidence: str, incident_result: dict,
                                recurrence_result: dict) -> dict:
    """Join only exact IPs explicitly present in supplied evidence and stored incidents."""
    if not isinstance(evidence, str) or not evidence.strip():
        raise ValueError("evidence must be non-empty text")
    if not isinstance(incident_result, dict) or not isinstance(recurrence_result, dict):
        raise TypeError("incident and recurrence snapshots must be dictionaries")
    from horus_forensics import build_evidence_manifest
    forensic = build_evidence_manifest(evidence)
    observed = _observed_ips(evidence, forensic["entries"])
    observed_values = {item["value"] for item in observed}
    incidents = incident_result.get("incidents", [])
    if not isinstance(incidents, list):
        incidents = []
    matches = []
    stored_ioc_context = []
    for incident in incidents[:MAX_INCIDENTS]:
        if not isinstance(incident, dict):
            continue
        incident_ip = incident.get("source_ip")
        if not isinstance(incident_ip, str):
            continue
        try:
            normalized_ip = str(ipaddress.ip_address(incident_ip))
        except ValueError:
            continue
        if normalized_ip not in observed_values:
            continue
        refs = next((item["evidence_refs"] for item in observed
                     if item["value"] == normalized_ip), [])
        matches.append({
            "incident_id": str(incident.get("incident_id", ""))[:64],
            "source_ip": normalized_ip,
            "evidence_refs": refs,
            "match_basis": "exact_ip_observed_in_operator_evidence_and_persisted_incident",
        })
        payload = incident.get("payload")
        findings = payload.get("findings", []) if isinstance(payload, dict) else []
        for finding in findings[:100] if isinstance(findings, list) else []:
            if not isinstance(finding, dict):
                continue
            if (finding.get("indicator_type") == "ip"
                    and finding.get("observed_field") == "src_ip"
                    and isinstance(finding.get("indicator"), str)):
                try:
                    finding_ip = str(ipaddress.ip_address(finding["indicator"]))
                except ValueError:
                    continue
                if finding_ip != normalized_ip:
                    continue
                stored_ioc_context.append({
                    "incident_id": str(incident.get("incident_id", ""))[:64],
                    "source_ip": normalized_ip,
                    "indicator": finding_ip,
                    "finding_ref": str(finding.get("rule_id", "stored_ioc"))[:80],
                    "event_ref": str(finding.get("event_ref", ""))[:32],
                    "evidence_refs": refs,
                    "match_basis": "exact_ip_ioc_observed_in_src_ip",
                })
    recurrence = recurrence_result.get("findings", [])
    recurrence_matches = []
    for item in recurrence[:100] if isinstance(recurrence, list) else []:
        if not isinstance(item, dict) or item.get("source_ip") not in observed_values:
            continue
        recurrence_matches.append({
            "rule_id": str(item.get("rule_id", ""))[:80],
            "source_ip": item["source_ip"],
            "occurrence_count": item.get("occurrence_count"),
            "evidence_refs": next((entry["evidence_refs"] for entry in observed
                                   if entry["value"] == item["source_ip"]), []),
        })
    return {
        "forensic_manifest": forensic["manifest"],
        "observed_indicators": observed,
        "incident_matches": matches[:MAX_MATCHES],
        "recurrence_matches": recurrence_matches[:MAX_MATCHES],
        "stored_ioc_context": stored_ioc_context[:MAX_MATCHES],
        "data_scope": "Evidence text supplied by the operator plus bounded persisted incident and recurrence snapshots; no new telemetry or network lookup.",
        "correlation_limits": [
            "Only exact validated IP equality is joined.",
            "An overlap does not prove causality, compromise, attribution, or that the IP was malicious.",
            "Stored IOC context is reported only when explicitly labelled in the persisted finding.",
            "Forensic hashes identify supplied text but do not verify acquisition authenticity or chain of custody.",
        ],
        "human_review_required": True,
        "execution_authorized": False,
    }
