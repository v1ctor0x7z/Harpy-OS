#!/usr/bin/env python3
"""Read-only digital-forensics workbench for operator-authorized evidence review.

Source images and memory dumps are opened read-only. Case metadata is stored
separately in a local SQLite database with a tamper-evident (not immutable)
hash-chained audit log. No remediation or evidence alteration is provided.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import sqlite3
import subprocess
import sys
from datetime import datetime, timezone
from urllib.parse import quote

MAX_TOOL_OUTPUT = 2_000_000
MAX_EVENTS = 50_000
IMAGE_TOOLS = ("img_stat", "mmls", "fls")
MEMORY_PLUGINS = {
    "windows.pslist", "windows.pstree", "windows.netscan", "windows.cmdline",
    "windows.dlllist", "windows.malfind", "windows.filescan",
    "linux.pslist", "linux.pstree", "linux.sockstat",
    "mac.pslist",
}
BROWSER_QUERIES = {
    "chrome": ("SELECT url, title, last_visit_time, visit_count FROM urls ORDER BY last_visit_time DESC LIMIT ?", "last_visit_time"),
    "edge": ("SELECT url, title, last_visit_time, visit_count FROM urls ORDER BY last_visit_time DESC LIMIT ?", "last_visit_time"),
    "firefox": ("SELECT url, title, last_visit_date, visit_count FROM moz_places ORDER BY last_visit_date DESC LIMIT ?", "last_visit_date"),
}

class ForensicsError(RuntimeError):
    pass

def _regular_file(path: str | Path) -> Path:
    p = Path(path).expanduser()
    try:
        st = p.lstat()
    except OSError as exc:
        raise ForensicsError(f"Cannot stat evidence source: {exc}") from exc
    if p.is_symlink() or not p.is_file():
        raise ForensicsError("Evidence source must be a regular, non-symlink file.")
    return p.resolve(strict=True)

def sha256_file(path: str | Path, chunk_size: int = 1024 * 1024) -> dict:
    p = _regular_file(path)
    digest = hashlib.sha256()
    size = 0
    with p.open("rb") as stream:
        while True:
            chunk = stream.read(chunk_size)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
    return {"path": str(p), "size_bytes": size, "sha256": digest.hexdigest(),
            "hashed_at_utc": datetime.now(timezone.utc).isoformat()}

def _run_readonly(binary: str, args: list[str], timeout: int = 120) -> dict:
    executable = shutil.which(binary)
    if not executable:
        raise ForensicsError(f"Optional forensic tool not installed: {binary}")
    try:
        completed = subprocess.run(
            [executable, *args], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, errors="replace", timeout=timeout,
            check=False, shell=False, env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                                           "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
        )
    except subprocess.TimeoutExpired as exc:
        raise ForensicsError(f"{binary} timed out after {timeout}s") from exc
    output = completed.stdout[:MAX_TOOL_OUTPUT]
    error = completed.stderr[:20_000]
    return {"tool": binary, "exit_code": completed.returncode, "stdout": output,
            "stderr": error, "truncated": len(completed.stdout) > MAX_TOOL_OUTPUT}

def inspect_image(path: str | Path) -> dict:
    """Hash and inspect a regular disk-image file; never mount or modify it."""
    source = sha256_file(path)
    stat = _run_readonly("img_stat", [source["path"]])
    partitions = _run_readonly("mmls", [source["path"]])
    return {"kind": "disk_image", "source": source, "image_metadata": stat,
            "partition_table": partitions, "source_opened_read_only": True,
            "acquisition_verified": False, "chain_of_custody_complete": False}

def list_filesystem_artifacts(path: str | Path, offset: int | None = None) -> dict:
    """List filesystem metadata from an image using Sleuth Kit fls; no extraction."""
    source = sha256_file(path)
    args = ["-r", "-p"]
    if offset is not None:
        if not isinstance(offset, int) or offset < 0:
            raise ForensicsError("Partition offset must be a non-negative integer.")
        args.extend(["-o", str(offset)])
    args.append(source["path"])
    listing = _run_readonly("fls", args, timeout=180)
    return {"kind": "filesystem_metadata_listing", "source": source,
            "listing": listing, "content_extracted": False,
            "source_opened_read_only": True}


def extract_file_artifact(path: str | Path, inode: str, output: str | Path,
                          offset: int | None = None, max_bytes: int = 512 * 1024 * 1024) -> dict:
    """Extract one inode to a new operator-selected file; never writes to source."""
    source = sha256_file(path)
    if not isinstance(inode, str) or not inode.isdigit():
        raise ForensicsError("Inode must be a numeric metadata address.")
    destination = Path(output).expanduser()
    if destination.exists() or destination.is_symlink():
        raise ForensicsError("Output path already exists; refusing to overwrite.")
    if not destination.parent.is_dir():
        raise ForensicsError("Output directory must already exist.")
    if destination.resolve(strict=False) == Path(source["path"]):
        raise ForensicsError("Output path cannot be the evidence source.")
    executable = shutil.which("icat")
    if not executable:
        raise ForensicsError("Sleuth Kit icat is not installed.")
    args = []
    if offset is not None:
        if not isinstance(offset, int) or offset < 0:
            raise ForensicsError("Partition offset must be a non-negative integer.")
        args.extend(["-o", str(offset)])
    args.extend([source["path"], inode])
    process = None
    written = 0
    try:
        with destination.open("xb") as target:
            process = subprocess.Popen([executable, *args], stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, shell=False,
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                     "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"})
            assert process.stdout is not None
            while True:
                chunk = process.stdout.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > max_bytes:
                    process.kill()
                    raise ForensicsError("Extracted artifact exceeds the configured size limit.")
                target.write(chunk)
            exit_code = process.wait(timeout=180)
            if exit_code != 0:
                raise ForensicsError(f"icat failed with exit code {exit_code}.")
    except Exception:
        if process is not None and process.poll() is None:
            process.kill()
            process.wait()
        try:
            destination.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    extracted = sha256_file(destination)
    return {"kind": "extracted_filesystem_artifact", "source": source,
            "inode": inode, "partition_offset": offset, "output": extracted,
            "source_modified": False, "human_review_required": True}

def analyze_memory_dump(path: str | Path, plugins: list[str]) -> dict:
    """Run a strict allowlist of Volatility 3 read-only analysis plugins."""
    if not plugins or len(plugins) > 8 or any(p not in MEMORY_PLUGINS for p in plugins):
        raise ForensicsError("Memory plugins must be selected from the documented allowlist.")
    source = sha256_file(path)
    executable = shutil.which("vol") or shutil.which("vol.py")
    if not executable:
        raise ForensicsError("Volatility 3 not installed; install it separately to enable memory analysis.")
    results = []
    for plugin in plugins:
        try:
            completed = subprocess.run(
                [executable, "-f", source["path"], plugin], stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                errors="replace", timeout=300, check=False, shell=False,
                env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"),
                     "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"},
            )
        except subprocess.TimeoutExpired as exc:
            results.append({"plugin": plugin, "error": "timeout"})
            continue
        out = completed.stdout[:MAX_TOOL_OUTPUT]
        results.append({"plugin": plugin, "exit_code": completed.returncode,
                        "stdout": out, "stderr": completed.stderr[:20_000],
                        "truncated": len(completed.stdout) > MAX_TOOL_OUTPUT})
    return {"kind": "memory_analysis", "source": source, "plugin_results": results,
            "source_opened_read_only": True, "human_review_required": True}

def extract_browser_history(database: str | Path, browser: str, limit: int = 1000) -> dict:
    """Read browser URL history only; never access saved credentials or cookies."""
    if browser not in BROWSER_QUERIES:
        raise ForensicsError("Browser must be chrome, edge, or firefox.")
    if not isinstance(limit, int) or not 1 <= limit <= 5000:
        raise ForensicsError("History limit must be between 1 and 5000.")
    p = _regular_file(database)
    query, time_column = BROWSER_QUERIES[browser]
    uri = "file:" + quote(str(p), safe="/") + "?mode=ro&immutable=1"
    try:
        connection = sqlite3.connect(uri, uri=True)
        connection.row_factory = sqlite3.Row
        try:
            rows = connection.execute(query, (limit,)).fetchall()
        finally:
            connection.close()
    except sqlite3.Error as exc:
        raise ForensicsError(f"Cannot read browser history database: {exc}") from exc
    records = []
    for row in rows:
        records.append({"url": row["url"], "title": row["title"],
                        "raw_visit_time": row[time_column],
                        "visit_count": row["visit_count"]})
    return {"kind": "browser_history", "browser": browser,
            "database": sha256_file(p), "records": records,
            "credentials_or_cookies_accessed": False,
            "source_opened_read_only": True}

def reconstruct_activity_timeline(events: list[dict]) -> dict:
    """Normalize supplied event records; does not infer missing events."""
    if not isinstance(events, list) or len(events) > MAX_EVENTS:
        raise ForensicsError(f"Supply at most {MAX_EVENTS} event records.")
    normalized = []
    for index, event in enumerate(events, 1):
        if not isinstance(event, dict) or not isinstance(event.get("timestamp"), str):
            raise ForensicsError(f"Event {index} must contain a timestamp string.")
        try:
            stamp = datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))
        except ValueError as exc:
            raise ForensicsError(f"Event {index} has an invalid ISO-8601 timestamp.") from exc
        if stamp.tzinfo is None:
            raise ForensicsError(f"Event {index} timestamp must include a timezone.")
        kind = event.get("event_type", "unspecified")
        description = event.get("description", "")
        if not isinstance(kind, str) or not isinstance(description, str):
            raise ForensicsError(f"Event {index} fields must be strings.")
        normalized.append({"source_event_id": f"U{index:05d}",
            "timestamp_utc": stamp.astimezone(timezone.utc).isoformat(),
            "event_type": kind[:100], "description": description[:2000],
            "source_ref": str(event.get("source_ref", ""))[:200]})
    normalized.sort(key=lambda item: item["timestamp_utc"])
    return {"kind": "user_activity_timeline", "events": normalized,
            "event_count": len(normalized), "inferred_events": 0,
            "human_review_required": True}

class CaseStore:
    """Local case index with a hash-chained audit log; not WORM storage."""
    def __init__(self, database: str | Path):
        self.path = Path(database).expanduser()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path)
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS cases (
          case_id TEXT PRIMARY KEY, title TEXT NOT NULL, created_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS evidence (
          evidence_id TEXT PRIMARY KEY, case_id TEXT NOT NULL REFERENCES cases(case_id),
          source_path TEXT NOT NULL, size_bytes INTEGER NOT NULL, sha256 TEXT NOT NULL,
          registered_at TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS audit (
          sequence INTEGER PRIMARY KEY AUTOINCREMENT, case_id TEXT NOT NULL REFERENCES cases(case_id),
          event_type TEXT NOT NULL, payload_json TEXT NOT NULL, created_at TEXT NOT NULL,
          previous_hash TEXT NOT NULL, event_hash TEXT NOT NULL UNIQUE);
        CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit
          BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
        CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit
          BEGIN SELECT RAISE(ABORT, 'audit log is append-only'); END;
        """)
        self.db.commit()

    def close(self):
        self.db.close()

    def _append(self, case_id: str, event_type: str, payload: dict):
        row = self.db.execute("SELECT event_hash FROM audit ORDER BY sequence DESC LIMIT 1").fetchone()
        previous = row[0] if row else "0" * 64
        created = datetime.now(timezone.utc).isoformat()
        payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        material = json.dumps({"case_id": case_id, "event_type": event_type,
            "payload": payload, "created_at": created, "previous_hash": previous},
            sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
        self.db.execute("INSERT INTO audit(case_id,event_type,payload_json,created_at,previous_hash,event_hash) VALUES(?,?,?,?,?,?)",
                        (case_id, event_type, payload_json, created, previous, digest))

    def create_case(self, case_id: str, title: str):
        if not case_id or len(case_id) > 80 or not title or len(title) > 300:
            raise ForensicsError("Case ID/title missing or too long.")
        created = datetime.now(timezone.utc).isoformat()
        with self.db:
            self.db.execute("INSERT INTO cases VALUES(?,?,?)", (case_id, title, created))
            self._append(case_id, "case_created", {"title": title, "created_at": created})

    def register_evidence(self, case_id: str, path: str | Path) -> dict:
        if not self.db.execute("SELECT 1 FROM cases WHERE case_id=?", (case_id,)).fetchone():
            raise ForensicsError("Unknown case ID.")
        source = sha256_file(path)
        evidence_id = case_id + "-EV-" + source["sha256"][:16]
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO evidence VALUES(?,?,?,?,?,?)",
                (evidence_id, case_id, source["path"], source["size_bytes"],
                 source["sha256"], source["hashed_at_utc"]))
            self._append(case_id, "evidence_registered", {"evidence_id": evidence_id,
                "path": source["path"], "size_bytes": source["size_bytes"],
                "sha256": source["sha256"]})
        return {"evidence_id": evidence_id, **source,
                "source_copied": False, "source_modified": False}

    def verify_chain(self) -> dict:
        rows = self.db.execute("SELECT case_id,event_type,payload_json,created_at,previous_hash,event_hash FROM audit ORDER BY sequence").fetchall()
        previous = "0" * 64
        for index, row in enumerate(rows, 1):
            case_id, event_type, payload_json, created, previous_hash, event_hash = row
            if previous_hash != previous:
                return {"valid": False, "failed_sequence": index, "event_count": len(rows)}
            payload = json.loads(payload_json)
            material = json.dumps({"case_id": case_id, "event_type": event_type,
                "payload": payload, "created_at": created, "previous_hash": previous_hash},
                sort_keys=True, ensure_ascii=False, separators=(",", ":"))
            calculated = hashlib.sha256(material.encode("utf-8")).hexdigest()
            if calculated != event_hash:
                return {"valid": False, "failed_sequence": index, "event_count": len(rows)}
            previous = event_hash
        return {"valid": True, "event_count": len(rows),
                "last_event_hash": previous, "tamper_evident_not_immutable": True}

