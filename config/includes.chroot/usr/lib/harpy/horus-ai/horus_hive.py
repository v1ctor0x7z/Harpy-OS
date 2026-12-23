#!/usr/bin/python3
"""HORÚS HIVE phase 3: bounded, provenance-aware inter-agent messaging."""
from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Protocol
from concurrent.futures import ThreadPoolExecutor, wait
from threading import BoundedSemaphore
import hashlib
import json
import re
import uuid

MAX_REQUEST_CHARS = 20_000
MAX_EVIDENCE_CHARS = 20_000
MAX_AGENTS_PER_PLAN = 12
MAX_TELEMETRY_EVENTS_PER_RUN = 20
MAX_RESULT_BYTES = 1_000_000
MAX_MESSAGE_CHARS = 12_000
MAX_MESSAGES_PER_RUN = 24
MAX_SHARED_CONTEXT_BYTES = 50_000
MAX_PARALLEL_AGENTS = 3
MAX_AGENT_RUNTIME_SECONDS = 120
_AGENT_SLOTS = BoundedSemaphore(MAX_PARALLEL_AGENTS)


@dataclass(frozen=True)
class AgentSpec:
    agent_id: str
    name: str
    description: str
    capabilities: tuple[str, ...]
    triggers: tuple[str, ...]
    priority: int = 100
    depends_on: tuple[str, ...] = ()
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
        if isinstance(self.priority, bool) or not isinstance(self.priority, int) or not 0 <= self.priority <= 1000:
            raise ValueError("Agent priority must be an integer from 0 to 1000")
        if len(set(self.depends_on)) != len(self.depends_on) or self.agent_id in self.depends_on:
            raise ValueError("Invalid agent dependencies")
        if len(self.depends_on) > MAX_AGENTS_PER_PLAN:
            raise ValueError("Too many agent dependencies")


@dataclass(frozen=True)
class AgentMessage:
    """A provenance-labelled message delivered only to explicitly named peers."""
    message_id: str
    request_id: str
    sender_id: str
    recipient_ids: tuple[str, ...]
    topic: str
    content: str
    sequence: int
    created_at: str
    trust: str = "untrusted_peer_analysis"

    def __post_init__(self):
        if not self.message_id or len(self.message_id) > 80:
            raise ValueError("Invalid message_id")
        if not self.request_id or len(self.request_id) > 80:
            raise ValueError("Invalid request_id")
        if not re.fullmatch(r"[a-z][a-z0-9_-]{1,47}", self.sender_id):
            raise ValueError("Invalid sender_id")
        if not self.recipient_ids or len(self.recipient_ids) > MAX_AGENTS_PER_PLAN:
            raise ValueError("Message requires bounded explicit recipients")
        if self.sender_id in self.recipient_ids:
            raise ValueError("Agents cannot send messages to themselves")
        if any(not re.fullmatch(r"[a-z][a-z0-9_-]{1,47}", item)
               for item in self.recipient_ids):
            raise ValueError("Invalid recipient_id")
        if not self.topic or len(self.topic) > 80:
            raise ValueError("Invalid message topic")
        if not isinstance(self.content, str) or not self.content.strip():
            raise ValueError("Message content must be non-empty text")
        if len(self.content) > MAX_MESSAGE_CHARS:
            raise ValueError("Message content exceeds limit")
        if isinstance(self.sequence, bool) or not isinstance(self.sequence, int) or self.sequence < 1:
            raise ValueError("Message sequence must be positive")
        if self.trust != "untrusted_peer_analysis":
            raise ValueError("Peer messages must remain untrusted")


