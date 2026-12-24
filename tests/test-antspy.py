#!/usr/bin/env python3
"""ANTSPY tests use synthetic procfs/sysfs fixtures; no host data is read."""
from __future__ import annotations

import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("harpy_antspy", ROOT / "antspy" / "antspy.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(MODULE)


class AntspyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.proc = self.root / "proc"
        self.sys = self.root / "sys"
        (self.proc / "net").mkdir(parents=True)
        (self.proc / "101").mkdir()
        (self.proc / "meminfo").write_text(
            "MemTotal: 8192 kB\nMemAvailable: 4096 kB\nSwapTotal: 0 kB\nSwapFree: 0 kB\n",
            encoding="utf-8",
        )
        (self.proc / "uptime").write_text("123.45 99.0\n", encoding="utf-8")
        (self.proc / "loadavg").write_text("0.10 0.20 0.30 1/50 100\n", encoding="utf-8")
        for table, rows in {
            "tcp": "sl local_address rem_address st tx_queue rx_queue tr tm->when retrnsmt uid timeout inode\n0: 0:0 0:0 0A 0 0 0 0 0 0 1\n",
            "tcp6": "header\n",
            "udp": "header\n0: row\n",
            "udp6": "header\n",
        }.items():
            (self.proc / "net" / table).write_text(rows, encoding="utf-8")
        iface = self.sys / "class" / "net" / "eth0"
        iface.mkdir(parents=True)
        (iface / "operstate").write_text("up\n", encoding="utf-8")

    def tearDown(self):
        self.temp.cleanup()

    def test_snapshot_is_minimal_and_read_only(self):
        snapshot = MODULE.collect_snapshot(self.proc, self.sys)
        self.assertEqual(snapshot["schema"], "harpy.antspy.snapshot.v1")
        self.assertEqual(snapshot["uptime_seconds"], 123.45)
        self.assertEqual(snapshot["memory_bytes"]["MemAvailable"], 4096 * 1024)
        self.assertEqual(snapshot["process_count"], 1)
        self.assertEqual(snapshot["network_interfaces"], [{"name": "eth0", "state": "up"}])
        self.assertEqual(snapshot["listening_or_bound_socket_counts"]["tcp"], 1)
        self.assertFalse(snapshot["collection"]["process_arguments_collected"])
        self.assertFalse(snapshot["collection"]["remote_transmission"])
        self.assertNotIn("cmdline", json.dumps(snapshot).lower())
        self.assertNotIn("local_address", json.dumps(snapshot))

    def test_evidence_round_trip_and_tamper_detection(self):
        path = self.root / "evidence.json"
        snapshot = MODULE.collect_snapshot(self.proc, self.sys)
        _, digest = MODULE.write_evidence(snapshot, path)
        self.assertEqual(len(digest), 64)
        self.assertTrue(MODULE.verify_evidence(path))
        path.write_text("{}\n", encoding="utf-8")
        self.assertFalse(MODULE.verify_evidence(path))

    def test_existing_evidence_is_never_overwritten(self):
        path = self.root / "existing.json"
        path.write_text("preserve me", encoding="utf-8")
        with self.assertRaises(FileExistsError):
            MODULE.write_evidence(MODULE.collect_snapshot(self.proc, self.sys), path)
        self.assertEqual(path.read_text(encoding="utf-8"), "preserve me")

    def test_image_overlay_matches_source(self):
        overlay = ROOT / "config/includes.chroot/usr/lib/harpy/antspy/antspy.py"
        self.assertEqual(overlay.read_bytes(), (ROOT / "antspy/antspy.py").read_bytes())


    def test_monitor_requires_exact_confirmation(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "evidence"
            calls = []
            result = MODULE.monitor(60, 60, destination,
                                    lambda _: "yes",
                                    lambda: calls.append(1) or {"schema": "test"},
                                    lambda: 0.0, lambda _: None)
            self.assertEqual(result, 1)
            self.assertFalse(destination.exists())
            self.assertEqual(calls, [])

    def test_monitor_creates_bounded_verified_snapshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "evidence"
            state = {"time": 0.0}
            def clock():
                return state["time"]
            def sleep(seconds):
                state["time"] += seconds
            def collect():
                return {"schema": "harpy.antspy.test.v1", "captured_at": "fixed"}
            result = MODULE.monitor(60, 120, destination, lambda _: "MONITOR",
                                    collect, clock, sleep)
            self.assertEqual(result, 0)
            files = sorted(destination.glob("snapshot-*.json"))
            self.assertEqual(len(files), 3)
            self.assertEqual(destination.stat().st_mode & 0o777, 0o700)
            self.assertTrue(all(MODULE.verify_evidence(path) for path in files))

    def test_monitor_rejects_unbounded_parameters(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = MODULE.monitor(1, 86400, Path(tmp) / "evidence",
                                    lambda _: self.fail("must reject before prompting"))
            self.assertEqual(result, 2)

    def test_monitor_enforces_total_snapshot_retention_cap(self):
        with tempfile.TemporaryDirectory() as tmp:
            destination = Path(tmp) / "evidence"
            destination.mkdir()
            for index in range(99):
                (destination / f"snapshot-old-{index:03d}.json").write_text("{}", encoding="utf-8")
            result = MODULE.monitor(
                60, 60, destination,
                lambda _: self.fail("must reject before prompting"),
                lambda: self.fail("must not collect"),
            )
            self.assertEqual(result, 2)
            self.assertEqual(len(list(destination.glob("snapshot-*.json"))), 99)

    def test_monitor_interrupt_prints_clean_line_and_stops(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = io.StringIO()
            def interrupted():
                raise KeyboardInterrupt
            with redirect_stdout(output):
                result = MODULE.monitor(
                    60, 60, Path(tmp) / "evidence",
                    lambda _: "MONITOR", interrupted,
                    lambda: 0.0, lambda _: None,
                )
            self.assertEqual(result, 130)
            self.assertIn("\\nANTSPY: sessão interrompida", output.getvalue())

    def test_missing_sidecar_fails_closed(self):
        path = self.root / "missing-hash.json"
        path.write_text("{}\n", encoding="utf-8")
        self.assertFalse(MODULE.verify_evidence(path))


if __name__ == "__main__":
    unittest.main(verbosity=2)
