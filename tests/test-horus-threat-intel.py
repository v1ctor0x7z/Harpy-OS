#!/usr/bin/python3
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from datetime import datetime, timezone

from horus.horus_threat_intel import load_feed, match_events, normalize_indicator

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


if __name__ == "__main__":
    unittest.main()
