#!/usr/bin/env python3
import importlib.util
import json
import os
import tempfile
import unittest
import sys
from unittest.mock import patch
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_core.py"
sys.path.insert(0, str(MODULE.parent))
spec = importlib.util.spec_from_file_location("horus_core", MODULE)
horus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(horus)

class HorusTests(unittest.TestCase):
    def test_redacts_bearer_token(self):
        sample = "Authorization: Bearer abcdef123456"
        self.assertIn("[REDACTED]", horus.redact_secrets(sample))
        self.assertNotIn("abcdef123456", horus.redact_secrets(sample))

    def test_redacts_password_assignment(self):
        sample = "password=SuperSecret123"
        self.assertNotIn("SuperSecret123", horus.redact_secrets(sample))

    def test_redacts_private_key_block(self):
        sample = "-----BEGIN RSA PRIVATE KEY-----\nprivate-material\n-----END RSA PRIVATE KEY-----"
        self.assertIn("[REDACTED PRIVATE KEY]", horus.redact_secrets(sample))
        self.assertNotIn("private-material", horus.redact_secrets(sample))

    def test_default_config_is_cloud_off(self):
        old = os.environ.get("HORUS_CONFIG_PATH")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                os.environ["HORUS_CONFIG_PATH"] = str(Path(tmp) / "not-created.toml")
                config = horus.load_config()
                self.assertEqual(config["provider"], "none")
                self.assertFalse(config["allow_cloud"])
        finally:
            if old is None:
                os.environ.pop("HORUS_CONFIG_PATH", None)
            else:
                os.environ["HORUS_CONFIG_PATH"] = old

    def test_build_model_router_falls_back_to_default_without_role_overrides(self):
        config = {"provider": "ollama", "model": "local", "allow_cloud": False,
                  "role_models": {}}
        self.assertTrue(callable(horus.build_model_router(config)))

    def test_build_model_router_accepts_digital_forensics_route(self):
        config = {"provider": "ollama", "model": "local", "allow_cloud": False,
                  "role_models": {"forensics": {"provider": "ollama", "model": "forensic-local"}}}
        router = horus.build_model_router(config)
        self.assertIn("forensics", router)
        with patch.object(horus, "query_model", side_effect=lambda cfg, user, system_prompt=None: cfg):
            routed = router["forensics"]("system", "evidence")
        self.assertEqual(routed["model"], "forensic-local")
        self.assertFalse(routed["allow_cloud"])

    def test_build_model_router_does_not_escalate_cloud_consent(self):
        config = {"provider": "ollama", "model": "local", "allow_cloud": False,
                  "role_models": {"triage": {"provider": "openai", "model": "remote",
                                             "allow_cloud": True}}}
        router = horus.build_model_router(config)
        self.assertIsInstance(router, dict)
        with patch.object(horus, "query_model", side_effect=lambda cfg, user, system_prompt=None: cfg):
            routed = router["triage"]("system", "user")
        self.assertFalse(routed["allow_cloud"])
        self.assertEqual(routed["provider"], "openai")

    def test_provider_timeout_is_bounded_to_120_seconds(self):
        with self.assertRaisesRegex(RuntimeError, "10 e 120"):
            horus.query_model({"provider": "ollama", "model": "local",
                               "timeout_seconds": 121}, "test")

    def test_rejects_remote_http_endpoint(self):
        config = {"provider": "openai", "base_url": "http://example.com", "allow_cloud": True}
        with self.assertRaises(RuntimeError):
            horus.provider_endpoint(config)

    def test_ollama_must_bind_to_loopback(self):
        config = {"provider": "ollama", "base_url": "https://remote.example"}
        with self.assertRaises(RuntimeError):
            horus.provider_endpoint(config)

    def test_gemini_uses_interactions_api_without_server_storage(self):
        config = {
            "provider": "gemini",
            "model": "example-model",
            "base_url": "https://generativelanguage.googleapis.com",
            "allow_cloud": True,
            "timeout_seconds": 30,
        }
        response = {
            "steps": [{
                "type": "model_output",
                "content": [{"type": "text", "text": "SOC summary"}],
            }]
        }
        with patch.dict(os.environ, {"GEMINI_API_KEY": "test-key"}):
            with patch.object(horus, "http_json", return_value=response) as request:
                self.assertEqual(horus.query_model(config, "Analyze event"), "SOC summary")
        url, payload, headers, timeout = request.call_args.args
        self.assertEqual(url, "https://generativelanguage.googleapis.com/v1beta/interactions")
        self.assertEqual(payload["model"], "example-model")
        self.assertIn("system_instruction", payload)
        self.assertEqual(payload["input"], "Analyze event")
        self.assertIs(payload["store"], False)
        self.assertEqual(headers["x-goog-api-key"], "test-key")

    def test_anthropic_uses_current_api_version_header(self):
        config = {
            "provider": "anthropic",
            "model": "example-model",
            "base_url": "https://api.anthropic.com",
            "allow_cloud": True,
            "timeout_seconds": 30,
        }
        response = {"content": [{"type": "text", "text": "OK"}]}
        with patch.dict(os.environ, {"ANTHROPIC_API_KEY": "test-key"}):
            with patch.object(horus, "http_json", return_value=response) as request:
                self.assertEqual(horus.query_model(config, "hello"), "OK")
        self.assertEqual(request.call_args.args[2]["anthropic-version"], "2026-10-21")

    def test_cloud_chat_redacts_secrets_before_request(self):
        config = {
            "provider": "openai",
            "model": "example-model",
            "base_url": "https://api.openai.com",
            "allow_cloud": True,
            "timeout_seconds": 30,
        }
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch.object(horus, "http_json", return_value={"output_text": "ok"}) as request:
                self.assertEqual(horus.query_model(config, "password=SuperSecret123"), "ok")
        sent = request.call_args.args[1]["input"]
        self.assertIn("[REDACTED]", sent)
        self.assertNotIn("SuperSecret123", sent)

    @unittest.skipUnless(importlib.util.find_spec("sympy"), "SymPy is installed in Debian CI")
    def test_safe_math_simplify(self):
        import sympy
        expr = horus.parse_math("(x**2 - 1)/(x - 1)")
        self.assertEqual(str(sympy.simplify(expr)), "x + 1")

    @unittest.skipUnless(importlib.util.find_spec("sympy"), "SymPy is installed in Debian CI")
    def test_rejects_imports_and_attribute_access(self):
        for expression in ["__import__('os').system('id')", "x.__class__", "open('x')"]:
            with self.subTest(expression=expression):
                with self.assertRaises((ValueError, SyntaxError)):
                    horus.parse_math(expression)

    @unittest.skipUnless(importlib.util.find_spec("sympy"), "SymPy is installed in Debian CI")
    def test_math_differentiation(self):
        self.assertEqual(horus.math_operation("diff", "x**3 + 2*x", "x"), "3*x**2 + 2")

    def test_custom_system_prompt_is_used_for_council_roles(self):
        config = {
            "provider": "openai", "model": "example-model",
            "base_url": "https://api.openai.com", "allow_cloud": True,
            "timeout_seconds": 30,
        }
        with patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}):
            with patch.object(horus, "http_json", return_value={"output_text": "ok"}) as request:
                self.assertEqual(
                    horus.query_model(config, "evidence", system_prompt="ROLE-SPECIFIC BOUNDARY"),
                    "ok",
                )
        self.assertEqual(request.call_args.args[1]["instructions"], "ROLE-SPECIFIC BOUNDARY")

    def test_ask_command_uses_configured_model_and_prints_reply(self):
        with patch.object(horus, "load_config", return_value={"provider": "ollama"}):
            with patch.object(horus, "query_model", return_value="Olá, sou HORÚS.") as query:
                with patch("builtins.print") as output:
                    self.assertEqual(horus.ask_command("Olá"), 0)
        query.assert_called_once_with({"provider": "ollama"}, "Olá")
        output.assert_called_once_with("Olá, sou HORÚS.")

    def test_ask_command_routes_digital_forensics_through_hive(self):
        report = {"summary": "Forensic review completed.",
            "findings": [{"statement": "Authentication failure recorded.",
                          "source_refs": ["E001"], "significance": "low"}],
            "hypotheses": [], "evidence_gaps": [], "alternative_explanations": [],
            "confidence": "low", "human_review_required": True}
        traceable = {"observed_facts": [{"statement": "An event is present.",
            "evidence_refs": ["E001"]}], "hypotheses": [], "inferences": [],
            "agreements": [], "disagreements": [], "evidence_gaps": [],
            "confidence": "low", "rationale": "Only one source line was supplied.",
            "human_review_required": True}
        base = {"agreements": [], "disagreements": [], "evidence_gaps": [],
            "confidence": "low", "rationale": "base", "human_review_required": True}
        responses = ["Triage", "Evidence", "Response", json.dumps(report),
                     json.dumps(base), json.dumps(traceable)]
        with patch.object(horus, "load_config", return_value={"provider": "ollama", "model": "test"}):
            with patch.object(horus, "query_model", side_effect=responses) as query:
                with patch("builtins.print") as output:
                    self.assertEqual(horus.ask_command("Faça perícia digital deste incidente"), 0)
        self.assertEqual(query.call_count, 6)
        rendered = output.call_args.args[0]
        self.assertIn("digital_forensics", rendered)
        self.assertIn("Forensic review completed.", rendered)

    def test_ask_command_routes_soc_chat_through_all_three_hive_roles(self):
        config = {"provider": "ollama", "model": "test-model"}
        with patch.object(horus, "load_config", return_value=config):
            with patch.object(horus, "query_model", side_effect=[
                "Triage analysis", "Evidence analysis", "Response analysis", json.dumps({"agreements": [], "disagreements": [], "evidence_gaps": [], "confidence": "low", "rationale": "base", "human_review_required": True}), json.dumps({"observed_facts": [], "hypotheses": [], "inferences": [], "agreements": [], "disagreements": [], "evidence_gaps": [], "confidence": "low", "rationale": "test", "human_review_required": True})
            ]) as query:
                with patch("builtins.print") as output:
                    self.assertEqual(
                        horus.ask_command("Investigue este incidente de segurança"),
                        0,
                    )
        self.assertEqual(query.call_count, 5)
        rendered = output.call_args.args[0]
        self.assertIn("HORÚS — análise coletiva HIVE", rendered)
        self.assertIn("Triage analysis", rendered)
        self.assertIn("Evidence analysis", rendered)
        self.assertIn("Response analysis", rendered)

    def test_ask_command_keeps_general_chat_on_single_model_path(self):
        with patch.object(horus, "load_config", return_value={"provider": "ollama"}):
            with patch.object(horus, "query_model", return_value="Olá") as query:
                with patch("builtins.print"):
                    self.assertEqual(horus.ask_command("Olá"), 0)
        query.assert_called_once_with({"provider": "ollama"}, "Olá")

    def test_ask_command_rejects_empty_and_oversized_messages(self):
        with patch("builtins.print"):
            self.assertEqual(horus.ask_command(" "), 2)
            self.assertEqual(horus.ask_command("x" * 20001), 2)

    def test_incidents_recurrence_cli_outputs_read_only_json(self):
        import horus_incidents as incident_module
        expected = {"finding_count": 1, "findings": [{"rule_id": "HORUS-AUTH-001"}],
                    "human_review_required": True, "execution_authorized": False}
        with patch.object(incident_module, "IncidentStore") as store_class:
            store_class.return_value.recurrence.return_value = expected
            with patch.object(sys, "argv", ["horus", "incidents", "recurrence",
                    "--window-seconds", "3600", "--min-occurrences", "3", "--limit", "10"]):
                with patch("builtins.print") as output:
                    self.assertEqual(horus.main(), 0)
        store_class.return_value.recurrence.assert_called_once_with(
            window_seconds=3600, min_occurrences=3, limit=10)
        self.assertEqual(json.loads(output.call_args.args[0]), expected)

    def test_incidents_list_cli_filters_and_limits_read_only_results(self):
        import horus_incidents as incident_module
        expected = {"incident_count": 1, "incidents": [{"incident_id": "HINC-TEST"}],
                    "execution_authorized": False}
        with patch.object(incident_module, "IncidentStore") as store_class:
            store_class.return_value.list_incidents.return_value = expected
            with patch.object(sys, "argv", ["horus", "incidents", "list",
                    "--status", "investigating", "--limit", "25"]):
                with patch("builtins.print") as output:
                    self.assertEqual(horus.main(), 0)
        store_class.return_value.list_incidents.assert_called_once_with(
            status="investigating", limit=25)
        self.assertEqual(json.loads(output.call_args.args[0]), expected)

    def test_incidents_show_cli_returns_read_only_timeline(self):
        import horus_incidents as incident_module
        expected = {"incident": {"incident_id": "HINC-TEST"},
                    "timeline": [{"event_type": "status_transition"}],
                    "execution_authorized": False}
        with patch.object(incident_module, "IncidentStore") as store_class:
            store_class.return_value.timeline.return_value = expected
            with patch.object(sys, "argv", ["horus", "incidents", "show",
                    "HINC-TEST", "--timeline-limit", "40"]):
                with patch("builtins.print") as output:
                    self.assertEqual(horus.main(), 0)
        store_class.return_value.timeline.assert_called_once_with("HINC-TEST", limit=40)
        self.assertEqual(json.loads(output.call_args.args[0]), expected)

    def test_incidents_show_cli_handles_missing_incident(self):
        import horus_incidents as incident_module
        with patch.object(incident_module, "IncidentStore") as store_class:
            store_class.return_value.timeline.side_effect = KeyError("missing")
            with patch.object(sys, "argv", ["horus", "incidents", "show", "HINC-MISSING"]):
                with patch("builtins.print"), patch("sys.stderr.write"):
                    self.assertEqual(horus.main(), 2)

    def test_incidents_overview_cli_combines_stored_counts_and_recurrence(self):
        import horus_incidents as incident_module
        listed = {"incidents": [
            {"status": "investigating", "severity": "high"},
            {"status": "new", "severity": "medium"},
        ]}
        recurring = {"finding_count": 1, "findings": [{"rule_id": "HORUS-AUTH-001"}],
                     "human_review_required": True, "execution_authorized": False}
        with patch.object(incident_module, "IncidentStore") as store_class:
            store_class.return_value.list_incidents.return_value = listed
            store_class.return_value.recurrence.return_value = recurring
            with patch.object(sys, "argv", ["horus", "incidents", "overview", "--limit", "75", "--recurrence-limit", "15"]):
                with patch("builtins.print") as output:
                    self.assertEqual(horus.main(), 0)
        store_class.return_value.list_incidents.assert_called_once_with(limit=75)
        store_class.return_value.recurrence.assert_called_once_with(limit=15)
        rendered = json.loads(output.call_args.args[0])
        self.assertEqual(rendered["overview"]["status_counts"],
                         {"investigating": 1, "new": 1})
        self.assertEqual(rendered["overview"]["severity_counts"],
                         {"high": 1, "medium": 1})
        self.assertEqual(rendered["recurrence"], recurring)
        self.assertFalse(rendered["execution_authorized"])


    def test_incident_dossier_cli_uses_bounded_read_only_store(self):
        import horus_incidents as incident_module
        dossier = {"schema_version": "1.0", "incident": {"incident_id": "HINC-ABC123"},
                   "human_review_required": True, "execution_authorized": False}
        with patch.object(incident_module, "IncidentStore") as store_class:
            store_class.return_value.case_dossier.return_value = dossier
            with patch.object(sys, "argv", ["horus", "incidents", "dossier", "HINC-ABC123",
                                            "--timeline-limit", "40", "--recurrence-limit", "12"]):
                with patch("builtins.print") as output:
                    self.assertEqual(horus.main(), 0)
        store_class.return_value.case_dossier.assert_called_once_with(
            "HINC-ABC123", timeline_limit=40, recurrence_limit=12
        )
        self.assertEqual(json.loads(output.call_args.args[0]), dossier)

    def test_incident_response_plan_cli_is_review_only(self):
        import horus_incidents as incident_module
        import horus_response_plan as response_module
        dossier = {"schema_version": "1.0", "incident": {"incident_id": "HINC-ABC123"}}
        plan = {"plan_id": "HRP-ABC", "actions": [], "execution_authorized": False}
        with patch.object(incident_module, "IncidentStore") as store_class:
            with patch.object(response_module, "build_response_plan", return_value=plan) as builder:
                store_class.return_value.case_dossier.return_value = dossier
                with patch.object(sys, "argv", ["horus", "incidents", "response-plan", "HINC-ABC123"]):
                    with patch("builtins.print") as output:
                        self.assertEqual(horus.main(), 0)
        builder.assert_called_once_with(dossier)
        self.assertEqual(json.loads(output.call_args.args[0]), plan)

    def test_hive_status_cli_reports_available_and_planned_agents_read_only(self):
        import horus_hive
        with patch.object(sys, "argv", ["horus", "hive", "status"]):
            with patch("builtins.print") as output:
                self.assertEqual(horus.main(), 0)
        report = json.loads(output.call_args.args[0])
        self.assertEqual(report["summary"]["available_agents"], 8)
        self.assertGreater(report["summary"]["planned_agents"], 0)
        self.assertTrue(all(item["available"] for item in report["available_agents"]))
        self.assertTrue(all(not item["enabled"] for item in report["planned_agents"]))
        self.assertTrue(report["human_review_required"])
        self.assertFalse(report["execution_authorized"])
        self.assertIn("nenhuma análise ou coleta", report["data_scope"])

if __name__ == "__main__":
    unittest.main()
