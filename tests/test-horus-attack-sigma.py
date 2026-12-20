#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from horus.horus_attack_sigma import annotate_finding, annotate_correlations, match_sigma_events, validate_sigma_rule

class AttackSigmaTests(unittest.TestCase):
    def rule(self, selection=None, product="auth"):
        return {"title":"Repeated auth failure", "id":"local-001",
                "logsource":{"product":product},
                "detection":{"selection":selection or {"action":"failed"}, "condition":"selection"}}
    def test_known_auth_rule_maps_only_as_candidate(self):
        result = annotate_finding({"rule_id":"HORUS-AUTH-001","severity":"high"})
        self.assertEqual(result["attack_mapping"]["technique_id"], "T1110")
        self.assertEqual(result["attack_mapping"]["mapping_status"], "candidate")
        self.assertTrue(result["attack_mapping"]["human_review_required"])
        self.assertFalse(result["execution_authorized"])
    def test_correlations_receive_attack_annotations(self):
        result = annotate_correlations({"auth":{"finding_count":1,"findings":[{"rule_id":"HORUS-AUTH-001"}]}})
        mapping = result["auth"]["findings"][0]["attack_mapping"]
        self.assertEqual(mapping["technique_id"], "T1110")
        self.assertEqual(result["auth"]["finding_count"], 1)
    def test_unknown_rule_is_explicitly_unmapped(self):
        result = annotate_finding({"rule_id":"unknown"})
        self.assertEqual(result["attack_mapping"]["mapping_status"], "unmapped")
    def test_restricted_sigma_exact_match(self):
        events = [{"source":"auth","action":"failed"},{"source":"auth","action":"success"}]
        result = match_sigma_events(events, [self.rule()])
        self.assertEqual(result["finding_count"], 1)
        self.assertEqual(result["findings"][0]["event_ref"], "E0001")
        self.assertTrue(result["findings"][0]["human_review_required"])
        self.assertFalse(result["execution_authorized"])
    def test_rejects_unsupported_fields_and_conditions(self):
        with self.assertRaises(ValueError):
            validate_sigma_rule(self.rule({"message|contains":"failed"}))
        bad = self.rule(); bad["detection"]["condition"] = "selection and not filter"
        with self.assertRaises(ValueError):
            validate_sigma_rule(bad)
    def test_rejects_unsupported_logsource_and_complex_values(self):
        with self.assertRaises(ValueError):
            validate_sigma_rule(self.rule(product="windows"))
        with self.assertRaises(ValueError):
            validate_sigma_rule(self.rule({"action":{"regex":"x"}}))
    def test_bounds(self):
        with self.assertRaises(ValueError):
            match_sigma_events([{}] * 501, [])
if __name__ == "__main__":
    unittest.main()
