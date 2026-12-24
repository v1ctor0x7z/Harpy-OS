#!/usr/bin/env python3
import importlib.util
import io
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_core.py"
spec = importlib.util.spec_from_file_location("horus_core", MODULE)
horus = importlib.util.module_from_spec(spec)
spec.loader.exec_module(horus)

class HorusTests(unittest.TestCase):

    def test_hde_ask_once_reads_stdin_and_returns_model_answer(self):
        output = io.StringIO()
        config = {"provider": "ollama", "model": "test", "allow_cloud": False}
        with patch.object(horus.sys, "stdin", io.StringIO("Analyze this event")):
            with patch.object(horus.sys, "stdout", output):
                with patch.object(horus, "load_config", return_value=config):
                    with patch.object(horus, "query_model", return_value="SOC summary") as query:
                        self.assertEqual(horus.ask_once(), 0)
        self.assertEqual(query.call_args.args[1], "Analyze this event")
        self.assertIn("SOC summary", output.getvalue())

    def test_hde_ask_once_rejects_empty_and_oversized_input(self):
        with patch.object(horus.sys, "stdin", io.StringIO("   ")):
            self.assertEqual(horus.ask_once(), 2)
        with patch.object(horus.sys, "stdin", io.StringIO("x" * 20001)):
            self.assertEqual(horus.ask_once(), 2)

    def test_ask_once_uses_general_assistant_mode_by_default(self):
        output = io.StringIO()
        config = {"provider": "ollama", "model": "test", "allow_cloud": False}
        with patch.object(horus.sys, "stdin", io.StringIO("Explain a mathematical concept")):
            with patch.object(horus.sys, "stdout", output):
                with patch.object(horus, "load_config", return_value=config):
                    with patch.object(horus, "query_model", return_value="General answer") as query:
                        self.assertEqual(horus.ask_once(), 0)
        self.assertEqual(query.call_args.args[1], "Explain a mathematical concept")
        self.assertEqual(query.call_args.kwargs["mode"], "general")

    def test_ask_once_can_select_soc_mode(self):
        config = {"provider": "ollama", "model": "test", "allow_cloud": False}
        with patch.object(horus.sys, "stdin", io.StringIO("Investigate this alert")):
            with patch.object(horus.sys, "stdout", io.StringIO()):
                with patch.object(horus, "load_config", return_value=config):
                    with patch.object(horus, "query_model", return_value="SOC report") as query:
                        self.assertEqual(horus.ask_once("soc"), 0)
        self.assertEqual(query.call_args.kwargs["mode"], "soc")

    def test_general_and_soc_prompts_are_separate(self):
        general = horus.build_system_prompt("general")
        soc = horus.build_system_prompt("soc")
        self.assertIn("general-purpose assistant", general)
        self.assertNotIn("For each case, produce these sections", general)
        self.assertIn("defensive SOC analysis assistant", soc)
        self.assertIn("HARPY LOCAL SOC KNOWLEDGE PACK", soc)

    def test_unknown_horus_mode_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "Modo HORÚS inválido"):
            horus.build_system_prompt("admin")

    def test_chatgpt_plan_requires_explicit_cloud_opt_in(self):
        args = type("Args", (), {
            "provider": "chatgpt-plan", "allow_cloud": False,
            "timeout": 90, "base_url": None, "model": "test-model"
        })()
        self.assertEqual(horus.configure(args), 2)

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

if __name__ == "__main__":
    unittest.main()
