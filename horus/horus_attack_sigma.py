#!/usr/bin/python3
"""Offline, conservative ATT&CK annotation and restricted Sigma subset matcher."""
from __future__ import annotations

MAX_RULES = 500
MAX_EVENTS = 500
MAX_SELECTION_FIELDS = 32
MAX_YAML_BYTES = 256 * 1024
MAX_YAML_TOKENS = 20000
MAX_YAML_DEPTH = 32
ALLOWED_LOGSOURCES = {"auth", "suricata", "journal"}
ALLOWED_FIELDS = {
    "source", "event_type", "src_ip", "dest_ip", "username",
    "process", "action", "status", "rule_id",
}
# Candidate mappings are deliberately narrow and never assert that a technique occurred.
ATTACK_CANDIDATES = {
    "HORUS-AUTH-001": {
        "technique_id": "T1110",
        "name": "Brute Force",
        "mapping_status": "candidate",
        "rationale": "Repeated authentication failures are consistent with brute-force activity, but may have benign causes.",
        "source": "MITRE ATT&CK Enterprise technique catalog",
        "catalog_version": "20.1",
        "technique_version": "2.8",
        "catalog_last_modified": "2026-11-03",
        "catalog_url": "https://attack.mitre.org/techniques/T1110/",
    },
    "HORUS-MHOST-AUTH-001": {
        "technique_id": "T1110",
        "name": "Brute Force",
        "mapping_status": "candidate",
        "rationale": "Repeated authentication failures across observed hosts may be consistent with brute-force activity; this does not establish lateral movement.",
        "source": "MITRE ATT&CK Enterprise technique catalog",
        "catalog_version": "20.1",
        "technique_version": "2.8",
        "catalog_last_modified": "2026-11-03",
        "catalog_url": "https://attack.mitre.org/techniques/T1110/",
    },
}


def annotate_finding(finding):
    """Return a copy with a candidate mapping, or an explicit unmapped status."""
    if not isinstance(finding, dict):
        raise ValueError("finding deve ser objeto.")
    result = dict(finding)
    candidate = ATTACK_CANDIDATES.get(finding.get("rule_id"))
    if candidate:
        result["attack_mapping"] = dict(candidate)
        result["attack_mapping"]["human_review_required"] = True
    else:
        result["attack_mapping"] = {
            "mapping_status": "unmapped",
            "reason": "No reviewed rule-to-technique mapping is registered.",
            "human_review_required": True,
        }
    result["execution_authorized"] = False
    return result



def _yaml_loader():
    try:
        import yaml
    except ImportError as exc:
        raise ValueError("PyYAML não está instalado; instale python3-yaml.") from exc
    class UniqueKeySafeLoader(yaml.SafeLoader):
        pass
    def construct_unique_mapping(loader, node, deep=False):
        mapping = {}
        for key_node, value_node in node.value:
            key = loader.construct_object(key_node, deep=deep)
            try:
                duplicate = key in mapping
            except TypeError as exc:
                raise ValueError("Chave YAML não-hashable.") from exc
            if duplicate:
                raise ValueError(f"Chave YAML duplicada: {key}")
            mapping[key] = loader.construct_object(value_node, deep=deep)
        return mapping
    UniqueKeySafeLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, construct_unique_mapping)
    return yaml, UniqueKeySafeLoader


def parse_sigma_yaml(raw_yaml):
    """Parse bounded YAML using SafeLoader; reject aliases, anchors and duplicate keys."""
    if not isinstance(raw_yaml, str) or not raw_yaml.strip():
        raise ValueError("YAML deve ser texto não vazio.")
    try:
        encoded = raw_yaml.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ValueError("YAML contém texto Unicode inválido.") from exc
    if len(encoded) > MAX_YAML_BYTES:
        raise ValueError("YAML excede o limite de 256 KiB.")
    yaml, loader = _yaml_loader()
    depth = token_count = 0
    try:
        for token in yaml.scan(raw_yaml, Loader=loader):
            token_count += 1
            if token_count > MAX_YAML_TOKENS:
                raise ValueError("YAML excede o limite de tokens.")
            if isinstance(token, (yaml.tokens.AnchorToken, yaml.tokens.AliasToken)):
                raise ValueError("Âncoras e aliases YAML não são suportados.")
            if isinstance(token, (yaml.tokens.BlockMappingStartToken, yaml.tokens.BlockSequenceStartToken,
                                  yaml.tokens.FlowMappingStartToken, yaml.tokens.FlowSequenceStartToken)):
                depth += 1
                if depth > MAX_YAML_DEPTH:
                    raise ValueError("YAML excede a profundidade máxima.")
            elif isinstance(token, (yaml.tokens.BlockEndToken, yaml.tokens.FlowMappingEndToken,
                                    yaml.tokens.FlowSequenceEndToken)):
                depth = max(0, depth - 1)
        parsed = yaml.load(raw_yaml, Loader=loader)
    except ValueError:
        raise
    except yaml.YAMLError as exc:
        raise ValueError(f"YAML inválido: {exc}") from exc
    rules = parsed if isinstance(parsed, list) else [parsed]
    if not 1 <= len(rules) <= MAX_RULES:
        raise ValueError("YAML deve conter entre 1 e 500 regras.")
    for rule in rules:
        validate_sigma_rule(rule)
    return rules


