#!/usr/bin/env python3
import importlib.util,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from unittest.mock import patch
MODULE=Path(__file__).resolve().parents[1]/"horus"/"horus_telemetry.py"
spec=importlib.util.spec_from_file_location("horus_telemetry",MODULE); telemetry=importlib.util.module_from_spec(spec); spec.loader.exec_module(telemetry)
class TelemetryTests(unittest.TestCase):
 def test_rejects_invalid_source_and_limit(self):
  for kwargs in ({"source":"shell"},{"limit":0},{"limit":501},{"limit":True}):
   with self.subTest(kwargs=kwargs),self.assertRaises(ValueError): telemetry.collect_local_telemetry(**kwargs)
 def test_journal_fixed_argv_and_redaction(self):
  payload=json.dumps({"MESSAGE":"Failed login password=hunter2","__REALTIME_TIMESTAMP":"1760000000000000"})
  fake=type("Result",(),{"returncode":0,"stdout":payload,"stderr":""})()
  with patch.object(telemetry.shutil,"which",return_value="/usr/bin/journalctl"):
   with patch.object(telemetry.subprocess,"run",return_value=fake) as run: events,error=telemetry._journal(10)
  self.assertIsNone(error); self.assertEqual(len(events),1); self.assertIn("[REDACTED]",events[0]["message"]); self.assertNotIn("hunter2",events[0]["message"]); self.assertIn("--output=json",run.call_args.args[0]); self.assertNotIn("shell",run.call_args.kwargs)

 def test_auth_collector_preserves_only_explicit_iso_timestamps(self):
  lines=["2026-12-20T12:00:00Z Failed password from 198.51.100.8","Dec 20 12:01:00 host sshd Failed password from 198.51.100.8"]
  with patch.object(telemetry,"_tail_lines",return_value=lines):
   events,error=telemetry._auth(10)
  self.assertIsNone(error)
  self.assertTrue(events[0]["timestamp_observed"])
  self.assertEqual(events[0]["message"],"Failed password from 198.51.100.8")
  self.assertFalse(events[1]["timestamp_observed"])
 def test_auth_context_extracts_user_process_host_without_guessing(self):
  line="Dec 20 12:01:00 node-a sshd[4321]: Failed password for invalid user admin from 198.51.100.8 port 22"
  with patch.object(telemetry,"_tail_lines",return_value=[line]):
   events,error=telemetry._auth(10)
  self.assertIsNone(error)
  self.assertEqual(events[0]["context"],{"host":"node-a","user":"admin","process":"sshd","pid":"4321"})
  self.assertFalse(events[0]["timestamp_observed"])

 def test_context_rejects_untrusted_field_characters(self):
  event=telemetry._event("journal","warning",context={"host":"node-a","user":"admin;rm -rf /","process":"sshd","pid":"12"})
  self.assertEqual(event["context"],{"host":"node-a","process":"sshd","pid":"12"})

 def test_suricata_filters_unrecognized_event_types(self):
  lines=[json.dumps({"event_type":"alert","timestamp":"2026-12-20T12:00:00Z","src_ip":"192.0.2.1"}),json.dumps({"event_type":"weird","payload":"ignored"})]
  with patch.object(telemetry,"_tail_lines",return_value=lines): events,error=telemetry._suricata(10)
  self.assertIsNone(error); self.assertEqual(len(events),1); self.assertIn("192.0.2.1",events[0]["message"])
 def test_missing_sources_report_warnings_and_no_execution(self):
  with patch.object(telemetry,"_journal",return_value=([],"no journal")):
   with patch.object(telemetry,"_auth",return_value=([],"no auth")):
    with patch.object(telemetry,"_suricata",return_value=([],"no eve")): result=telemetry.collect_local_telemetry()
  self.assertEqual(result["event_count"],0); self.assertEqual(len(result["source_warnings"]),3); self.assertFalse(result["execution_authorized"])
 def test_secret_redaction(self): self.assertNotIn("topsecret",telemetry._redact("api_key=topsecret"))

 def test_correlates_repeated_auth_failures_with_evidence_refs(self):
  events=[{"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,"message":f"Failed password for invalid user admin from 198.51.100.23 port 22"} for i in range(5)]
  result=telemetry.correlate_auth_failures(events)
  self.assertEqual(result["finding_count"],1)
  finding=result["findings"][0]
  self.assertEqual(finding["severity"],"medium")
  self.assertEqual(finding["source_ip"],"198.51.100.23")
  self.assertEqual(finding["evidence_refs"],["E0001","E0002","E0003","E0004","E0005"])
  self.assertEqual(finding["observed_context"],[])
  self.assertIn("não comprova identidade",finding["context_interpretation"])
  self.assertFalse(finding["execution_authorized"])
 def test_auth_correlation_carries_bounded_observed_context_without_claiming_identity(self):
  events=[{
   "source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
   "message":"Failed password for invalid user admin from 198.51.100.23 port 22",
   "context":{"host":"node-a","user":"admin","process":"sshd","pid":"4321","uid":"1001"}
  } for i in range(5)]
  result=telemetry.correlate_auth_failures(events)
  context=result["findings"][0]["observed_context"]
  self.assertEqual(context,[{"host":"node-a","user":"admin","process":"sshd","pid":"4321","uid":"1001"}])
  self.assertIn("não comprova identidade",result["findings"][0]["context_interpretation"])
  self.assertFalse(result["execution_authorized"])

 def test_auth_correlation_rejects_unsafe_context_values(self):
  events=[{
   "source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
   "message":"Failed password from 198.51.100.23",
   "context":{"host":"node-a","user":"admin;sudo","process":"sshd","pid":"42"}
  } for i in range(5)]
  context=telemetry.correlate_auth_failures(events)["findings"][0]["observed_context"]
  self.assertEqual(context,[{"host":"node-a","process":"sshd","pid":"42"}])

 def test_correlator_ignores_untrusted_or_undated_events(self):
  events=[{"source":"auth","timestamp":"2026-12-20T12:00:00","timestamp_observed":True,"message":"Failed password from 198.51.100.23"} for _ in range(8)]
  self.assertEqual(telemetry.correlate_auth_failures(events)["finding_count"],0)

 def test_correlator_severity_thresholds(self):
  for count,severity in ((10,"high"),(20,"critical")):
   events=[{"source":"auth","timestamp":f"2026-12-20T12:00:{i:02d}Z","timestamp_observed":True,"message":"Failed password from 203.0.113.9"} for i in range(count)]
   with self.subTest(count=count):
    result=telemetry.correlate_auth_failures(events)
    self.assertEqual(result["findings"][0]["severity"],severity)
 def test_correlator_does_not_join_events_outside_window(self):
  events=[{"source":"auth","timestamp":f"2026-12-20T12:{i*3:02d}:00Z","timestamp_observed":True,"message":"Failed password from 203.0.113.10"} for i in range(5)]
  self.assertEqual(telemetry.correlate_auth_failures(events)["finding_count"],0)
 def test_collector_fallback_time_is_not_marked_observed(self):
  event=telemetry._event("auth","Failed password from 198.51.100.1")
  self.assertFalse(event["timestamp_observed"])

 def test_cross_source_correlation_requires_same_ip_and_time_window(self):
  events=[
   {"source":"auth","timestamp":"2026-12-20T12:00:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.44"},
   {"source":"auth","timestamp":"2026-12-20T12:01:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.44"},
   {"source":"auth","timestamp":"2026-12-20T12:02:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.44"},
   {"source":"suricata","timestamp":"2026-12-20T12:03:00Z","timestamp_observed":True,"message":json.dumps({"event_type":"alert","src_ip":"198.51.100.44","alert":{"signature":"ET SCAN Suspicious inbound"}})},
  ]
  result=telemetry.correlate_auth_suricata(events)
  self.assertEqual(result["finding_count"],1)
  finding=result["findings"][0]
  self.assertEqual(finding["severity"],"high")
  self.assertEqual(finding["source_ip"],"198.51.100.44")
  self.assertEqual(len(finding["evidence_refs"]),4)
  self.assertTrue(finding["human_review_required"])
  self.assertFalse(finding["execution_authorized"])
 def test_cross_source_correlation_preserves_only_bounded_auth_context(self):
  events=[
   {"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
    "message":"Failed password from 198.51.100.44",
    "context":{"host":"node-a","user":"admin","process":"sshd","pid":"4321","uid":"1001"}}
   for i in range(3)
  ]
  events.append({"source":"suricata","timestamp":"2026-12-20T12:03:00Z","timestamp_observed":True,
   "message":json.dumps({"event_type":"alert","src_ip":"198.51.100.44","alert":{"signature":"ET SCAN test"}})})
  finding=telemetry.correlate_auth_suricata(events)["findings"][0]
  self.assertEqual(finding["observed_auth_context"],[
   {"host":"node-a","user":"admin","process":"sshd","pid":"4321","uid":"1001"}
  ])
  self.assertIn("não comprova identidade",finding["context_interpretation"])
  self.assertEqual(finding["evidence_refs"],["E0001","E0002","E0003","E0004"])
  self.assertFalse(finding["execution_authorized"])

 def test_cross_source_correlation_rejects_different_ip_and_stale_alert(self):
  events=[
   {"source":"auth","timestamp":"2026-12-20T12:00:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.44"},
   {"source":"auth","timestamp":"2026-12-20T12:01:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.44"},
   {"source":"auth","timestamp":"2026-12-20T12:02:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.44"},
   {"source":"suricata","timestamp":"2026-12-20T13:00:00Z","timestamp_observed":True,"message":json.dumps({"event_type":"alert","src_ip":"203.0.113.8","alert":{"signature":"test"}})},
  ]
  self.assertEqual(telemetry.correlate_auth_suricata(events)["finding_count"],0)
 def test_multi_host_auth_campaign_requires_multiple_observed_hosts(self):
  events=[]
  for i, host in enumerate(["node-a","node-a","node-b","node-b","node-c"]):
   events.append({"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
    "message":"Failed password from 198.51.100.88","context":{"host":host}})
  result=telemetry.correlate_multi_host_auth(events)
  self.assertEqual(result["finding_count"],1)
  finding=result["findings"][0]
  self.assertEqual(finding["host_count"],3)
  self.assertEqual(finding["observed_hosts"],["node-a","node-b","node-c"])
  self.assertIn("não demonstra movimento lateral",finding["interpretation"])
  self.assertFalse(finding["execution_authorized"])

 def test_multi_host_auth_rejects_missing_host_and_untrusted_time(self):
  events=[
   {"source":"auth","timestamp":"2026-12-20T12:00:00Z","timestamp_observed":True,"message":"Failed password from 198.51.100.88"},
   {"source":"auth","timestamp":"2026-12-20T12:01:00","timestamp_observed":True,"message":"Failed password from 198.51.100.88","context":{"host":"node-b"}},
  ]
  self.assertEqual(telemetry.correlate_multi_host_auth(events)["finding_count"],0)

 def test_correlator_rejects_invalid_parameters_and_ip(self):
  with self.assertRaises(ValueError): telemetry.correlate_auth_failures([],threshold=1)
  events=[{"source":"auth","timestamp":"2026-12-20T12:00:00Z","timestamp_observed":True,"message":"Failed password from not-an-ip"} for _ in range(8)]
  self.assertEqual(telemetry.correlate_auth_failures(events)["finding_count"],0)

 def test_collection_aggregates_and_persists_incidents_without_authorizing_actions(self):
  import horus.horus_incidents as incident_module
  auth_events=[{"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,"message":f"Failed password for invalid user admin from 198.51.100.77 port 22"} for i in range(5)]
  alert={"source":"suricata","timestamp":"2026-12-20T12:04:30Z","timestamp_observed":True,"message":json.dumps({"event_type":"alert","src_ip":"198.51.100.77","alert":{"signature":"ET SCAN test"}})}
  with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=(auth_events,None)), patch.object(telemetry,"_suricata",return_value=([alert],None)), patch.object(incident_module,"IncidentStore") as store_class:
   store_class.return_value.ingest.return_value={"ingested":1,"execution_authorized":False}
   result=telemetry.collect_local_telemetry(source="all",limit=50)
  self.assertEqual(result["incidents"]["incident_count"],1)
  self.assertTrue(result["incident_persistence"]["enabled"])
  self.assertEqual(result["incident_persistence"]["ingested"],1)
  stored=store_class.return_value.ingest.call_args.args[0]
  self.assertEqual(len(stored),1)
  self.assertTrue(stored[0]["human_review_required"])
  self.assertFalse(stored[0]["execution_authorized"])
  self.assertFalse(result["execution_authorized"])


 def test_optional_local_ioc_feed_is_correlated_and_persisted(self):
  import json, tempfile
  import horus.horus_incidents as incident_module
  from pathlib import Path
  with tempfile.TemporaryDirectory() as directory:
   feed=Path(directory)/"feed.json"
   feed.write_text(json.dumps({"feed_name":"local-test","source":"operator fixture","indicators":[
    {"type":"ip","value":"203.0.113.77","confidence":85}
   ]}),encoding="utf-8")
   event={"source":"suricata","timestamp":"2026-12-20T12:00:00Z","timestamp_observed":True,
    "message":json.dumps({"event_type":"alert","src_ip":"203.0.113.77","alert":{"signature":"test"}})}
   with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=([],None)), patch.object(telemetry,"_suricata",return_value=([event],None)), patch.object(incident_module,"IncidentStore") as store_class:
    store_class.return_value.ingest.return_value={"ingested":1,"execution_authorized":False}
    result=telemetry.collect_local_telemetry(source="all",limit=20,threat_intel_feed=feed)
   self.assertEqual(result["correlations"]["threat_intel"]["finding_count"],1)
   self.assertEqual(result["correlations"]["threat_intel"]["findings"][0]["event_ref"],"E0001")
   self.assertEqual(result["incidents"]["incident_count"],1)
   self.assertIn("HORUS-IOC-001",result["incidents"]["incidents"][0]["rule_ids"])
   self.assertTrue(result["incidents"]["incidents"][0]["human_review_required"])
   self.assertFalse(result["execution_authorized"])

 def test_invalid_optional_ioc_feed_warns_without_breaking_telemetry(self):
  import tempfile
  from pathlib import Path
  with tempfile.TemporaryDirectory() as directory:
   feed=Path(directory)/"invalid.json"
   feed.write_text("{invalid",encoding="utf-8")
   with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=([],None)), patch.object(telemetry,"_suricata",return_value=([],None)):
    result=telemetry.collect_local_telemetry(source="all",limit=20,threat_intel_feed=feed)
   self.assertEqual(result["event_count"],0)
   self.assertEqual(result["source_warnings"][0]["source"],"threat_intel")


 def test_optional_local_sigma_rules_match_telemetry(self):
  import tempfile
  import horus.horus_incidents as incident_module
  from pathlib import Path
  with tempfile.TemporaryDirectory() as directory:
   rules=Path(directory)/"rules.yml"
   rules.write_text("""title: Failed SSH login
id: local-ssh-failure
logsource:
  product: auth
detection:
  selection:
    action: failed
  condition: selection
""",encoding="utf-8")
   event={"source":"auth","timestamp":"2026-12-20T12:00:00Z","timestamp_observed":True,
    "message":"Failed password for invalid user admin from 198.51.100.77 port 22"}
   with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=([event],None)), patch.object(telemetry,"_suricata",return_value=([],None)), patch.object(incident_module,"IncidentStore") as store_class:
    store_class.return_value.ingest.return_value={"ingested":1,"execution_authorized":False}
    result=telemetry.collect_local_telemetry(source="all",limit=20,sigma_rules_file=rules)
   self.assertEqual(result["correlations"]["sigma"]["finding_count"],1)
   finding=result["correlations"]["sigma"]["findings"][0]
   self.assertEqual(finding["rule_id"],"local-ssh-failure")
   self.assertTrue(finding["human_review_required"])
   self.assertFalse(finding["execution_authorized"])
   self.assertEqual(result["incidents"]["incident_count"],1)
   incident=result["incidents"]["incidents"][0]
   self.assertIn("local-ssh-failure",incident["rule_ids"])
   self.assertEqual(incident["findings"][0]["attack_mapping"]["mapping_status"],"unmapped")
   self.assertFalse(incident["execution_authorized"])
   self.assertFalse(result["execution_authorized"])

 def test_threat_hunt_finding_flows_into_review_only_incident(self):
  import horus.horus_incidents as incident_module
  events=[
   {"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
    "message":"Failed password for admin from 198.51.100.77 port 22"}
   for i in range(3)
  ]
  events.append({"source":"auth","timestamp":"2026-12-20T12:04:00Z","timestamp_observed":True,
   "message":"Accepted publickey for admin from 198.51.100.77 port 22"})
  with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=(events,None)), patch.object(telemetry,"_suricata",return_value=([],None)), patch.object(incident_module,"IncidentStore") as store_class:
   store_class.return_value.ingest.return_value={"ingested":1,"execution_authorized":False}
   result=telemetry.collect_local_telemetry(source="all",limit=20)
  self.assertEqual(result["correlations"]["threat_hunt"]["finding_count"],1)
  finding=result["correlations"]["threat_hunt"]["findings"][0]
  self.assertEqual(finding["rule_id"],"HORUS-HUNT-AUTH-001")
  self.assertTrue(finding["human_review_required"])
  self.assertFalse(finding["execution_authorized"])
  self.assertEqual(result["incidents"]["incident_count"],1)
  incident=result["incidents"]["incidents"][0]
  self.assertIn("HORUS-HUNT-AUTH-001",incident["rule_ids"])
  self.assertTrue(incident["human_review_required"])
  self.assertFalse(incident["execution_authorized"])

 def test_invalid_optional_sigma_rules_warn_without_breaking_collection(self):
  import tempfile
  from pathlib import Path
  with tempfile.TemporaryDirectory() as directory:
   rules=Path(directory)/"bad.yml"
   rules.write_text("title: [broken",encoding="utf-8")
   with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=([],None)), patch.object(telemetry,"_suricata",return_value=([],None)):
    result=telemetry.collect_local_telemetry(source="all",limit=20,sigma_rules_file=rules)
   self.assertEqual(result["event_count"],0)
   self.assertEqual(result["source_warnings"][0]["source"],"sigma")


 def test_cross_source_threat_hunt_flows_into_review_only_incident(self):
  import json
  import horus.horus_incidents as incident_module
  events=[
   {"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
    "message":"Failed password for admin from 198.51.100.91 port 22"}
   for i in range(3)
  ]
  events.append({"source":"auth","timestamp":"2026-12-20T12:03:00Z","timestamp_observed":True,
   "message":"Accepted publickey for admin from 198.51.100.91 port 22"})
  events.append({"source":"suricata","timestamp":"2026-12-20T12:04:00Z","timestamp_observed":True,
   "message":json.dumps({"event_type":"alert","src_ip":"198.51.100.91",
    "alert":{"signature":"ET POLICY test alert"}})})
  with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=(events[:4],None)), patch.object(telemetry,"_suricata",return_value=([events[4]],None)), patch.object(incident_module,"IncidentStore") as store_class:
   store_class.return_value.ingest.return_value={"ingested":1,"execution_authorized":False}
   result=telemetry.collect_local_telemetry(source="all",limit=20)
  hunt=result["correlations"]["threat_hunt_cross_source"]
  self.assertEqual(hunt["finding_count"],1)
  finding=hunt["findings"][0]
  self.assertEqual(finding["rule_id"],"HORUS-HUNT-XCORR-001")
  self.assertEqual(finding["evidence_refs"],["E0001","E0002","E0003","E0004","E0005"])
  self.assertTrue(finding["human_review_required"])
  self.assertFalse(finding["execution_authorized"])
  self.assertEqual(result["incidents"]["incident_count"],1)
  incident=result["incidents"]["incidents"][0]
  self.assertIn("HORUS-HUNT-XCORR-001",incident["rule_ids"])
  self.assertTrue(incident["human_review_required"])
  self.assertFalse(incident["execution_authorized"])
  self.assertFalse(result["execution_authorized"])


 def test_local_ioc_enriches_cross_source_hunt_only_for_same_src_ip(self):
  import json, tempfile
  from pathlib import Path
  with tempfile.TemporaryDirectory() as directory:
   feed=Path(directory)/"feed.json"
   feed.write_text(json.dumps({"feed_name":"local-test","source":"operator fixture","indicators":[
    {"type":"ip","value":"198.51.100.92","confidence":92,"reference":"case-92"}
   ]}),encoding="utf-8")
   auth=[
    {"source":"auth","timestamp":f"2026-12-20T12:0{i}:00Z","timestamp_observed":True,
     "message":"Failed password from 198.51.100.92 port 22"}
    for i in range(3)
   ]
   auth.append({"source":"auth","timestamp":"2026-12-20T12:03:00Z","timestamp_observed":True,
    "message":"Accepted publickey from 198.51.100.92 port 22"})
   alert={"source":"suricata","timestamp":"2026-12-20T12:04:00Z","timestamp_observed":True,
    "message":json.dumps({"event_type":"alert","src_ip":"198.51.100.92",
     "alert":{"signature":"ET POLICY test"}})}
   with patch.object(telemetry,"_journal",return_value=([],None)), patch.object(telemetry,"_auth",return_value=(auth,None)), patch.object(telemetry,"_suricata",return_value=([alert],None)):
    result=telemetry.collect_local_telemetry(source="all",limit=20,threat_intel_feed=feed)
   enriched=result["correlations"]["threat_hunt_ioc"]["findings"][0]
   self.assertEqual(enriched["rule_id"],"HORUS-HUNT-XCORR-001")
   self.assertEqual(enriched["ioc_match_count"],1)
   self.assertEqual(enriched["ioc_evidence_refs"],["E0005"])
   self.assertEqual(enriched["ioc_matches"][0]["reference"],"case-92")
   self.assertFalse(result["execution_authorized"])

if __name__=="__main__": unittest.main()
