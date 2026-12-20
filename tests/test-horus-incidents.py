#!/usr/bin/env python3
import importlib.util
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_incidents.py"
spec = importlib.util.spec_from_file_location("horus_incidents", MODULE)
incidents = importlib.util.module_from_spec(spec)
spec.loader.exec_module(incidents)


class IncidentAggregationTests(unittest.TestCase):
    def test_merges_overlapping_same_ip_findings_and_preserves_evidence(self):
        results = {
            "auth": {"findings": [{"rule_id": "HORUS-AUTH-001", "title": "Falhas de login",
                "severity": "medium", "confidence": 65, "source_ip": "198.51.100.7",
                "evidence_refs": ["E0001", "E0002"], "execution_authorized": False}]},
            "cross": {"findings": [{"rule_id": "HORUS-XCORR-001", "title": "Auth + IDS",
                "severity": "high", "confidence": 80, "source_ip": "198.51.100.7",
                "evidence_refs": ["E0002", "E0003"], "execution_authorized": False}]},
        }
        result = incidents.build_incidents(results)
        self.assertEqual(result["incident_count"], 1)
        item = result["incidents"][0]
        self.assertEqual(item["severity"], "high")
        self.assertEqual(item["confidence"], 80)
        self.assertEqual(item["evidence_refs"], ["E0001", "E0002", "E0003"])
        self.assertEqual(item["finding_count"], 2)
        self.assertTrue(item["human_review_required"])
        self.assertFalse(item["execution_authorized"])

    def test_does_not_merge_different_ips_or_disjoint_evidence(self):
        findings = [
            {"rule_id": "A", "severity": "medium", "source_ip": "198.51.100.1", "evidence_refs": ["E1"]},
            {"rule_id": "B", "severity": "high", "source_ip": "198.51.100.1", "evidence_refs": ["E2"]},
            {"rule_id": "C", "severity": "low", "source_ip": "198.51.100.2", "evidence_refs": ["E1"]},
        ]
        result = incidents.build_incidents({"x": {"findings": findings}})
        self.assertEqual(result["incident_count"], 3)

    def test_incident_id_is_stable_and_order_independent(self):
        a = {"findings": [{"rule_id": "A", "severity": "high", "source_ip": "203.0.113.1",
                           "evidence_refs": ["E2", "E1"]}]}
        b = {"findings": [{"rule_id": "A", "severity": "high", "source_ip": "203.0.113.1",
                           "evidence_refs": ["E1", "E2"]}]}
        self.assertEqual(incidents.build_incidents(a)["incidents"][0]["incident_id"],
                         incidents.build_incidents(b)["incidents"][0]["incident_id"])

    def test_rejects_non_object_input_and_never_authorizes_execution(self):
        with self.assertRaises(ValueError):
            incidents.build_incidents([])
        result = incidents.build_incidents({"empty": {"findings": []}})
        self.assertEqual(result["incident_count"], 0)
        self.assertFalse(result["execution_authorized"])


if __name__ == "__main__":
    unittest.main()
