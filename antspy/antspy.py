#!/usr/bin/python3
"""ANTSPY: opt-in, local-only, read-only endpoint inventory for HARPY OS.

This first release deliberately avoids process arguments, file contents,
credentials, packet payloads, remote transmission, persistence, and remediation.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import platform
import socket
import sys
import time
from pathlib import Path
from typing import Callable, Iterable

MAX_EVIDENCE_BYTES = 1_000_000
MAX_MONITOR_SNAPSHOTS = 100
DEFAULT_MONITOR_DIR = Path.home() / ".local" / "state" / "harpy" / "antspy"
SOCKET_TABLES = ("tcp", "tcp6", "udp", "udp6")


def _read_text(path: Path, limit: int = 65536) -> str:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as stream:
            return stream.read(limit)
    except (OSError, PermissionError):
        return ""


def _memory(proc: Path) -> dict[str, int]:
    values: dict[str, int] = {}
    for line in _read_text(proc / "meminfo").splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[0].rstrip(":") in {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}:
            try:
                values[fields[0].rstrip(":")] = int(fields[1]) * 1024
            except ValueError:
                continue
    return values


def _socket_counts(proc: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for table in SOCKET_TABLES:
        lines = _read_text(proc / "net" / table).splitlines()
        # /proc/net/tcp* state 0A means LISTEN. UDP rows are counted only;
        # endpoint addresses and ports are intentionally not exported.
        if table.startswith("tcp"):
            counts[table] = sum(1 for row in lines[1:] if len(row.split()) > 3 and row.split()[3] == "0A")
        else:
            counts[table] = max(0, len(lines) - 1)
    return counts


def _interfaces(sys_root: Path) -> list[dict[str, str]]:
    result: list[dict[str, str]] = []
    net = sys_root / "class" / "net"
    try:
        entries = sorted(net.iterdir(), key=lambda item: item.name)
    except OSError:
        return result
    for entry in entries:
        # Only interface name and operational state are retained; no MAC/IP.
        name = entry.name
        if not name or len(name) > 32 or any(ch not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_.:-" for ch in name):
            continue
        state = _read_text(entry / "operstate", 128).strip() or "unknown"
        result.append({"name": name, "state": state[:32]})
    return result


def collect_snapshot(proc_root: str | Path = "/proc", sys_root: str | Path = "/sys") -> dict:
    proc, sysfs = Path(proc_root), Path(sys_root)
    uptime_fields = _read_text(proc / "uptime", 128).split()
    try:
        uptime_seconds = round(float(uptime_fields[0]), 2)
    except (IndexError, ValueError):
        uptime_seconds = None
    load_fields = _read_text(proc / "loadavg", 128).split()
    loads = load_fields[:3] if len(load_fields) >= 3 else []
    processes = 0
    try:
        processes = sum(1 for item in proc.iterdir() if item.name.isdecimal())
    except OSError:
        pass
    return {
        "schema": "harpy.antspy.snapshot.v1",
        "captured_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "host": {
            "hostname": socket.gethostname(),
            "kernel": platform.release(),
            "architecture": platform.machine(),
        },
        "uptime_seconds": uptime_seconds,
        "load_average": loads,
        "memory_bytes": _memory(proc),
        "process_count": processes,
        "network_interfaces": _interfaces(sysfs),
        "listening_or_bound_socket_counts": _socket_counts(proc),
        "collection": {
            "mode": "local-read-only",
            "process_arguments_collected": False,
            "file_contents_collected": False,
            "network_payloads_collected": False,
            "remote_transmission": False,
        },
    }


def _canonical_json(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write_evidence(snapshot: dict, destination: str | Path) -> tuple[Path, str]:
    path = Path(destination).expanduser()
    payload = _canonical_json(snapshot)
    if len(payload) > MAX_EVIDENCE_BYTES:
        raise ValueError("evidence snapshot exceeds the 1 MB safety limit")
    digest = hashlib.sha256(payload).hexdigest()
    sidecar = Path(str(path) + ".sha256")
    created: list[Path] = []
    try:
        for target, data in ((path, payload), (sidecar, (digest + "  " + path.name + "\n").encode("utf-8"))):
            flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            fd = os.open(target, flags, 0o600)
            created.append(target)
            with os.fdopen(fd, "wb") as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
    except Exception:
        # Only remove files created by this invocation; never overwrite an
        # existing evidence file. A partial pair is not reported as successful.
        for target in reversed(created):
            try:
                target.unlink()
            except OSError:
                pass
        raise
    return path, digest



def monitor(interval: int, duration: int, output_dir: str | Path = DEFAULT_MONITOR_DIR,
            confirmer: Callable[[str], str] = input,
            collector: Callable[[], dict] = collect_snapshot,
            clock: Callable[[], float] = time.monotonic,
            sleeper: Callable[[float], None] = time.sleep) -> int:
    """Run an explicitly approved, bounded foreground collection session."""
    if not 60 <= interval <= 3600 or not 60 <= duration <= 86400:
        print("ANTSPY: intervalo deve ser 60–3600 s e duração 60–86400 s.", file=sys.stderr)
        return 2
    expected = duration // interval + 1
    if expected > MAX_MONITOR_SNAPSHOTS:
        print(f"ANTSPY: sessão excederia o limite de {MAX_MONITOR_SNAPSHOTS} snapshots.", file=sys.stderr)
        return 2
    destination = Path(output_dir).expanduser()
    if destination.is_symlink():
        print("ANTSPY: diretório de evidências não pode ser link simbólico.", file=sys.stderr)
        return 2
    if destination.exists() and not destination.is_dir():
        print("ANTSPY: destino de evidências existe, mas não é um diretório.", file=sys.stderr)
        return 2
    existing_snapshots = (
        sum(1 for item in destination.glob("snapshot-*.json") if item.is_file())
        if destination.exists() else 0
    )
    if existing_snapshots + expected > MAX_MONITOR_SNAPSHOTS:
        print(
            f"ANTSPY: o diretório já contém {existing_snapshots} snapshots; "
            f"a sessão ultrapassaria o limite total de {MAX_MONITOR_SNAPSHOTS}. "
            "Arquive ou remova evidências antigas explicitamente.",
            file=sys.stderr,
        )
        return 2
    print(f"ANTSPY: coleta local somente leitura por até {duration} segundos.")
    print(f"Intervalo: {interval} s | máximo de snapshots: {expected}")
    print(f"Destino: {destination}")
    print("Nenhum daemon será instalado; nenhum dado será enviado pela rede.")
    try:
        answer = confirmer("Digite MONITOR para iniciar: ")
    except (EOFError, KeyboardInterrupt):
        print("\nANTSPY: monitoramento cancelado.")
        return 130
    if answer != "MONITOR":
        print("ANTSPY: confirmação incorreta; nenhuma coleta iniciada.")
        return 1
    try:
        destination.mkdir(parents=True, exist_ok=True, mode=0o700)
        destination.chmod(0o700)
    except OSError as exc:
        print(f"ANTSPY: não foi possível preparar o diretório: {exc}", file=sys.stderr)
        return 2

    started = clock()
    count = 0
    try:
        while count < MAX_MONITOR_SNAPSHOTS:
            elapsed = clock() - started
            if elapsed > duration:
                break
            snapshot = collector()
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            path = destination / f"snapshot-{stamp}-{count:03d}.json"
            write_evidence(snapshot, path)
            count += 1
            print(f"ANTSPY: evidência {count}/{expected} salva: {path.name}")
            elapsed = clock() - started
            if elapsed >= duration or count >= expected:
                break
            sleeper(min(interval, duration - elapsed))
    except KeyboardInterrupt:
        print("\nANTSPY: sessão interrompida pelo operador.")
        return 130
    except (OSError, ValueError) as exc:
        print(f"ANTSPY: sessão encerrada por erro de evidência: {exc}", file=sys.stderr)
        return 2
    print(f"ANTSPY: sessão finalizada; {count} snapshots locais criados.")
    return 0


def verify_evidence(path_value: str | Path) -> bool:
    path = Path(path_value).expanduser()
    sidecar = Path(str(path) + ".sha256")
    try:
        if path.stat().st_size > MAX_EVIDENCE_BYTES:
            return False
        expected = sidecar.read_text(encoding="utf-8").split()[0]
        if len(expected) != 64 or any(ch not in "0123456789abcdef" for ch in expected.lower()):
            return False
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        return actual == expected.lower()
    except (OSError, IndexError, UnicodeError):
        return False


def main(argv: Iterable[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="antspy",
        description="ANTSPY — inventário local, explícito e somente leitura do HARPY OS.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="exibe um resumo local sem gravar evidências")
    snapshot_parser = sub.add_parser("snapshot", help="gera evidência JSON local com SHA-256")
    snapshot_parser.add_argument("--output", required=True, help="novo caminho; arquivos existentes nunca são sobrescritos")
    monitor_parser = sub.add_parser("monitor", help="coleta snapshots locais em sessão limitada e aprovada")
    monitor_parser.add_argument("--interval", type=int, default=60, help="intervalo em segundos (60–3600)")
    monitor_parser.add_argument("--duration", type=int, default=3600, help="duração total em segundos (60–86400)")
    monitor_parser.add_argument("--output-dir", default=str(DEFAULT_MONITOR_DIR), help="diretório local de evidências")
    verify_parser = sub.add_parser("verify", help="verifica o SHA-256 de um snapshot")
    verify_parser.add_argument("path", help="caminho do snapshot JSON")
    args = parser.parse_args(list(argv) if argv is not None else None)

    if args.command == "monitor":
        return monitor(args.interval, args.duration, args.output_dir)
    if args.command == "verify":
        valid = verify_evidence(args.path)
        print("ANTSPY: integridade SHA-256 válida." if valid else "ANTSPY: falha de integridade ou evidência ausente.", file=sys.stdout if valid else sys.stderr)
        return 0 if valid else 1

    snapshot = collect_snapshot()
    if args.command == "status":
        host = snapshot["host"]
        memory = snapshot["memory_bytes"]
        print(f"ANTSPY local — {host['hostname']} ({host['architecture']})")
        print(f"Kernel: {host['kernel']}")
        print(f"Uptime: {snapshot['uptime_seconds']} s | processos: {snapshot['process_count']}")
        print(f"RAM disponível: {memory.get('MemAvailable', 0)} bytes")
        print(f"Interfaces: {len(snapshot['network_interfaces'])}")
        print("Modo: somente leitura; sem transmissão remota.")
        return 0

    try:
        path, digest = write_evidence(snapshot, args.output)
    except (OSError, ValueError) as exc:
        print(f"ANTSPY: não foi possível salvar evidência: {exc}", file=sys.stderr)
        return 2
    print(f"Evidência salva: {path}")
    print(f"SHA-256: {digest}")
    print("Nenhum dado foi enviado pela rede; o arquivo foi criado sem sobrescrever outro.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
