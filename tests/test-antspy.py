#!/usr/bin/env python3
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "antspy"))
from antspy_core import EventStore, process_snapshot, telemetry_snapshot, network_snapshot


class AntspyTests(unittest.TestCase):
    def test_process_snapshot_shape(self):
        processes = process_snapshot()
        self.assertIsInstance(processes, list)
        if processes:
            self.assertIn("pid", processes[0])
            self.assertIn("name", processes[0])
            self.assertNotIn("cmdline", processes[0])

    def test_telemetry_candidates_are_labeled_not_verdicts(self):
        result = telemetry_snapshot([{
            "name": "whoopsie", "pid": 10, "user": "root"
        }])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["classification"], "telemetry_candidate")

    def test_event_and_audit_hash_chains(self):
        with tempfile.TemporaryDirectory() as directory:
            store = EventStore(Path(directory))
            store.record({"type": "unit_test", "value": 1})
            store.audit("unit_test", {"ok": True})
            self.assertTrue(store.verify(store.events_path)["valid"])
            self.assertTrue(store.verify(store.audit_path)["valid"])

    def test_retention_cleanup_only_touches_antspy_events(self):
        with tempfile.TemporaryDirectory() as directory:
            store = EventStore(Path(directory))
            store.record({"type": "keep"})
            store.audit("before_cleanup", {"marker": "preserve"})
            before_audit = store.audit_path.read_text(encoding="utf-8")
            result = store.purge_older_than(3650, confirm=True)
            self.assertEqual(result["removed"], 0)
            after_audit = store.audit_path.read_text(encoding="utf-8")
            self.assertTrue(after_audit.startswith(before_audit))
            self.assertGreater(len(after_audit), len(before_audit))
            self.assertTrue(store.verify(store.events_path)["valid"])
            self.assertTrue(store.verify(store.audit_path)["valid"])
            audit_records = [json.loads(line) for line in store.audit_path.read_text().splitlines()]
            self.assertEqual(audit_records[-1]["event"]["action"], "retention_purge")
            self.assertFalse(audit_records[-1]["event"]["details"]["system_logs_touched"])

    def test_cleanup_requires_confirmation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = EventStore(Path(directory))
            with self.assertRaises(PermissionError):
                store.purge_older_than(30, confirm=False)

    def test_invalid_retention_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            store = EventStore(Path(directory))
            with self.assertRaises(ValueError):
                store.purge_older_than(0, confirm=True)

    def test_network_snapshot_is_read_only_shape(self):
        result = network_snapshot()
        self.assertIn("available", result)
        self.assertIn("connections", result)


if __name__ == "__main__":
    unittest.main()
