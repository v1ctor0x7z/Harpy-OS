#!/usr/bin/python3
"""Local, opt-in, four-tier memory store for HORUS AI.

Memory is disabled until the operator explicitly enables it. Records are plain
JSONL, stored with owner-only permissions, bounded in size, and never uploaded.
"""
from __future__ import annotations

import json
import os
import re
import time
import uuid
from pathlib import Path
from typing import Any

LEVELS = ("working", "episodic", "semantic", "procedural")
MAX_RECORD_CHARS = 8_000
MAX_FILE_BYTES = 2_000_000
MAX_RESULTS = 100

_SECRET_PATTERNS = (
    (re.compile(r"(?i)(authorization\\s*:\\s*bearer\\s+)[A-Za-z0-9._~+/-]+=*"), r"\\1[REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key|client[_-]?secret|access[_-]?token|password|passwd|secret)(\\s*[:=]\\s*)[^\\s,;]+"), r"\\1\\2[REDACTED]"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\\s\\S]*?-----END [A-Z ]*PRIVATE KEY-----"), "[REDACTED PRIVATE KEY]"),
    (re.compile(r"\\bAKIA[0-9A-Z]{16}\\b"), "[REDACTED AWS ACCESS KEY]"),
)


def redact(text: str) -> str:
    for pattern, replacement in _SECRET_PATTERNS:
        text = pattern.sub(replacement, text)
    return text


class MemoryStore:
    """Four distinct local memory tiers with explicit opt-in."""

    def __init__(self, root: Path | str | None = None):
        self.root = Path(root) if root is not None else (
            Path.home() / ".local" / "share" / "harpy" / "horus" / "memory"
        )
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        try:
            self.root.chmod(0o700)
        except OSError:
            pass
        self.enabled_file = self.root / ".enabled"
        self.audit_file = self.root / "audit.jsonl"

    @property
    def enabled(self) -> bool:
        return self.enabled_file.is_file() and self.enabled_file.read_text(
            encoding="utf-8"
        ).strip() == "enabled"

    def set_enabled(self, enabled: bool) -> None:
        if enabled:
            fd = os.open(self.enabled_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write("enabled\\n")
            self._audit("memory_enabled")
        else:
            self.enabled_file.unlink(missing_ok=True)
            self._audit("memory_disabled")

    def _path(self, level: str) -> Path:
        if level not in LEVELS:
            raise ValueError(f"Camada inválida. Escolha: {', '.join(LEVELS)}")
        return self.root / f"{level}.jsonl"

    def _audit(self, event: str, level: str | None = None) -> None:
        record = {"time": int(time.time()), "event": event, "level": level}
        self._append(self.audit_file, record, MAX_FILE_BYTES)

    @staticmethod
    def _append(path: Path, record: dict[str, Any], max_bytes: int) -> None:
        encoded = (json.dumps(record, ensure_ascii=False, separators=(",", ":")) + "\\n").encode("utf-8")
        current = path.stat().st_size if path.exists() else 0
        if current + len(encoded) > max_bytes:
            raise RuntimeError(f"Limite de armazenamento atingido: {path.name}")
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
        with os.fdopen(fd, "ab") as handle:
            handle.write(encoded)

    def add(self, level: str, content: str, *, tags: list[str] | None = None) -> str:
        if not self.enabled:
            raise PermissionError("Memória desativada. Habilite explicitamente com 'horus memory enable'.")
        path = self._path(level)
        clean = redact(str(content)).strip()
        if not clean:
            raise ValueError("A memória não pode estar vazia.")
        if len(clean) > MAX_RECORD_CHARS:
            raise ValueError(f"Registro excede {MAX_RECORD_CHARS} caracteres.")
        safe_tags = [redact(str(tag))[:64] for tag in (tags or [])[:12]]
        record = {
            "id": uuid.uuid4().hex,
            "time": int(time.time()),
            "level": level,
            "content": clean,
            "tags": safe_tags,
        }
        self._append(path, record, MAX_FILE_BYTES)
        self._audit("memory_added", level)
        return record["id"]

    def search(self, query: str, *, level: str | None = None, limit: int = 20) -> list[dict[str, Any]]:
        if not self.enabled:
            return []
        if level is not None:
            paths = [self._path(level)]
        else:
            paths = [self._path(item) for item in LEVELS]
        terms = [term.casefold() for term in query.split() if term]
        found: list[dict[str, Any]] = []
        for path in paths:
            if not path.exists():
                continue
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    try:
                        record = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    haystack = (record.get("content", "") + " " + " ".join(record.get("tags", []))).casefold()
                    if not terms or all(term in haystack for term in terms):
                        found.append(record)
        found.sort(key=lambda item: item.get("time", 0), reverse=True)
        return found[:max(1, min(int(limit), MAX_RESULTS))]

    def clear(self, level: str) -> None:
        path = self._path(level)
        path.unlink(missing_ok=True)
        self._audit("memory_cleared", level)

    def status(self) -> dict[str, Any]:
        counts = {}
        for level in LEVELS:
            path = self._path(level)
            counts[level] = sum(1 for _ in path.open("r", encoding="utf-8")) if path.exists() else 0
        return {"enabled": self.enabled, "root": str(self.root), "records": counts}
