#!/usr/bin/env python3
import importlib.util
import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "horus" / "chatgpt_plan.py"
spec = importlib.util.spec_from_file_location("chatgpt_plan", MODULE)
bridge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bridge)


class ChatGPTPlanTests(unittest.TestCase):
    def test_keyring_accepts_first_party_secret_service_backend(self):
        backend_type = type(
            "Keyring",
            (),
            {"__module__": "keyring.backends.SecretService", "priority": 5},
        )
        fake = SimpleNamespace(get_keyring=lambda: backend_type())
        with patch.dict(sys.modules, {"keyring": fake}):
            self.assertIs(bridge._keyring(), fake)

    def test_keyring_rejects_plaintext_file_backend_even_with_positive_priority(self):
        backend_type = type(
            "PlaintextKeyring",
            (),
            {"__module__": "keyrings.alt.file", "priority": 1},
        )
        fake = SimpleNamespace(get_keyring=lambda: backend_type())
        with patch.dict(sys.modules, {"keyring": fake}):
            with self.assertRaisesRegex(RuntimeError, "não é um cofre"):
                bridge._keyring()

    def test_keyring_rejects_unknown_custom_backend_with_high_priority(self):
        backend_type = type(
            "CustomKeyring",
            (),
            {"__module__": "custom_backend", "priority": 100},
        )
        fake = SimpleNamespace(get_keyring=lambda: backend_type())
        with patch.dict(sys.modules, {"keyring": fake}):
            with self.assertRaisesRegex(RuntimeError, "não é um cofre"):
                bridge._keyring()

    def test_pkce_challenge_is_url_safe_and_unpadded(self):
        verifier = "a" * 64
        challenge = bridge._b64url(bridge.hashlib.sha256(verifier.encode()).digest())
        self.assertNotIn("=", challenge)
        self.assertRegex(challenge, r"^[A-Za-z0-9_-]+$")

    def test_query_uses_nonstored_stream_and_waits_for_completion(self):
        events = [
            {"type": "response.output_text.delta", "delta": "HOR"},
            {"type": "response.output_text.delta", "delta": "US"},
            {"type": "response.completed"},
        ]
        payload = b"".join(("data: " + json.dumps(event) + "\n\n").encode() for event in events)
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_args): return False
            def __iter__(self): return iter(io.BytesIO(payload))
        with patch.object(bridge, "get_access_token", return_value="oauth-token"), \
             patch.object(bridge.urllib.request, "urlopen", return_value=Response()) as urlopen:
            result = bridge.query("model-x", "system", "hello")
        self.assertEqual(result, "HORUS")
        request = urlopen.call_args.args[0]
        body = json.loads(request.data)
        self.assertIs(body["store"], False)
        self.assertIs(body["stream"], True)
        self.assertEqual(request.get_header("Authorization"), "Bearer oauth-token")

    def test_query_rejects_stream_without_completed_event(self):
        payload = b'data: {"type":"response.output_text.delta","delta":"partial"}\n\n'
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_args): return False
            def __iter__(self): return iter(io.BytesIO(payload))
        with patch.object(bridge, "get_access_token", return_value="oauth-token"), \
             patch.object(bridge.urllib.request, "urlopen", return_value=Response()):
            with self.assertRaisesRegex(RuntimeError, "response.completed"):
                bridge.query("model-x", "system", "hello")

    def test_query_maps_plan_usage_limit(self):
        event = {"type": "response.failed", "response": {"error": {
            "code": "subscription_sharing_usage_limit_exceeded"
        }}}
        payload = ("data: " + json.dumps(event) + "\n\n").encode()
        class Response:
            def __enter__(self): return self
            def __exit__(self, *_args): return False
            def __iter__(self): return iter(io.BytesIO(payload))
        with patch.object(bridge, "get_access_token", return_value="oauth-token"), \
             patch.object(bridge.urllib.request, "urlopen", return_value=Response()):
            with self.assertRaisesRegex(RuntimeError, "Limite de uso"):
                bridge.query("model-x", "system", "hello")


if __name__ == "__main__":
    unittest.main()