@dataclass(frozen=True)
class AgentRequest:
    """Versioned, bounded input envelope shared by all specialist adapters."""
    objective: str
    evidence: str = ""
    request_id: str = ""
    include_telemetry: bool = False
    include_hardware: bool = False
    include_incidents: bool = False
    include_investigative_context: bool = False
    context_messages: tuple[AgentMessage, ...] = ()
    protocol_version: str = "1.0"

    def __post_init__(self):
        if not isinstance(self.objective, str) or not self.objective.strip():
            raise ValueError("Objective must be non-empty text")
        if len(self.objective) > MAX_REQUEST_CHARS:
            raise ValueError("Objective exceeds the 20,000 character limit")
        if not isinstance(self.evidence, str) or len(self.evidence) > MAX_EVIDENCE_CHARS:
            raise ValueError("Evidence exceeds the 20,000 character limit")
        if any(not isinstance(flag, bool) for flag in (self.include_telemetry, self.include_hardware, self.include_incidents, self.include_investigative_context)):
            raise ValueError("Optional collection flags must be boolean")
        if len(self.context_messages) > MAX_MESSAGES_PER_RUN:
            raise ValueError("Too many shared context messages")
        if any(not isinstance(item, AgentMessage) for item in self.context_messages):
            raise TypeError("context_messages must contain AgentMessage objects")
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
            raise ValueError("HIVE agents cannot authorize execution")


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


class AgentMessageBus:
    """In-memory, request-scoped message bus with strict sender/recipient checks."""

    def __init__(self, request_id: str, participants: Iterable[str]):
        self.request_id = request_id
        self.participants = frozenset(participants)
        self._messages: list[AgentMessage] = []

    def send(self, sender_id: str, recipient_ids: Iterable[str],
             topic: str, content: str) -> AgentMessage:
        recipients = tuple(dict.fromkeys(recipient_ids))
        if sender_id not in self.participants:
            raise PermissionError("Sender is not part of this HIVE run")
        if not recipients or any(item not in self.participants for item in recipients):
            raise PermissionError("Every recipient must be part of this HIVE run")
        if sender_id in recipients:
            raise PermissionError("Self-messaging is not allowed")
        if len(self._messages) >= MAX_MESSAGES_PER_RUN:
            raise ValueError("HIVE message budget exhausted")
        message = AgentMessage(
            message_id=str(uuid.uuid4()), request_id=self.request_id,
            sender_id=sender_id, recipient_ids=recipients, topic=topic,
            content=content, sequence=len(self._messages) + 1,
            created_at=datetime.now(timezone.utc).isoformat(),
        )
        projected = json.dumps(
            [asdict(item) for item in (*self._messages, message)],
            ensure_ascii=False,
        ).encode("utf-8")
        if len(projected) > MAX_SHARED_CONTEXT_BYTES:
            raise ValueError("Shared context exceeds the 50 KB run limit")
        self._messages.append(message)
        return message

    def inbox(self, recipient_id: str) -> tuple[AgentMessage, ...]:
        if recipient_id not in self.participants:
            raise PermissionError("Recipient is not part of this HIVE run")
        return tuple(item for item in self._messages
                     if recipient_id in item.recipient_ids)

    def all_messages(self) -> tuple[AgentMessage, ...]:
        return tuple(self._messages)


