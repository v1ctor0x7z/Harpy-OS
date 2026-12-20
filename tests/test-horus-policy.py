#!/usr/bin/env python3
import tempfile, unittest, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "horus"))
from unittest.mock import patch
from horus_policy import ApprovalBroker

class ApprovalBrokerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.broker = ApprovalBroker(Path(self.tmp.name) / "policy")
    def tearDown(self): self.tmp.cleanup()
    def propose(self, **extra):
        fields = dict(action="isolate_endpoint", target="host-01",
                      rationale="Suspected compromise; analyst review required.", risk="high")
        fields.update(extra)
        return self.broker.propose(**fields)
    def test_pending_proposal_is_not_execution(self):
        item = self.propose()
        self.assertEqual(self.broker.list()[0]["decision"], "pending")
        self.assertNotIn("execute", item)
    def test_explicit_digest_bound_approval(self):
        item = self.propose()
        result = self.broker.approve(item["id"], operator="analyst-1",
                                     confirmation=f"APROVAR {item['id']}")
        self.assertEqual(result["proposal_digest"], item["digest"])
        self.assertEqual(result["status"], "approved_not_executed")
    def test_wrong_confirmation_rejected(self):
        item = self.propose()
        with self.assertRaises(PermissionError):
            self.broker.approve(item["id"], operator="analyst", confirmation="APROVAR")
    def test_duplicate_approval_rejected(self):
        item = self.propose()
        args = dict(operator="analyst", confirmation=f"APROVAR {item['id']}")
        self.broker.approve(item["id"], **args)
        with self.assertRaises(PermissionError): self.broker.approve(item["id"], **args)
    def test_expired_proposal_rejected(self):
        item = self.propose(ttl_seconds=1)
        with patch("horus_policy.time.time", return_value=item["expires_at"] + 1):
            with self.assertRaises(PermissionError):
                self.broker.approve(item["id"], operator="analyst", confirmation=f"APROVAR {item['id']}")
    def test_invalid_risk_and_ttl_rejected(self):
        with self.assertRaises(ValueError): self.propose(risk="unknown")
        with self.assertRaises(ValueError): self.propose(ttl_seconds=0)
    def test_ledger_is_owner_only(self):
        self.propose()
        self.assertEqual(self.broker.ledger.stat().st_mode & 0o777, 0o600)

if __name__ == "__main__": unittest.main()
