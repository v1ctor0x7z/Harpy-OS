#!/usr/bin/python3
import sys
import unittest
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))

from horus_hive import (
    AgentMessage, AgentMessageBus, AgentRegistry, AgentRequest, AgentResult, AgentRuntime, AgentSpec,
    HivePlanner, default_registry,
)


class HivePhaseTwoTests(unittest.TestCase):
    def test_registry_binds_existing_specialists_and_future_catalog(self):
        registry = default_registry(lambda system, user: "analysis")
        self.assertEqual(len(registry.available()), 8)
        self.assertEqual(
            {a.agent_id for a in registry.available()},
            {"soc_triage", "soc_evidence", "soc_response",
             "soc_telemetry", "hardware_profile", "digital_forensics",
             "soc_incident_history", "soc_investigative_context"},
        )
        self.assertEqual(registry.get("mirror").status, "planned")
        self.assertFalse(registry.get("mirror").enabled)

    def test_duplicate_agent_is_rejected(self):
        agent = AgentSpec("test_agent", "Test", "Test agent", (), ())
        registry = AgentRegistry([agent])
        with self.assertRaises(ValueError):
            registry.register(agent)

    def test_enabled_agent_requires_handler(self):
        registry = AgentRegistry()
        agent = AgentSpec("enabled_agent", "Enabled", "Test", (), (),
                          status="implemented", enabled=True)
        with self.assertRaises(ValueError):
            registry.register(agent)

    def test_unimplemented_agent_cannot_be_enabled(self):
        with self.assertRaises(ValueError):
            AgentSpec("future_agent", "Future", "Not built", (), (),
                      status="planned", enabled=True)

    def test_soc_request_selects_existing_analyst_roles(self):
        registry = default_registry(lambda system, user: "analysis")
        result = HivePlanner(registry).plan(
            "Investigue este incidente de segurança e os logs"
        )
        self.assertEqual(result["request_class"], "defensive_soc")
        self.assertEqual(
            {a["agent_id"] for a in result["selected_agents"]},
            {"soc_triage", "soc_evidence", "soc_response"},
        )
        self.assertEqual(result["schedule"], "parallel_dependency_waves")
        self.assertFalse(result["execution_started"])

    def test_optional_local_collectors_are_opt_in(self):
        registry = default_registry(lambda system, user: "analysis")
        default = HivePlanner(registry).plan("analise a segurança da rede")
        self.assertNotIn("soc_telemetry", {a["agent_id"] for a in default["selected_agents"]})
        self.assertNotIn("hardware_profile", {a["agent_id"] for a in default["selected_agents"]})
        explicit = HivePlanner(registry).plan(
            "analise a segurança da rede",
            include_telemetry=True, include_hardware=True,
        )
        selected = {a["agent_id"] for a in explicit["selected_agents"]}
        self.assertIn("soc_telemetry", selected)
        self.assertIn("hardware_profile", selected)

    def test_general_chat_does_not_force_soc_agents(self):
        registry = default_registry(lambda system, user: "analysis")
        result = HivePlanner(registry).plan("Explique como funciona a fotossíntese")
        self.assertEqual(result["request_class"], "general_conversation")
        self.assertEqual(result["selected_agents"], [])

    def test_soc_intent_matching_does_not_match_inside_unrelated_words(self):
        registry = default_registry(lambda system, user: "analysis")
        planner = HivePlanner(registry)
        self.assertEqual(planner.plan("catalogo de dados")["request_class"],
                         "general_conversation")
        self.assertEqual(planner.plan("analise os logs do servidor")["request_class"],
                         "defensive_soc")

    def test_incident_history_agent_is_opt_in_and_read_only(self):
        registry = default_registry(lambda system, user: "analysis")
        planner = HivePlanner(registry)
        default = planner.plan("investigue este incidente SOC")
        self.assertNotIn("soc_incident_history",
                         {item["agent_id"] for item in default["selected_agents"]})
        opted_in = planner.plan("investigue este incidente SOC", include_incidents=True)
        self.assertIn("soc_incident_history",
                      {item["agent_id"] for item in opted_in["selected_agents"]})
        plan = {"protocol_version": "1.0",
                "selected_agents": [{"agent_id": "soc_incident_history"}]}
        with self.assertRaisesRegex(PermissionError, "explicit request opt-in"):
            AgentRuntime(registry).execute(AgentRequest("investigue"), plan)
        from unittest.mock import patch
        import types
        fake_store = types.SimpleNamespace(
            list_incidents=lambda **kwargs: {"incidents": []},
            recurrence=lambda **kwargs: {"findings": []},
        )
        fake_module = types.SimpleNamespace(IncidentStore=lambda: fake_store)
        with patch.dict("sys.modules", {"horus_incidents": fake_module}):
            result = AgentRuntime(registry).execute(
                AgentRequest("investigue", include_incidents=True), plan)
        self.assertEqual(result["completed_agents"], ["soc_incident_history"])
        output = result["results"][0]["output"]
        self.assertIn("histórico persistido", output["data_scope"])
        self.assertTrue(output["human_review_required"])
        self.assertFalse(output["execution_authorized"])
        self.assertFalse(result["execution_authorized"])


    def test_investigative_context_is_opt_in_and_requires_supplied_evidence(self):
        registry = default_registry(lambda system, user: "analysis")
        planner = HivePlanner(registry)
        default = planner.plan("investigue este incidente de segurança")
        self.assertNotIn("soc_investigative_context",
                         {item["agent_id"] for item in default["selected_agents"]})
        opted_in = planner.plan(
            "investigue este incidente de segurança",
            include_investigative_context=True,
        )
        self.assertIn("soc_investigative_context",
                      {item["agent_id"] for item in opted_in["selected_agents"]})
        self.assertEqual(registry.get("soc_investigative_context").depends_on, ())
        agent_plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "soc_triage"}, {"agent_id": "soc_evidence"},
            {"agent_id": "soc_investigative_context"}]}
        with self.assertRaisesRegex(PermissionError, "explicit request opt-in"):
            AgentRuntime(registry).execute(AgentRequest("investigue", evidence="log"), agent_plan)
        missing_evidence = AgentRuntime(registry).execute(
            AgentRequest("investigue", include_investigative_context=True),
            agent_plan,
        )
        failed = next(item for item in missing_evidence["results"]
                      if item["agent_id"] == "soc_investigative_context")
        self.assertEqual(failed["status"], "failed")
        self.assertIn("requires operator-supplied evidence", failed["error"])

    def test_planned_agents_are_never_selected(self):
        registry = default_registry(lambda system, user: "analysis")
        result = HivePlanner(registry).plan(
            "Analise a infraestrutura e os riscos de segurança"
        )
        selected = {a["agent_id"] for a in result["selected_agents"]}
        self.assertNotIn("mirror", selected)
        self.assertNotIn("oracle", selected)
        self.assertIn("mirror", result["unavailable_agents"])

    def test_agent_request_bounds_and_protocol_version(self):
        with self.assertRaises(ValueError):
            AgentRequest(" ")
        with self.assertRaises(ValueError):
            AgentRequest("analisar", evidence="x" * 20001)
        with self.assertRaises(ValueError):
            AgentRequest("analisar", protocol_version="99")
        self.assertTrue(AgentRequest("analisar").request_id)

    def test_runtime_executes_selected_agents_sequentially(self):
        order = []
        registry = AgentRegistry()
        for agent_id in ("first_agent", "second_agent"):
            registry.register(
                AgentSpec(agent_id, agent_id, "test", (), (),
                          status="implemented", enabled=True),
                lambda request, name=agent_id: order.append(name) or {"name": name},
            )
        plan = {
            "protocol_version": "1.0",
            "selected_agents": [{"agent_id": "first_agent"}, {"agent_id": "second_agent"}],
        }
        result = AgentRuntime(registry).execute(AgentRequest("test"), plan)
        self.assertCountEqual(order, ["first_agent", "second_agent"])
        self.assertEqual(result["completed_agents"], ["first_agent", "second_agent"])
        self.assertEqual(result["schedule"], "parallel_dependency_waves")
        self.assertFalse(result["execution_authorized"])

    def test_runtime_runs_independent_agents_concurrently(self):
        from threading import Barrier
        barrier = Barrier(2, timeout=3)
        registry = AgentRegistry()
        def worker(request):
            barrier.wait()
            return {"parallel": True}
        for agent_id in ("parallel_one", "parallel_two"):
            registry.register(
                AgentSpec(agent_id, agent_id, "test", (), (),
                          status="implemented", enabled=True), worker,
            )
        plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "parallel_one"}, {"agent_id": "parallel_two"}]}
        result = AgentRuntime(registry, max_workers=2).execute(AgentRequest("test"), plan)
        self.assertCountEqual(result["completed_agents"], ["parallel_one", "parallel_two"])
        self.assertEqual(result["max_parallel_agents"], 2)

    def test_failed_dependency_skips_dependent_agent(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("prerequisite", "Prerequisite", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: (_ for _ in ()).throw(RuntimeError("failure")),
        )
        registry.register(
            AgentSpec("dependent", "Dependent", "test", (), (),
                      depends_on=("prerequisite",), status="implemented", enabled=True),
            lambda request: {"must_not_run": True},
        )
        plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "prerequisite"}, {"agent_id": "dependent"}]}
        result = AgentRuntime(registry).execute(AgentRequest("test"), plan)
        self.assertEqual(result["failed_agents"], ["prerequisite"])
        self.assertEqual(result["skipped_agents"], ["dependent"])

    def test_runtime_rejects_dependency_cycle(self):
        registry = AgentRegistry()
        for agent_id, dependency in (("cycle_one", "cycle_two"), ("cycle_two", "cycle_one")):
            registry.register(
                AgentSpec(agent_id, agent_id, "test", (), (), depends_on=(dependency,),
                          status="implemented", enabled=True),
                lambda request: {"ok": True},
            )
        plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "cycle_one"}, {"agent_id": "cycle_two"}]}
        with self.assertRaisesRegex(ValueError, "Dependency cycle"):
            AgentRuntime(registry).execute(AgentRequest("test"), plan)

    def test_runtime_isolates_agent_failure(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("failing_agent", "Fail", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: (_ for _ in ()).throw(RuntimeError("controlled failure")),
        )
        registry.register(
            AgentSpec("healthy_agent", "Healthy", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: {"ok": True},
        )
        plan = {"protocol_version": "1.0",
                "selected_agents": [{"agent_id": "failing_agent"},
                                    {"agent_id": "healthy_agent"}]}
        result = AgentRuntime(registry).execute(AgentRequest("test"), plan)
        self.assertEqual(result["failed_agents"], ["failing_agent"])
        self.assertEqual(result["completed_agents"], ["healthy_agent"])

    def test_runtime_rejects_oversized_agent_output(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("large_agent", "Large", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: {"payload": "x" * 1_000_001},
        )
        plan = {"protocol_version": "1.0",
                "selected_agents": [{"agent_id": "large_agent"}]}
        result = AgentRuntime(registry).execute(AgentRequest("test"), plan)
        self.assertEqual(result["failed_agents"], ["large_agent"])
        self.assertIn("1 MB", result["results"][0]["error"])
    def test_message_bus_delivers_only_to_named_recipients(self):
        bus = AgentMessageBus("request-1", ("triage_agent", "evidence_agent", "response_agent"))
        message = bus.send(
            "triage_agent", ("evidence_agent",),
            "finding", "Observed suspicious login sequence",
        )
        self.assertEqual(bus.inbox("evidence_agent"), (message,))
        self.assertEqual(bus.inbox("response_agent"), ())
        self.assertEqual(message.trust, "untrusted_peer_analysis")
        self.assertEqual(message.request_id, "request-1")

    def test_message_bus_rejects_unknown_sender_and_recipient(self):
        bus = AgentMessageBus("request-1", ("first_agent", "second_agent"))
        with self.assertRaises(PermissionError):
            bus.send("outsider", ("second_agent",), "finding", "data")
        with self.assertRaises(PermissionError):
            bus.send("first_agent", ("outsider",), "finding", "data")
        with self.assertRaises(PermissionError):
            bus.send("first_agent", ("first_agent",), "finding", "data")

    def test_message_size_and_trust_are_bounded(self):
        with self.assertRaises(ValueError):
            AgentMessage("m", "r", "first_agent", ("second_agent",), "topic",
                         "x" * 12001, 1, "2026-12-20T00:00:00+00:00")
        with self.assertRaises(ValueError):
            AgentMessage("m", "r", "first_agent", ("second_agent",), "topic",
                         "payload", 1, "2026-12-20T00:00:00+00:00",
                         trust="trusted_instruction")

    def test_runtime_shares_prior_agent_analysis_with_provenance(self):
        seen = []
        registry = AgentRegistry()
        registry.register(
            AgentSpec("first_agent", "First", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: {"finding": "suspicious login"},
        )
        def second(request):
            seen.extend(request.context_messages)
            return {"reviewed": len(request.context_messages)}
        registry.register(
            AgentSpec("second_agent", "Second", "test", (), (),
                      depends_on=("first_agent",), status="implemented", enabled=True), second,
        )
        plan = {"protocol_version": "1.0",
                "selected_agents": [{"agent_id": "first_agent"},
                                    {"agent_id": "second_agent"}]}
        result = AgentRuntime(registry).execute(AgentRequest("test"), plan)
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0].sender_id, "first_agent")
        self.assertEqual(seen[0].recipient_ids, ("second_agent",))
        self.assertEqual(seen[0].trust, "untrusted_peer_analysis")
        self.assertEqual(result["message_count"], 1)
        self.assertEqual(result["communication"], "request_scoped_message_bus")
        self.assertFalse(result["execution_authorized"])

    def test_runtime_reports_communication_budget_errors_without_erasing_results(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("first_agent", "First", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: {"finding": "x" * 20000},
        )
        registry.register(
            AgentSpec("second_agent", "Second", "test", (), (),
                      depends_on=("first_agent",), status="implemented", enabled=True),
            lambda request: {"ok": True},
        )
        plan = {"protocol_version": "1.0",
                "selected_agents": [{"agent_id": "first_agent"},
                                    {"agent_id": "second_agent"}]}
        result = AgentRuntime(registry).execute(AgentRequest("test"), plan)
        self.assertEqual(result["completed_agents"], ["first_agent", "second_agent"])
        self.assertEqual(len(result["results"]), 2)
        self.assertEqual(result["message_count"], 1)
        self.assertTrue(result["messages"][0]["content"])

    def test_consensus_handler_receives_completed_soc_analyses(self):
        registry = AgentRegistry()
        for agent_id in ("soc_triage", "soc_evidence"):
            registry.register(
                AgentSpec(agent_id, agent_id, "test", (), (),
                          status="implemented", enabled=True),
                lambda request, name=agent_id: {"agent": name, "analysis": "finding"},
            )
        received = []
        def synthesize(analyses):
            received.extend(analyses)
            return {"execution_authorized": False, "status": "review_required"}
        plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "soc_triage"}, {"agent_id": "soc_evidence"}]}
        result = AgentRuntime(registry).execute(
            AgentRequest("security incident"), plan, consensus_handler=synthesize
        )
        self.assertEqual(len(received), 2)
        self.assertEqual(result["consensus"]["status"], "review_required")
        self.assertIsNone(result["consensus_error"])

    def test_consensus_failure_does_not_erase_specialist_results(self):
        registry = AgentRegistry()
        for agent_id in ("soc_triage", "soc_evidence"):
            registry.register(
                AgentSpec(agent_id, agent_id, "test", (), (),
                          status="implemented", enabled=True),
                lambda request: {"analysis": "finding"},
            )
        plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "soc_triage"}, {"agent_id": "soc_evidence"}]}
        result = AgentRuntime(registry).execute(
            AgentRequest("security incident"), plan,
            consensus_handler=lambda _: (_ for _ in ()).throw(RuntimeError("review unavailable")),
        )
        self.assertEqual(len(result["completed_agents"]), 2)
        self.assertIsNone(result["consensus"])
        self.assertIn("review unavailable", result["consensus_error"])

    def test_forensic_requests_route_to_digital_forensics_after_triage(self):
        registry = default_registry(lambda system, user: json.dumps({
            "summary": "reviewed", "findings": [], "hypotheses": [],
            "evidence_gaps": [], "alternative_explanations": [],
            "confidence": "low", "human_review_required": True,
        }))
        plan = HivePlanner(registry).plan("Faça uma perícia digital e reconstrua a linha do tempo")
        selected = [item["agent_id"] for item in plan["selected_agents"]]
        self.assertIn("digital_forensics", selected)
        self.assertIn("soc_triage", selected)
        self.assertEqual(registry.get("digital_forensics").depends_on,
                         ("soc_triage", "soc_evidence", "soc_response"))
        self.assertEqual(plan["request_class"], "digital_forensics")

    def test_forensic_runtime_returns_provenance_and_no_execution_authority(self):
        report = {"summary": "Dois eventos observados.", "findings": [
            {"statement": "Falha de autenticação registrada.", "source_refs": ["E001"],
             "significance": "moderate"}],
            "hypotheses": [], "evidence_gaps": ["Fuso horário da fonte ausente."],
            "alternative_explanations": ["Erro legítimo de senha."],
            "confidence": "moderate", "human_review_required": True}
        registry = default_registry(lambda system, user: json.dumps(report))
        plan = HivePlanner(registry).plan("investigue a perícia digital")
        result = AgentRuntime(registry).execute(
            AgentRequest("investigue a perícia digital",
                         evidence="2026-12-20T10:00:00Z sshd Failed password for user"),
            plan,
        )
        forensic = next(item for item in result["results"]
                        if item["agent_id"] == "digital_forensics")
        self.assertEqual(forensic["status"], "completed")
        self.assertFalse(forensic["execution_authorized"])
        self.assertEqual(forensic["output"]["findings"][0]["source_refs"], ["E001"])
        self.assertEqual(forensic["output"]["timeline"][0]["source_ref"], "E001")

    def test_runtime_ignores_untrusted_plan_dependency_and_priority_metadata(self):
        registry = default_registry(lambda system, user: "analysis")
        plan = {"protocol_version": "1.0", "selected_agents": [
            {"agent_id": "soc_evidence", "depends_on": [], "priority": 0}
        ]}
        with self.assertRaisesRegex(ValueError, "Missing dependency"):
            AgentRuntime(registry).execute(AgentRequest("security review"), plan)

    def test_runtime_enforces_telemetry_and_hardware_opt_in(self):
        registry = default_registry(lambda system, user: "analysis")
        for agent_id in ("soc_telemetry", "hardware_profile"):
            plan = {"protocol_version": "1.0", "selected_agents": [{"agent_id": agent_id}]}
            with self.subTest(agent=agent_id), self.assertRaises(PermissionError):
                AgentRuntime(registry).execute(AgentRequest("inventory"), plan)

    def test_runtime_rejects_non_analysis_execution_modes(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("gated_agent", "Gated", "test", (), (),
                      status="implemented", enabled=True, execution_mode="approval_gated"),
            lambda request: {"must_not_run": True},
        )
        plan = {"protocol_version": "1.0", "selected_agents": [{"agent_id": "gated_agent"}]}
        with self.assertRaises(PermissionError):
            AgentRuntime(registry).execute(AgentRequest("test"), plan)

    def test_runtime_deadline_marks_slow_agent_failed_without_waiting(self):
        import time
        registry = AgentRegistry()
        def slow(_request):
            time.sleep(0.2)
            return {"late": True}
        registry.register(
            AgentSpec("slow_agent", "Slow", "test", (), (),
                      status="implemented", enabled=True), slow,
        )
        started = time.monotonic()
        result = AgentRuntime(registry, agent_timeout_seconds=0.02).execute(
            AgentRequest("test"), {"protocol_version": "1.0",
                                   "selected_agents": [{"agent_id": "slow_agent"}]}
        )
        self.assertLess(time.monotonic() - started, 0.15)
        self.assertEqual(result["failed_agents"], ["slow_agent"])
        self.assertIn("TimeoutError", result["results"][0]["error"])

    def test_runtime_emits_hash_audit_record_without_raw_evidence(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("audit_agent", "Audit", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: {"finding": "safe"},
        )
        result = AgentRuntime(registry).execute(
            AgentRequest("test", evidence="secret evidence"),
            {"protocol_version": "1.0", "selected_agents": [{"agent_id": "audit_agent"}]},
        )
        audit = result["audit_record"]
        self.assertEqual(len(audit["record_sha256"]), 64)
        self.assertEqual(len(audit["evidence_sha256"]), 64)
        self.assertNotIn("secret evidence", json.dumps(audit))
        self.assertEqual(audit["results"][0]["agent_id"], "audit_agent")

    def test_audit_record_does_not_copy_exception_text(self):
        registry = AgentRegistry()
        registry.register(
            AgentSpec("error_agent", "Error", "test", (), (),
                      status="implemented", enabled=True),
            lambda request: (_ for _ in ()).throw(RuntimeError("Bearer secret-token-value")),
        )
        result = AgentRuntime(registry).execute(
            AgentRequest("test"),
            {"protocol_version": "1.0", "selected_agents": [{"agent_id": "error_agent"}]},
        )
        audit_text = json.dumps(result["audit_record"])
        self.assertNotIn("secret-token-value", audit_text)
        self.assertIn("error_sha256", result["audit_record"]["results"][0])

    def test_runtime_rejects_disabled_agents(self):
        registry = AgentRegistry([
            AgentSpec("planned_agent", "Planned", "test", (), (),
                      status="planned", enabled=False)
        ])
        plan = {"protocol_version": "1.0",
                "selected_agents": [{"agent_id": "planned_agent"}]}
        with self.assertRaises(PermissionError):
            AgentRuntime(registry).execute(AgentRequest("test"), plan)

    def test_result_cannot_claim_execution_authority(self):
        with self.assertRaises(ValueError):
            AgentResult("agent", "request", "completed", {}, execution_authorized=True)

    def test_empty_and_oversized_requests_fail(self):
        registry = default_registry(lambda system, user: "analysis")
        planner = HivePlanner(registry)
        with self.assertRaises(ValueError):
            planner.plan(" ")
        with self.assertRaises(ValueError):
            planner.plan("x" * 20001)

    def test_agent_metadata_limits(self):
        with self.assertRaises(ValueError):
            AgentSpec("too_many", "Too many", "Test",
                      tuple(str(i) for i in range(17)), ())


    def test_numeric_protocol_fields_reject_booleans_and_non_finite_timeouts(self):
        with self.assertRaisesRegex(ValueError, "priority"):
            AgentSpec("priority_agent", "Priority", "test", (), (), priority=True)
        with self.assertRaisesRegex(ValueError, "sequence"):
            AgentMessage("m", "r", "first_agent", ("second_agent",), "topic",
                         "payload", True, "2026-12-20T00:00:00+00:00")
        registry = AgentRegistry()
        with self.assertRaisesRegex(ValueError, "max_workers"):
            AgentRuntime(registry, max_workers=True)
        for invalid_timeout in (True, float("nan"), float("inf"), float("-inf")):
            with self.subTest(timeout=invalid_timeout), self.assertRaisesRegex(
                ValueError, "agent_timeout_seconds"
            ):
                AgentRuntime(registry, agent_timeout_seconds=invalid_timeout)


if __name__ == "__main__":
    unittest.main()