def default_registry(model_call: Callable[[str, str], str] | None = None) -> AgentRegistry:
    """Build the registry and bind existing read-only specialist implementations."""
    from horus_agents import AnalystCouncil, ROLES
    from horus_telemetry import collect_local_telemetry
    from horus_hardware import hardware_report
    from horus_forensics import DigitalForensicsAnalyst

    if model_call is None:
        def unavailable_model(_system: str, _user: str) -> str:
            raise RuntimeError("Configure um provedor HORÚS antes de executar os analistas.")
        model_call = unavailable_model

    registry = AgentRegistry()
    council = AnalystCouncil(model_call)
    forensic_analyst = DigitalForensicsAnalyst(model_call)
    for role in ROLES:
        spec = AgentSpec(
            "soc_" + role.name, "SOC " + role.name.title(), role.focus,
            ("severity_assessment", "evidence_review", "defensive_planning"),
            ("security", "soc", "alert", "incident", "log", "evidence",
             "forensic", "investigation", "vulnerability", "threat",
             "firewall", "network", "server", "suricata", "endpoint"),
            priority={"triage": 10, "evidence": 20, "response": 20}.get(role.name, 100),
            depends_on=("soc_triage",) if role.name in {"evidence", "response"} else (),
            status="implemented", enabled=True,
        )
        registry.register(
            spec,
            lambda request, role_name=role.name: council.analyze_role(
                request.evidence, role_name, context_messages=request.context_messages
            ),
        )

    registry.register(
        AgentSpec(
            "digital_forensics", "Digital Forensics AI",
            "Read-only analysis of operator-supplied forensic text, source provenance, and event timelines.",
            ("evidence_integrity_review", "timeline_reconstruction",
             "artifact_correlation", "forensic_hypothesis_review"),
            ("forensic", "forensics", "forense", "perícia", "pericia",
             "timeline", "linha do tempo", "cadeia de custódia", "hash"),
            priority=30, depends_on=("soc_triage", "soc_evidence", "soc_response"),
            status="implemented", enabled=True, execution_mode="analysis_only",
        ),
        lambda request: forensic_analyst.analyze(request.evidence, request.objective),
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

    def incident_history(request):
        from horus_incidents import IncidentStore
        store = IncidentStore()
        incidents = store.list_incidents(limit=50)
        recurrence = store.recurrence(limit=25)
        return {
            "incidents": incidents,
            "recurrence": recurrence,
            "data_scope": "Somente histórico persistido; nenhuma coleta nova ou alteração de estado.",
            "human_review_required": True,
            "execution_authorized": False,
        }

    registry.register(
        AgentSpec("soc_incident_history", "SOC Incident History",
                  "Read-only context from persisted incidents and recurrence.",
                  ("incident_history", "recurrence_patterns"),
                  ("incident_history", "historical_incidents"),
                  priority=25, status="implemented", enabled=True),
        incident_history,
    )

    def investigative_context(request):
        from horus_incidents import IncidentStore
        from horus_investigative_context import build_investigative_context
        if not request.evidence.strip():
            raise ValueError("Investigative context requires operator-supplied evidence text.")
        store = IncidentStore()
        incidents = store.list_incidents(limit=50)
        recurrence = store.recurrence(limit=25)
        return build_investigative_context(
            request.evidence, incidents, recurrence
        )

    registry.register(
        AgentSpec(
            "soc_investigative_context", "SOC Investigative Context",
            "Deterministic, read-only joins between supplied forensic evidence, persisted incidents, recurrence, and stored IOC observations.",
            ("forensic_manifest", "exact_observable_overlap", "incident_context",
             "recurrence_context", "stored_ioc_context"),
            ("investigative_context", "cross_source_context"),
            # Deterministic joins do not consume model triage/evidence outputs, so
            # optional model agents must not gate this specialist's execution.
            priority=26, depends_on=(),
            status="implemented", enabled=True,
        ),
        investigative_context,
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


FORENSIC_TERMS = (
    "forensic", "forensics", "forense", "perícia", "pericia",
    "linha do tempo", "cadeia de custódia", "cadeia de custodia",
    "imagem forense", "artefato forense", "autopsy", "sleuth kit",
)

SOC_TERMS = (
    "security", "segurança", "seguranca", "soc", "alert", "alerts", "alerta",
    "alertas", "incident", "incidents", "incidente", "incidentes", "log", "logs",
    "firewall", "network", "server", "servers", "infraestrutura",
    "cibersegurança", "ciberseguranca", "vulnerabilidade", "vulnerabilidades",
    "ameaça", "ameaca", "ataque", "evidência", "evidencia", "evidências",
    "evidencias", "suricata", "auth.log", "journald", "endpoint", "telemetria",
)


class HivePlanner:
    """Create a transparent plan; no execution occurs in the planner."""

    def __init__(self, registry: AgentRegistry | None = None):
        self.registry = registry or default_registry()

    def plan(self, request: str, *, include_telemetry: bool = False,
             include_hardware: bool = False, include_incidents: bool = False,
             include_investigative_context: bool = False) -> dict:
        if not isinstance(request, str) or not request.strip():
            raise ValueError("Request must be non-empty text")
        if len(request) > MAX_REQUEST_CHARS:
            raise ValueError(f"Request exceeds {MAX_REQUEST_CHARS} characters")
        if any(not isinstance(flag, bool) for flag in (include_telemetry, include_hardware, include_incidents, include_investigative_context)):
            raise ValueError("Optional collection flags must be boolean")
        normalized = request.casefold()
        is_forensic = any(
            re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", normalized)
            for term in FORENSIC_TERMS
        )
        is_soc = is_forensic or any(
            re.search(r"(?<!\w)" + re.escape(term) + r"(?!\w)", normalized)
            for term in SOC_TERMS
        )
        selected: list[AgentSpec] = []
        if is_soc:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id.startswith("soc_")
                            and a.agent_id not in {"soc_telemetry", "soc_incident_history", "soc_investigative_context"})
        if is_forensic:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "digital_forensics")
        if include_telemetry:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "soc_telemetry")
        if include_hardware:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "hardware_profile")
        if include_incidents:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "soc_incident_history")
        if include_investigative_context:
            selected.extend(a for a in self.registry.available()
                            if a.agent_id == "soc_investigative_context")
        selected = selected[:MAX_AGENTS_PER_PLAN]
        return {
            "protocol_version": "1.0",
            "hive_version": "0.7.0-phase7",
            "request_class": "digital_forensics" if is_forensic else
                             ("defensive_soc" if is_soc else "general_conversation"),
            "selected_agents": [asdict(agent) for agent in selected],
            "planned_agents": [a.agent_id for a in self.registry.all()
                               if a.status == "planned"],
            "unavailable_agents": [a.agent_id for a in self.registry.all()
                                   if a.status != "implemented" or not a.enabled
                                   or a.agent_id not in self.registry._handlers],
            "execution_started": False,
            "execution_authorized": False,
            "schedule": "parallel_dependency_waves",
            "max_parallel_agents": MAX_PARALLEL_AGENTS,
            "communication": "request_scoped_message_bus",
        }


