#!/usr/bin/env python3
import importlib.util
import http.server
import os
import tempfile
import threading
import unittest
from unittest.mock import patch
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "horus" / "horus_core.py"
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

    def test_http_json_does_not_follow_redirects(self):
        reached_redirect_target = []

        class RedirectHandler(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                if self.path == "/start":
                    self.send_response(302)
                    self.send_header(
                        "Location",
                        f"http://127.0.0.1:{self.server.server_port}/target",
                    )
                    self.end_headers()
                    return
                reached_redirect_target.append(self.path)
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(b'{"ok": true}')

            def log_message(self, *_args):
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), RedirectHandler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            endpoint = f"http://127.0.0.1:{server.server_port}/start"
            with self.assertRaisesRegex(RuntimeError, "HTTP 302"):
                horus.http_json(endpoint, {}, {}, 3)
            self.assertEqual(reached_redirect_target, [])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2)

    def test_read_evidence_does_not_disclose_local_path(self):
        with tempfile.TemporaryDirectory(prefix="harpy-private-home-") as tmp:
            path = Path(tmp) / "sensitive-case-name.log"
            path.write_text("Failed login from 192.0.2.10", encoding="utf-8")
            evidence = horus.read_evidence(str(path))
        self.assertIn("Fonte da evidência: arquivo local", evidence)
        self.assertIn("Failed login from 192.0.2.10", evidence)
        self.assertNotIn(tmp, evidence)
        self.assertNotIn(path.name, evidence)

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

    def test_configure_refuses_symlink_without_touching_target(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "external.toml"
            target.write_text("[model]\nprovider = \"none\"\n", encoding="utf-8")
            config = root / "harpy" / "horus.toml"
            config.parent.mkdir()
            config.symlink_to(target)
            args = type("Args", (), {
                "provider": "ollama", "allow_cloud": False, "timeout": 30,
                "base_url": None, "model": "local-test",
            })()
            with patch.object(horus, "USER_CONFIG", config):
                self.assertEqual(horus.configure(args), 1)
            self.assertTrue(config.is_symlink())
            self.assertIn('provider = "none"', target.read_text(encoding="utf-8"))

    def test_configure_replaces_existing_file_with_private_atomic_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            config = Path(tmp) / "harpy" / "horus.toml"
            config.parent.mkdir()
            config.write_text("old config\n", encoding="utf-8")
            config.chmod(0o644)
            args = type("Args", (), {
                "provider": "ollama", "allow_cloud": False, "timeout": 30,
                "base_url": None, "model": "local-test",
            })()
            with patch.object(horus, "USER_CONFIG", config):
                self.assertEqual(horus.configure(args), 0)
            self.assertEqual(config.stat().st_mode & 0o777, 0o600)
            self.assertIn('model = "local-test"', config.read_text(encoding="utf-8"))

    def test_configure_refuses_symlinked_config_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            real_dir = root / "real"
            real_dir.mkdir()
            link_dir = root / "linked"
            link_dir.symlink_to(real_dir, target_is_directory=True)
            config = link_dir / "horus.toml"
            args = type("Args", (), {
                "provider": "ollama", "allow_cloud": False, "timeout": 30,
                "base_url": None, "model": "local-test",
            })()
            with patch.object(horus, "USER_CONFIG", config):
                self.assertEqual(horus.configure(args), 1)
            self.assertFalse((real_dir / "horus.toml").exists())

if __name__ == "__main__":
    unittest.main()