def available_tools() -> dict:
    return {name: shutil.which(name) for name in
            ("img_stat", "mmls", "fls", "icat", "istat", "autopsy", "vol", "vol.py")}

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="HORÚS read-only digital forensics workbench")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("tools")
    image = sub.add_parser("image"); image.add_argument("path")
    fs = sub.add_parser("filesystem"); fs.add_argument("path"); fs.add_argument("--offset", type=int)
    extract = sub.add_parser("extract"); extract.add_argument("path"); extract.add_argument("inode"); extract.add_argument("output"); extract.add_argument("--offset", type=int)
    mem = sub.add_parser("memory"); mem.add_argument("path"); mem.add_argument("--plugin", action="append", required=True)
    browser = sub.add_parser("browser-history"); browser.add_argument("database"); browser.add_argument("--browser", choices=sorted(BROWSER_QUERIES), required=True); browser.add_argument("--limit", type=int, default=1000)
    create = sub.add_parser("case-create"); create.add_argument("database"); create.add_argument("case_id"); create.add_argument("title")
    add = sub.add_parser("case-add-evidence"); add.add_argument("database"); add.add_argument("case_id"); add.add_argument("path")
    verify = sub.add_parser("case-verify"); verify.add_argument("database")
    args = parser.parse_args(argv)
    try:
        if args.command == "tools":
            result = {"tools": available_tools(), "notes": "Autopsy is a GUI workflow; no automated case modification is performed."}
        elif args.command == "image": result = inspect_image(args.path)
        elif args.command == "filesystem": result = list_filesystem_artifacts(args.path, args.offset)
        elif args.command == "extract": result = extract_file_artifact(args.path, args.inode, args.output, args.offset)
        elif args.command == "memory": result = analyze_memory_dump(args.path, args.plugin)
        elif args.command == "browser-history": result = extract_browser_history(args.database, args.browser, args.limit)
        else:
            store = CaseStore(args.database)
            try:
                if args.command == "case-create":
                    store.create_case(args.case_id, args.title); result = {"created": True, "case_id": args.case_id}
                elif args.command == "case-add-evidence":
                    result = store.register_evidence(args.case_id, args.path)
                else: result = store.verify_chain()
            finally: store.close()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except (ForensicsError, OSError, sqlite3.Error) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
