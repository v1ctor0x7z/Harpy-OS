#!/usr/bin/python3
"""HORÚS HIVE phase 1: bounded agent registry and deterministic task planner.

This module plans work only. It does not invoke models, tools, shell commands,
network operations, or system changes. Later phases add execution and messaging.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Iterable
import re

MAX_REQUEST_CHARS = 20_000
MAX_AGENTS_PER_PLAN = 12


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


class AgentRegistry:
    """In-memory registry with duplicate protection and explicit availability."""

    def __init__(self, agents: Iterable[AgentSpec] = ()):
        self._agents: dict[str, AgentSpec] = {}
        for agent in agents:
            self.register(agent)

    def register(self, agent: AgentSpec) -> None:
        if not isinstance(agent, AgentSpec):
            raise TypeError("agent must be an AgentSpec")
        if agent.agent_id in self._agents:
            raise ValueError(f"Duplicate agent: {agent.agent_id}")
        self._agents[agent.agent_id] = agent

    def get(self, agent_id: str) -> AgentSpec:
        return self._agents[agent_id]

    def all(self) -> tuple[AgentSpec, ...]:
        return tuple(self._agents[key] for key in sorted(self._agents))

    def available(self) -> tuple[AgentSpec, ...]:
        return tuple(agent for agent in self.all()
                     if agent.enabled and agent.status == "implemented")


def default_registry() -> AgentRegistry:
    """Register the current council as available and future modules as planned."""
    agents = [
        AgentSpec(
            "soc_triage", "SOC Triage", "Incident severity and initial classification.",
            ("severity_assessment", "incident_triage"),
            ("alert", "incident", "severity", "soc", "security event"),
            status="implemented", enabled=True,
        ),
        AgentSpec(
            "soc_evidence", "Evidence Review", "Evidence quality, timeline and contradictions.",
            ("evidence_review", "timeline"),
            ("evidence", "timeline", "log", "forensic", "investigation"),
            status="implemented", enabled=True,
        ),
        AgentSpec(
            "soc_response", "Defensive Response Planner", "Non-destructive defensive investigation planning.",
            ("defensive_planning",),
            ("response", "containment", "mitigation", "defense"),
            status="implemented", enabled=True,
        ),
    ]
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
        agents.append(AgentSpec(agent_id, name, description, capabilities, (),
                                status="planned", enabled=False))
    return AgentRegistry(agents)


SOC_TERMS = (
    "security", "soc", "alert", "incident", "log", "firewall", "network",
    "server", "infraestrutura", "cibersegurança", "ciberseguranca",
    "vulnerabilidade", "ameaça", "ameaca", "ataque", "evidência", "evidencia",
    "suricata", "auth.log", "journald", "endpoint",
)


class HivePlanner:
    """Create a transparent, bounded plan without executing any agent."""

    def __init__(self, registry: AgentRegistry | None = None):
        self.registry = registry or default_registry()

    def plan(self, request: str) -> dict:
        if not isinstance(request, str) or not request.strip():
            raise ValueError("Request must be non-empty text")
        if len(request) > MAX_REQUEST_CHARS:
            raise ValueError(f"Request exceeds {MAX_REQUEST_CHARS} characters")
        normalized = request.casefold()
        is_soc = any(term in normalized for term in SOC_TERMS)
        selected = []
        if is_soc:
            for agent in self.registry.available():
                if any(trigger in normalized for trigger in agent.triggers):
                    selected.append(agent)
            if not selected:
                selected = [a for a in self.registry.available()
                            if a.agent_id.startswith("soc_")]
        selected = selected[:MAX_AGENTS_PER_PLAN]
        return {
            "hive_version": "0.1.0-phase1",
            "request_class": "defensive_soc" if is_soc else "general_conversation",
            "selected_agents": [asdict(agent) for agent in selected],
            "planned_agents": [a.agent_id for a in self.registry.all()
                               if a.status == "planned"],
            "unavailable_agents": [a.agent_id for a in self.registry.all()
                                   if a.status != "implemented" or not a.enabled],
            "execution_started": False,
            "execution_authorized": False,
            "next_phase": "agent execution and chat orchestration",
            "note": ("This is a routing plan only. No model calls, tools, commands, "
                     "network requests, or system changes were performed."),
        }
