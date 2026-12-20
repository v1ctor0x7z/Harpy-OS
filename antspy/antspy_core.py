#!/usr/bin/python3
"""ANTSPY — local-first endpoint visibility and privacy auditor.

Read-only collectors. The only destructive operation is retention-based cleanup
of ANTSPY's own event store; every cleanup is recorded in a separate hash-chained
audit ledger. System logs and external evidence are never modified.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pwd
import re
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VERSION = "0.1.0"
MAX_LOG_BYTES = 8 * 1024 * 1024
DEFAULT_HOME = Path(os.environ.get("ANTSPY_HOME", Path.home() / ".local" / "state" / "antspy"))
EVENTS_FILE = "events.jsonl"
AUDIT_FILE = "audit.jsonl"

TELEMETRY_NAMES = {
    "whoopsie", "apport", "popularity-contest", "ubuntu-advantage",
    "ubuntu-pro", "packagekit", "fwupd", "tracker-miner-fs",
    "baloo_file", "zeitgeist", "geoclue", "reportbug",
}
SUSPICIOUS_NAME_HINTS = ("miner", "crypt", "keylog", "rat", "inject")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _secure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.chmod(0o700)
    except OSError:
        pass


def _read_text(path: Path, limit: int = 4096) -> str:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            return handle.read(limit)
    except (OSError, PermissionError):
        return ""


def _uid_name(uid: int) -> str:
    try:
        return pwd.getpwuid(uid).pw_name
    except (KeyError, OSError):
        return str(uid)


def process_snapshot(proc_root: Path = Path("/proc")) -> list[dict[str, Any]]:
    """Collect a minimal process inventory without command-line arguments."""
    result = []
    try:
        entries = list(proc_root.iterdir())
    except OSError:
        return result
    for entry in entries:
        if not entry.name.isdigit():
            continue
        status = _read_text(entry / "status", 16384)
        stat = _read_text(entry / "stat", 4096)
        comm = _read_text(entry / "comm", 256).strip()
        if not comm:
            continue
        uid_match = re.search(r"^Uid:\s+(\d+)", status, re.MULTILINE)
        state_match = re.search(r"^State:\s+(.+)$", status, re.MULTILINE)
        rss_match = re.search(r"^VmRSS:\s+(\d+)\s+kB", status, re.MULTILINE)
        result.append({
            "pid": int(entry.name),
            "name": comm[:128],
            "uid": int(uid_match.group(1)) if uid_match else None,
            "user": _uid_name(int(uid_match.group(1))) if uid_match else "unknown",
            "state": state_match.group(1).strip()[:32] if state_match else "unknown",
            "rss_kib": int(rss_match.group(1)) if rss_match else 0,
            "start_ticks": _process_start_ticks(stat),
        })
    return sorted(result, key=lambda item: item["pid"])


def _process_start_ticks(stat: str) -> int | None:
    # /proc/PID/stat comm may contain spaces and parentheses.
    try:
        tail = stat[stat.rfind(")") + 2:].split()
        return int(tail[19])
    except (ValueError, IndexError):
        return None


def network_snapshot() -> dict[str, Any]:
    """Read current socket metadata through ss; never opens or probes connections."""
    binary = shutil.which("ss")
    if not binary:
        return {"available": False, "reason": "ss não está instalado", "connections": []}
    try:
        completed = subprocess.run(
            [binary, "-H", "-tunap"], capture_output=True, text=True,
            timeout=4, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"available": False, "reason": str(exc), "connections": []}
    if completed.returncode not in (0, 1):
        return {"available": False, "reason": completed.stderr.strip()[:240], "connections": []}
    rows = []
    for line in completed.stdout.splitlines()[:2000]:
        parts = line.split()
        if len(parts) < 5:
            continue
        rows.append({
            "protocol": parts[0],
            "state": parts[1],
            "local": parts[4] if len(parts) > 4 else "",
            "peer": parts[5] if len(parts) > 5 else "",
            "process": " ".join(parts[6:])[:240] if len(parts) > 6 else "unavailable",
        })
    return {"available": True, "connections": rows, "count": len(rows)}


def telemetry_snapshot(processes: list[dict[str, Any]] | None = None) -> list[dict[str, str]]:
    """Report known telemetry-related service names as candidates, not verdicts."""
    processes = processes if processes is not None else process_snapshot()
    matches = []
    for process in processes:
        name = process["name"].lower()
        if name in TELEMETRY_NAMES:
            matches.append({
                "name": process["name"],
                "pid": str(process["pid"]),
                "user": process["user"],
                "classification": "telemetry_candidate",
                "note": "Serviço conhecido; confirme finalidade e configuração antes de alterar.",
            })
    return matches


def _canonical(record: dict[str, Any]) -> bytes:
    return json.dumps(record, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _last_hash(path: Path) -> str:
    if not path.exists():
        return "0" * 64
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
        if not lines:
            return "0" * 64
        last = json.loads(lines[-1])
        return str(last.get("record_hash", "0" * 64))
    except (OSError, ValueError, IndexError):
        raise RuntimeError(f"Ledger inválido ou ilegível: {path}")


class EventStore:
    def __init__(self, root: Path | None = None):
        self.root = root or DEFAULT_HOME
        _secure_dir(self.root)
        self.events_path = self.root / EVENTS_FILE
        self.audit_path = self.root / AUDIT_FILE

    def _append_chained(self, path: Path, event: dict[str, Any]) -> str:
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            raise RuntimeError(f"Limite de tamanho atingido: {path.name}; exporte e arquive antes de continuar.")
        record = {
            "timestamp": utc_now(),
            "event": event,
            "previous_hash": _last_hash(path),
        }
        record["record_hash"] = hashlib.sha256(_canonical(record)).hexdigest()
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            with os.fdopen(fd, "a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
                handle.flush()
                os.fsync(handle.fileno())
        except Exception:
            raise
        return record["record_hash"]

    def record(self, event: dict[str, Any]) -> str:
        return self._append_chained(self.events_path, event)

    def audit(self, action: str, details: dict[str, Any]) -> str:
        return self._append_chained(self.audit_path, {
            "action": action,
            "actor_uid": os.getuid() if hasattr(os, "getuid") else None,
            "details": details,
        })

    def verify(self, path: Path) -> dict[str, Any]:
        previous = "0" * 64
        count = 0
        if not path.exists():
            return {"valid": True, "records": 0, "last_hash": previous}
        with path.open("r", encoding="utf-8") as handle:
            for number, line in enumerate(handle, 1):
                record = json.loads(line)
                supplied = record.pop("record_hash", None)
                if record.get("previous_hash") != previous:
                    return {"valid": False, "line": number, "reason": "previous_hash mismatch"}
                expected = hashlib.sha256(_canonical(record)).hexdigest()
                if supplied != expected:
                    return {"valid": False, "line": number, "reason": "record_hash mismatch"}
                previous = supplied
                count += 1
        return {"valid": True, "records": count, "last_hash": previous}

    def purge_older_than(self, days: int, confirm: bool = False) -> dict[str, Any]:
        if not 1 <= days <= 3650:
            raise ValueError("Retenção deve ficar entre 1 e 3650 dias.")
        if not confirm:
            raise PermissionError("Limpeza exige confirmação explícita.")
        events_integrity = self.verify(self.events_path)
        audit_integrity = self.verify(self.audit_path)
        if not events_integrity["valid"] or not audit_integrity["valid"]:
            raise RuntimeError("Integridade inválida; limpeza bloqueada para preservar a cadeia de auditoria.")
        if self.audit_path.exists() and self.audit_path.stat().st_size > MAX_LOG_BYTES - 4096:
            raise RuntimeError("Ledger de auditoria próximo do limite; limpeza bloqueada para não perder o registro da operação.")
        cutoff = time.time() - days * 86400
        kept, removed = [], 0
        if self.events_path.exists():
            with self.events_path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    record = json.loads(line)
                    stamp = datetime.fromisoformat(record["timestamp"]).timestamp()
                    if stamp < cutoff:
                        removed += 1
                    else:
                        kept.append(record)
        # Rebuild only the event-retention file, then record the operation in
        # the independent audit ledger. The audit ledger is never purged here.
        temp = self.events_path.with_suffix(".jsonl.tmp")
        previous = "0" * 64
        with temp.open("w", encoding="utf-8") as handle:
            for old in kept:
                payload = {"timestamp": old["timestamp"], "event": old["event"], "previous_hash": previous}
                payload["record_hash"] = hashlib.sha256(_canonical(payload)).hexdigest()
                previous = payload["record_hash"]
                handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temp, 0o600)
        os.replace(temp, self.events_path)
        audit_hash = self.audit("retention_purge", {
            "retention_days": days,
            "removed_event_records": removed,
            "remaining_event_records": len(kept),
            "system_logs_touched": False,
        })
        return {"removed": removed, "remaining": len(kept), "audit_hash": audit_hash}


def collect(store: EventStore) -> dict[str, Any]:
    processes = process_snapshot()
    network = network_snapshot()
    telemetry = telemetry_snapshot(processes)
    snapshot = {
        "type": "host_snapshot",
        "process_count": len(processes),
        "processes": processes[:1000],
        "network": network,
        "telemetry_candidates": telemetry,
    }
    event_hash = store.record(snapshot)
    store.audit("collect_snapshot", {"event_hash": event_hash, "process_count": len(processes)})
    return snapshot


def status(store: EventStore) -> dict[str, Any]:
    return {
        "version": VERSION,
        "storage": str(store.root),
        "events_integrity": store.verify(store.events_path),
        "audit_integrity": store.verify(store.audit_path),
        "events_bytes": store.events_path.stat().st_size if store.events_path.exists() else 0,
        "audit_bytes": store.audit_path.stat().st_size if store.audit_path.exists() else 0,
    }


def dashboard(store: EventStore) -> int:
    """Small terminal dashboard; menu actions are explicit and confirmation-gated."""
    while True:
        print("\nANTSPY — Central de Privacidade e Segurança")
        print("[1] Visão geral / coletar snapshot")
        print("[2] Processos ativos")
        print("[3] Conexões de rede")
        print("[4] Candidatos a telemetria")
        print("[5] Integridade das evidências")
        print("[6] Limpar logs antigos (política de retenção)")
        print("[0] Sair")
        choice = input("ANTSPY > ").strip()
        if choice == "0":
            return 0
        if choice == "1":
            data = collect(store)
            print(f"Snapshot: {data['process_count']} processos; {data['network'].get('count', 0)} conexões.")
        elif choice == "2":
            for item in process_snapshot():
                print(f"{item['pid']:>7}  {item['user']:<16} {item['state']:<12} {item['name']}")
        elif choice == "3":
            print(json.dumps(network_snapshot(), ensure_ascii=False, indent=2))
        elif choice == "4":
            print(json.dumps(telemetry_snapshot(), ensure_ascii=False, indent=2))
        elif choice == "5":
            print(json.dumps(status(store), ensure_ascii=False, indent=2))
        elif choice == "6":
            raw_days = input("Manter quantos dias? (1–3650): ").strip()
            try:
                days = int(raw_days)
                if input(f"Confirmar limpeza de eventos ANTSPY anteriores a {days} dias? [digite LIMPAR]: ").strip() != "LIMPAR":
                    print("Cancelado; nenhum registro alterado.")
                    continue
                result = store.purge_older_than(days, confirm=True)
                print(f"{result['removed']} eventos antigos removidos; operação registrada no ledger de auditoria.")
            except (ValueError, OSError, RuntimeError, PermissionError) as exc:
                print(f"Limpeza não realizada: {exc}", file=sys.stderr)
        else:
            print("Opção inválida.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="antspy", description="ANTSPY — monitoramento local, privacidade e evidências.")
    parser.add_argument("--version", action="version", version=f"ANTSPY {VERSION}")
    parser.add_argument("--store", help="diretório de dados ANTSPY (padrão: ~/.local/state/antspy)")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("dashboard", help="abrir painel interativo")
    sub.add_parser("status", help="integridade e estado do armazenamento")
    sub.add_parser("processes", help="listar processos sem argumentos de linha de comando")
    sub.add_parser("network", help="listar metadados de sockets via ss")
    sub.add_parser("telemetry", help="identificar serviços conhecidos relacionados a telemetria")
    sub.add_parser("collect", help="coletar snapshot local e registrar evidência")
    verify = sub.add_parser("verify", help="verificar cadeia de integridade")
    verify.add_argument("ledger", choices=["events", "audit", "all"], default="all", nargs="?")
    purge = sub.add_parser("purge", help="limpeza de retenção dos eventos ANTSPY; nunca apaga o ledger de auditoria")
    purge.add_argument("--older-than-days", type=int, required=True)
    purge.add_argument("--confirm", action="store_true", help="confirma a política de retenção")
    args = parser.parse_args(argv)
    store = EventStore(Path(args.store).expanduser() if args.store else None)
    try:
        if args.command in (None, "dashboard"):
            return dashboard(store)
        if args.command == "status":
            print(json.dumps(status(store), ensure_ascii=False, indent=2))
        elif args.command == "processes":
            print(json.dumps(process_snapshot(), ensure_ascii=False, indent=2))
        elif args.command == "network":
            print(json.dumps(network_snapshot(), ensure_ascii=False, indent=2))
        elif args.command == "telemetry":
            print(json.dumps(telemetry_snapshot(), ensure_ascii=False, indent=2))
        elif args.command == "collect":
            print(json.dumps(collect(store), ensure_ascii=False, indent=2))
        elif args.command == "verify":
            targets = ["events", "audit"] if args.ledger == "all" else [args.ledger]
            results = {name: store.verify(store.events_path if name == "events" else store.audit_path) for name in targets}
            print(json.dumps(results, ensure_ascii=False, indent=2))
            return 0 if all(item["valid"] for item in results.values()) else 1
        elif args.command == "purge":
            result = store.purge_older_than(args.older_than_days, confirm=args.confirm)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (OSError, RuntimeError, ValueError, PermissionError, json.JSONDecodeError) as exc:
        print(f"ANTSPY: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
