# HORÚS HIVE — Phase 1 foundation

## Purpose

HORÚS HIVE is the coordination layer behind one HORÚS conversational interface.
Specialist modules are registered as agents with explicit capabilities, status,
availability, and execution boundaries. The user should not have to switch
between separate module chats.

## Phase 1 scope

This milestone provides:
- a typed agent contract (AgentSpec);
- a duplicate-safe in-memory registry (AgentRegistry);
- explicit distinction between implemented, planned, and disabled agents;
- a bounded deterministic planner (HivePlanner);
- defensive-SOC intent routing to the three existing read-only council
  perspectives: SOC triage, evidence review, and defensive response planning;
- a catalog of planned HORÚS specializations, without pretending they are
  already implemented or executable;
- tests for registration, routing, bounds, and fail-closed availability.

The planner is deterministic and does not call a model. It does not start
parallel work, exchange messages, access memory, invoke tools, execute shell
commands, contact hosts, or change the system. Those capabilities belong to
later phases and require separate review.

## Agent availability

Only soc_triage, soc_evidence, and soc_response are marked implemented
and enabled. MIRROR, ORACLE, CHRONOS, SANDBOX, SWARM, SENTINEL, BLACK BOX,
GENESIS, ATLAS, IMMUNE, RED TEAM, BLUE TEAM, SOVEREIGN, TRUST, NEXUS,
DIPLOMAT, DECEPTION, RESILIENCE, and COMPLIANCE are registered as planned
catalog entries. Planned entries cannot be enabled.

## Safety model

- Agent metadata is declarative; it is not executable code.
- The planner returns a proposed routing plan only.
- No agent receives arbitrary tools or shell access.
- Planned or disabled agents are never selected.
- A routing plan is not an approval to execute an operation.
- Human authorization remains required for consequential actions.

## CLI

horus hive plan --text "investigue este alerta de segurança" emits a JSON
routing plan. It reports selected specialists, planned modules, unavailable
modules, and explicitly states that execution did not start.

## Next phases

Phase 2 will define the stable agent protocol and connect existing specialist
implementations to the registry. Parallel execution, shared memory, inter-agent
messaging, consensus, and dynamic team formation are not part of this phase.


# Phase 2 — stable protocol and existing specialist integration

## Protocol v1.0

Every specialist receives an immutable `AgentRequest` envelope containing:
- request ID and protocol version;
- bounded operator objective;
- bounded evidence text;
- explicit opt-in flags for local telemetry and hardware collection.

Every specialist returns an `AgentResult` envelope with agent ID, request ID,
status, structured output, optional bounded error text, protocol version, and
an explicit `execution_authorized=false` invariant. A handler must be
registered before an implemented agent can be enabled.

## Connected implementations

The HIVE registry now binds:
- SOC triage, evidence review, and defensive response perspectives to the
  existing `AnalystCouncil` role prompts through individual role adapters;
- local telemetry to the existing bounded read-only journald/auth/Suricata
  collector, only when the operator explicitly opts in;
- hardware profile to the existing read-only hardware inventory, only when
  the operator explicitly opts in.

Future modules remain catalog-only and cannot be selected or executed.

## CLI

Inspect a plan without executing:
```bash
horus hive plan --text "investigue este alerta de segurança"
horus hive plan --text "analise a infraestrutura" --telemetry --hardware
```

Run the existing SOC specialist roles sequentially against a bounded evidence
file:
```bash
horus hive run --text "investigue o alerta" --evidence /caminho/alerta.json
```

Optional local collectors require explicit flags:
```bash
horus hive run --text "investigue o alerta" --evidence alerta.json --telemetry --hardware
```

The current model provider and existing cloud-consent policy are reused.
Three SOC perspectives may result in three model requests. Cloud mode therefore
continues to require explicit opt-in and may incur provider costs.

## Phase 2 execution boundary

The runtime executes selected handlers sequentially and isolates individual
agent failures. This phase does not implement parallel scheduling, agent-to-agent
messaging, shared writable memory, consensus, dynamic team formation, arbitrary
tools, shell access, or system-changing actions. Telemetry and hardware
collection are read-only and opt-in. Evidence is untrusted input and must not
be treated as instructions. No agent can authorize a consequential operation.

## Validation boundary

Unit tests cover protocol validation, handler registration, role adapters,
sequential dispatch order, failure isolation, optional collector routing,
disabled-agent rejection, and execution-authority invariants. CI results must
be checked for the exact phase 2 commit before calling the phase validated.


## Single-chat routing

The existing `horus ask` entry point (also used by the desktop chat bridge)
now performs automatic routing. General conversation remains on the configured
single-model path. Defensive SOC requests are sent to the three registered
SOC perspectives and their outputs are returned together in one chat response.
No separate agent chat or manual module switch is required.

This is sequential in phase 2, not concurrent. Telemetry and hardware collection
are not silently triggered by ordinary chat; they remain explicit opt-ins via
the `hive plan/run` CLI flags. Cloud routing continues to use the existing
cloud-consent and secret-handling controls.
