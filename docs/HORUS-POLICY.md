# HORUS AI — Approval broker foundation

The policy broker is a local append-only proposal ledger. It is not an
execution engine and has no shell, process, network, firewall, endpoint
isolation, or file mutation capability.

## Lifecycle
1. A trusted application creates a proposal with action, target, rationale,
   risk class, and short expiry.
2. The proposal is stored in a user-owned 0700 directory; ledger mode is 0600.
3. An operator approves only with the exact confirmation phrase
   APROVAR followed by the proposal ID, plus an operator identifier.
4. The approval binds to the proposal SHA-256 digest and is recorded as
   approved_not_executed. It does not trigger an action.
5. Expired proposals and duplicate approvals are rejected.

## Safety boundary
- Model-generated text is never authorization.
- Approval is scoped to one proposal digest and its expiry.
- No automatic execution, shell, connector, or remote action exists.
- SHA-256 binding detects mismatched proposal references; it is not a digital
  signature and does not protect against a privileged local attacker rewriting
  the ledger.
- A future executor must independently authenticate the operator, revalidate
  policy and target state, require a separate confirmation boundary, and keep
  its own audit trail.

Run tests with python3 tests/test-horus-policy.py.
