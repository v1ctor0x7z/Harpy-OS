#!/usr/bin/python3
"""Local HORUS proposal/approval ledger. It never executes approved actions."""
from __future__ import annotations
import hashlib, json, os, time, uuid
from pathlib import Path

MAX_RECORD_BYTES = 32768
MAX_LOG_BYTES = 4000000
MAX_TTL_SECONDS = 86400
ALLOWED_RISK = {"low", "medium", "high", "critical"}

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

class ApprovalBroker:
    """Append-only proposal ledger; approvals are records, never execution tokens."""
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else Path.home() / ".local/share/harpy/horus/policy"
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try: self.root.chmod(0o700)
        except OSError: pass
        self.ledger = self.root / "proposals.jsonl"

    def _append(self, record):
        data = canonical(record) + b"\n"
        if len(data) > MAX_RECORD_BYTES: raise ValueError("Registro excede o limite.")
        size = self.ledger.stat().st_size if self.ledger.exists() else 0
        if size + len(data) > MAX_LOG_BYTES: raise RuntimeError("Ledger atingiu o limite.")
        fd = os.open(self.ledger, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "ab") as stream: stream.write(data)

    def _records(self):
        if not self.ledger.exists(): return []
        if self.ledger.stat().st_size > MAX_LOG_BYTES: raise RuntimeError("Ledger excede limite de leitura.")
        records = []
        with self.ledger.open(encoding="utf-8") as stream:
            for number, line in enumerate(stream, 1):
                try: item = json.loads(line)
                except json.JSONDecodeError as exc: raise RuntimeError(f"Ledger corrompido na linha {number}.") from exc
                if not isinstance(item, dict): raise RuntimeError(f"Registro inválido na linha {number}.")
                records.append(item)
        return records

    def propose(self, *, action, target, rationale, risk, ttl_seconds=900):
        fields = {"action": action.strip(), "target": target.strip(), "rationale": rationale.strip(), "risk": risk}
        if any(not isinstance(v, str) or not v for v in fields.values()):
            raise ValueError("Ação, alvo, justificativa e risco são obrigatórios.")
        if risk not in ALLOWED_RISK: raise ValueError("Nível de risco inválido.")
        if any(len(fields[k]) > n for k, n in (("action",128),("target",512),("rationale",2000))):
            raise ValueError("Campo excede o limite.")
        if not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= MAX_TTL_SECONDS:
            raise ValueError("Validade deve ficar entre 1 e 86400 segundos.")
        now = int(time.time())
        body = {"id": uuid.uuid4().hex, **fields, "created_at": now, "expires_at": now + ttl_seconds}
        record = {"type": "proposal", **body, "digest": digest(body)}
        self._append(record)
        return record

    def approve(self, proposal_id, *, operator, confirmation):
        operator = operator.strip()
        if not operator or len(operator) > 128: raise ValueError("Identificação do operador inválida.")
        records = self._records()
        proposals = {r["id"]: r for r in records if r.get("type") == "proposal"}
        proposal = proposals.get(proposal_id)
        if proposal is None: raise KeyError("Proposta não encontrada.")
        if confirmation != f"APROVAR {proposal_id}": raise PermissionError("Confirmação literal incorreta.")
        now = int(time.time())
        if now > proposal["expires_at"]: raise PermissionError("Proposta expirada; crie outra.")
        if any(r.get("type") == "approval" and r.get("proposal_id") == proposal_id for r in records):
            raise PermissionError("Proposta já recebeu decisão.")
        approval = {"type":"approval","proposal_id":proposal_id,"proposal_digest":proposal["digest"],
                    "operator":operator,"approved_at":now,"proposal_expires_at":proposal["expires_at"],
                    "status":"approved_not_executed"}
        approval["approval_digest"] = digest({k:approval[k] for k in
            ("proposal_id","proposal_digest","operator","approved_at")})
        self._append(approval)
        return approval

    def list(self):
        records = self._records()
        approvals = {r["proposal_id"]:r for r in records if r.get("type") == "approval"}
        result = []
        for item in records:
            if item.get("type") == "proposal":
                row = dict(item)
                row["decision"] = approvals.get(item["id"],{}).get("status","pending")
                result.append(row)
        return result
