#!/usr/bin/python3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))
from horus_response_plan import build_response_plan


def dossier(severity="high", source_ip="203.0.113.8", rule_ids=None, assets=None):
    return {
        "schema_version": "1.0",
        "incident": {
            "incident_id": "HINC-0123456789ABCDEF",
            "severity": severity,
            "source_ip": source_ip,
            "rule_ids": rule_ids if rule_ids is not None else ["HORUS-AUTH-001"],
            "affected_assets": assets if assets is not None else [{"asset": "srv-01"}],
        },
    }


class ResponsePlanTests(unittest.TestCase):
    def test_builds_explainable_review_only_recommendations(self):
        result = build_response_plan(dossier())
        kinds = {item["action_type"] for item in result["actions"]}
        self.assertEqual(result["response_tier"], "priority_review")
        self.assertIn("preserve_and_validate_evidence", kinds)
        self.assertIn("review_network_containment", kinds)
        self.assertIn("review_account_protection", kinds)
        self.assertIn("review_endpoint_isolation", kinds)
        self.assertTrue(all(item["commands"] == [] for item in result["actions"]))
        self.assertTrue(all(item["status"] == "proposed_not_executed" for item in result["actions"]))
        self.assertTrue(all(item["required_approvals"] for item in result["actions"]))
        self.assertFalse(result["execution_authorized"])
        self.assertEqual(len(result["dossier_sha256"]), 64)
        self.assertEqual(result["dossier_sha256"], build_response_plan(dossier())["dossier_sha256"])
        changed = dossier()
        changed["incident"]["severity"] = "medium"
        self.assertNotEqual(result["dossier_sha256"], build_response_plan(changed)["dossier_sha256"])
        self.assertTrue(result["approval_policy"]["all_actions_require_human_approval"])

    def test_no_unfounded_network_or_endpoint_actions(self):
        result = build_response_plan(dossier("low", source_ip=None, rule_ids=["HORUS-OTHER"], assets=[]))
        kinds = {item["action_type"] for item in result["actions"]}
        self.assertNotIn("review_network_containment", kinds)
        self.assertNotIn("review_endpoint_isolation", kinds)
        self.assertNotIn("review_account_protection", kinds)
        self.assertEqual(result["response_tier"], "standard_review")
        invalid_ip = build_response_plan(dossier("high", source_ip="not-an-ip", rule_ids=["OTHER"], assets=[]))
        self.assertNotIn("review_network_containment",
                         {item["action_type"] for item in invalid_ip["actions"]})


    def test_rejects_malformed_incident_ids_and_handles_untrusted_severity_types(self):
        invalid = dossier()
        invalid["incident"]["incident_id"] = "HINC-../../etc/passwd"
        with self.assertRaises(ValueError):
            build_response_plan(invalid)
        result = build_response_plan(dossier(["unexpected", "severity"]))
        self.assertEqual(result["incident_severity"], "informational")
        self.assertEqual(result["response_tier"], "monitoring_review")

    def test_bounds_untrusted_rule_and_asset_collections(self):
        result = build_response_plan(dossier(
            "high", source_ip=None,
            rule_ids=["OTHER"] * 10000,
            assets=[{"asset": f"host-{index}"} for index in range(10000)],
        ))
        kinds = {item["action_type"] for item in result["actions"]}
        self.assertIn("review_endpoint_isolation", kinds)
        self.assertLessEqual(result["action_count"], 12)

    def test_rejects_oversized_or_non_json_dossiers(self):
        oversized = dossier()
        oversized["operator_note"] = "x" * (1024 * 1024)
        with self.assertRaises(ValueError):
            build_response_plan(oversized)
        too_deep = dossier()
        nested = too_deep
        for _ in range(34):
            nested["next"] = {}
            nested = nested["next"]
        with self.assertRaises(ValueError):
            build_response_plan(too_deep)
        too_many_nodes = dossier()
        too_many_nodes["items"] = [None] * 100001
        with self.assertRaises(ValueError):
            build_response_plan(too_many_nodes)
        invalid_json = dossier()
        invalid_json["operator_note"] = object()
        with self.assertRaises(ValueError):
            build_response_plan(invalid_json)

    def test_rejects_large_container_before_expanding_traversal_stack(self):
        oversized = dossier()
        oversized["items"] = [None] * 100001
        with self.assertRaisesRegex(ValueError, "node limit"):
            build_response_plan(oversized)

    def test_rejects_invalid_dossiers_and_unknown_severity_falls_back(self):
        with self.assertRaises(ValueError):
            build_response_plan({})
        with self.assertRaises(ValueError):
            build_response_plan({"schema_version": "1.0", "incident": "bad"})
        result = build_response_plan(dossier("untrusted-severity"))
        self.assertEqual(result["incident_severity"], "informational")
        self.assertEqual(result["response_tier"], "monitoring_review")


if __name__ == "__main__":
    unittest.main()
