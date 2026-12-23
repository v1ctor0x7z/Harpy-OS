#!/usr/bin/python3
"""Local, opt-in, four-tier memory store for HORUS AI."""
from __future__ import annotations

import fcntl
import json
import os
import re
import stat
import time
import uuid
from pathlib import Path
from typing import Any

LEVELS = ("working", "episodic", "semantic", "procedural")
MAX_RECORD_CHARS = 8_000
MAX_FILE_BYTES = 2_000_000
MAX_RESULTS = 100
MAX_QUERY_CHARS = 2_000
MAX_QUERY_TERMS = 32

_SECRET_PATTERNS = (
    (re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._~+/-]+=*"), r"\1[REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key|client[_-]?secret|access[_-]?token|password|passwd|secret)(\s*[:=]\s*)[^\s,;]+"), r"\1\2[REDACTED]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED PRIVATE KEY]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED AWS ACCESS KEY]"),
)


def redact(text: str) -> str:
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def _open_private_memory_directory(path: Path) -> int:
    """Create/open every path component without following symlinks."""
    absolute = Path(os.path.abspath(os.fspath(path)))
    parts = absolute.parts
    if len(parts) < 2 or parts[0] != os.sep:
        raise ValueError("O diretório de memória precisa ser absoluto e não pode ser a raiz.")

    flags = os.O_RDONLY | getattr(os, "O_DIRECTORY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
    current_fd = os.open(os.sep, flags)
    try:
        for index, component in enumerate(parts[1:]):
            try:
                next_fd = os.open(component, flags, dir_fd=current_fd)
            except FileNotFoundError:
                try:
                    os.mkdir(component, 0o700, dir_fd=current_fd)
                except FileExistsError:
                    # Another HORÚS process created this directory concurrently.
                    pass
                next_fd = os.open(component, flags, dir_fd=current_fd)

            info = os.fstat(next_fd)
            if not stat.S_ISDIR(info.st_mode):
                os.close(next_fd)
                raise PermissionError(f"Componente do diretório de memória não é diretório: {component}")

            is_final = index == len(parts[1:]) - 1
            if is_final:
                if hasattr(os, "getuid") and info.st_uid != os.getuid():
                    os.close(next_fd)
                    raise PermissionError("Diretório de memória pertence a outro usuário.")
                os.fchmod(next_fd, 0o700)

            os.close(current_fd)
            current_fd = next_fd

        return current_fd
    except Exception:
        os.close(current_fd)
        raise


class MemoryStore:
    """Four distinct local memory tiers with explicit opt-in."""

    def __init__(self, root: Path | str | None = None):
        self.root = Path(root) if root is not None else (
            Path.home() / ".local" / "share" / "harpy" / "horus" / "memory"
        )
        # Keep this descriptor open: every later operation is relative to the
        # exact directory inode that was validated, not a re-resolved path.
        self._root_fd = _open_private_memory_directory(self.root)
        self.enabled_file = self.root / ".enabled"  # display/test convenience only
        self.audit_file = self.root / "audit.jsonl"  # display/test convenience only

    def close(self) -> None:
        """Close the pinned directory descriptor; safe to call more than once."""
        fd = getattr(self, "_root_fd", -1)
        if fd >= 0:
            os.close(fd)
            self._root_fd = -1

    def __del__(self) -> None:
        try:
            self.close()
        except OSError:
            pass

    @property
    def enabled(self) -> bool:
        try:
            marker = self._read_text_file(".enabled", 64)
        except FileNotFoundError:
            return False
        return marker.strip() == "enabled"

    def set_enabled(self, enabled: bool) -> None:
        if enabled:
            flags = os.O_WRONLY | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
            flags |= getattr(os, "O_CLOEXEC", 0)
            fd = os.open(".enabled", flags, 0o600, dir_fd=self._root_fd)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                info = os.fstat(fd)
                if not stat.S_ISREG(info.st_mode):
                    raise PermissionError("Marcador de memória não é um arquivo regular.")
                if hasattr(os, "getuid") and info.st_uid != os.getuid():
                    raise PermissionError("Marcador de memória pertence a outro usuário.")
                if info.st_nlink != 1:
                    raise PermissionError("Marcador de memória possui links adicionais.")
                os.fchmod(fd, 0o600)
                os.ftruncate(fd, 0)
                os.lseek(fd, 0, os.SEEK_SET)
                os.write(fd, b"enabled\n")
                os.fsync(fd)
            finally:
                try:
                    fcntl.flock(fd, fcntl.LOCK_UN)
                finally:
                    os.close(fd)
            self._audit("memory_enabled")
        else:
            # unlink removes a symlink itself; it never follows its target.
            try:
                os.unlink(".enabled", dir_fd=self._root_fd)
            except FileNotFoundError:
                pass
            self._audit("memory_disabled")

    def _path(self, level: str) -> str:
        if level not in LEVELS:
            raise ValueError(f"Camada inválida. Escolha: {', '.join(LEVELS)}")
        return f"{level}.jsonl"

    def _audit(self, event: str, level: str | None = None) -> None:
        record = {"time": int(time.time()), "event": event, "level": level}
        self._append("audit.jsonl", record, MAX_FILE_BYTES)

    def _append(self, filename: str, record: dict[str, Any], max_bytes: int) -> None:
        encoded = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")
        flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0)
        flags |= getattr(os, "O_CLOEXEC", 0)
        fd = os.open(filename, flags, 0o600, dir_fd=self._root_fd)
        with os.fdopen(fd, "ab") as handle:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX)
            try:
                info = os.fstat(handle.fileno())
                if not stat.S_ISREG(info.st_mode):
                    raise PermissionError(f"Memória não é um arquivo regular: {filename}")
                if hasattr(os, "getuid") and info.st_uid != os.getuid():
                    raise PermissionError(f"Arquivo de memória pertence a outro usuário: {filename}")
                if info.st_nlink != 1:
                    raise PermissionError(f"Arquivo de memória possui links adicionais: {filename}")
                os.fchmod(handle.fileno(), 0o600)
                if info.st_size + len(encoded) > max_bytes:
                    raise RuntimeError(f"Limite de armazenamento atingido: {filename}")
                handle.write(encoded)
                handle.flush()
                os.fsync(handle.fileno())
            finally:
                fcntl.flock(handle.fileno(), fcntl.LOCK_UN)

    def _read_text_file(self, filename: str, max_bytes: int) -> str:
        flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_CLOEXEC", 0)
        fd = os.open(filename, flags, dir_fd=self._root_fd)
        with os.fdopen(fd, "rb") as handle:
            info = os.fstat(handle.fileno())
            if not stat.S_ISREG(info.st_mode):
                raise PermissionError(f"Memória não é um arquivo regular: {filename}")
            if hasattr(os, "getuid") and info.st_uid != os.getuid():
                raise PermissionError(f"Arquivo de memória pertence a outro usuário: {filename}")
            if info.st_nlink != 1:
                raise PermissionError(f"Arquivo de memória possui links adicionais: {filename}")
            os.fchmod(handle.fileno(), 0o600)
            if info.st_size > max_bytes:
                raise RuntimeError(f"Arquivo excede o limite de armazenamento: {filename}")
            raw = handle.read(max_bytes + 1)
            if len(raw) > max_bytes:
                raise RuntimeError(f"Arquivo excede o limite de armazenamento: {filename}")
        return raw.decode("utf-8")

    def add(self, level: str, content: str, *, tags: list[str] | None = None) -> str:
        if not self.enabled:
            raise PermissionError("Memória desativada. Habilite explicitamente com 'horus memory enable'.")
        filename = self._path(level)
        if not isinstance(content, str):
            raise TypeError("O conteúdo da memória deve ser texto.")
        if len(content) > MAX_RECORD_CHARS:
            raise ValueError(f"Registro excede {MAX_RECORD_CHARS} caracteres.")
        clean = redact(content).strip()
        if not clean:
            raise ValueError("A memória não pode estar vazia.")
        if tags is not None and not isinstance(tags, list):
            raise TypeError("As tags da memória devem ser uma lista de textos.")
        if tags is not None and len(tags) > 12:
            raise ValueError("Cada registro pode conter até 12 tags.")
        if tags and any(not isinstance(tag, str) or len(tag) > 256 for tag in tags):
            raise TypeError("Cada tag deve ser texto com até 256 caracteres.")
        safe_tags = [redact(tag)[:64] for tag in (tags or [])]
        record = {
            "id": uuid.uuid4().hex,
            "time": int(time.time()),
            "level": level,
            "content": clean,
            "tags": safe_tags,
        }
        self._append(filename, record, MAX_FILE_BYTES)
        self._audit("memory_added", level)
        return record["id"]

    def search(self, query: str, *, level: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        if not self.enabled:
            return []
        if not isinstance(query, str) or len(query) > MAX_QUERY_CHARS:
            raise ValueError(f"A consulta deve ter até {MAX_QUERY_CHARS} caracteres.")
        filenames = [self._path(level)] if level is not None else [self._path(item) for item in LEVELS]
        terms = [term.casefold() for term in query.split() if term]
        if len(terms) > MAX_QUERY_TERMS:
            raise ValueError(f"A consulta pode ter até {MAX_QUERY_TERMS} termos.")
        try:
            result_limit = max(1, min(int(limit), MAX_RESULTS))
        except (TypeError, ValueError):
            raise ValueError("Limite de resultados inválido.") from None
        found: list[dict[str, Any]] = []
        for filename in filenames:
            try:
                raw = self._read_text_file(filename, MAX_FILE_BYTES)
            except FileNotFoundError:
                continue
            for line in raw.splitlines():
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(record, dict) or not isinstance(record.get("content"), str):
                    continue
                tags = record.get("tags", [])
                if not isinstance(tags, list):
                    tags = []
                safe_tags = [tag for tag in tags if isinstance(tag, str)]
                haystack = (record["content"] + " " + " ".join(safe_tags)).casefold()
                if not terms or all(term in haystack for term in terms):
                    found.append(record)
        found.sort(key=lambda item: item.get("time", 0) if isinstance(item.get("time", 0), int) else 0,
                   reverse=True)
        return found[:result_limit]

    def clear(self, level: str, *, confirm: bool = False) -> None:
        filename = self._path(level)
        if not confirm:
            raise PermissionError("Limpeza de memória exige confirmação explícita (--confirm).")
        try:
            info = os.stat(filename, dir_fd=self._root_fd, follow_symlinks=False)
        except FileNotFoundError:
            info = None
        if info is not None:
            if not stat.S_ISREG(info.st_mode) or stat.S_ISLNK(info.st_mode):
                raise PermissionError("A camada de memória não é um arquivo regular; limpeza bloqueada.")
            if hasattr(os, "getuid") and info.st_uid != os.getuid():
                raise PermissionError("A camada de memória pertence a outro usuário.")
            if info.st_nlink != 1:
                raise PermissionError("A camada de memória possui links adicionais.")
        self._audit("memory_clear_requested", level)
        try:
            os.unlink(filename, dir_fd=self._root_fd)
        except FileNotFoundError:
            pass
        self._audit("memory_cleared", level)

    def status(self) -> dict[str, Any]:
        counts = {}
        for level in LEVELS:
            filename = self._path(level)
            try:
                raw = self._read_text_file(filename, MAX_FILE_BYTES)
            except FileNotFoundError:
                counts[level] = 0
            else:
                counts[level] = sum(1 for line in raw.splitlines() if line.strip())
        return {"enabled": self.enabled, "root": str(self.root), "records": counts}
