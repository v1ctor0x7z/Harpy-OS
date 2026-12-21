#!/usr/bin/python3
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datetime import datetime, timezone

from horus.horus_threat_intel import load_feed, match_events, normalize_indicator, correlate_ioc_with_auth_hunt

NOW = datetime(2026, 12, 20, tzinfo=timezone.utc)


class ThreatIntelTests(unittest.TestCase):
    def feed(self, indicators):
        return {"feed_name": "unit-test", "source": "local fixture", "indicators": indicators}

    def event(self, record):
        return {"source": "suricata", "timestamp": NOW.isoformat(),
                "timestamp_observed": True, "message": json.dumps(record)}

    def test_normalizes_and_matches_ip_domain_and_hash(self):
        digest = "a" * 64
        feed = load_feed(self.feed([
            {"type": "ip", "value": "192.0.2.10", "confidence": 90},
            {"type": "domain", "value": "EVIL.Example."},
            {"type": "sha256", "value": digest.upper()},
        ]), now=NOW)
        event = self.event({"event_type": "alert", "src_ip": "192.0.2.10",
                            "dns": {"rrname": "evil.example"},
                            "fileinfo": {"sha256": digest}})
        result = match_events([event], feed)
        self.assertEqual(result["finding_count"], 3)
        self.assertTrue(all(x["human_review_required"] for x in result["findings"]))
        self.assertTrue(all(x["execution_authorized"] is False for x in result["findings"]))

    def test_expired_indicators_are_ignored(self):
        feed = load_feed(self.feed([{"type": "domain", "value": "bad.example",
                                     "expires_at": "2026-12-19T00:00:00Z"}]), now=NOW)
        self.assertEqual(feed["indicator_count"], 0)

    def test_rejects_invalid_ip_hash_and_timezone(self):
        with self.assertRaises(ValueError):
            normalize_indicator("ip", "999.1.1.1")
        with self.assertRaises(ValueError):
            normalize_indicator("sha256", "abc")
        with self.assertRaises(ValueError):
            load_feed(self.feed([{"type": "ip", "value": "192.0.2.1",
                                  "expires_at": "2026-12-30T00:00:00"}]), now=NOW)

    def test_ignores_unstructured_and_non_suricata_events(self):
        feed = load_feed(self.feed([{"type": "ip", "value": "192.0.2.10"}]), now=NOW)
        events = [{"source": "auth", "message": "192.0.2.10"},
                  {"source": "suricata", "message": "src_ip=192.0.2.10"}]
        self.assertEqual(match_events(events, feed)["finding_count"], 0)

    def test_rejects_oversized_feed_and_indicator_limit(self):
        with self.assertRaises(ValueError):
            load_feed(" " * (2_000_001), now=NOW)
        with self.assertRaises(ValueError):
            load_feed(self.feed([{"type": "domain", "value": "x.example"}] * 10_001), now=NOW)


    def test_ioc_enrichment_requires_same_src_ip_and_shared_evidence_reference(self):
        hunt = {"findings": [{
            "rule_id": "HORUS-HUNT-XCORR-001", "source_ip": "192.0.2.10",
            "evidence_refs": ["E0001", "E0002"], "execution_authorized": False,
        }]}
        ioc = {"findings": [
            {"indicator_type": "ip", "indicator": "192.0.2.10", "observed_field": "src_ip",
             "event_ref": "E0002", "confidence": 90, "feed_name": "local-feed",
             "feed_source": "operator", "reference": "case-1"},
            {"indicator_type": "ip", "indicator": "192.0.2.10", "observed_field": "dest_ip",
             "event_ref": "E0001", "confidence": 90},
            {"indicator_type": "ip", "indicator": "192.0.2.10", "observed_field": "src_ip",
             "event_ref": "E0099", "confidence": 90},
            {"indicator_type": "ip", "indicator": "203.0.113.9", "observed_field": "src_ip",
             "event_ref": "E0001", "confidence": 90},
        ]}
        result = correlate_ioc_with_auth_hunt(hunt, ioc)
        finding = result["findings"][0]
        self.assertEqual(result["finding_count"], 1)
        self.assertEqual(finding["ioc_match_count"], 1)
        self.assertEqual(finding["ioc_evidence_refs"], ["E0002"])
        self.assertEqual(finding["ioc_matches"][0]["feed_name"], "local-feed")
        self.assertIn("não confirma malícia", finding["ioc_context_interpretation"])
        self.assertFalse(result["execution_authorized"])

    def test_ioc_enrichment_rejects_invalid_inputs(self):
        with self.assertRaises(ValueError):
            correlate_ioc_with_auth_hunt({}, {"findings": []})
        with self.assertRaises(ValueError):
            correlate_ioc_with_auth_hunt({"findings": []}, {})

    def test_matcher_bounds_untrusted_event_json_and_indicator_catalog(self):
        feed = load_feed(self.feed([
            {"type": "ip", "value": "192.0.2.10"},
        ]), now=NOW)
        oversized = {
            "source": "suricata",
            "message": json.dumps({"src_ip": "192.0.2.10"}) + (" " * 32_769),
        }
        self.assertEqual(match_events([oversized], feed)["finding_count"], 0)
        oversized_catalog = {
            "indicators": [{"type": "ip", "value": "192.0.2.10"}] * 10_001,
        }
        with self.assertRaisesRegex(ValueError, "limite de indicadores"):
            match_events([], oversized_catalog)
        with self.assertRaises(ValueError):
            match_events([], {"indicators": [{"type": "ip", "value": "999.1.1.1"}]})

    def test_ioc_enrichment_ignores_malformed_and_boolean_evidence_references(self):
        result = correlate_ioc_with_auth_hunt(
            {"findings": [{
                "source_ip": "192.0.2.10",
                "evidence_refs": [{"unhashable": "object"}, True, "E0001"],
            }]},
            {"findings": [{
                "indicator_type": "ip", "indicator": "192.0.2.10",
                "observed_field": "src_ip", "event_ref": "E0001",
            }]},
        )
        finding = result["findings"][0]
        self.assertEqual(finding["ioc_match_count"], 1)
        self.assertEqual(finding["ioc_evidence_refs"], ["E0001"])
        self.assertFalse(result["execution_authorized"])


if __name__ == "__main__":
    unittest.main()
