#!/usr/bin/env python3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from horus.horus_threat_hunt import hunt_auth_failure_then_success, correlate_auth_sequence_suricata


class ThreatHuntTests(unittest.TestCase):
    def event(self, minute, message, *, ip="198.51.100.42", observed=True):
        return {
            "source": "auth",
            "timestamp": f"2026-12-20T12:{minute:02d}:00Z",
            "timestamp_observed": observed,
            "message": message.format(ip=ip),
        }

    def test_finds_failures_followed_by_same_ip_success(self):
        events = [
            self.event(0, "Failed password for admin from {ip} port 22"),
            self.event(2, "Failed password for admin from {ip} port 22"),
            self.event(4, "Failed password for admin from {ip} port 22"),
            self.event(5, "Accepted publickey for admin from {ip} port 22"),
        ]
        result = hunt_auth_failure_then_success(events)
        self.assertEqual(result["finding_count"], 1)
        finding = result["findings"][0]
        self.assertEqual(finding["rule_id"], "HORUS-HUNT-AUTH-001")
        self.assertEqual(finding["failure_count"], 3)
        self.assertEqual(finding["success_event_ref"], "E0004")
        self.assertEqual(finding["evidence_refs"], ["E0001", "E0002", "E0003", "E0004"])
        self.assertTrue(finding["human_review_required"])
        self.assertFalse(finding["execution_authorized"])

    def test_does_not_correlate_different_ips_or_success_before_failures(self):
        different = [
            self.event(0, "Failed password from {ip}"),
            self.event(1, "Failed password from {ip}"),
            self.event(2, "Failed password from {ip}"),
            self.event(3, "Accepted password from {ip}", ip="203.0.113.8"),
        ]
        self.assertEqual(hunt_auth_failure_then_success(different)["finding_count"], 0)
        reversed_events = [
            self.event(0, "Accepted password from {ip}"),
            self.event(1, "Failed password from {ip}"),
            self.event(2, "Failed password from {ip}"),
            self.event(3, "Failed password from {ip}"),
        ]
        self.assertEqual(hunt_auth_failure_then_success(reversed_events)["finding_count"], 0)

    def test_rejects_unobserved_or_timezone_naive_timestamps(self):
        events = [
            self.event(0, "Failed password from {ip}", observed=False),
            self.event(1, "Failed password from {ip}"),
            self.event(2, "Failed password from {ip}"),
            {"source": "auth", "timestamp": "2026-12-20T12:03:00",
             "timestamp_observed": True, "message": "Accepted password from 198.51.100.42"},
        ]
        self.assertEqual(hunt_auth_failure_then_success(events)["finding_count"], 0)

    def test_window_and_threshold_validation(self):
        with self.assertRaises(ValueError):
            hunt_auth_failure_then_success([], window_seconds=0)
        with self.assertRaises(ValueError):
            hunt_auth_failure_then_success([], failure_threshold=1)

    def test_ignores_invalid_ip_and_caps_input(self):
        invalid = [
            self.event(0, "Failed password from {ip}", ip="999.999.999.999"),
            self.event(1, "Failed password from {ip}", ip="999.999.999.999"),
            self.event(2, "Failed password from {ip}", ip="999.999.999.999"),
            self.event(3, "Accepted password from {ip}", ip="999.999.999.999"),
        ]
        self.assertEqual(hunt_auth_failure_then_success(invalid)["finding_count"], 0)


    def test_correlates_failures_success_then_suricata_alert_same_ip(self):
        import json
        events = [
            self.event(0, "Failed password from {ip}"),
            self.event(1, "Failed password from {ip}"),
            self.event(2, "Failed password from {ip}"),
            self.event(3, "Accepted publickey from {ip}"),
            {"source": "suricata", "timestamp": "2026-12-20T12:04:00Z",
             "timestamp_observed": True,
             "message": json.dumps({"event_type": "alert", "src_ip": "198.51.100.42",
                                    "alert": {"signature": "ET TEST alert"}})},
        ]
        result = correlate_auth_sequence_suricata(events)
        self.assertEqual(result["finding_count"], 1)
        finding = result["findings"][0]
        self.assertEqual(finding["rule_id"], "HORUS-HUNT-XCORR-001")
        self.assertEqual(finding["evidence_refs"], ["E0001", "E0002", "E0003", "E0004", "E0005"])
        self.assertTrue(finding["human_review_required"])
        self.assertFalse(finding["execution_authorized"])

    def test_cross_source_hunt_rejects_different_ip_stale_alert_and_alert_before_success(self):
        import json
        base = [
            self.event(0, "Failed password from {ip}"),
            self.event(1, "Failed password from {ip}"),
            self.event(2, "Failed password from {ip}"),
            self.event(3, "Accepted password from {ip}"),
        ]
        different = base + [{"source": "suricata", "timestamp": "2026-12-20T12:04:00Z",
            "timestamp_observed": True, "message": json.dumps({"event_type": "alert",
            "src_ip": "203.0.113.9", "alert": {"signature": "test"}})}]
        self.assertEqual(correlate_auth_sequence_suricata(different)["finding_count"], 0)
        before = [base[0], base[1], base[2],
            {"source": "suricata", "timestamp": "2026-12-20T12:02:30Z",
             "timestamp_observed": True, "message": json.dumps({"event_type": "alert",
             "src_ip": "198.51.100.42", "alert": {"signature": "test"}})}, base[3]]
        self.assertEqual(correlate_auth_sequence_suricata(before)["finding_count"], 0)
        stale = base + [{"source": "suricata", "timestamp": "2026-12-20T13:00:00Z",
            "timestamp_observed": True, "message": json.dumps({"event_type": "alert",
            "src_ip": "198.51.100.42", "alert": {"signature": "test"}})}]
        self.assertEqual(correlate_auth_sequence_suricata(stale)["finding_count"], 0)

    def test_cross_source_hunt_rejects_unobserved_or_timezone_naive_alert(self):
        import json
        events = [self.event(i, "Failed password from {ip}") for i in range(3)]
        events.append(self.event(3, "Accepted password from {ip}"))
        events.append({"source": "suricata", "timestamp": "2026-12-20T12:04:00",
            "timestamp_observed": True, "message": json.dumps({"event_type": "alert",
            "src_ip": "198.51.100.42", "alert": {"signature": "test"}})})
        self.assertEqual(correlate_auth_sequence_suricata(events)["finding_count"], 0)


if __name__ == "__main__":
    unittest.main()
