#!/usr/bin/python3
"""Offline, bounded, evidence-led authentication threat hunting for HORUS AI."""
from __future__ import annotations

import ipaddress
import re
from datetime import datetime, timedelta, timezone

MAX_EVENTS = 500
FAILURE_PATTERNS = (
    re.compile(r"(?i)failed password"),
    re.compile(r"(?i)authentication failure"),
    re.compile(r"(?i)invalid user"),
    re.compile(r"(?i)failed publickey"),
)
SUCCESS_PATTERN = re.compile(r"(?i)accepted (?:password|publickey)")
SOURCE_IP_PATTERN = re.compile(r"(?i)\\b(?:from|rhost=|src(?:_ip)?[=: ]+)\\s*([0-9a-f:.]{3,})")


def _timestamp(value):
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def hunt_auth_failure_then_success(events, *, window_seconds=900, failure_threshold=3):
    """Find an observed auth success preceded by repeated failures from the same IP."""
    if not isinstance(events, list):
        raise ValueError("events deve ser uma lista.")
    if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or not 1 <= window_seconds <= 86400:
        raise ValueError("window_seconds deve ficar entre 1 e 86400.")
    if not isinstance(failure_threshold, int) or isinstance(failure_threshold, bool) or not 2 <= failure_threshold <= 100:
        raise ValueError("failure_threshold deve ficar entre 2 e 100.")

    grouped = {}
    for index, event in enumerate(events[:MAX_EVENTS]):
        if not isinstance(event, dict) or event.get("source") != "auth" or event.get("timestamp_observed") is not True:
            continue
        stamp = _timestamp(event.get("timestamp"))
        if stamp is None:
            continue
        message = str(event.get("message", ""))
        match = SOURCE_IP_PATTERN.search(message)
        if not match:
            continue
        try:
            ip = str(ipaddress.ip_address(match.group(1)))
        except ValueError:
            continue
        kind = "failure" if any(pattern.search(message) for pattern in FAILURE_PATTERNS) else (
            "success" if SUCCESS_PATTERN.search(message) else None
        )
        if kind:
            grouped.setdefault(ip, []).append((stamp, kind, f"E{index + 1:04d}"))

    findings = []
    for ip, records in sorted(grouped.items()):
        records.sort(key=lambda item: (item[0], item[2]))
        best = None
        for success_index, (success_time, kind, success_ref) in enumerate(records):
            if kind != "success":
                continue
            failures = [
                item for item in records[:success_index]
                if item[1] == "failure"
                and timedelta(0) <= success_time - item[0] <= timedelta(seconds=window_seconds)
            ]
            if len(failures) >= failure_threshold:
                candidate = (len(failures), success_time, success_ref, failures)
                if best is None or candidate[0] > best[0]:
                    best = candidate
        if best is None:
            continue
        count, success_time, success_ref, failures = best
        refs = sorted({item[2] for item in failures} | {success_ref})
        findings.append({
            "rule_id": "HORUS-HUNT-AUTH-001",
            "title": "Sucesso de autenticação após múltiplas falhas da mesma origem",
            "severity": "high" if count >= 5 else "medium",
            "confidence": 75,
            "source_ip": ip,
            "failure_count": count,
            "success_event_ref": success_ref,
            "window_seconds": window_seconds,
            "window_start": failures[0][0].isoformat(),
            "window_end": success_time.isoformat(),
            "evidence_refs": refs,
            "rationale": (
                f"{count} falhas e um sucesso de autenticação da mesma origem IP "
                f"foram observados dentro de {window_seconds} segundos."
            ),
            "false_positive_checks": [
                "Verificar se o usuário realizou tentativas legítimas antes de acertar a credencial.",
                "Validar NAT, VPN, proxy, jump host ou origem compartilhada.",
                "Confirmar a identidade e o host de destino com telemetria independente.",
                "Investigar atividade posterior sem presumir comprometimento.",
            ],
            "interpretation": (
                "Sequência temporal compatível com tentativa repetida seguida de autenticação; "
                "não prova brute force bem-sucedido, comprometimento ou autoria."
            ),
            "human_review_required": True,
            "execution_authorized": False,
        })

    return {
        "engine": "horus_evidence_led_threat_hunt",
        "finding_count": len(findings),
        "findings": findings,
        "execution_authorized": False,
        "limitations": [
            "Somente eventos auth com timestamp ISO e fuso explicitamente observados são usados.",
            "Falhas e sucesso precisam expor o mesmo IP de origem no texto do evento.",
            "A regra não prova que o sucesso foi causado pelas falhas anteriores.",
            "Amostra limitada aos primeiros 500 eventos recebidos.",
        ],
    }
