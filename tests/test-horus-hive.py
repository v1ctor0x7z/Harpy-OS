#!/usr/bin/python3
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))

from horus_hive import AgentRegistry, AgentSpec, HivePlanner, default_registry


class HiveFoundationTests(unittest.TestCase):
    def test_registry_has_implemented_and_planned_agents(self):
        registry = default_registry()
        self.assertEqual(len(registry.available()), 3)
        self.assertEqual(registry.get("mirror").status, "planned")
        self.assertFalse(registry.get("mirror").enabled)
        self.assertGreaterEqual(len(registry.all()), 20)

    def test_duplicate_agent_is_rejected(self):
        agent = AgentSpec("test_agent", "Test", "Test agent", (), ())
        registry = AgentRegistry([agent])
        with self.assertRaises(ValueError):
            registry.register(agent)

    def test_unimplemented_agent_cannot_be_enabled(self):
        with self.assertRaises(ValueError):
            AgentSpec("future_agent", "Future", "Not built", (), (),
                      status="planned", enabled=True)

    def test_soc_request_selects_existing_specialists(self):
        result = HivePlanner().plan("Investigue este incidente de segurança e os logs")
        self.assertEqual(result["request_class"], "defensive_soc")
        self.assertEqual(
            {a["agent_id"] for a in result["selected_agents"]},
            {"soc_triage", "soc_evidence", "soc_response"},
        )
        self.assertFalse(result["execution_started"])

    def test_general_chat_does_not_force_soc_agents(self):
        result = HivePlanner().plan("Explique como funciona a fotossíntese")
        self.assertEqual(result["request_class"], "general_conversation")
        self.assertEqual(result["selected_agents"], [])

    def test_planned_agents_are_never_selected(self):
        result = HivePlanner().plan("Analise a infraestrutura e os riscos de segurança")
        selected = {a["agent_id"] for a in result["selected_agents"]}
        self.assertNotIn("mirror", selected)
        self.assertNotIn("oracle", selected)
        self.assertIn("mirror", result["unavailable_agents"])

    def test_empty_and_oversized_requests_fail(self):
        with self.assertRaises(ValueError):
            HivePlanner().plan(" ")
        with self.assertRaises(ValueError):
            HivePlanner().plan("x" * 20001)

    def test_agent_metadata_limits(self):
        with self.assertRaises(ValueError):
            AgentSpec("too_many", "Too many", "Test", tuple(str(i) for i in range(17)), ())


if __name__ == "__main__":
    unittest.main()
