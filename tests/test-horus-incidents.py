#!/usr/bin/env python3
import importlib.util
import tempfile
import unittest
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_incidents.py"
spec = importlib.util.spec_from_file_location("horus_incidents", MODULE)
incidents = importlib.util.module_from_spec(spec)
spec.loader.exec_module(incidents)


class IncidentAggregationTests(unittest.TestCase):
    def test_priority_is_explainable_and_does_not_inflate_severity_by_rule_count(self):
        base = {"auth": {"findings": [{"rule_id": "A", "severity": "medium", "confidence": 70,
            "source_ip": "198.51.100.44", "evidence_refs": ["E1", "E2"],
            "window_start": "2026-12-20T12:00:00Z"}]}}
        duplicate_rules = {"auth": {"findings": [dict(base["auth"]["findings"][0], rule_id=f"RULE-{i}") for i in range(10)]}}
        first = incidents.build_incidents(base)["incidents"][0]
        repeated = incidents.build_incidents(duplicate_rules)["incidents"][0]
        self.assertEqual(first["severity"], "medium")
        self.assertEqual(repeated["severity"], "medium")
        self.assertEqual(first["priority"]["score"], repeated["priority"]["score"])
        self.assertEqual(first["priority"]["components"]["severity"], 20)
        self.assertEqual(first["priority"]["components"]["confidence"], 21)
        self.assertEqual(first["priority"]["components"]["evidence_volume"], 8)
        self.assertEqual(first["priority"]["components"]["explicit_time_quality"], 10)
        self.assertIn("não representa probabilidade", first["priority"]["interpretation"])

    def test_priority_is_bounded_and_missing_time_does_not_receive_time_points(self):
        item = {"auth": {"findings": [{"rule_id": "A", "severity": "critical", "confidence": 100,
            "evidence_refs": [f"E{i}" for i in range(100)]}]}}
        incident = incidents.build_incidents(item)["incidents"][0]
        self.assertEqual(incident["priority"]["score"], 90)
        self.assertEqual(incident["priority"]["band"], "urgent")
        self.assertEqual(incident["priority"]["components"]["evidence_volume"], 20)
        self.assertEqual(incident["priority"]["components"]["explicit_time_quality"], 0)
        self.assertEqual(incident["severity"], "critical")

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

    def test_normalizes_ip_addresses_before_cross_finding_merge(self):
        findings = {
            "source_a": {"findings": [{
                "rule_id": "A", "severity": "medium",
                "source_ip": "2001:0db8:0:0::1", "evidence_refs": ["E1"],
            }]},
            "source_b": {"findings": [{
                "rule_id": "B", "severity": "high",
                "source_ip": "2001:db8::1", "evidence_refs": ["E1"],
            }]},
        }
        result = incidents.build_incidents(findings)
        self.assertEqual(result["incident_count"], 1)
        self.assertEqual(result["incidents"][0]["source_ip"], "2001:db8::1")
        self.assertEqual(result["incidents"][0]["finding_count"], 2)

    def test_invalid_source_ip_is_not_used_as_a_correlation_key(self):
        findings = {"auth": {"findings": [
            {"rule_id": "A", "severity": "low", "source_ip": "not-an-ip",
             "evidence_refs": ["E1"]},
            {"rule_id": "B", "severity": "high", "source_ip": "not-an-ip",
             "evidence_refs": ["E1"]},
        ]}}
        result = incidents.build_incidents(findings)
        self.assertEqual(result["incident_count"], 2)
        self.assertTrue(all(item["source_ip"] is None for item in result["incidents"]))

    def test_does_not_merge_different_ips_or_disjoint_evidence(self):
        findings = [
            {"rule_id": "A", "severity": "medium", "source_ip": "198.51.100.1", "evidence_refs": ["E1"]},
            {"rule_id": "B", "severity": "high", "source_ip": "198.51.100.1", "evidence_refs": ["E2"]},
            {"rule_id": "C", "severity": "low", "source_ip": "198.51.100.2", "evidence_refs": ["E1"]},
        ]
        self.assertEqual(incidents.build_incidents({"x": {"findings": findings}})["incident_count"], 3)

    def test_incident_id_is_stable_and_order_independent(self):
        a = {"auth": {"findings": [{"rule_id": "A", "severity": "high", "source_ip": "203.0.113.1",
                           "evidence_refs": ["E2", "E1"]}]}}
        b = {"auth": {"findings": [{"rule_id": "A", "severity": "high", "source_ip": "203.0.113.1",
                           "evidence_refs": ["E1", "E2"]}]}}
        self.assertEqual(incidents.build_incidents(a)["incidents"][0]["incident_id"],
                         incidents.build_incidents(b)["incidents"][0]["incident_id"])

    def test_timestamped_incident_id_survives_new_evidence_indices(self):
        first = {"auth": {"findings": [{"rule_id": "HORUS-AUTH-001", "severity": "high",
            "source_ip": "203.0.113.55", "window_start": "2026-12-20T12:01:00Z",
            "evidence_refs": ["E0001", "E0002"]}]}}
        next_collection = {"auth": {"findings": [{"rule_id": "HORUS-AUTH-001", "severity": "high",
            "source_ip": "203.0.113.55", "window_start": "2026-12-20T12:08:00+00:00",
            "evidence_refs": ["E0017", "E0022"]}]}}
        first_id = incidents.build_incidents(first)["incidents"][0]["incident_id"]
        next_id = incidents.build_incidents(next_collection)["incidents"][0]["incident_id"]
        self.assertEqual(first_id, next_id)

    def test_timestamped_incidents_in_different_time_buckets_do_not_share_id(self):
        findings = {"auth": {"findings": [{"rule_id": "HORUS-AUTH-001", "severity": "high",
            "source_ip": "203.0.113.55", "window_start": "2026-12-20T12:01:00Z",
            "evidence_refs": ["E1"]}]}}
        later = {"auth": {"findings": [{"rule_id": "HORUS-AUTH-001", "severity": "high",
            "source_ip": "203.0.113.55", "window_start": "2026-12-20T12:16:00Z",
            "evidence_refs": ["E1"]}]}}
        self.assertNotEqual(incidents.build_incidents(findings)["incidents"][0]["incident_id"],
                            incidents.build_incidents(later)["incidents"][0]["incident_id"])

    def test_rejects_non_object_input_and_never_authorizes_execution(self):
        with self.assertRaises(ValueError):
            incidents.build_incidents([])
        result = incidents.build_incidents({"empty": {"findings": []}})
        self.assertEqual(result["incident_count"], 0)
        self.assertFalse(result["execution_authorized"])


class IncidentStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = incidents.IncidentStore(Path(self.tmp.name) / "incidents.db")
        self.item = {"incident_id": "HINC-ABC123", "status": "new", "severity": "high",
                     "source_ip": "198.51.100.9", "title": "Teste", "evidence_refs": ["E1"],
                     "execution_authorized": False}

    def tearDown(self):
        self.tmp.cleanup()

    def test_ingest_persists_and_deduplicates_same_id(self):
        self.assertEqual(self.store.ingest([self.item])["ingested"], 1)
        self.store.ingest([dict(self.item, severity="critical")])
        listed = self.store.list_incidents()["incidents"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["severity"], "critical")
        self.assertEqual(listed[0]["status"], "new")
        self.assertEqual(len(self.store.history("HINC-ABC123")["history"]), 1)

    def test_status_transition_is_validated_and_audited(self):
        self.store.ingest([self.item])
        result = self.store.transition("HINC-ABC123", "acknowledged", actor="analyst", note="Reviewed")
        self.assertEqual(result["status"], "acknowledged")
        self.store.transition("HINC-ABC123", "investigating", actor="analyst")
        self.assertEqual(len(self.store.history("HINC-ABC123")["history"]), 3)
        with self.assertRaises(ValueError):
            self.store.transition("HINC-ABC123", "new", actor="analyst")

    def test_unknown_incident_and_invalid_status_are_rejected(self):
        with self.assertRaises(KeyError):
            self.store.transition("HINC-MISSING", "closed", actor="analyst")
        with self.assertRaises(ValueError):
            self.store.list_incidents(status="deleted")

    def test_timeline_returns_chronological_creation_and_status_history(self):
        self.store.ingest([self.item])
        self.store.transition("HINC-ABC123", "acknowledged", actor="analyst", note="Reviewed")
        self.store.transition("HINC-ABC123", "investigating", actor="analyst", note="Evidence review")
        result = self.store.timeline("HINC-ABC123")
        self.assertEqual(result["timeline_count"], 3)
        self.assertEqual([event["status"] for event in result["timeline"]],
                         ["new", "acknowledged", "investigating"])
        timestamps = [event["timestamp"] for event in result["timeline"]]
        self.assertEqual(timestamps, sorted(timestamps))
        self.assertFalse(result["execution_authorized"])
        self.assertIn("no missing events are inferred", result["chronology"])

    def test_timeline_rejects_unknown_ids_and_invalid_limits(self):
        with self.assertRaises(KeyError):
            self.store.timeline("HINC-MISSING")
        with self.assertRaises(ValueError):
            self.store.timeline("not-an-incident")
        with self.assertRaises(ValueError):
            self.store.timeline("HINC-ABC123", limit=True)

    def test_timeline_exact_limit_is_not_marked_truncated(self):
        self.store.ingest([self.item])
        result = self.store.timeline("HINC-ABC123", limit=1)
        self.assertEqual(result["timeline_count"], 1)
        self.assertFalse(result["truncated"])

    def test_timeline_limit_is_bounded_and_reports_truncation(self):
        self.store.ingest([self.item])
        self.store.transition("HINC-ABC123", "acknowledged", actor="analyst")
        result = self.store.timeline("HINC-ABC123", limit=1)
        self.assertEqual(result["timeline_count"], 1)
        self.assertTrue(result["truncated"])


    def test_case_dossier_is_bounded_read_only_and_hash_manifested(self):
        self.store.ingest([self.item])
        self.store.transition("HINC-ABC123", "acknowledged", actor="analyst")
        dossier = self.store.case_dossier("HINC-ABC123", timeline_limit=10, recurrence_limit=5)
        self.assertEqual(dossier["incident"]["incident_id"], "HINC-ABC123")
        self.assertEqual(dossier["timeline"]["timeline_count"], 2)
        self.assertEqual(len(dossier["provenance"]["incident_payload_sha256"]), 64)
        self.assertTrue(dossier["provenance"]["hash_is_integrity_reference_not_signature"])
        self.assertTrue(dossier["human_review_required"])
        self.assertFalse(dossier["execution_authorized"])

    def test_case_dossier_preserves_recurrence_scan_truncation_flag(self):
        self.store.ingest([self.item])
        self.store.recurrence = lambda **kwargs: {
            "findings": [], "observation_scan_truncated": True,
            "human_review_required": True, "execution_authorized": False,
        }
        dossier = self.store.case_dossier("HINC-ABC123")
        self.assertTrue(dossier["recurrence_context"]["scan_truncated"])

    def test_case_dossier_rejects_unknown_id_and_invalid_limits(self):
        with self.assertRaises(KeyError):
            self.store.case_dossier("HINC-MISSING")
        with self.assertRaises(ValueError):
            self.store.case_dossier("HINC-ABC123", timeline_limit=True)
        with self.assertRaises(ValueError):
            self.store.case_dossier("HINC-ABC123", recurrence_limit=201)

    def test_ingest_does_not_overwrite_operator_status(self):
        self.store.ingest([self.item])
        self.store.transition("HINC-ABC123", "acknowledged", actor="analyst")
        self.store.ingest([self.item])
        self.assertEqual(self.store.list_incidents()["incidents"][0]["status"], "acknowledged")


    def test_explicit_affected_asset_context_is_bounded_and_does_not_infer_assets(self):
        results = {"auth": {"findings": [
            {"rule_id": "A", "severity": "medium", "source_ip": "198.51.100.8",
             "host": "srv-01", "username": "analyst", "process": "sshd", "evidence_refs": ["E1"]},
            {"rule_id": "B", "severity": "high", "source_ip": "198.51.100.8",
             "hostname": "srv-01", "username": "analyst", "process": "sshd", "evidence_refs": ["E1", "E2"]},
            {"rule_id": "C", "severity": "low", "source_ip": "198.51.100.8",
             "evidence_refs": ["E1", "E3"]},
        ]}}
        incident = incidents.build_incidents(results)["incidents"][0]
        self.assertEqual(incident["affected_asset_count"], 1)
        self.assertEqual(incident["asset_observation_count"], 2)
        self.assertEqual(incident["affected_assets"][0]["asset"], "srv-01")
        self.assertEqual(incident["affected_assets"][0]["observations"], 2)
        self.assertEqual(incident["affected_assets"][0]["users"], ["analyst"])
        self.assertEqual(incident["affected_assets"][0]["processes"], ["sshd"])
        self.assertIn("não provam recorrência temporal", incident["asset_context_interpretation"])

    def test_asset_context_ignores_unobserved_host_and_caps_list(self):
        findings = [{"rule_id": "A", "severity": "low", "source_ip": "198.51.100.8", "evidence_refs": ["E1"]}]
        findings.extend({"rule_id": "A", "severity": "low", "source_ip": "198.51.100.8", "host": f"host-{i:02d}",
                         "evidence_refs": ["E1", f"E{i+2}"]} for i in range(55))
        result = incidents.build_incidents({"auth": {"findings": findings}})["incidents"][0]
        self.assertEqual(result["affected_asset_count"], 55)
        self.assertEqual(len(result["affected_assets"]), 50)
        self.assertTrue(result["asset_context_truncated"])
        self.assertNotIn("source_ip", [asset["asset"] for asset in result["affected_assets"]])


if __name__ == "__main__":
    unittest.main()
