#!/usr/bin/python3
"""HARPY WINBRIDGE: explicit Wine launcher using a dedicated user prefix.

This is compatibility plumbing, not a security sandbox. Windows executables can
still access files and networks available to the invoking Linux user.
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Sequence

DEFAULT_PREFIX = Path.home() / ".local" / "share" / "harpy" / "winbridge" / "default"


def _environment(prefix: Path = DEFAULT_PREFIX) -> dict[str, str]:
    env = os.environ.copy()
    env["WINEPREFIX"] = str(prefix)
    env.setdefault("WINEDEBUG", "-all")
    return env


def _run(command: Sequence[str], runner: Callable = subprocess.run,
         env: dict[str, str] | None = None, cwd: str | None = None) -> int:
    try:
        result = runner(list(command), check=False, env=env, cwd=cwd)
        return int(result.returncode)
    except FileNotFoundError:
        print(f"WINBRIDGE: comando não encontrado: {command[0]}", file=sys.stderr)
        return 127
    except OSError as exc:
        print(f"WINBRIDGE: não foi possível iniciar o processo: {exc}", file=sys.stderr)
        return 1


def status(prefix: Path = DEFAULT_PREFIX, which: Callable = shutil.which) -> int:
    wine = which("wine")
    if not wine:
        print("WINBRIDGE: Wine não instalado. Instale conscientemente com: hpm install wine")
        return 1
    print(f"Wine: {wine}")
    print(f"Prefixo isolado por usuário: {prefix}")
    print("Prefixo: inicializado" if prefix.is_dir() else "Prefixo: ainda não inicializado")
    print("Aviso: prefixo dedicado não é sandbox; programas podem acessar recursos do usuário.")
    return 0


def initialize(prefix: Path = DEFAULT_PREFIX, runner: Callable = subprocess.run,
               confirmer: Callable[[str], str] = input,
               which: Callable = shutil.which) -> int:
    wine = which("wine")
    wineboot = which("wineboot")
    if not wine or not wineboot:
        print("WINBRIDGE: wine e wineboot são necessários. Instale Wine primeiro.", file=sys.stderr)
        return 127
    if prefix.is_symlink():
        print("WINBRIDGE: o prefixo não pode ser um link simbólico.", file=sys.stderr)
        return 1
    if prefix.exists():
        if not prefix.is_dir():
            print(f"WINBRIDGE: o caminho do prefixo não é um diretório: {prefix}", file=sys.stderr)
            return 1
        if any(prefix.iterdir()):
            print(f"WINBRIDGE: o prefixo já contém dados; não será sobrescrito: {prefix}", file=sys.stderr)
            return 1
    print(f"Será criado um prefixo Wine dedicado em: {prefix}")
    print("Isso cria arquivos de configuração no diretório do usuário; não instala Windows.")
    try:
        answer = confirmer("Digite CREATE para continuar: ")
    except (EOFError, KeyboardInterrupt):
        print("\nWINBRIDGE: operação cancelada.")
        return 130
    if answer != "CREATE":
        print("WINBRIDGE: confirmação incorreta; nada foi criado.")
        return 1
    prefix.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        prefix.chmod(0o700)
    except OSError:
        pass
    return _run([wineboot, "--init"], runner, _environment(prefix))


def run_executable(path_text: str, prefix: Path = DEFAULT_PREFIX,
                   runner: Callable = subprocess.run,
                   confirmer: Callable[[str], str] = input,
                   which: Callable = shutil.which) -> int:
    wine = which("wine")
    if not wine:
        print("WINBRIDGE: Wine não instalado. Use 'hpm install wine' após revisar a transação.", file=sys.stderr)
        return 127
    if not prefix.is_dir() or prefix.is_symlink():
        print("WINBRIDGE: prefixo ausente ou inválido. Execute 'harpy-winbridge init' primeiro.", file=sys.stderr)
        return 2
    try:
        executable = Path(path_text).expanduser().resolve(strict=True)
    except (OSError, RuntimeError):
        print("WINBRIDGE: arquivo não encontrado ou caminho inválido.", file=sys.stderr)
        return 2
    if not executable.is_file() or executable.suffix.lower() != ".exe":
        print("WINBRIDGE: informe um arquivo .exe existente.", file=sys.stderr)
        return 2
    print(f"Executável selecionado: {executable}")
    print("Wine não é uma sandbox: o programa pode acessar arquivos e rede disponíveis ao seu usuário.")
    try:
        answer = confirmer("Digite RUN para executar: ")
    except (EOFError, KeyboardInterrupt):
        print("\nWINBRIDGE: execução cancelada.")
        return 130
    if answer != "RUN":
        print("WINBRIDGE: confirmação incorreta; o executável não foi iniciado.")
        return 1
    return _run([wine, str(executable)], runner, _environment(prefix), str(executable.parent))


def configure(prefix: Path = DEFAULT_PREFIX, runner: Callable = subprocess.run,
              which: Callable = shutil.which) -> int:
    winecfg = which("winecfg")
    if not winecfg:
        print("WINBRIDGE: winecfg não encontrado. Instale Wine primeiro.", file=sys.stderr)
        return 127
    if not prefix.is_dir() or prefix.is_symlink():
        print("WINBRIDGE: prefixo ausente ou inválido. Execute 'harpy-winbridge init' primeiro.", file=sys.stderr)
        return 2
    return _run([winecfg], runner, _environment(prefix))


def main(argv: Sequence[str] | None = None, runner: Callable = subprocess.run,
         confirmer: Callable[[str], str] = input, which: Callable = shutil.which) -> int:
    parser = argparse.ArgumentParser(
        prog="harpy-winbridge",
        description="WINBRIDGE — integração opcional de aplicativos Windows por Wine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status", help="verificar Wine e prefixo dedicado")
    sub.add_parser("init", help="criar prefixo dedicado após confirmação")
    sub.add_parser("config", help="abrir winecfg no prefixo dedicado")
    run_parser = sub.add_parser("run", help="executar um .exe após confirmação explícita")
    run_parser.add_argument("executable")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "status":
        return status(DEFAULT_PREFIX, which)
    if args.command == "init":
        return initialize(DEFAULT_PREFIX, runner, confirmer, which)
    if args.command == "config":
        return configure(DEFAULT_PREFIX, runner, which)
    if args.command == "run":
        return run_executable(args.executable, DEFAULT_PREFIX, runner, confirmer, which)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
