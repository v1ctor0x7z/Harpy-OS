#!/usr/bin/env python3
import importlib.util
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "horus" / "horus_forensics_workbench.py"
spec = importlib.util.spec_from_file_location("horus_forensics_workbench", MODULE)
fw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fw)

class ForensicsWorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.image = self.root / "evidence.img"
        self.image.write_bytes(b"forensic-image-bytes")
    def tearDown(self):
        self.tmp.cleanup()

    def test_hashes_source_without_modifying_it(self):
        before = self.image.read_bytes()
        result = fw.sha256_file(self.image)
        self.assertEqual(result["size_bytes"], len(before))
        self.assertEqual(self.image.read_bytes(), before)

    def test_rejects_symlink_sources(self):
        link = self.root / "link.img"
        link.symlink_to(self.image)
        with self.assertRaises(fw.ForensicsError):
            fw.sha256_file(link)

    def test_disk_image_uses_only_readonly_sleuthkit_tools(self):
        calls = []
        def fake(binary, args, timeout=120):
            calls.append((binary, args))
            return {"tool": binary, "exit_code": 0, "stdout": "metadata", "stderr": "", "truncated": False}
        with patch.object(fw, "_run_readonly", side_effect=fake):
            result = fw.inspect_image(self.image)
        self.assertEqual([x[0] for x in calls], ["img_stat", "mmls"])
        self.assertTrue(result["source_opened_read_only"])
        self.assertFalse(result["chain_of_custody_complete"])

    def test_filesystem_listing_never_extracts_content(self):
        with patch.object(fw, "_run_readonly", return_value={"exit_code": 0, "stdout": "", "stderr": ""}) as run:
            result = fw.list_filesystem_artifacts(self.image, 2048)
        self.assertEqual(run.call_args.args[1], ["-r", "-p", "-o", "2048", str(self.image.resolve())])
        self.assertFalse(result["content_extracted"])

    def test_memory_plugins_are_allowlisted(self):
        with self.assertRaises(fw.ForensicsError):
            fw.analyze_memory_dump(self.image, ["windows.malfind;rm -rf /"])
        with self.assertRaises(fw.ForensicsError):
            fw.analyze_memory_dump(self.image, ["unknown.plugin"])

    def test_browser_history_reads_only_known_history_schema(self):
        db = self.root / "History"
        conn = sqlite3.connect(db)
        conn.execute("CREATE TABLE urls(url TEXT,title TEXT,last_visit_time INTEGER,visit_count INTEGER)")
        conn.execute("INSERT INTO urls VALUES('https://example.test','Example',123,2)")
        conn.commit(); conn.close()
        result = fw.extract_browser_history(db, "chrome")
        self.assertEqual(result["records"][0]["url"], "https://example.test")
        self.assertFalse(result["credentials_or_cookies_accessed"])

    def test_activity_timeline_requires_timezone_and_sorts(self):
        result = fw.reconstruct_activity_timeline([
            {"timestamp":"2026-12-20T11:00:00-03:00","event_type":"login"},
            {"timestamp":"2026-12-20T13:30:00Z","event_type":"process"}])
        self.assertEqual(result["events"][0]["event_type"], "login")
        with self.assertRaises(fw.ForensicsError):
            fw.reconstruct_activity_timeline([{"timestamp":"2026-12-20T10:00:00"}])

    def test_case_store_hash_chain_and_append_only_audit(self):
        db = self.root / "cases.sqlite"
        store = fw.CaseStore(db)
        store.create_case("CASE-1", "Incident review")
        result = store.register_evidence("CASE-1", self.image)
        self.assertFalse(result["source_copied"])
        self.assertTrue(store.verify_chain()["valid"])
        with self.assertRaises(sqlite3.IntegrityError):
            store.db.execute("UPDATE audit SET event_type='tampered' WHERE sequence=1")
        store.close()

    def test_case_store_detects_modified_audit_hash(self):
        db = self.root / "cases.sqlite"
        store = fw.CaseStore(db)
        store.create_case("CASE-2", "Integrity check")
        store.db.execute("DROP TRIGGER audit_no_update")
        store.db.execute("UPDATE audit SET event_type='changed' WHERE sequence=1")
        store.db.commit()
        self.assertFalse(store.verify_chain()["valid"])
        store.close()

if __name__ == "__main__":
    unittest.main()
