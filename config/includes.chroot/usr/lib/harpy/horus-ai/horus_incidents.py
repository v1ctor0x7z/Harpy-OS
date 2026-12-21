#!/usr/bin/python3
"""Local SQLite incident lifecycle for HORUS AI; no response-action execution."""
from __future__ import annotations

import hashlib
import ipaddress
import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

STATUSES = {"new", "acknowledged", "investigating", "resolved", "closed"}
TRANSITIONS = {
    "new": {"acknowledged", "investigating", "closed"},
    "acknowledged": {"investigating", "resolved", "closed"},
    "investigating": {"resolved", "closed"},
    "resolved": {"investigating", "closed"},
    "closed": {"investigating"},
}
DEFAULT_DB = Path("/var/lib/harpy/horus-ai/incidents.db")
MAX_STORED_OBSERVATIONS = 10000
MAX_RECURRENCE_SCAN = 2000


def _now():
    return datetime.now(timezone.utc).isoformat()


SEVERITY_RANK = {"informational": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def _stable_time_bucket(findings):
    """Return a UTC 15-minute bucket when a finding has a trusted timezone-aware start."""
    starts = []
    for finding in findings:
        raw = finding.get("window_start")
        if not isinstance(raw, str):
            continue
        try:
            value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            continue
        if value.tzinfo is None or value.utcoffset() is None:
            continue
        starts.append(int(value.astimezone(timezone.utc).timestamp()) // 900)
    return min(starts) if starts else None


def _priority_assessment(items, evidence_refs, severity, confidence_values):
    """Transparent triage score; never changes analyst-facing severity."""
    severity_points = round((SEVERITY_RANK.get(severity, 0) / 4) * 40)
    confidence = max(0, min(100, max(confidence_values) if confidence_values else 0))
    confidence_points = round(confidence * 0.30)
    evidence_points = min(20, len(evidence_refs) * 4)
    has_explicit_time = False
    for finding in items:
        for key in ("window_start", "window_end", "event_timestamp"):
            value = finding.get(key)
            if not isinstance(value, str):
                continue
            try:
                parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            except ValueError:
                continue
            if parsed.tzinfo is not None and parsed.utcoffset() is not None:
                has_explicit_time = True
                break
        if has_explicit_time:
            break
    time_points = 10 if has_explicit_time else 0
    score = severity_points + confidence_points + evidence_points + time_points
    band = "urgent" if score >= 80 else "high" if score >= 60 else "normal" if score >= 35 else "low"
    return {
        "score": score, "band": band,
        "components": {"severity": severity_points, "confidence": confidence_points,
                       "evidence_volume": evidence_points, "explicit_time_quality": time_points},
        "interpretation": (
            "Pontuação de triagem explicável; não altera severity, não soma regras duplicadas "
            "e não representa probabilidade estatística de comprometimento."
        ),
    }



def _explicit_asset_context(items):
    """Summarize only asset/user/process identifiers explicitly present in findings."""
    assets = {}
    total_observations = 0
    for finding in items[:200]:
        if not isinstance(finding, dict):
            continue
        raw_hosts = []
        for key in ("host", "hostname", "host_name", "asset"):
            value = finding.get(key)
            if isinstance(value, str) and value.strip():
                raw_hosts.append(value.strip()[:128])
        listed_hosts = finding.get("affected_hosts")
        if isinstance(listed_hosts, list):
            raw_hosts.extend(value.strip()[:128] for value in listed_hosts[:50]
                             if isinstance(value, str) and value.strip())
        for host in set(raw_hosts):
            entry = assets.setdefault(host, {"asset": host, "observations": 0,
                                              "users": set(), "processes": set()})
            entry["observations"] += 1
            total_observations += 1
            user = finding.get("username", finding.get("user"))
            if isinstance(user, str) and user.strip():
                entry["users"].add(user.strip()[:128])
            process = finding.get("process")
            if isinstance(process, str) and process.strip():
                entry["processes"].add(process.strip()[:160])
    result = []
    for host in sorted(assets)[:50]:
        entry = assets[host]
        result.append({"asset": host, "observations": entry["observations"],
                       "users": sorted(entry["users"])[:20],
                       "processes": sorted(entry["processes"])[:20]})
    return {"affected_assets": result,
            "affected_asset_count": len(assets),
            "asset_observation_count": total_observations,
            "asset_context_truncated": len(assets) > 50,
            "asset_context_interpretation": (
                "Ativos, usuários e processos refletem somente campos explicitamente observados. "
                "Observações repetidas não provam recorrência temporal, comprometimento ou causalidade."
            )}

def build_incidents(correlation_results):
    """Aggregate correlated findings into deterministic, review-only incidents."""
    if not isinstance(correlation_results, dict):
        raise ValueError("correlation_results deve ser um objeto.")
    findings = []
    for result in correlation_results.values():
        if not isinstance(result, dict):
            continue
        items = result.get("findings", [])
        if not isinstance(items, list):
            continue
        for finding in items:
            if isinstance(finding, dict):
                findings.append(finding)
            if len(findings) >= 200:
                break
        if len(findings) >= 200:
            break

    # Merge only when both the source IP and at least one evidence reference match.
    groups = []
    for finding in findings:
        raw_ip = finding.get("source_ip")
        try:
            ip = str(ipaddress.ip_address(raw_ip.strip())) if isinstance(raw_ip, str) and raw_ip.strip() else None
        except ValueError:
            ip = None
        raw_refs = finding.get("evidence_refs", [])
        refs = sorted({str(ref)[:160] for ref in raw_refs[:500]
                       if isinstance(ref, (str, int)) and str(ref)}) if isinstance(raw_refs, list) else []
        merged = []
        for group in groups:
            if ip is not None and group["source_ip"] == ip and set(refs).intersection(group["evidence_refs"]):
                merged.append(group)
        if not merged:
            groups.append({"source_ip": ip, "findings": [finding], "evidence_refs": set(refs)})
            continue
        target = merged[0]
        target["findings"].append(finding)
        target["evidence_refs"].update(refs)
        for extra in merged[1:]:
            target["findings"].extend(extra["findings"])
            target["evidence_refs"].update(extra["evidence_refs"])
            groups.remove(extra)

    incidents = []
    for group in groups:
        items = group["findings"]
        rules = sorted({str(item.get("rule_id", "UNKNOWN"))[:80] for item in items})
        refs = sorted(group["evidence_refs"])[:500]
        severity = max((str(item.get("severity", "informational")).lower() for item in items),
                       key=lambda value: SEVERITY_RANK.get(value, 0))
        confidence_values = [item.get("confidence") for item in items
                             if isinstance(item.get("confidence"), int)
                             and not isinstance(item.get("confidence"), bool)]
        priority = _priority_assessment(items, refs, severity, confidence_values)
        asset_context = _explicit_asset_context(items)
        time_bucket = _stable_time_bucket(items)
        identity_data = {"source_ip": group["source_ip"], "rule_ids": rules}
        if time_bucket is not None:
            # Stable across separate collections whose evidence indices are regenerated.
            identity_data["time_bucket_15m_utc"] = time_bucket
        else:
            # Undated/untrusted findings retain evidence-based identity; never guess time.
            identity_data["evidence_refs"] = refs
        identity = json.dumps(identity_data, sort_keys=True, separators=(",", ":"))
        incident_id = "HINC-" + __import__("hashlib").sha256(identity.encode("utf-8")).hexdigest()[:24].upper()
        incidents.append({
            "incident_id": incident_id,
            "title": max(items, key=lambda item: SEVERITY_RANK.get(
                str(item.get("severity", "informational")).lower(), 0)).get("title", "HORUS correlated incident"),
            "source_ip": group["source_ip"],
            "severity": severity if severity in SEVERITY_RANK else "informational",
            "confidence": max(confidence_values) if confidence_values else 0,
            "priority": priority,
            "affected_assets": asset_context["affected_assets"],
            "affected_asset_count": asset_context["affected_asset_count"],
            "asset_observation_count": asset_context["asset_observation_count"],
            "asset_context_truncated": asset_context["asset_context_truncated"],
            "asset_context_interpretation": asset_context["asset_context_interpretation"],
            "rule_ids": rules,
            "finding_count": len(items),
            "findings": items,
            "evidence_refs": refs,
            "human_review_required": True,
            "execution_authorized": False,
        })
    incidents.sort(key=lambda item: item["incident_id"])
    return {"incident_count": len(incidents), "incidents": incidents,
            "execution_authorized": False, "truncated": len(findings) >= 200}


class IncidentStore:
    """SQLite incident snapshots, status audit history, and bounded observation retention."""

    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = Path(db_path)
        if self.db_path.name in {"", ".", ".."}:
            raise ValueError("Caminho de banco inválido.")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self):
        connection = sqlite3.connect(str(self.db_path), timeout=5)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys=ON")
        return connection

    def _initialize(self):
        with self._connect() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("""CREATE TABLE IF NOT EXISTS incidents (
                incident_id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                severity TEXT NOT NULL,
                source_ip TEXT,
                title TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                first_seen TEXT NOT NULL,
                last_seen TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS incident_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT NOT NULL REFERENCES incidents(incident_id),
                previous_status TEXT,
                new_status TEXT NOT NULL,
                actor TEXT NOT NULL,
                note TEXT NOT NULL,
                changed_at TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status)")
            db.execute("CREATE INDEX IF NOT EXISTS idx_history_incident ON incident_history(incident_id, id)")
            db.execute("""CREATE TABLE IF NOT EXISTS incident_observations (
                observation_key TEXT PRIMARY KEY,
                incident_id TEXT NOT NULL REFERENCES incidents(incident_id),
                event_timestamp TEXT NOT NULL, rule_id TEXT NOT NULL, source_ip TEXT NOT NULL,
                host TEXT, finding_json TEXT NOT NULL, recorded_at TEXT NOT NULL
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS idx_observations_event ON incident_observations(event_timestamp)")

    def ingest(self, incidents):
        if not isinstance(incidents, list) or len(incidents) > 200:
            raise ValueError("incidents deve ser uma lista com no máximo 200 itens.")
        now = _now()
        accepted = 0
        with self._connect() as db:
            for item in incidents:
                if not isinstance(item, dict):
                    continue
                incident_id = str(item.get("incident_id", ""))
                if not incident_id.startswith("HINC-") or len(incident_id) > 64:
                    continue
                payload = json.dumps(item, ensure_ascii=False, sort_keys=True)
                existing = db.execute("SELECT status, first_seen FROM incidents WHERE incident_id=?",
                                      (incident_id,)).fetchone()
                if existing:
                    # Preserve analyst-owned status; refresh only the observed snapshot.
                    db.execute("""UPDATE incidents SET severity=?, source_ip=?, title=?,
                        payload_json=?, last_seen=?, updated_at=? WHERE incident_id=?""",
                        (str(item.get("severity", "informational"))[:24],
                         str(item.get("source_ip"))[:64] if item.get("source_ip") else None,
                         str(item.get("title", "Incident"))[:160], payload, now, now, incident_id))
                else:
                    db.execute("""INSERT INTO incidents
                        (incident_id,status,severity,source_ip,title,payload_json,first_seen,last_seen,updated_at)
                        VALUES(?,?,?,?,?,?,?,?,?)""",
                        (incident_id, "new", str(item.get("severity", "informational"))[:24],
                         str(item.get("source_ip"))[:64] if item.get("source_ip") else None,
                         str(item.get("title", "Incident"))[:160], payload, now, now, now))
                    db.execute("""INSERT INTO incident_history
                        (incident_id,previous_status,new_status,actor,note,changed_at)
                        VALUES(?,NULL,'new','horus','Incident created from correlation snapshot',?)""",
                        (incident_id, now))
                for finding in (item.get("findings", [])[:200] if isinstance(item.get("findings"), list) else []):
                    if not isinstance(finding, dict):
                        continue
                    rule_id, source_ip = finding.get("rule_id"), finding.get("source_ip") or item.get("source_ip")
                    if not isinstance(rule_id, str) or not rule_id.strip() or not isinstance(source_ip, str) or not source_ip.strip():
                        continue
                    event_time = None
                    for key in ("window_start", "event_timestamp", "window_end"):
                        raw = finding.get(key)
                        if not isinstance(raw, str):
                            continue
                        try:
                            parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                        except ValueError:
                            continue
                        if parsed.tzinfo is not None and parsed.utcoffset() is not None:
                            event_time = parsed.astimezone(timezone.utc).isoformat()
                            break
                    if event_time is None:
                        continue
                    host = next((finding[k].strip()[:128] for k in ("host", "hostname", "host_name", "asset")
                                 if isinstance(finding.get(k), str) and finding[k].strip()), None)
                    finding_json = json.dumps(finding, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                    identity = json.dumps({"incident_id": incident_id, "event_timestamp": event_time,
                        "rule_id": rule_id.strip()[:80], "source_ip": source_ip.strip()[:64],
                        "host": host, "finding": finding}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                    key = __import__("hashlib").sha256(identity.encode("utf-8")).hexdigest()
                    db.execute("""INSERT OR IGNORE INTO incident_observations
                        (observation_key,incident_id,event_timestamp,rule_id,source_ip,host,finding_json,recorded_at)
                        VALUES(?,?,?,?,?,?,?,?)""",
                        (key, incident_id, event_time, rule_id.strip()[:80], source_ip.strip()[:64],
                         host, finding_json, now))
                # Rolling retention bounds disk use; oldest recorded observations expire first.
                db.execute("DELETE FROM incident_observations WHERE observation_key IN (SELECT observation_key FROM incident_observations ORDER BY recorded_at DESC, rowid DESC LIMIT -1 OFFSET ?)", (MAX_STORED_OBSERVATIONS,))
                accepted += 1
        return {"ingested": accepted, "execution_authorized": False}

    def recurrence(self, *, window_seconds=86400, min_occurrences=2, limit=200):
        """Find repeated rule/IP/host signatures from explicit event timestamps."""
        if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or not 60 <= window_seconds <= 2592000:
            raise ValueError("window_seconds deve ficar entre 60 e 2592000.")
        if not isinstance(min_occurrences, int) or isinstance(min_occurrences, bool) or not 2 <= min_occurrences <= 100:
            raise ValueError("min_occurrences deve ficar entre 2 e 100.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit deve ficar entre 1 e 200.")
        with self._connect() as db:
            rows = db.execute("""SELECT event_timestamp,rule_id,source_ip,host,incident_id,finding_json
                FROM incident_observations ORDER BY recorded_at DESC, rowid DESC LIMIT ?""",
                (MAX_RECURRENCE_SCAN + 1,)).fetchall()
        scan_truncated = len(rows) > MAX_RECURRENCE_SCAN
        rows = rows[:MAX_RECURRENCE_SCAN]
        groups = {}
        for row in rows:
            try:
                stamp = datetime.fromisoformat(row["event_timestamp"].replace("Z", "+00:00"))
            except (TypeError, ValueError):
                continue
            if stamp.tzinfo is None or stamp.utcoffset() is None:
                continue
            signature = (row["rule_id"], row["source_ip"], row["host"])
            groups.setdefault(signature, []).append((stamp.astimezone(timezone.utc), row))
        findings = []
        for (rule_id, source_ip, host), observations in groups.items():
            observations.sort(key=lambda pair: pair[0], reverse=True)
            newest = observations[0][0]
            matched = [(stamp, row) for stamp, row in observations
                       if (newest - stamp).total_seconds() <= window_seconds]
            distinct = {}
            for stamp, row in matched:
                distinct.setdefault(stamp.isoformat(), row)
            if len(distinct) < min_occurrences:
                continue
            stamps = sorted(datetime.fromisoformat(value) for value in distinct)
            refs = set()
            for _, row in matched:
                evidence = json.loads(row["finding_json"]).get("evidence_refs", [])
                if isinstance(evidence, list):
                    refs.update(str(value)[:160] for value in evidence if isinstance(value, (str, int)))
            findings.append({
                "rule_id": rule_id, "source_ip": source_ip, "host": host,
                "occurrence_count": len(distinct), "first_event": stamps[0].isoformat(),
                "last_event": stamps[-1].isoformat(), "window_seconds": window_seconds,
                "incident_ids": sorted({row["incident_id"] for _, row in matched}),
                "evidence_refs": sorted(refs)[:100],
                "interpretation": "Padrão de detecção observado novamente; não comprova mesmo ataque, comprometimento, causalidade ou autoria.",
                "human_review_required": True, "execution_authorized": False,
            })
        findings.sort(key=lambda item: (-item["occurrence_count"], item["rule_id"], item["source_ip"], item["host"] or ""))
        return {"finding_count": min(len(findings), limit), "findings": findings[:limit],
                "truncated": len(findings) > limit, "observations_scanned": len(rows),
                "observation_scan_truncated": scan_truncated,
                "chronology": "Somente timestamps de evento explícitos com fuso; recorded_at/first_seen/last_seen não participam.",
                "human_review_required": True, "execution_authorized": False}

    def transition(self, incident_id, new_status, *, actor, note=""):
        if new_status not in STATUSES:
            raise ValueError("Status inválido.")
        actor = str(actor).strip()[:80]
        note = str(note).strip()[:500]
        if not actor:
            raise ValueError("actor é obrigatório para auditoria.")
        now = _now()
        with self._connect() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("SELECT status FROM incidents WHERE incident_id=?", (incident_id,)).fetchone()
            if row is None:
                raise KeyError("Incidente não encontrado.")
            previous = row["status"]
            if new_status not in TRANSITIONS.get(previous, set()):
                raise ValueError(f"Transição não permitida: {previous} -> {new_status}.")
            db.execute("UPDATE incidents SET status=?, updated_at=? WHERE incident_id=?",
                       (new_status, now, incident_id))
            db.execute("""INSERT INTO incident_history
                (incident_id,previous_status,new_status,actor,note,changed_at)
                VALUES(?,?,?,?,?,?)""", (incident_id, previous, new_status, actor, note, now))
        return {"incident_id": incident_id, "previous_status": previous,
                "status": new_status, "execution_authorized": False}

    def list_incidents(self, *, status=None, limit=100):
        if status is not None and status not in STATUSES:
            raise ValueError("Status inválido.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 200:
            raise ValueError("limit deve ficar entre 1 e 200.")
        with self._connect() as db:
            if status:
                rows = db.execute("SELECT * FROM incidents WHERE status=? ORDER BY updated_at DESC LIMIT ?",
                                  (status, limit)).fetchall()
            else:
                rows = db.execute("SELECT * FROM incidents ORDER BY updated_at DESC LIMIT ?",
                                  (limit,)).fetchall()
        result = []
        for row in rows:
            item = dict(row)
            item["payload"] = json.loads(item.pop("payload_json"))
            result.append(item)
        return {"incident_count": len(result), "incidents": result, "execution_authorized": False}


    def case_dossier(self, incident_id, *, timeline_limit=200, recurrence_limit=50):
        """Build a read-only, hash-manifested case dossier from persisted incident state."""
        incident_id = str(incident_id).strip()
        if not re.fullmatch(r"HINC-[A-Za-z0-9-]{1,59}", incident_id):
            raise ValueError("Identificador de incidente inválido.")
        if not isinstance(timeline_limit, int) or isinstance(timeline_limit, bool) or not 1 <= timeline_limit <= 500:
            raise ValueError("timeline_limit deve ficar entre 1 e 500.")
        if not isinstance(recurrence_limit, int) or isinstance(recurrence_limit, bool) or not 1 <= recurrence_limit <= 200:
            raise ValueError("recurrence_limit deve ficar entre 1 e 200.")
        with self._connect() as db:
            row = db.execute("SELECT * FROM incidents WHERE incident_id=?", (incident_id,)).fetchone()
        if row is None:
            raise KeyError("Incidente não encontrado.")
        incident = dict(row)
        incident["payload"] = json.loads(incident.pop("payload_json"))
        timeline = self.timeline(incident_id, limit=timeline_limit)
        recurrence = self.recurrence(limit=recurrence_limit)
        recurrence_findings = recurrence.get("findings", [])
        matching_recurrence = [
            item for item in recurrence_findings
            if isinstance(item, dict)
            and item.get("source_ip") == incident.get("source_ip")
            and (not incident["payload"].get("rule_ids")
                 or item.get("rule_id") in incident["payload"].get("rule_ids", []))
        ][:recurrence_limit]
        canonical = json.dumps(incident, ensure_ascii=False, sort_keys=True,
                               separators=(",", ":"), allow_nan=False)
        dossier = {
            "schema_version": "1.0",
            "incident": incident,
            "timeline": timeline,
            "recurrence_context": {
                "findings": matching_recurrence,
                "scan_truncated": recurrence.get("observation_scan_truncated", False),
            },
            "provenance": {
                "incident_payload_sha256": hashlib.sha256(canonical.encode("utf-8")).hexdigest(),
                "timeline_event_count": len(timeline.get("timeline", [])),
                "source": "local_incident_store",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "hash_is_integrity_reference_not_signature": True,
            },
            "data_scope": "Persisted incident snapshot, lifecycle timeline, and bounded recurrence records only; no new telemetry collection.",
            "human_review_required": True,
            "execution_authorized": False,
        }
        return dossier

    def history(self, incident_id, *, limit=100):
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise ValueError("limit deve ficar entre 1 e 500.")
        with self._connect() as db:
            rows = db.execute("""SELECT previous_status,new_status,actor,note,changed_at
                FROM incident_history WHERE incident_id=? ORDER BY id DESC LIMIT ?""",
                (incident_id, limit)).fetchall()
        return {"history": [dict(row) for row in rows], "execution_authorized": False}

    def timeline(self, incident_id, *, limit=200):
        """Return a bounded chronological incident lifecycle timeline."""
        incident_id = str(incident_id).strip()
        if not incident_id.startswith("HINC-") or len(incident_id) > 64:
            raise ValueError("Identificador de incidente inválido.")
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise ValueError("limit deve ficar entre 1 e 500.")
        with self._connect() as db:
            incident = db.execute(
                "SELECT incident_id,title,severity,first_seen,last_seen,status FROM incidents WHERE incident_id=?",
                (incident_id,)
            ).fetchone()
            if incident is None:
                raise KeyError("Incidente não encontrado.")
            rows = db.execute("""SELECT previous_status,new_status,actor,note,changed_at
                FROM incident_history WHERE incident_id=? ORDER BY id ASC LIMIT ?""",
                (incident_id, limit + 1)).fetchall()
        truncated = len(rows) > limit
        rows = rows[:limit]
        events = [{
            "event_type": "status_transition",
            "timestamp": row["changed_at"],
            "previous_status": row["previous_status"],
            "status": row["new_status"],
            "actor": row["actor"],
            "note": row["note"],
        } for row in rows]
        events.sort(key=lambda item: item["timestamp"])
        return {
            "incident": dict(incident),
            "timeline": events,
            "timeline_count": len(events),
            "truncated": truncated,
            "chronology": "UTC ISO-8601 timestamps as recorded; no missing events are inferred",
            "execution_authorized": False,
        }
