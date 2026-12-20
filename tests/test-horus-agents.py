#!/usr/bin/env python3
import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))
from horus_agents import AnalystCouncil, CouncilError, MAX_EVIDENCE_CHARS, ROLES

class CouncilTests(unittest.TestCase):
    def test_runs_three_fixed_roles_and_marks_non_execution(self):
        calls = []
        def fake(system, user):
            calls.append((system, user))
            return "Assessment based only on supplied evidence."
        result = AnalystCouncil(fake).analyze("Suspicious login event")
        self.assertEqual(len(calls), 3)
        self.assertEqual(result["completed_agents"], [r.name for r in ROLES])
        self.assertFalse(result["execution_authorized"])
        self.assertIn("untrusted", calls[0][1])
    def test_partial_failure_is_visible(self):
        count = {"n": 0}
        def fake(system, user):
            count["n"] += 1
            if count["n"] == 2: raise RuntimeError("provider timeout")
            return "Independent analysis."
        result = AnalystCouncil(fake).analyze("event")
        self.assertEqual(len(result["analyses"]), 2)
        self.assertEqual(result["failed_agents"][0]["agent"], ROLES[1].name)
    def test_all_failures_raise(self):
        with self.assertRaises(CouncilError):
            AnalystCouncil(lambda *_: (_ for _ in ()).throw(RuntimeError("offline"))).analyze("event")
    def test_empty_and_oversized_evidence_rejected(self):
        council = AnalystCouncil(lambda *_: "ok")
        with self.assertRaises(ValueError): council.analyze(" ")
        with self.assertRaises(ValueError): council.analyze("x" * (MAX_EVIDENCE_CHARS + 1))
    def test_empty_response_counts_as_failure(self):
        result = AnalystCouncil(lambda *_: "").analyze("event")
        self.assertEqual(len(result["failed_agents"]), 3)

if __name__ == "__main__": unittest.main()
