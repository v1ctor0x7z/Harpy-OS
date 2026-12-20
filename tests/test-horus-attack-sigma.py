#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from horus.horus_attack_sigma import annotate_finding, annotate_correlations, match_sigma_events, validate_sigma_rule, parse_sigma_yaml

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
        self.assertEqual(result["attack_mapping"]["catalog_version"], "20.1")
        self.assertEqual(result["attack_mapping"]["technique_version"], "2.8")
        self.assertEqual(result["attack_mapping"]["catalog_last_modified"], "2026-11-03")
        self.assertEqual(result["attack_mapping"]["catalog_url"], "https://attack.mitre.org/techniques/T1110/")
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
    def test_safe_yaml_parser_accepts_restricted_rule(self):
        raw = """title: Failed login
id: local-yaml-1
logsource:
  product: auth
detection:
  selection:
    action: failed
  condition: selection
"""
        parsed = parse_sigma_yaml(raw)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["detection"]["selection"]["action"], "failed")
        result = match_sigma_events([{"source":"auth","action":"failed"}], parsed)
        self.assertEqual(result["finding_count"], 1)
    def test_yaml_rejects_duplicate_keys_and_aliases(self):
        duplicate = """title: First
title: Second
logsource:
  product: auth
detection:
  selection:
    action: failed
  condition: selection
"""
        alias = """title: Alias
id: alias-1
logsource: &src
  product: auth
detection:
  selection:
    action: failed
  condition: selection
"""
        with self.assertRaises(ValueError):
            parse_sigma_yaml(duplicate)
        with self.assertRaises(ValueError):
            parse_sigma_yaml(alias)
    def test_yaml_rejects_oversize_and_unsupported_fields(self):
        with self.assertRaises(ValueError):
            parse_sigma_yaml("x" * (256 * 1024 + 1))
        raw = """title: Unsupported
id: x
description: not-allowed
logsource:
  product: auth
detection:
  selection:
    action: failed
  condition: selection
"""
        with self.assertRaises(ValueError):
            parse_sigma_yaml(raw)
    def test_bounds(self):
        with self.assertRaises(ValueError):
            match_sigma_events([{}] * 501, [])

    def test_yaml_rejects_excessive_depth_and_rule_count(self):
        deep = "title: Deep\\nid: x\\nlogsource:\\n  product: auth\\ndetection:\\n  selection:\\n    action: failed\\n  condition: selection\\n"
        deep = deep.replace("action: failed", "action: " + "[" * 40 + "x" + "]" * 40)
        with self.assertRaises(ValueError):
            parse_sigma_yaml(deep)
        many = "[" + ",".join(["{}"] * 501) + "]"
        with self.assertRaises(ValueError):
            parse_sigma_yaml(many)

if __name__ == "__main__":
    unittest.main()
