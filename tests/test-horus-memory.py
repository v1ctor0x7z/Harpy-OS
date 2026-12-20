#!/usr/bin/env python3
import importlib.util
import json
import tempfile
import unittest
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

    def test_clear_only_removes_selected_tier(self):
        self.store.set_enabled(True)
        self.store.add("working", "short lived")
        self.store.add("semantic", "stable fact")
        self.store.clear("working")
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
