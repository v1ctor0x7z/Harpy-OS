#!/usr/bin/python3
"""HPM: conservative Debian APT frontend with explicit transaction approval."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from typing import Callable, Sequence

PACKAGE_RE = re.compile(r"^[a-z0-9][a-z0-9+.-]*(?::[a-z0-9]+)?$")
MAX_PACKAGES = 32


DEFAULT_COMMAND_TIMEOUT_SECONDS = 120
TRANSACTION_TIMEOUT_SECONDS = 1800


def _run(command: Sequence[str], runner: Callable = subprocess.run,
         timeout: int = DEFAULT_COMMAND_TIMEOUT_SECONDS) -> int:
    try:
        result = runner(list(command), check=False, text=True, timeout=timeout)
        return int(result.returncode)
    except FileNotFoundError:
        print(f"HPM: comando necessário não encontrado: {command[0]}", file=sys.stderr)
        return 127
    except subprocess.TimeoutExpired:
        print(f"HPM: operação excedeu o limite de {timeout} segundos.", file=sys.stderr)
        return 124


def validate_packages(packages: Sequence[str]) -> list[str]:
    if not packages or len(packages) > MAX_PACKAGES:
        raise ValueError(f"Informe entre 1 e {MAX_PACKAGES} pacotes.")
    clean = []
    for package in packages:
        if not PACKAGE_RE.fullmatch(package):
            raise ValueError(f"Nome de pacote inválido: {package!r}")
        clean.append(package)
    return clean


def transaction(action: str, packages: Sequence[str] | None = None,
                runner: Callable = subprocess.run,
                confirmer: Callable[[str], str] = input) -> int:
    if action not in {"install", "remove", "upgrade"}:
        raise ValueError("Ação de transação não permitida.")
    clean = validate_packages(packages or []) if action != "upgrade" else []
    if action == "upgrade" and packages:
        raise ValueError("dist-upgrade não aceita nomes de pacote nesta interface.")

    simulated = ["apt-get", "--simulate", action if action != "upgrade" else "dist-upgrade"]
    if clean:
        simulated += ["--", *clean]
    print("HPM: simulando a transação; nenhuma alteração será aplicada nesta etapa.")
    if _run(simulated, runner, timeout=TRANSACTION_TIMEOUT_SECONDS) != 0:
        return 1

    phrase = {"install": "INSTALL", "remove": "REMOVE", "upgrade": "UPGRADE"}[action]
    target = ", ".join(clean) if clean else "todos os pacotes atualizáveis"
    print(f"Transação solicitada: {action} — {target}")
    print(f"Para autorizar, digite exatamente {phrase}. O APT ainda poderá pedir confirmação.")
    try:
        answer = confirmer("> ")
    except (EOFError, KeyboardInterrupt):
        print("\nHPM: transação cancelada.")
        return 130
    if answer != phrase:
        print("HPM: confirmação não corresponde; nenhuma alteração aplicada.")
        return 1

    command = ["sudo", "apt-get", action if action != "upgrade" else "dist-upgrade"]
    if clean:
        command += ["--", *clean]
    print("HPM: iniciando transação aprovada via APT.")
    return _run(command, runner, timeout=TRANSACTION_TIMEOUT_SECONDS)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hpm",
        description="HPM — interface conservadora para o gerenciador de pacotes Debian APT.",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("installed", help="lista pacotes instalados (somente leitura)")
    sub.add_parser("updates", help="lista atualizações disponíveis (somente leitura)")
    search = sub.add_parser("search", help="pesquisa nos índices APT")
    search.add_argument("query", nargs="+")
    info = sub.add_parser("info", help="exibe metadados de um pacote")
    info.add_argument("package")
    for action in ("install", "remove"):
        item = sub.add_parser(action, help=f"simula e solicita aprovação para {action}")
        item.add_argument("packages", nargs="+")
    sub.add_parser("upgrade", help="simula e solicita aprovação para dist-upgrade")
    return parser


def main(argv: Sequence[str] | None = None, runner: Callable = subprocess.run,
         confirmer: Callable[[str], str] = input) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "installed":
        return _run(["dpkg-query", "-W", "-f=${binary:Package}\t${Version}\n"], runner)
    if args.command == "updates":
        return _run(["apt", "list", "--upgradable"], runner)
    if args.command == "search":
        return _run(["apt-cache", "search", " ".join(args.query)], runner)
    if args.command == "info":
        try:
            package = validate_packages([args.package])[0]
        except ValueError as exc:
            print(f"HPM: {exc}", file=sys.stderr)
            return 2
        return _run(["apt-cache", "show", package], runner)
    if args.command in {"install", "remove"}:
        try:
            packages = validate_packages(args.packages)
        except ValueError as exc:
            print(f"HPM: {exc}", file=sys.stderr)
            return 2
        return transaction(args.command, packages, runner, confirmer)
    if args.command == "upgrade":
        return transaction("upgrade", [], runner, confirmer)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
