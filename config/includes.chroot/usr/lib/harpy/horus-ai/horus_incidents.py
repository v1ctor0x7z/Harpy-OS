#!/usr/bin/python3
"""Local SQLite incident lifecycle for HORUS AI; no response-action execution."""
from __future__ import annotations

import json
import os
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


def _now():
    return datetime.now(timezone.utc).isoformat()


class IncidentStore:
    """SQLite-backed incident snapshots and append-only status audit history."""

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
                accepted += 1
        return {"ingested": accepted, "execution_authorized": False}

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

    def history(self, incident_id, *, limit=100):
        if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 500:
            raise ValueError("limit deve ficar entre 1 e 500.")
        with self._connect() as db:
            rows = db.execute("""SELECT previous_status,new_status,actor,note,changed_at
                FROM incident_history WHERE incident_id=? ORDER BY id DESC LIMIT ?""",
                (incident_id, limit)).fetchall()
        return {"history": [dict(row) for row in rows], "execution_authorized": False}
