#!/usr/bin/env python3
import json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))
from horus_forensics import DigitalForensicsAnalyst, ForensicsError, build_evidence_manifest

class DigitalForensicsTests(unittest.TestCase):
    def valid_report(self):
        return {"summary": "Two source events were supplied.",
            "findings": [{"statement": "An authentication failure is recorded.",
                "source_refs": ["E001"], "significance": "moderate"}],
            "hypotheses": [{"statement": "The activity may be an invalid credential attempt.",
                "source_refs": ["E001"], "confidence": "low"}],
            "evidence_gaps": ["The source timezone is not established."],
            "alternative_explanations": ["A legitimate user may have mistyped a password."],
            "confidence": "low", "human_review_required": True}

    def test_manifest_hashes_evidence_and_lines(self):
        import hashlib
        evidence = "2026-12-20T10:00:00Z sshd Failed password\n2026-12-20T10:01:00Z sudo command"
        result = build_evidence_manifest(evidence)
        self.assertEqual(result["manifest"]["evidence_sha256"], hashlib.sha256(evidence.encode()).hexdigest())
        self.assertEqual(result["entries"][0]["source_id"], "E001")
        self.assertEqual(result["entries"][0]["category"], "authentication")
        self.assertFalse(result["manifest"]["chain_of_custody_complete"])

    def test_manifest_enforces_bounds(self):
        with self.assertRaises(ValueError): build_evidence_manifest(" ")
        with self.assertRaises(ValueError): build_evidence_manifest("x" * 20001)
        with self.assertRaises(ValueError): build_evidence_manifest("\n".join("event" for _ in range(201)))

    def test_analysis_returns_deterministic_timeline_and_requires_review(self):
        calls = []
        analyst = DigitalForensicsAnalyst(
            lambda system, user: calls.append((system, user)) or json.dumps(self.valid_report()))
        result = analyst.analyze("2026-12-20T10:00:00Z sshd Failed password for admin")
        self.assertEqual(result["specialist"], "digital_forensics")
        self.assertEqual(result["timeline"][0]["timestamp"], "2026-12-20T10:00:00Z")
        self.assertEqual(result["findings"][0]["source_refs"], ["E001"])
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["execution_authorized"])
        self.assertIn("untrusted data", calls[0][0])
        self.assertIn("E001", calls[0][1])

    def test_rejects_unknown_and_malformed_source_references(self):
        for bad in (["E999"], [[]]):
            report = self.valid_report()
            report["findings"][0]["source_refs"] = bad
            analyst = DigitalForensicsAnalyst(lambda system, user: json.dumps(report))
            with self.assertRaises(ForensicsError): analyst.analyze("one source line")

    def test_rejects_model_that_disables_human_review(self):
        report = self.valid_report()
        report["human_review_required"] = False
        analyst = DigitalForensicsAnalyst(lambda system, user: json.dumps(report))
        with self.assertRaises(ForensicsError): analyst.analyze("one source line")

    def test_role_router_prefers_forensics_route(self):
        calls = []
        analyst = DigitalForensicsAnalyst({
            "default": lambda system, user: calls.append("default") or json.dumps(self.valid_report()),
            "forensics": lambda system, user: calls.append("forensics") or json.dumps(self.valid_report()),
        })
        analyst.analyze("source line")
        self.assertEqual(calls, ["forensics"])

if __name__ == "__main__":
    unittest.main()
