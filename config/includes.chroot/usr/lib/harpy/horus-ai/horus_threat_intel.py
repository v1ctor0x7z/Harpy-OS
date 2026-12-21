#!/usr/bin/python3
"""Offline, bounded IOC normalization and exact-match engine for HORUS AI."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re
from datetime import datetime, timezone

MAX_FEED_BYTES = 2_000_000
MAX_INDICATORS = 10_000
MAX_EVENTS = 500
MAX_EVENT_MESSAGE_CHARS = 32_768
MAX_EVIDENCE_REFS = 500
MAX_REFERENCE = 512
DOMAIN_RE = re.compile(r"(?=.{1,253}$)(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?)(?:\.(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?))*\.?$")


def _aware_time(value, field):
    if not isinstance(value, str) or not value:
        raise ValueError(f"{field} deve ser timestamp ISO-8601 com fuso.")
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError(f"{field} inválido.") from exc
    if parsed.tzinfo is None:
        raise ValueError(f"{field} deve conter fuso horário.")
    return parsed.astimezone(timezone.utc)


def _normalize_domain(value):
    if not isinstance(value, str):
        raise ValueError("Domínio inválido.")
    value = value.strip().rstrip(".")
    try:
        normalized = value.encode("idna").decode("ascii").lower()
    except UnicodeError as exc:
        raise ValueError("Domínio IDNA inválido.") from exc
    if not DOMAIN_RE.fullmatch(normalized) or "." not in normalized:
        raise ValueError("Domínio inválido.")
    return normalized


def normalize_indicator(kind, value):
    if kind in {"ipv4", "ipv6", "ip"}:
        try:
            address = ipaddress.ip_address(value)
        except (ValueError, TypeError) as exc:
            raise ValueError("Endereço IP inválido.") from exc
        if kind == "ipv4" and address.version != 4 or kind == "ipv6" and address.version != 6:
            raise ValueError("Família do endereço IP incompatível.")
        return str(address)
    if kind == "domain":
        return _normalize_domain(value)
    if kind == "sha256":
        if not isinstance(value, str) or not re.fullmatch(r"[A-Fa-f0-9]{64}", value):
            raise ValueError("SHA-256 deve conter exatamente 64 caracteres hexadecimais.")
        return value.lower()
    raise ValueError("Tipo de indicador não suportado.")


def load_feed(feed, *, now=None):
    """Validate an already supplied JSON feed; performs no network access."""
    if isinstance(feed, (bytes, bytearray)):
        if len(feed) > MAX_FEED_BYTES:
            raise ValueError("Feed excede o limite de tamanho.")
        try:
            feed = feed.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("Feed deve ser UTF-8.") from exc
    if isinstance(feed, str):
        if len(feed.encode("utf-8")) > MAX_FEED_BYTES:
            raise ValueError("Feed excede o limite de tamanho.")
        try:
            feed = json.loads(feed)
        except json.JSONDecodeError as exc:
            raise ValueError("Feed JSON inválido.") from exc
    if not isinstance(feed, dict) or not isinstance(feed.get("indicators"), list):
        raise ValueError("Feed deve ser objeto JSON com lista indicators.")
    if len(feed["indicators"]) > MAX_INDICATORS:
        raise ValueError("Feed excede o limite de indicadores.")
    feed_name = feed.get("feed_name", "unnamed")
    source = feed.get("source", "unspecified")
    if not isinstance(feed_name, str) or not 1 <= len(feed_name) <= 128:
        raise ValueError("feed_name inválido.")
    if not isinstance(source, str) or not 1 <= len(source) <= 256:
        raise ValueError("source inválida.")
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("now deve conter fuso horário.")
    current = current.astimezone(timezone.utc)
    normalized = {}
    for index, raw in enumerate(feed["indicators"]):
        if not isinstance(raw, dict):
            raise ValueError(f"Indicador {index} inválido.")
        kind = raw.get("type")
        value = normalize_indicator(kind, raw.get("value"))
        confidence = raw.get("confidence", 50)
        if not isinstance(confidence, int) or isinstance(confidence, bool) or not 0 <= confidence <= 100:
            raise ValueError(f"confidence inválida no indicador {index}.")
        expires = _aware_time(raw["expires_at"], "expires_at") if raw.get("expires_at") else None
        first_seen = _aware_time(raw["first_seen"], "first_seen") if raw.get("first_seen") else None
        last_seen = _aware_time(raw["last_seen"], "last_seen") if raw.get("last_seen") else None
        reference = raw.get("reference", "")
        if not isinstance(reference, str) or len(reference) > MAX_REFERENCE:
            raise ValueError(f"reference inválida no indicador {index}.")
        if expires and expires <= current:
            continue
        item = {
            "type": "ip" if kind in {"ip", "ipv4", "ipv6"} else kind,
            "value": value, "confidence": confidence,
            "feed_name": feed_name, "source": source,
            "reference": reference,
            "expires_at": expires.isoformat() if expires else None,
            "first_seen": first_seen.isoformat() if first_seen else None,
            "last_seen": last_seen.isoformat() if last_seen else None,
        }
        normalized[(item["type"], value)] = item
    return {"engine": "horus_offline_threat_intel", "feed_name": feed_name,
            "source": source, "indicator_count": len(normalized),
            "indicators": list(normalized.values()), "network_access": False,
            "execution_authorized": False}


def _event_observables(event):
    """Extract only exact observables from structured Suricata JSON events."""
    if not isinstance(event, dict) or event.get("source") != "suricata":
        return []
    message = event.get("message")
    if not isinstance(message, str) or len(message) > MAX_EVENT_MESSAGE_CHARS:
        return []
    try:
        record = json.loads(message)
    except (TypeError, json.JSONDecodeError):
        return []
    if not isinstance(record, dict):
        return []
    values = []
    for field in ("src_ip", "dest_ip"):
        if record.get(field):
            values.append(("ip", record[field], field))
    for section, field in (("dns", "rrname"), ("http", "hostname"), ("tls", "sni")):
        data = record.get(section)
        if isinstance(data, dict) and data.get(field):
            values.append(("domain", data[field], f"{section}.{field}"))
    fileinfo = record.get("fileinfo")
    if isinstance(fileinfo, dict):
        hashes = fileinfo.get("sha256")
        if hashes:
            values.append(("sha256", hashes, "fileinfo.sha256"))
    return values


def match_events(events, intelligence):
    """Match structured observed telemetry to loaded indicators; never blocks or remediates."""
    if not isinstance(events, list):
        raise ValueError("events deve ser uma lista.")
    if not isinstance(intelligence, dict) or not isinstance(intelligence.get("indicators"), list):
        raise ValueError("intelligence inválida.")
    raw_indicators = intelligence["indicators"]
    if len(raw_indicators) > MAX_INDICATORS:
        raise ValueError("intelligence excede o limite de indicadores.")
    lookup = {}
    for item in raw_indicators:
        if not isinstance(item, dict):
            raise ValueError("intelligence contém indicador inválido.")
        kind = item.get("type")
        value = normalize_indicator(kind, item.get("value"))
        lookup[(kind, value)] = item
    findings = []
    for index, event in enumerate(events[:MAX_EVENTS]):
        for kind, raw_value, field in _event_observables(event):
            try:
                value = normalize_indicator(kind, raw_value)
            except ValueError:
                continue
            indicator = lookup.get((kind, value))
            if not indicator:
                continue
            findings.append({
                "rule_id": "HORUS-IOC-001",
                "title": "Indicador de ameaça conhecido observado na telemetria",
                "indicator_type": kind, "indicator": value,
                "confidence": indicator.get("confidence", 50),
                "feed_name": indicator.get("feed_name", "unknown"),
                "feed_source": indicator.get("source", "unknown"),
                "reference": indicator.get("reference", ""),
                "event_ref": f"E{index + 1:04d}",
                "observed_field": field,
                "event_timestamp": event.get("timestamp") if event.get("timestamp_observed") is True else None,
                "human_review_required": True,
                "execution_authorized": False,
            })
    return {"engine": "horus_offline_threat_intel", "finding_count": len(findings),
            "findings": findings, "network_access": False,
            "execution_authorized": False,
            "limitations": [
                "Correspondência exata não comprova atividade maliciosa nem comprometimento.",
                "Somente campos estruturados de eventos Suricata são examinados.",
                "Feeds são fornecidos pelo operador; atualização e confiabilidade da fonte não são presumidas.",
                "Nenhum bloqueio, contenção, consulta externa ou execução é realizado.",
            ]}


def correlate_ioc_with_auth_hunt(hunt_result, ioc_result):
    """Attach only same-source-IP Suricata IOC hits already in a hunt's evidence."""
    if not isinstance(hunt_result, dict) or not isinstance(hunt_result.get("findings"), list):
        raise ValueError("hunt_result inválido.")
    if not isinstance(ioc_result, dict) or not isinstance(ioc_result.get("findings"), list):
        raise ValueError("ioc_result inválido.")
    enriched = []
    for raw in hunt_result["findings"][:MAX_EVENTS]:
        if not isinstance(raw, dict):
            continue
        finding = dict(raw)
        source_ip = finding.get("source_ip")
        try:
            source_ip = str(ipaddress.ip_address(source_ip))
        except (ValueError, TypeError):
            finding["ioc_matches"] = []
            finding["ioc_match_count"] = 0
            enriched.append(finding)
            continue
        raw_evidence = finding.get("evidence_refs", [])
        evidence = {
            str(ref)[:160] for ref in raw_evidence[:MAX_EVIDENCE_REFS]
            if isinstance(ref, (str, int)) and not isinstance(ref, bool) and str(ref)
        } if isinstance(raw_evidence, list) else set()
        matches = []
        for item in ioc_result["findings"][:MAX_EVENTS]:
            if not isinstance(item, dict):
                continue
            if (item.get("indicator_type") == "ip"
                    and item.get("observed_field") == "src_ip"
                    and item.get("indicator") == source_ip
                    and isinstance(item.get("event_ref"), str)
                    and item.get("event_ref") in evidence):
                matches.append({
                    "indicator": source_ip,
                    "confidence": item.get("confidence", 0),
                    "feed_name": str(item.get("feed_name", "unknown"))[:128],
                    "feed_source": str(item.get("feed_source", "unknown"))[:256],
                    "reference": str(item.get("reference", ""))[:MAX_REFERENCE],
                    "event_ref": item["event_ref"],
                    "observed_field": "src_ip",
                })
        finding["ioc_matches"] = matches[:20]
        finding["ioc_match_count"] = len(matches)
        finding["ioc_evidence_refs"] = sorted({item["event_ref"] for item in matches})[:20]
        if matches:
            finding["ioc_context_interpretation"] = (
                "O IP de origem também correspondeu exatamente a um IOC do feed local em "
                "um evento Suricata já presente nas evidências desta hipótese. A correspondência "
                "não confirma malícia, comprometimento, autoria ou causalidade."
            )
        enriched.append(finding)
    return {
        "engine": "horus_ioc_auth_hunt_enrichment",
        "finding_count": len(enriched),
        "findings": enriched,
        "network_access": False,
        "execution_authorized": False,
        "limitations": [
            "Somente IOC IP observado no campo Suricata src_ip e referenciado pela hipótese é anexado.",
            "IOC em dest_ip, DNS, HTTP, TLS ou hash não é tratado como origem da conexão.",
            "Correspondência exata não comprova atividade maliciosa nem comprometimento.",
        ],
    }
