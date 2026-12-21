#!/usr/bin/python3
"""Deterministic defensive response planning; recommendations only, never execution."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import re

MAX_ACTIONS = 12
MAX_DOSSIER_BYTES = 1024 * 1024
MAX_DOSSIER_DEPTH = 32
MAX_DOSSIER_NODES = 100000
SEVERITY_TIER = {
    "critical": "urgent_review",
    "high": "priority_review",
    "medium": "standard_review",
    "low": "standard_review",
    "informational": "monitoring_review",
}


def _action(incident_id: str, action_type: str, priority: int, recommendation: str,
            rationale: str, preconditions: list[str], risks: list[str],
            rollback: list[str], approvals: list[str]) -> dict:
    identity = f"{incident_id}|{action_type}"
    return {
        "action_id": "HRA-" + hashlib.sha256(identity.encode("utf-8")).hexdigest()[:16].upper(),
        "action_type": action_type,
        "priority": priority,
        "recommendation": recommendation,
        "rationale": rationale,
        "preconditions": preconditions,
        "risks": risks,
        "rollback_considerations": rollback,
        "required_approvals": approvals,
        "status": "proposed_not_executed",
        "commands": [],
        "execution_authorized": False,
    }


def _validate_bounded_json(value) -> None:
    """Reject oversized/deep Python objects before canonical JSON serialization."""
    stack = [(value, 0)]
    nodes = 0
    text_bytes = 0
    while stack:
        current, depth = stack.pop()
        nodes += 1
        if nodes > MAX_DOSSIER_NODES:
            raise ValueError("Incident dossier exceeds the JSON node limit")
        if depth > MAX_DOSSIER_DEPTH:
            raise ValueError("Incident dossier exceeds the JSON nesting limit")
        if isinstance(current, str):
            if len(current) > MAX_DOSSIER_BYTES:
                raise ValueError("Incident dossier exceeds the 1 MiB input limit")
            text_bytes += len(current.encode("utf-8"))
        elif isinstance(current, dict):
            if len(current) > MAX_DOSSIER_NODES - nodes:
                raise ValueError("Incident dossier exceeds the JSON node limit")
            for key, item in current.items():
                if not isinstance(key, str):
                    raise ValueError("Dossier object keys must be strings")
                if len(key) > MAX_DOSSIER_BYTES:
                    raise ValueError("Incident dossier exceeds the 1 MiB input limit")
                text_bytes += len(key.encode("utf-8"))
                stack.append((item, depth + 1))
        elif isinstance(current, (list, tuple)):
            if len(current) > MAX_DOSSIER_NODES - nodes:
                raise ValueError("Incident dossier exceeds the JSON node limit")
            for item in current:
                stack.append((item, depth + 1))
        elif current is None or isinstance(current, (bool, int, float)):
            pass
        else:
            raise ValueError("Dossier must contain finite JSON-compatible values")
        if text_bytes > MAX_DOSSIER_BYTES:
            raise ValueError("Incident dossier exceeds the 1 MiB input limit")


def build_response_plan(dossier: dict) -> dict:
    """Build bounded, explainable recommendations from one validated incident dossier."""
    if not isinstance(dossier, dict) or dossier.get("schema_version") != "1.0":
        raise ValueError("Unsupported or invalid incident dossier")
    _validate_bounded_json(dossier)
    try:
        canonical_dossier = json.dumps(
            dossier, sort_keys=True, separators=(",", ":"),
            ensure_ascii=False, allow_nan=False,
        ).encode("utf-8")
    except (TypeError, ValueError, RecursionError) as exc:
        raise ValueError("Dossier must contain finite JSON-compatible values") from exc
    if len(canonical_dossier) > MAX_DOSSIER_BYTES:
        raise ValueError("Incident dossier exceeds the 1 MiB input limit")
    dossier_sha256 = hashlib.sha256(canonical_dossier).hexdigest()
    incident = dossier.get("incident")
    if not isinstance(incident, dict):
        raise ValueError("Dossier incident payload is missing")
    incident_id = incident.get("incident_id")
    if not isinstance(incident_id, str) or not re.fullmatch(r"HINC-[A-Za-z0-9-]{1,59}", incident_id):
        raise ValueError("Invalid incident identifier")
    severity = incident.get("severity", "informational")
    if not isinstance(severity, str) or severity not in SEVERITY_TIER:
        severity = "informational"
    source_ip = incident.get("source_ip")
    if isinstance(source_ip, str):
        try:
            source_ip = str(ipaddress.ip_address(source_ip))
        except ValueError:
            source_ip = None
    else:
        source_ip = None
    rule_ids = incident.get("rule_ids", [])
    if not isinstance(rule_ids, list):
        rule_ids = []
    rule_ids = [rule for rule in rule_ids[:200] if isinstance(rule, str) and rule][:200]
    assets = incident.get("affected_assets", [])
    if not isinstance(assets, list):
        assets = []
    assets = [asset for asset in assets[:50] if isinstance(asset, (str, dict))][:50]
    actions = [
        _action(
            incident_id, "preserve_and_validate_evidence", 10,
            "Preservar as fontes originais, registrar hashes e confirmar a proveniência antes de qualquer resposta.",
            "Toda decisão subsequente depende da integridade e do contexto das evidências disponíveis.",
            ["Identificar o custodiante da evidência", "Registrar origem, horário e método de coleta"],
            ["A cópia ou manipulação inadequada pode alterar metadados ou perder contexto"],
            ["Manter o original imutável e repetir a aquisição em nova cópia se necessário"],
            ["Analista responsável pela investigação"],
        ),
        _action(
            incident_id, "confirm_scope_and_business_impact", 20,
            "Validar ativos, usuários, serviços e impacto com os responsáveis operacionais.",
            "Os ativos listados são observações explícitas do incidente; não equivalem a escopo confirmado.",
            ["Confirmar inventário e proprietário do ativo", "Validar criticidade e dependências"],
            ["Escopo incorreto pode interromper serviço legítimo ou deixar sistemas fora da análise"],
            ["Registrar escopo revisado e atualizar a avaliação antes de contenção"],
            ["Analista SOC", "Responsável pelo ativo ou serviço"],
        ),
    ]
    if isinstance(source_ip, str) and source_ip:
        actions.append(_action(
            incident_id, "review_network_containment", 30,
            "Avaliar se a restrição temporária do indicador de origem é apropriada; não aplicar bloqueio automaticamente.",
            "O endereço está associado ao snapshot do incidente, mas sua presença não comprova atividade maliciosa.",
            ["Validar indicador em fontes independentes", "Verificar NAT, proxy, VPN, allowlists e impacto operacional"],
            ["Bloqueio pode afetar usuários legítimos, serviços compartilhados ou resposta a incidentes"],
            ["Definir prazo, proprietário, critério de remoção e procedimento de reversão antes de aprovar"],
            ["Líder SOC", "Responsável pela rede", "Aprovador de mudança"],
        ))
    if any("AUTH" in str(rule).upper() or "LOGIN" in str(rule).upper() for rule in rule_ids):
        actions.append(_action(
            incident_id, "review_account_protection", 40,
            "Revisar autenticações e considerar medidas proporcionais para contas potencialmente afetadas.",
            "As regras associadas incluem contexto de autenticação; isso não confirma tomada de conta.",
            ["Correlacionar eventos por conta e janela temporal", "Confirmar identidade e validar canais de contato"],
            ["Redefinições indiscriminadas podem causar indisponibilidade e perda de acesso"],
            ["Planejar recuperação de acesso, MFA e comunicação antes de qualquer alteração"],
            ["Responsável IAM", "Líder SOC", "Dono da conta/serviço"],
        ))
    if assets:
        actions.append(_action(
            incident_id, "review_endpoint_isolation", 50,
            "Avaliar isolamento controlado dos ativos explicitamente observados, somente se houver evidência adicional e aprovação.",
            "A lista de ativos registra observações, não comprova comprometimento de cada ativo.",
            ["Validar telemetria do endpoint", "Confirmar criticidade, redundância e dependências"],
            ["Isolamento pode interromper serviços críticos ou destruir acesso remoto de investigação"],
            ["Definir método de reentrada, janela, responsável e teste de recuperação"],
            ["Líder de resposta", "Dono do ativo", "Aprovador de mudança"],
        ))
    actions = sorted(actions, key=lambda item: (item["priority"], item["action_type"]))[:MAX_ACTIONS]
    return {
        "schema_version": "1.0",
        "plan_id": "HRP-" + hashlib.sha256(incident_id.encode("utf-8")).hexdigest()[:20].upper(),
        "incident_id": incident_id,
        "dossier_sha256": dossier_sha256,
        "dossier_integrity_reference": "SHA-256 of canonical input dossier; not a signature or chain-of-custody proof",
        "response_tier": SEVERITY_TIER[severity],
        "incident_severity": severity,
        "actions": actions,
        "action_count": len(actions),
        "approval_policy": {
            "all_actions_require_human_approval": True,
            "high_impact_actions_require_change_approval": True,
            "no_commands_or_automated_execution": True,
        },
        "limitations": [
            "Recommendations are decision support, not proof of compromise or attribution.",
            "Validate the incident, evidence, asset ownership, and business impact before acting.",
            "No network, account, endpoint, firewall, or system state is changed.",
        ],
        "human_review_required": True,
        "execution_authorized": False,
    }
