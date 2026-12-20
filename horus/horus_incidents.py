#!/usr/bin/python3
"""Deterministic, bounded incident aggregation for HORUS AI; analysis only."""
from __future__ import annotations

import hashlib

MAX_FINDINGS = 200
MAX_EVIDENCE_REFS = 500
SEVERITY_ORDER = {"informational": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def build_incidents(correlation_results):
    """Group overlapping findings for the same source IP without asserting causality."""
    if not isinstance(correlation_results, dict):
        raise ValueError("correlation_results deve ser um objeto.")
    findings = []
    for result in correlation_results.values():
        if not isinstance(result, dict):
            continue
        entries = result.get("findings", [])
        if not isinstance(entries, list):
            continue
        findings.extend(item for item in entries if isinstance(item, dict))
    if len(findings) > MAX_FINDINGS:
        findings = findings[:MAX_FINDINGS]

    groups = []
    for finding in findings:
        ip = str(finding.get("source_ip", ""))[:64]
        refs = finding.get("evidence_refs", [])
        if not isinstance(refs, list):
            refs = []
        refs = sorted({str(ref)[:32] for ref in refs if isinstance(ref, (str, int))})[:MAX_EVIDENCE_REFS]
        rule_id = str(finding.get("rule_id", "HORUS-UNKNOWN"))[:80]
        candidate = None
        for group in groups:
            if group["source_ip"] == ip and set(group["evidence_refs"]).intersection(refs):
                candidate = group
                break
        if candidate is None:
            candidate = {"source_ip": ip, "findings": [], "evidence_refs": []}
            groups.append(candidate)
        candidate["findings"].append(finding)
        candidate["evidence_refs"] = sorted(set(candidate["evidence_refs"]).union(refs))[:MAX_EVIDENCE_REFS]

    incidents = []
    for group in groups:
        source_findings = group["findings"]
        rule_ids = sorted({str(item.get("rule_id", "HORUS-UNKNOWN"))[:80] for item in source_findings})
        severities = [str(item.get("severity", "informational")).lower() for item in source_findings]
        severity = max(severities, key=lambda value: SEVERITY_ORDER.get(value, 0))
        confidences = [item.get("confidence") for item in source_findings
                       if isinstance(item.get("confidence"), int) and not isinstance(item.get("confidence"), bool)]
        identity = "|".join([group["source_ip"], *rule_ids, *group["evidence_refs"]])
        incident_id = "HINC-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16].upper()
        incidents.append({
            "incident_id": incident_id,
            "status": "new",
            "title": "Atividade correlacionada requer investigação" if len(source_findings) > 1
                     else str(source_findings[0].get("title", "Finding HORÚS"))[:160],
            "severity": severity if severity in SEVERITY_ORDER else "informational",
            "confidence": max(confidences) if confidences else 0,
            "source_ip": group["source_ip"] or None,
            "finding_count": len(source_findings),
            "rule_ids": rule_ids,
            "evidence_refs": group["evidence_refs"],
            "findings": source_findings,
            "human_review_required": True,
            "execution_authorized": False,
            "limitations": [
                "Agrupamento determinístico por IP de origem e referências de evidência compartilhadas.",
                "Agrupamento não prova causalidade, identidade do agente ou comprometimento.",
                "Estado é apenas um snapshot em memória; não há persistência nem ciclo de vida de incidentes.",
            ],
        })
    incidents.sort(key=lambda item: (-SEVERITY_ORDER[item["severity"]], item["incident_id"]))
    return {
        "engine": "horus_incident_aggregator",
        "incident_count": len(incidents),
        "incidents": incidents,
        "human_review_required": bool(incidents),
        "execution_authorized": False,
        "limitations": ["Somente findings fornecidos são agregados; nenhuma coleta adicional é realizada."],
    }
