#!/usr/bin/env python3
"""WINBRIDGE: cautious Windows application compatibility foundation.

Wine prefixes provide application-level configuration separation; they are NOT
a security sandbox. Never run untrusted Windows binaries on a sensitive host.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


DEFAULT_HOME = Path.home() / ".local" / "share" / "harpy" / "winbridge"


def winbridge_home() -> Path:
    return Path(os.environ.get("WINBRIDGE_HOME", str(DEFAULT_HOME))).expanduser()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def inspect_executable(value: str | Path) -> dict[str, Any]:
    path = Path(value).expanduser()
    try:
        resolved = path.resolve(strict=True)
    except OSError as exc:
        raise ValueError(f"Arquivo não encontrado: {exc}") from exc
    if not resolved.is_file():
        raise ValueError("O caminho informado não é um arquivo regular.")
    if resolved.stat().st_size < 2:
        raise ValueError("Arquivo pequeno demais para ser um executável Windows.")
    with resolved.open("rb") as stream:
        signature = stream.read(2)
    if signature != b"MZ":
        raise ValueError("Assinatura MZ ausente; o arquivo não foi reconhecido como PE/Windows.")
    return {
        "path": str(resolved),
        "size_bytes": resolved.stat().st_size,
        "sha256": sha256_file(resolved),
        "format": "PE candidate (MZ signature; not a malware verdict)",
        "execution_performed": False,
    }


def app_prefix_name(executable: dict[str, Any]) -> str:
    stem = Path(executable["path"]).stem.lower()
    safe = re.sub(r"[^a-z0-9]+", "-", stem).strip("-")[:32] or "windows-app"
    return f"{safe}-{executable['sha256'][:10]}"


def create_prefix(executable: dict[str, Any], home: Path | None = None) -> Path:
    root = (home or winbridge_home()) / "prefixes"
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    prefix = root / app_prefix_name(executable)
    prefix.mkdir(mode=0o700, parents=False, exist_ok=True)
    try:
        prefix.chmod(0o700)
    except OSError:
        pass
    return prefix


def runtime_status() -> dict[str, Any]:
    return {
        "wine": shutil.which("wine"),
        "wineboot": shutil.which("wineboot"),
        "winetricks": shutil.which("winetricks"),
        "qemu_system_x86_64": shutil.which("qemu-system-x86_64"),
        "kvm_device": Path("/dev/kvm").exists(),
        "prefix_root": str(winbridge_home() / "prefixes"),
        "note": "Wine prefixes isolate configuration, not host privileges or kernel access.",
    }


def initialize_prefix(prefix: Path) -> None:
    wineboot = shutil.which("wineboot")
    if not wineboot:
        raise RuntimeError("wineboot não encontrado. Instale o Wine antes de criar prefixos.")
    env = os.environ.copy()
    env["WINEPREFIX"] = str(prefix)
    env.setdefault("WINEARCH", "win64")
    completed = subprocess.run(
        [wineboot, "-u"], env=env, check=False,
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, timeout=180,
    )
    if completed.returncode:
        raise RuntimeError(completed.stderr.strip() or "Falha ao inicializar o prefixo Wine.")


def run_executable(executable: dict[str, Any], prefix: Path, confirm: bool = False) -> int:
    if not confirm:
        raise PermissionError("Execução bloqueada: informe --confirm-run após revisar o arquivo.")
    wine = shutil.which("wine")
    if not wine:
        raise RuntimeError("Wine não encontrado. Instale o Wine antes de executar.")
    env = os.environ.copy()
    env["WINEPREFIX"] = str(prefix)
    env.setdefault("WINEDEBUG", "-all")
    completed = subprocess.run(
        [wine, executable["path"]], env=env, check=False,
        stdin=None, timeout=None,
    )
    return completed.returncode


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="winbridge", description="Compatibilidade Windows no HARPY OS")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="Mostrar mecanismos de compatibilidade disponíveis")
    inspect_parser = commands.add_parser("inspect", help="Inspecionar um .exe sem executá-lo")
    inspect_parser.add_argument("executable")
    prefix_parser = commands.add_parser("prefix-create", help="Criar prefixo Wine isolado por aplicativo")
    prefix_parser.add_argument("executable")
    run_parser = commands.add_parser("run", help="Executar .exe com Wine após confirmação")
    run_parser.add_argument("executable")
    run_parser.add_argument("--confirm-run", action="store_true", help="Confirma explicitamente a execução")
    args = parser.parse_args(argv)

    try:
        if args.command == "status":
            print(json.dumps(runtime_status(), ensure_ascii=False, indent=2))
            return 0
        details = inspect_executable(args.executable)
        if args.command == "inspect":
            print(json.dumps(details, ensure_ascii=False, indent=2))
            return 0
        prefix = create_prefix(details)
        if args.command == "prefix-create":
            initialize_prefix(prefix)
            print(json.dumps({"prefix": str(prefix), "initialized": True}, ensure_ascii=False))
            return 0
        return run_executable(details, prefix, confirm=args.confirm_run)
    except (ValueError, RuntimeError, PermissionError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"winbridge: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
