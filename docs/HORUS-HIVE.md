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