def validate_sigma_rule(rule):
    """Validate a pre-parsed, deliberately restricted Sigma-like rule object.

    This validates a restricted subset, not the full Sigma specification. Accepted
    selection syntax is equality or a non-empty list of equality alternatives.
    """
    if not isinstance(rule, dict):
        raise ValueError("Regra deve ser objeto pré-processado.")
    if set(rule) - {"title", "id", "logsource", "detection"}:
        raise ValueError("A regra contém campos de topo não suportados.")
    if not isinstance(rule.get("title"), str) or not 1 <= len(rule["title"]) <= 160:
        raise ValueError("title inválido.")
    logsource = rule.get("logsource")
    if (not isinstance(logsource, dict) or set(logsource) != {"product"}
            or logsource.get("product") not in ALLOWED_LOGSOURCES):
        raise ValueError("logsource deve conter somente um product suportado.")
    detection = rule.get("detection")
    if not isinstance(detection, dict) or set(detection) != {"selection", "condition"}:
        raise ValueError("detection deve conter somente selection e condition.")
    selection = detection["selection"]
    if not isinstance(selection, dict) or not 1 <= len(selection) <= MAX_SELECTION_FIELDS:
        raise ValueError("selection inválida.")
    for field, value in selection.items():
        if field not in ALLOWED_FIELDS:
            raise ValueError(f"Campo não permitido: {field}")
        values = value if isinstance(value, list) else [value]
        if not values or len(values) > 64:
            raise ValueError(f"Valores inválidos para {field}.")
        if any(not isinstance(item, (str, int, bool)) for item in values):
            raise ValueError(f"Tipo de valor não permitido para {field}.")
        if any(isinstance(item, str) and len(item) > 256 for item in values):
            raise ValueError(f"Valor excede limite para {field}.")
    if detection["condition"] != "selection":
        raise ValueError("Somente condition: selection é suportada.")
    rule_id = rule.get("id", "")
    if not isinstance(rule_id, str) or len(rule_id) > 128:
        raise ValueError("id inválido.")
    return {
        "title": rule["title"],
        "id": rule_id,
        "logsource": logsource["product"],
        "selection": dict(selection),
        "condition": "selection",
        "status": "validated_restricted_subset",
        "full_sigma_compatibility": False,
    }


def match_sigma_events(events, rules):
    """Match validated rules against normalized event dictionaries (exact equality)."""
    if not isinstance(events, list) or not isinstance(rules, list):
        raise ValueError("events e rules devem ser listas.")
    if len(events) > MAX_EVENTS or len(rules) > MAX_RULES:
        raise ValueError("Limite de eventos ou regras excedido.")
    validated = [validate_sigma_rule(rule) for rule in rules]
    findings = []
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            continue
        for rule in validated:
            if event.get("source") != rule["logsource"]:
                continue
            selection = rule["selection"]
            if all(event.get(field) in (value if isinstance(value, list) else [value])
                   for field, value in selection.items()):
                findings.append({
                    "rule_id": rule["id"] or "SIGMA-LOCAL",
                    "title": rule["title"],
                    "event_ref": f"E{index + 1:04d}",
                    "severity": "informational",
                    "confidence": 50,
                    "match_type": "exact_field_equality",
                    "human_review_required": True,
                    "execution_authorized": False,
                })
    return {
        "engine": "horus_sigma_restricted",
        "validated_rule_count": len(validated),
        "finding_count": len(findings),
        "findings": findings,
        "full_sigma_compatibility": False,
        "execution_authorized": False,
        "limitations": [
            "YAML aceita somente um subconjunto restrito; não há compatibilidade Sigma completa.",
            "Não suporta modificadores, wildcards, regex, pipes, aggregations ou condições compostas.",
            "Correspondência exata não prova atividade maliciosa.",
        ],
    }


def annotate_correlations(correlations):
    """Annotate every finding in a bounded correlation result mapping."""
    if not isinstance(correlations, dict):
        raise ValueError("correlations deve ser objeto.")
    result = {}
    for name, payload in correlations.items():
        if not isinstance(name, str) or not isinstance(payload, dict):
            continue
        updated = dict(payload)
        items = payload.get("findings")
        if isinstance(items, list):
            updated["findings"] = [annotate_finding(item) for item in items[:MAX_EVENTS]
                                   if isinstance(item, dict)]
            updated["finding_count"] = len(updated["findings"])
        result[name] = updated
    return result
