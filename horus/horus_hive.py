#!/usr/bin/python3
"""HORÚS HIVE phase 2: stable specialist protocol and sequential integration.

This phase connects existing read-only specialists. Scheduling remains
sequential; parallel execution and agent-to-agent messaging are later phases.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Callable, Iterable, Protocol
import json
import re
import uuid

MAX_REQUEST_CHARS = 20_000
MAX_EVIDENCE_CHARS = 20_000
MAX_AGENTS_PER_PLAN = 12
MAX_TELEMETRY_EVENTS_PER_RUN = 20
MAX_RESULT_BYTES = 1_000_000


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    name: str
    description: str
    capabilities: tuple[str, ...]
    triggers: tuple[str, ...]
    status: str = "planned"
    enabled: bool = False
    requires_approval: bool = True
    execution_mode: str = "analysis_only"

    def __post_init__(self):
        if not re.fullmatch(r"[a-z][a-z0-9_-]{1,47}", self.agent_id):
            raise ValueError("Invalid agent_id")
        if self.status not in {"implemented", "planned", "disabled"}:
            raise ValueError("Invalid agent status")
        if self.execution_mode not in {"analysis_only", "simulation_only", "approval_gated"}:
            raise ValueError("Invalid execution mode")
        if self.enabled and self.status != "implemented":
            raise ValueError("Only implemented agents can be enabled")
        if len(self.capabilities) > 16 or len(self.triggers) > 32:
            raise ValueError("Agent metadata exceeds limits")


@dataclass(frozen=True)
class AgentRequest:
    """Versioned, bounded input envelope shared by all specialist adapters."""
    objective: str
    evidence: str = ""
    request_id: str = ""
    include_telemetry: bool = False
    include_hardware: bool = False
    protocol_version: str = "1.0"

    def __post_init__(self):
        if not isinstance(self.objective, str) or not self.objective.strip():
            raise ValueError("Objective must be non-empty text")
        if len(self.objective) > MAX_REQUEST_CHARS:
            raise ValueError("Objective exceeds the 20,000 character limit")
        if not isinstance(self.evidence, str) or len(self.evidence) > MAX_EVIDENCE_CHARS:
            raise ValueError("Evidence exceeds the 20,000 character limit")
        if not isinstance(self.include_telemetry, bool) or not isinstance(self.include_hardware, bool):
            raise ValueError("Optional collection flags must be boolean")
        if self.protocol_version != "1.0":
            raise ValueError("Unsupported agent protocol version")
        if not self.request_id:
            object.__setattr__(self, "request_id", str(uuid.uuid4()))
        elif len(self.request_id) > 80:
            raise ValueError("request_id exceeds the 80 character limit")


@dataclass(frozen=True)
class AgentResult:
    """Normalized response envelope; payload remains structured data."""
    agent_id: str
    request_id: str
    status: str
    output: dict[str, Any]
    error: str | None = None
    protocol_version: str = "1.0"
    execution_authorized: bool = False

    def __post_init__(self):
        if self.status not in {"completed", "failed", "skipped"}:
            raise ValueError("Invalid agent result status")
        if self.status == "failed" and not self.error:
            raise ValueError("Failed result requires an error")
        if self.execution_authorized:
            raise ValueError("Phase 2 agents cannot authorize execution")


class AgentHandler(Protocol):
    def __call__(self, request: AgentRequest) -> dict[str, Any]: ...


class AgentRegistry:
    """Duplicate-safe registry with an explicit handler for each available agent."""

    def __init__(self, agents: Iterable[AgentSpec] = ()):
        self._agents: dict[str, AgentSpec] = {}
        self._handlers: dict[str, AgentHandler] = {}
        for agent in agents:
            self.register(agent)

    def register(self, agent: AgentSpec, handler: AgentHandler | None = None) -> None:
        if not isinstance(agent, AgentSpec):
            raise TypeError("agent must be an AgentSpec")
        if agent.agent_id in self._agents:
            raise ValueError(f"Duplicate agent: {agent.agent_id}")
        if handler is not None and not callable(handler):
            raise TypeError("handler must be callable")
        if agent.enabled and agent.status == "implemented" and handler is None:
            raise ValueError("An enabled implemented agent requires a handler")
        self._agents[agent.agent_id] = agent
        if handler is not None:
            self._handlers[agent.agent_id] = handler

    def get(self, agent_id: str) -> AgentSpec:
        return self._agents[agent_id]

    def handler(self, agent_id: str) -> AgentHandler:
        return self._handlers[agent_id]

    def all(self) -> tuple[AgentSpec, ...]:
        return tuple(self._agents[key] for key in sorted(self._agents))

    def available(self) -> tuple[AgentSpec, ...]:
        return tuple(agent for agent in self.all()
                     if agent.enabled and agent.status == "implemented"
                     and agent.agent_id in self._handlers)


def default_registry(model_call: Callable[[str, str], str] | None = None) -> AgentRegistry:
    """Build the registry and bind existing read-only specialist implementations."""
    from horus_agents import AnalystCouncil, ROLES
    from horus_telemetry import collect_local_telemetry
    from horus_hardware import hardware_report

    if model_call is None:
        def unavailable_model(_system: str, _user: str) -> str:
            raise RuntimeError("Configure um provedor HORÚS antes de executar os analistas.")
        model_call = unavailable_model

    registry = AgentRegistry()
    council = AnalystCouncil(model_call)
    for role in ROLES:
        spec = AgentSpec(
            "soc_" + role.name, "SOC " + role.name.title(), role.focus,
            ("severity_assessment", "evidence_review", "defensive_planning"),
            ("security", "soc", "alert", "incident", "log", "evidence",
             "forensic", "investigation", "vulnerability", "threat",
             "firewall", "network", "server", "suricata", "endpoint"),
            status="implemented", enabled=True,
        )
        registry.register(
            spec,
            lambda request, role_name=role.name: council.analyze_role(
                request.evidence, role_name
            ),
        )

    registry.register(
        AgentSpec("soc_telemetry", "Local Telemetry", "Bounded local security-event collection.",
                  ("journal", "auth_logs", "suricata_eve"),
                  ("telemetry", "local_events"), status="implemented", enabled=True),
        lambda request: collect_local_telemetry(
            source="all", limit=MAX_TELEMETRY_EVENTS_PER_RUN
        ),
    )
    registry.register(
        AgentSpec("hardware_profile", "Hardware Profile", "Read-only hardware and local model capability profile.",
                  ("cpu", "memory", "gpu", "disk", "ollama_status"),
                  ("hardware", "model_profile"), status="implemented", enabled=True),
        lambda request: hardware_report(),
    )

    planned = [
        ("mirror", "MIRROR", "Infrastructure digital twin.", ("asset_graph", "dependency_analysis")),
        ("oracle", "ORACLE", "Risk and scenario analysis.", ("risk_forecasting", "scenario_analysis")),
        ("chronos", "CHRONOS", "Historical incident correlation.", ("incident_history",)),
        ("sandbox", "SANDBOX", "Isolated change and scenario simulation.", ("simulation",)),
        ("swarm", "SWARM", "Dynamic specialist team composition.", ("team_composition",)),
        ("sentinel", "SENTINEL", "Continuous defensive telemetry analysis.", ("telemetry_analysis",)),
        ("black_box", "BLACK BOX", "Decision and evidence audit trail.", ("audit_traceability",)),
        ("genesis", "GENESIS", "Forensic reconstruction.", ("forensic_reconstruction",)),
        ("atlas", "ATLAS", "Infrastructure relationship mapping.", ("dependency_mapping",)),
        ("immune", "IMMUNE", "Baseline deviation analysis.", ("behavioral_baselines",)),
        ("red_team", "RED TEAM", "Authorized defensive validation.", ("authorized_validation",)),
        ("blue_team", "BLUE TEAM", "Defensive control assessment.", ("defense_assessment",)),
        ("sovereign", "SOVEREIGN", "Local and institution-controlled operation.", ("sovereign_operation",)),
        ("trust", "TRUST", "Provenance and trust evidence.", ("provenance",)),
        ("nexus", "NEXUS", "Cross-module context integration.", ("context_fusion",)),
        ("diplomat", "DIPLOMAT", "Controlled federated indicator exchange.", ("federated_sharing",)),
        ("deception", "DECEPTION", "Defensive decoy environment analysis.", ("decoy_detection",)),
        ("resilience", "RESILIENCE", "Continuity and recovery assessment.", ("resilience_analysis",)),
        ("compliance", "COMPLIANCE", "Control and compliance evidence mapping.", ("compliance_mapping",)),
    ]
    for agent_id, name, description, capabilities in planned:
        registry.register(AgentSpec(agent_id, name, description, capabilities, (),
                                    status="planned", enabled=False))
    return registry


SOC_TERMS = (
    "security", "soc", "alert", "incident", "log", "firewall", "network",
    "server", "infraestrutura", "cibersegurança", "ciberseguranca",
    "vulnerabilidade", "ameaça", "ameaca", "ataque", "evidência", "evidencia",
    "suricata", "auth.log", "journald", "endpoint", "telemetria",
)


class HivePlanner:
    """Create a transparent plan; no execution occurs in the planner."""

    def __init__(self, registry: AgentRegistry | None = None):
        self.registry = registry or default_registry()

    def plan(self, request: str, *, include_telemetry: bool = False,
             include_hardware: bool = False) -> dict:
        if not isinstance(request, str) or not request.strip():
            raise ValueError("Request must be non-empty text")
        if len(request) > MAX_REQUEST_CHARS:
            raise ValueError(f"Request exceeds {MAX_REQUEST_CHARS} characters")
        if not isinstance(include_telemetry, bool) or not isinstance(include_hardware, bool):
            raise ValueError("Optional collection flags must be boolean")
        normalized = request.casefold()
        is_soc = any(term in normalized for term in SOC_TERMS)
        selected: list[AgentSpec] = []
        if is_soc:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id.startswith("soc_")
                            and a.agent_id != "soc_telemetry")
        if include_telemetry:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "soc_telemetry")
        if include_hardware:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "hardware_profile")
        selected = selected[:MAX_AGENTS_PER_PLAN]
        return {
            "protocol_version": "1.0",
            "hive_version": "0.2.0-phase2",
            "request_class": "defensive_soc" if is_soc else "general_conversation",
            "selected_agents": [asdict(agent) for agent in selected],
            "planned_agents": [a.agent_id for a in self.registry.all()
                               if a.status == "planned"],
            "unavailable_agents": [a.agent_id for a in self.registry.all()
                                   if a.status != "implemented" or not a.enabled
                                   or a.agent_id not in self.registry._handlers],
            "execution_started": False,
            "execution_authorized": False,
            "schedule": "sequential",
        }


class AgentRuntime:
    """Phase 2 sequential dispatcher. Each agent failure is isolated."""

    def __init__(self, registry: AgentRegistry):
        self.registry = registry

    def execute(self, request: AgentRequest, plan: dict) -> dict:
        if not isinstance(request, AgentRequest):
            raise TypeError("request must be an AgentRequest")
        if plan.get("protocol_version") != request.protocol_version:
            raise ValueError("Agent protocol version mismatch")
        results: list[AgentResult] = []
        for selected in plan.get("selected_agents", []):
            agent_id = selected.get("agent_id")
            spec = self.registry.get(agent_id)
            if not spec.enabled or spec.status != "implemented":
                raise PermissionError(f"Agent is not enabled: {agent_id}")
            try:
                handler = self.registry.handler(agent_id)
                output = handler(request)
                if not isinstance(output, dict):
                    raise TypeError("Agent handler must return a dictionary")
                encoded = json.dumps(output, ensure_ascii=False, allow_nan=False).encode("utf-8")
                if len(encoded) > MAX_RESULT_BYTES:
                    raise ValueError("Agent output exceeds the 1 MB protocol limit")
                results.append(AgentResult(agent_id, request.request_id, "completed", output))
            except Exception as exc:
                results.append(AgentResult(
                    agent_id, request.request_id, "failed", {},
                    error=f"{type(exc).__name__}: {str(exc)[:500]}",
                ))
        return {
            "protocol_version": request.protocol_version,
            "hive_version": "0.2.0-phase2",
            "request_id": request.request_id,
            "schedule": "sequential",
            "execution_started": True,
            "execution_authorized": False,
            "completed_agents": [r.agent_id for r in results if r.status == "completed"],
            "failed_agents": [r.agent_id for r in results if r.status == "failed"],
            "results": [asdict(result) for result in results],
            "note": "Existing read-only specialists executed sequentially. No system-changing action was authorized.",
        }
