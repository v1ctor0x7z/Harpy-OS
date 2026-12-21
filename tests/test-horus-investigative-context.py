#!/usr/bin/python3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))
from horus_investigative_context import build_investigative_context


class InvestigativeContextTests(unittest.TestCase):
    def test_exact_ip_overlap_links_forensic_refs_to_incident_and_recurrence(self):
        evidence = "2026-12-20T10:00:00Z auth failure from 192.0.2.10"
        incidents = {"incidents": [{
            "incident_id": "HINC-001", "source_ip": "192.0.2.10",
            "payload": {"findings": [{"source": "threat_intel", "rule_id": "IOC-1"}]},
        }]}
        recurrence = {"findings": [{
            "rule_id": "HORUS-AUTH-001", "source_ip": "192.0.2.10",
            "occurrence_count": 3,
        }]}
        result = build_investigative_context(evidence, incidents, recurrence)
        self.assertEqual(result["incident_matches"][0]["incident_id"], "HINC-001")
        self.assertEqual(result["incident_matches"][0]["evidence_refs"], ["E001"])
        self.assertEqual(result["recurrence_matches"][0]["rule_id"], "HORUS-AUTH-001")
        self.assertEqual(result["stored_ioc_context"][0]["finding_ref"], "IOC-1")
        self.assertTrue(result["human_review_required"])
        self.assertFalse(result["execution_authorized"])

    def test_no_join_for_different_or_invalid_ip_and_no_inference(self):
        result = build_investigative_context(
            "Observed source 192.0.2.10",
            {"incidents": [{"incident_id": "HINC-2", "source_ip": "192.0.2.11"}]},
            {"findings": [{"rule_id": "R", "source_ip": "192.0.2.11", "occurrence_count": 2}]},
        )
        self.assertEqual(result["incident_matches"], [])
        self.assertEqual(result["recurrence_matches"], [])
        self.assertEqual(result["stored_ioc_context"], [])
        self.assertIn("does not prove causality", result["correlation_limits"][1])

    def test_evidence_bounds_are_inherited_from_forensic_manifest(self):
        with self.assertRaises(ValueError):
            build_investigative_context("", {"incidents": []}, {"findings": []})
        with self.assertRaises(ValueError):
            build_investigative_context("x" * 20001, {"incidents": []}, {"findings": []})


if __name__ == "__main__":
    unittest.main()