class AgentRuntime:
    """Bounded parallel dispatcher using explicit dependency waves."""

    def __init__(self, registry: AgentRegistry, max_workers: int = MAX_PARALLEL_AGENTS,
                 agent_timeout_seconds: float = MAX_AGENT_RUNTIME_SECONDS):
        if isinstance(max_workers, bool) or not isinstance(max_workers, int) or not 1 <= max_workers <= MAX_PARALLEL_AGENTS:
            raise ValueError(f"max_workers must be between 1 and {MAX_PARALLEL_AGENTS}")
        if (isinstance(agent_timeout_seconds, bool)
                or not isinstance(agent_timeout_seconds, (int, float))
                or not 0 < agent_timeout_seconds <= MAX_AGENT_RUNTIME_SECONDS):
            raise ValueError(f"agent_timeout_seconds must be between 0 and {MAX_AGENT_RUNTIME_SECONDS}")
        self.registry = registry
        self.max_workers = max_workers
        self.agent_timeout_seconds = float(agent_timeout_seconds)

    def execute(self, request: AgentRequest, plan: dict, *, consensus_handler: Callable[[list[dict]], dict] | None = None) -> dict:
        if not isinstance(request, AgentRequest):
            raise TypeError("request must be an AgentRequest")
        if plan.get("protocol_version") != request.protocol_version:
            raise ValueError("Agent protocol version mismatch")
        selected = plan.get("selected_agents", [])
        if not isinstance(selected, list) or any(not isinstance(item, dict) for item in selected):
            raise ValueError("Invalid selected agent list")
        selected_ids = [item.get("agent_id") for item in selected]
        if (len(selected_ids) > MAX_AGENTS_PER_PLAN
                or any(not isinstance(agent_id, str) for agent_id in selected_ids)
                or len(set(selected_ids)) != len(selected_ids)):
            raise ValueError("Invalid selected agent list")
        specs = {}
        for item in selected:
            agent_id = item["agent_id"]
            try:
                spec = self.registry.get(agent_id)
                handler = self.registry.handler(agent_id)
            except KeyError as exc:
                raise PermissionError(f"Unknown or unavailable agent: {agent_id}") from exc
            if not spec.enabled or spec.status != "implemented" or not callable(handler):
                raise PermissionError(f"Agent is not enabled: {agent_id}")
            # Plan JSON is advisory. Security metadata always comes from registry.
            if spec.execution_mode != "analysis_only":
                raise PermissionError(f"Execution mode is not permitted in HIVE: {agent_id}")
            if agent_id == "soc_telemetry" and not request.include_telemetry:
                raise PermissionError("Local telemetry requires explicit request opt-in")
            if agent_id == "hardware_profile" and not request.include_hardware:
                raise PermissionError("Hardware collection requires explicit request opt-in")
            if agent_id == "soc_incident_history" and not request.include_incidents:
                raise PermissionError("Incident history requires explicit request opt-in")
            if agent_id == "soc_investigative_context" and not request.include_investigative_context:
                raise PermissionError("Investigative context requires explicit request opt-in")
            dependencies = tuple(spec.depends_on)
            if any(dep not in selected_ids for dep in dependencies):
                raise ValueError(f"Missing dependency for {agent_id}")
            specs[agent_id] = (spec, dependencies, spec.priority)
        original_order = {agent_id: index for index, agent_id in enumerate(selected_ids)}
        bus = AgentMessageBus(request.request_id, selected_ids)
        results: dict[str, AgentResult] = {}
        communication_errors: list[dict[str, str]] = []
        pending = set(selected_ids)

        def invoke(agent_id: str) -> AgentResult:
            if not _AGENT_SLOTS.acquire(blocking=False):
                return AgentResult(agent_id, request.request_id, "failed", {},
                                   error="Runtime capacity exhausted; retry after an active agent finishes.")
            try:
                output = self.registry.handler(agent_id)(
                    replace(request, context_messages=bus.inbox(agent_id))
                )
                if not isinstance(output, dict):
                    raise TypeError("Agent handler must return a dictionary")
                encoded = json.dumps(output, ensure_ascii=False, allow_nan=False).encode("utf-8")
                if len(encoded) > MAX_RESULT_BYTES:
                    raise ValueError("Agent output exceeds the 1 MB protocol limit")
                return AgentResult(agent_id, request.request_id, "completed", output)
            except Exception as exc:
                return AgentResult(agent_id, request.request_id, "failed", {},
                                   error=f"{type(exc).__name__}: {str(exc)[:500]}")
            finally:
                _AGENT_SLOTS.release()

        while pending:
            ready = [agent_id for agent_id in pending
                     if all(dep in results for dep in specs[agent_id][1])]
            if not ready:
                unresolved = {agent_id: list(specs[agent_id][1]) for agent_id in pending}
                raise ValueError(f"Dependency cycle or unresolved dependency: {unresolved}")
            ready.sort(key=lambda agent_id: (specs[agent_id][2], original_order[agent_id]))
            wave = ready[:self.max_workers]
            blocked = [agent_id for agent_id in wave
                       if any(results[dep].status != "completed" for dep in specs[agent_id][1])]
            runnable = [agent_id for agent_id in wave if agent_id not in blocked]
            for agent_id in blocked:
                failed_dependencies = [dep for dep in specs[agent_id][1]
                                       if results[dep].status != "completed"]
                results[agent_id] = AgentResult(
                    agent_id, request.request_id, "skipped", {},
                    error="Dependency did not complete: " + ", ".join(failed_dependencies),
                )
                pending.remove(agent_id)
            wave_results = {}
            if runnable:
                pool = ThreadPoolExecutor(max_workers=len(runnable),
                                          thread_name_prefix="horus-hive")
                futures = {pool.submit(invoke, agent_id): agent_id for agent_id in runnable}
                done, unfinished = wait(futures, timeout=self.agent_timeout_seconds)
                for future in done:
                    agent_id = futures[future]
                    try:
                        wave_results[agent_id] = future.result()
                    except Exception as exc:
                        wave_results[agent_id] = AgentResult(
                            agent_id, request.request_id, "failed", {},
                            error=f"{type(exc).__name__}: {str(exc)[:500]}",
                        )
                for future in unfinished:
                    agent_id = futures[future]
                    future.cancel()
                    wave_results[agent_id] = AgentResult(
                        agent_id, request.request_id, "failed", {},
                        error=f"TimeoutError: agent exceeded {self.agent_timeout_seconds:g}s execution deadline",
                    )
                # Running Python threads cannot be safely killed; global slots cap them.
                pool.shutdown(wait=False, cancel_futures=True)
            for agent_id in runnable:
                results[agent_id] = wave_results[agent_id]
                pending.remove(agent_id)
            remaining = [agent_id for agent_id in selected_ids if agent_id in pending]
            for agent_id in wave:
                result = results[agent_id]
                if result.status != "completed" or not remaining:
                    continue
                content = json.dumps({"output": result.output, "source": "specialist_result"},
                                     ensure_ascii=False, allow_nan=False)
                if len(content) > MAX_MESSAGE_CHARS:
                    content = json.dumps({
                        "source": "specialist_result", "output_truncated": True,
                        "preview": content[:MAX_MESSAGE_CHARS - 256],
                    }, ensure_ascii=False)
                try:
                    bus.send(agent_id, remaining, "specialist_analysis", content)
                except (ValueError, PermissionError) as exc:
                    communication_errors.append({
                        "sender_id": agent_id,
                        "error": f"{type(exc).__name__}: {str(exc)[:300]}",
                    })

        ordered_results = [results[agent_id] for agent_id in selected_ids]
        messages = [asdict(item) for item in bus.all_messages()]
        audit_payload = {
            "schema_version": "1.0",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "request_id": request.request_id,
            "objective_sha256": hashlib.sha256(request.objective.encode("utf-8")).hexdigest(),
            "evidence_sha256": hashlib.sha256(request.evidence.encode("utf-8")).hexdigest(),
            "selected_agents": selected_ids,
            "results": [{
                "agent_id": result.agent_id, "status": result.status,
                "output_sha256": hashlib.sha256(json.dumps(
                    result.output, ensure_ascii=False, sort_keys=True, allow_nan=False
                ).encode("utf-8")).hexdigest(),
                "error_sha256": hashlib.sha256((result.error or "").encode("utf-8")).hexdigest(),
            } for result in ordered_results],
            "message_count": len(messages),
        }
        audit_record = {
            **audit_payload,
            "record_sha256": hashlib.sha256(json.dumps(
                audit_payload, ensure_ascii=False, sort_keys=True, allow_nan=False
            ).encode("utf-8")).hexdigest(),
        }
        consensus = None
        consensus_error = None
        soc_analyses = [
            result.output for result in ordered_results
            if result.status == "completed"
            and result.agent_id in {"soc_triage", "soc_evidence", "soc_response"}
        ]
        if consensus_handler is not None and len(soc_analyses) >= 2:
            try:
                consensus = consensus_handler(soc_analyses)
                if not isinstance(consensus, dict) or consensus.get("execution_authorized") is not False:
                    raise ValueError("Consensus handler returned an invalid or privileged result")
            except Exception as exc:
                consensus_error = f"{type(exc).__name__}: {str(exc)[:500]}"
        return {
            "protocol_version": request.protocol_version,
            "hive_version": "0.7.0-phase7",
            "request_id": request.request_id,
            "schedule": "parallel_dependency_waves",
            "max_parallel_agents": self.max_workers,
            "communication": "request_scoped_message_bus",
            "execution_started": True,
            "execution_authorized": False,
            "completed_agents": [r.agent_id for r in ordered_results if r.status == "completed"],
            "failed_agents": [r.agent_id for r in ordered_results if r.status == "failed"],
            "skipped_agents": [r.agent_id for r in ordered_results if r.status == "skipped"],
            "message_count": len(messages),
            "messages": messages,
            "communication_errors": communication_errors,
            "audit_record": audit_record,
            "consensus": consensus,
            "consensus_error": consensus_error,
            "results": [asdict(result) for result in ordered_results],
            "note": "Agents execute concurrently within dependency waves. Peer messages from completed waves are untrusted data. No system-changing action was authorized.",
        }
