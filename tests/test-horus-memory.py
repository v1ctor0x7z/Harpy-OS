#!/usr/bin/env python3
import importlib.util
import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_memory.py"
spec = importlib.util.spec_from_file_location("horus_memory", MODULE)
horus_memory = importlib.util.module_from_spec(spec)
spec.loader.exec_module(horus_memory)
MemoryStore = horus_memory.MemoryStore


class MemoryStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = MemoryStore(Path(self.tmp.name) / "memory")

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_memory_is_disabled_by_default(self):
        self.assertFalse(self.store.enabled)
        with self.assertRaises(PermissionError):
            self.store.add("working", "should not be stored")

    def test_four_levels_are_separate_and_searchable(self):
        self.store.set_enabled(True)
        for level in ("working", "episodic", "semantic", "procedural"):
            self.store.add(level, f"record for {level}")
        self.assertEqual(self.store.status()["records"], {
            "working": 1, "episodic": 1, "semantic": 1, "procedural": 1
        })
        self.assertEqual(self.store.search("episodic", level="episodic")[0]["level"], "episodic")

    def test_secrets_are_redacted_before_storage(self):
        self.store.set_enabled(True)
        self.store.add("semantic", "password=SuperSecret123")
        saved = self.store.search("password", level="semantic")[0]["content"]
        self.assertIn("[REDACTED]", saved)
        self.assertNotIn("SuperSecret123", saved)

    def test_disable_blocks_reads_and_writes(self):
        self.store.set_enabled(True)
        self.store.add("working", "temporary context")
        self.store.set_enabled(False)
        self.assertEqual(self.store.search("temporary"), [])
        with self.assertRaises(PermissionError):
            self.store.add("working", "blocked")

    def test_invalid_level_rejected(self):
        self.store.set_enabled(True)
        with self.assertRaises(ValueError):
            self.store.add("admin", "not a memory tier")


    def test_clear_requires_explicit_confirmation(self):
        self.store.set_enabled(True)
        self.store.add("episodic", "preserve until approved")
        with self.assertRaises(PermissionError):
            self.store.clear("episodic")
        self.assertEqual(self.store.status()["records"]["episodic"], 1)
        self.store.clear("episodic", confirm=True)
        self.assertEqual(self.store.status()["records"]["episodic"], 0)
        audit = [json.loads(line) for line in (self.store.root / "audit.jsonl").read_text().splitlines()]
        self.assertEqual(audit[-2]["event"], "memory_clear_requested")
        self.assertEqual(audit[-1]["event"], "memory_cleared")

    def test_append_restricts_existing_file_permissions(self):
        self.store.set_enabled(True)
        path = self.store.root / "working.jsonl"
        path.write_text("", encoding="utf-8")
        path.chmod(0o644)
        self.store.add("working", "sensitive local note")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)


    def test_operations_remain_pinned_if_path_is_replaced(self):
        self.store.set_enabled(True)
        original_directory = self.store.root
        moved_directory = Path(self.tmp.name) / "moved-memory"
        outside_directory = Path(self.tmp.name) / "outside"
        outside_directory.mkdir()
        original_directory.rename(moved_directory)
        try:
            original_directory.symlink_to(outside_directory, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            moved_directory.rename(original_directory)
            self.skipTest(f"directory symlinks are unavailable: {exc}")

        self.store.add("semantic", "kept in the validated directory")
        self.assertTrue((moved_directory / "semantic.jsonl").is_file())
        self.assertFalse((outside_directory / "semantic.jsonl").exists())
        self.assertEqual(self.store.search("validated", level="semantic")[0]["content"],
                         "kept in the validated directory")

    def test_concurrent_memory_store_initialization_is_safe(self):
        root = Path(self.tmp.name) / "shared" / "memory"
        def create_store(_):
            store = MemoryStore(root)
            try:
                return store.status()["enabled"]
            finally:
                store.close()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(create_store, range(16)))
        self.assertEqual(results, [False] * 16)
        self.assertEqual(root.stat().st_mode & 0o777, 0o700)


    def test_operations_remain_pinned_if_path_is_replaced(self):
        self.store.set_enabled(True)
        original_directory = self.store.root
        moved_directory = Path(self.tmp.name) / "moved-memory"
        outside_directory = Path(self.tmp.name) / "outside"
        outside_directory.mkdir()
        original_directory.rename(moved_directory)
        try:
            original_directory.symlink_to(outside_directory, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            moved_directory.rename(original_directory)
            self.skipTest(f"directory symlinks are unavailable: {exc}")

        self.store.add("semantic", "kept in the validated directory")
        self.assertTrue((moved_directory / "semantic.jsonl").is_file())
        self.assertFalse((outside_directory / "semantic.jsonl").exists())
        self.assertEqual(self.store.search("validated", level="semantic")[0]["content"],
                         "kept in the validated directory")

    def test_symlinked_parent_directory_is_rejected(self):
        real_parent = Path(self.tmp.name) / "real-parent"
        real_parent.mkdir()
        symlink_parent = Path(self.tmp.name) / "linked-parent"
        try:
            symlink_parent.symlink_to(real_parent, target_is_directory=True)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"directory symlinks are unavailable: {exc}")
        with self.assertRaises(OSError):
            MemoryStore(symlink_parent / "memory")
        self.assertFalse((real_parent / "memory").exists())

    def test_symlinked_memory_tier_is_rejected(self):
        self.store.set_enabled(True)
        outside = Path(self.tmp.name) / "outside.jsonl"
        outside.write_text("do not follow\n", encoding="utf-8")
        link = self.store.root / "working.jsonl"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError) as exc:
            self.skipTest(f"symlinks are unavailable: {exc}")
        with self.assertRaises(OSError):
            self.store.add("working", "must not follow link")
        self.assertEqual(outside.read_text(encoding="utf-8"), "do not follow\n")

    def test_search_skips_non_object_json_lines_and_bounds_queries(self):
        self.store.set_enabled(True)
        path = self.store.root / "working.jsonl"
        path.write_text('[]\n{"content":"valid record","tags":["safe"],"time":1}\n', encoding="utf-8")
        self.assertEqual(self.store.search("valid")[0]["content"], "valid record")
        with self.assertRaises(ValueError):
            self.store.search("x" * (horus_memory.MAX_QUERY_CHARS + 1))
        with self.assertRaises(ValueError):
            self.store.search(" ".join(["term"] * (horus_memory.MAX_QUERY_TERMS + 1)))

    def test_concurrent_appends_remain_valid_jsonl(self):
        self.store.set_enabled(True)
        def write(index):
            self.store.add("working", f"concurrent-{index}")
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(write, range(64)))
        records = [json.loads(line) for line in (self.store.root / "working.jsonl").read_text().splitlines()]
        self.assertEqual(len(records), 64)
        self.assertEqual(len({record["id"] for record in records}), 64)

    def test_clear_only_removes_selected_tier(self):
        self.store.set_enabled(True)
        self.store.add("working", "short lived")
        self.store.add("semantic", "stable fact")
        self.store.clear("working", confirm=True)
        self.assertEqual(self.store.status()["records"]["working"], 0)
        self.assertEqual(self.store.status()["records"]["semantic"], 1)

    def test_records_are_jsonl_and_owner_only(self):
        self.store.set_enabled(True)
        self.store.add("procedural", "approved workflow")
        path = Path(self.tmp.name) / "memory" / "procedural.jsonl"
        self.assertEqual(json.loads(path.read_text().splitlines()[0])["level"], "procedural")
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)


if __name__ == "__main__":
    unittest.main()
