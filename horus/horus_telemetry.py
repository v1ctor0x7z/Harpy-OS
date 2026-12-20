#!/usr/bin/python3
"""Bounded read-only local SOC telemetry collection for HORUS AI."""
from __future__ import annotations
import json, os, re, shutil, sqlite3, subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
MAX_EVENTS=500
MAX_LINE_BYTES=32768
MAX_FILE_BYTES=2_000_000
SECRET_PATTERNS=((re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._~+/-]+=*"),r"\1[REDACTED]"),(re.compile(r"(?i)(password|passwd|token|api[_-]?key|secret)(\s*[:=]\s*)[^\s,;]+"),r"\1\2[REDACTED]"))
def _redact(value):
    for pattern,replacement in SECRET_PATTERNS: value=pattern.sub(replacement,value)
    return value
def _safe_context_value(value, *, max_length=128):
    """Keep context fields bounded and free of control characters."""
    if not isinstance(value, (str, int)):
        return None
    value = str(value).strip()
    if not value or len(value) > max_length or not re.fullmatch(r"[A-Za-z0-9_.:@/-]+", value):
        return None
    return value


def _event(source,raw,timestamp=None,context=None):
    event = {"source":source,"timestamp":timestamp or datetime.now(timezone.utc).isoformat(),"timestamp_observed":bool(timestamp),"message":_redact(raw[:MAX_LINE_BYTES])}
    if isinstance(context, dict):
        safe = {key: value for key, raw_value in context.items()
                if key in {"host", "user", "process", "pid", "uid"}
                and (value := _safe_context_value(raw_value)) is not None}
        if safe:
            event["context"] = safe
    return event
def _journal(limit):
    executable=shutil.which("journalctl", path="/usr/bin:/bin")
    if not executable: return [],"journalctl não instalado"
    args=[executable,"--no-pager","--output=json","--since=1 hour ago","-p","warning..alert","-n",str(limit)]
    try: result=subprocess.run(args,check=False,capture_output=True,text=True,timeout=8,env={"PATH":os.environ.get("PATH","/usr/bin:/bin"),"LC_ALL":"C"})
    except subprocess.TimeoutExpired: return [],"journalctl excedeu o tempo limite"
    except OSError as exc: return [],f"journalctl indisponível: {exc}"
    if result.returncode!=0: return [],f"journalctl retornou {result.returncode}: {_redact((result.stderr or 'acesso negado')[:500])}"
    events=[]
    for line in result.stdout.splitlines()[-limit:]:
        try: item=json.loads(line)
        except json.JSONDecodeError: continue
        timestamp=item.get("__REALTIME_TIMESTAMP")
        if timestamp and str(timestamp).isdigit():
            from datetime import datetime
            timestamp=datetime.fromtimestamp(int(timestamp)/1_000_000,timezone.utc).isoformat()
        events.append(_event("journal",str(item.get("MESSAGE","")),str(timestamp) if timestamp else None,{"host":item.get("_HOSTNAME"),"user":item.get("_UID"),"process":item.get("_COMM"),"pid":item.get("_PID")}))
    return events,None
def _tail_lines(path,limit):
    try:
        with path.open("rb") as handle:
            handle.seek(0,os.SEEK_END); handle.seek(max(0,handle.tell()-MAX_FILE_BYTES)); raw=handle.read(MAX_FILE_BYTES)
    except OSError: return []
    return [line.decode("utf-8",errors="replace")[:MAX_LINE_BYTES] for line in raw.splitlines()[-limit:]]
AUTH_LOG_ISO_PREFIX = re.compile(r"^(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2}))\s+(.*)$")

def _auth(limit):
    for path in (Path("/var/log/auth.log"),Path("/var/log/secure")):
        lines=_tail_lines(path,limit)
        if lines:
            events=[]
            for line in lines:
                match=AUTH_LOG_ISO_PREFIX.match(line)
                message = match.group(2) if match else line
                user_match = re.search(r"(?i)failed password for (?:invalid user )?([A-Za-z0-9_.@-]{1,64})", message)
                process_match = re.search(r"\b([A-Za-z0-9_.-]{1,48})\[(\d{1,10})\]:", message)
                host_match = re.match(r"^[A-Z][a-z]{2}\s+\d{1,2}\s+\d{2}:\d{2}:\d{2}\s+([A-Za-z0-9_.-]{1,128})\s+", line)
                context = {"user": user_match.group(1) if user_match else None,
                           "process": process_match.group(1) if process_match else None,
                           "pid": process_match.group(2) if process_match else None,
                           "host": host_match.group(1) if host_match else None}
                events.append(_event("auth",message,match.group(1) if match else None,context))
            return events,None
    return [],"nenhum arquivo auth.log/secure legível; use journald quando disponível"
def _suricata(limit):
    lines=_tail_lines(Path("/var/log/suricata/eve.json"),limit)
    if not lines: return [],"Suricata EVE ausente ou sem permissão de leitura"
    events=[]; allowed=("timestamp","event_type","src_ip","src_port","dest_ip","dest_port","proto","alert","dns","http","tls","flow","anomaly")
    for line in lines:
        try: item=json.loads(line)
        except json.JSONDecodeError: continue
        if item.get("event_type") not in {"alert","dns","http","tls","flow","anomaly","fileinfo"}: continue
        summary={key:item[key] for key in allowed if key in item}
        events.append(_event("suricata",json.dumps(summary,ensure_ascii=False),str(item.get("timestamp")) if item.get("timestamp") else None))
    return events[-limit:],None

AUTH_FAILURE_PATTERNS = (
    re.compile(r"(?i)failed password"),
    re.compile(r"(?i)authentication failure"),
    re.compile(r"(?i)invalid user"),
    re.compile(r"(?i)failed publickey"),
)
SOURCE_IP_PATTERN = re.compile(r"(?i)\b(?:from|rhost=|src(?:_ip)?[=: ]+)\s*([0-9a-f:.]{3,})")

def _parse_event_time(value):
    """Parse only explicit timezone-aware ISO timestamps; never guess a timezone."""
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)

def correlate_auth_failures(events, *, window_seconds=600, threshold=5):
    """Create conservative, read-only brute-force leads from timestamped auth events."""
    if not isinstance(events, list):
        raise ValueError("events deve ser uma lista.")
    if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or not 1 <= window_seconds <= 86400:
        raise ValueError("window_seconds deve ficar entre 1 e 86400.")
    if not isinstance(threshold, int) or isinstance(threshold, bool) or not 2 <= threshold <= 100:
        raise ValueError("threshold deve ficar entre 2 e 100.")
    candidates = {}
    observed_context = {}
    for index, event in enumerate(events):
        if not isinstance(event, dict) or event.get("source") != "auth":
            continue
        message = str(event.get("message", ""))
        if not any(pattern.search(message) for pattern in AUTH_FAILURE_PATTERNS):
            continue
        match = SOURCE_IP_PATTERN.search(message)
        timestamp = _parse_event_time(event.get("timestamp")) if event.get("timestamp_observed") is True else None
        if not match or not timestamp:
            continue
        ip = match.group(1).strip()
        # Validate the address rather than accepting arbitrary log text as an IOC.
        import ipaddress
        try:
            ip = str(ipaddress.ip_address(ip))
        except ValueError:
            continue
        candidates.setdefault(ip, []).append((timestamp, f"E{index + 1:04d}"))
        raw_context = event.get("context")
        if isinstance(raw_context, dict):
            safe_context = {key: value for key, raw_value in raw_context.items()
                            if key in {"host", "user", "process", "pid", "uid"}
                            and (value := _safe_context_value(raw_value)) is not None}
            if safe_context:
                signature = tuple(sorted(safe_context.items()))
                observed_context.setdefault(ip, {})[signature] = safe_context
    findings = []
    for ip, records in sorted(candidates.items()):
        records.sort(key=lambda item: item[0])
        best = []
        left = 0
        for right, (end, _) in enumerate(records):
            while records[left][0] < end - timedelta(seconds=window_seconds):
                left += 1
            current = records[left:right + 1]
            if len(current) > len(best):
                best = current
        if len(best) < threshold:
            continue
        count = len(best)
        severity = "critical" if count >= 20 else "high" if count >= 10 else "medium"
        findings.append({
            "rule_id": "HORUS-AUTH-001",
            "title": "Múltiplas falhas de autenticação a partir do mesmo IP",
            "severity": severity,
            "confidence": 65,
            "source_ip": ip,
            "event_count": count,
            "window_seconds": window_seconds,
            "window_start": best[0][0].isoformat(),
            "window_end": best[-1][0].isoformat(),
            "evidence_refs": [ref for _, ref in best],
            "observed_context": sorted(
                observed_context.get(ip, {}).values(),
                key=lambda item: tuple(sorted(item.items()))
            )[:10],
            "context_interpretation": (
                "Contexto extraído dos mesmos eventos auth; não comprova identidade, "
                "propriedade do processo nem autoria do tráfego."
            ),
            "rationale": f"{count} falhas de autenticação observadas em até {window_seconds} segundos.",
            "false_positive_checks": [
                "Verificar se o IP pertence a NAT, VPN, proxy ou serviço compartilhado.",
                "Confirmar com o proprietário do ativo se houve erro operacional ou rotação de credenciais.",
                "Correlacionar com sucesso de login e telemetria independente antes de concluir comprometimento.",
            ],
            "execution_authorized": False,
        })
    return {"engine": "horus_deterministic_correlator", "finding_count": len(findings),
            "findings": findings, "execution_authorized": False,
            "limitations": ["Regra heurística; não prova ataque nem identifica o usuário legítimo.",
                            "Somente timestamps ISO com fuso explícito são correlacionados.",
                            "Eventos auth sem IP de origem ou horário confiável são ignorados."]}


def correlate_auth_suricata(events, *, window_seconds=900, auth_threshold=3):
    """Correlate observed auth failures and Suricata alerts sharing a source IP."""
    if not isinstance(events, list):
        raise ValueError("events deve ser uma lista.")
    if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or not 1 <= window_seconds <= 86400:
        raise ValueError("window_seconds deve ficar entre 1 e 86400.")
    if not isinstance(auth_threshold, int) or isinstance(auth_threshold, bool) or not 2 <= auth_threshold <= 100:
        raise ValueError("auth_threshold deve ficar entre 2 e 100.")
    import ipaddress
    auth_by_ip = {}
    alerts_by_ip = {}
    for index, event in enumerate(events):
        if not isinstance(event, dict) or event.get("timestamp_observed") is not True:
            continue
        timestamp = _parse_event_time(event.get("timestamp"))
        if timestamp is None:
            continue
        message = str(event.get("message", ""))
        ref = f"E{index + 1:04d}"
        if event.get("source") == "auth" and any(p.search(message) for p in AUTH_FAILURE_PATTERNS):
            match = SOURCE_IP_PATTERN.search(message)
            if not match:
                continue
            raw_ip = match.group(1)
            try:
                ip = str(ipaddress.ip_address(raw_ip))
            except ValueError:
                continue
            raw_context = event.get("context")
            context = {}
            if isinstance(raw_context, dict):
                context = {key: value for key, raw_value in raw_context.items()
                           if key in {"host", "user", "process", "pid", "uid"}
                           and (value := _safe_context_value(raw_value)) is not None}
            auth_by_ip.setdefault(ip, []).append((timestamp, ref, context))
        elif event.get("source") == "suricata":
            try:
                record = json.loads(message)
            except (TypeError, json.JSONDecodeError):
                continue
            if record.get("event_type") != "alert":
                continue
            try:
                ip = str(ipaddress.ip_address(record.get("src_ip", "")))
            except ValueError:
                continue
            alerts_by_ip.setdefault(ip, []).append((timestamp, ref, str((record.get("alert") or {}).get("signature", "Suricata alert"))[:240]))
    findings = []
    for ip in sorted(set(auth_by_ip) & set(alerts_by_ip)):
        auth_records = sorted(auth_by_ip[ip], key=lambda item: (item[0], item[1]))
        alert_records = sorted(alerts_by_ip[ip])
        best = None
        for alert_time, alert_ref, signature in alert_records:
            matching = [(stamp, ref, context) for stamp, ref, context in auth_records
                        if abs((stamp - alert_time).total_seconds()) <= window_seconds]
            if len(matching) >= auth_threshold:
                candidate = (len(matching), alert_time, alert_ref, signature, matching)
                if best is None or candidate[0] > best[0]:
                    best = candidate
        if best is None:
            continue
        count, alert_time, alert_ref, signature, matching = best
        observed_context = {}
        for _, _, context in matching:
            if context:
                signature_key = tuple(sorted(context.items()))
                observed_context[signature_key] = context
        findings.append({
            "rule_id": "HORUS-XCORR-001",
            "title": "Falhas de autenticação correlacionadas com alerta Suricata",
            "severity": "critical" if count >= 10 else "high",
            "confidence": 80,
            "source_ip": ip,
            "auth_failure_count": count,
            "suricata_alert_signature": signature,
            "window_seconds": window_seconds,
            "evidence_refs": sorted({ref for _, ref, _ in matching} | {alert_ref}),
            "observed_auth_context": sorted(
                observed_context.values(),
                key=lambda item: tuple(sorted(item.items()))
            )[:10],
            "context_interpretation": (
                "Contexto extraído dos eventos auth correlacionados; não comprova identidade, "
                "propriedade do processo nem autoria do tráfego."
            ),
            "rationale": f"{count} falhas de autenticação e um alerta Suricata compartilham o IP de origem {ip} dentro da janela configurada.",
            "false_positive_checks": [
                "Confirmar se o IP é compartilhado por NAT, VPN, proxy ou scanner autorizado.",
                "Validar a assinatura Suricata, o ativo de destino e a direção do tráfego.",
                "Verificar se os eventos pertencem ao mesmo host e período usando fontes independentes.",
            ],
            "human_review_required": True,
            "execution_authorized": False,
        })
    return {"engine": "horus_cross_source_correlator", "finding_count": len(findings),
            "findings": findings, "execution_authorized": False,
            "limitations": ["Correlação por IP e proximidade temporal não prova causalidade nem comprometimento.",
                            "Somente timestamps explicitamente observados e alertas Suricata estruturados são aceitos."]}


def correlate_multi_host_auth(events, *, window_seconds=1800, host_threshold=2, event_threshold=5):
    """Identify auth-failure campaigns observed on multiple explicitly named hosts."""
    if not isinstance(events, list):
        raise ValueError("events deve ser uma lista.")
    if not isinstance(window_seconds, int) or isinstance(window_seconds, bool) or not 1 <= window_seconds <= 86400:
        raise ValueError("window_seconds deve ficar entre 1 e 86400.")
    if not isinstance(host_threshold, int) or isinstance(host_threshold, bool) or not 2 <= host_threshold <= 50:
        raise ValueError("host_threshold deve ficar entre 2 e 50.")
    if not isinstance(event_threshold, int) or isinstance(event_threshold, bool) or not host_threshold <= event_threshold <= 500:
        raise ValueError("event_threshold deve ficar entre host_threshold e 500.")
    import ipaddress
    by_ip = {}
    for index, event in enumerate(events[:MAX_EVENTS]):
        if not isinstance(event, dict) or event.get("source") != "auth" or event.get("timestamp_observed") is not True:
            continue
        timestamp = _parse_event_time(event.get("timestamp"))
        if timestamp is None:
            continue
        message = str(event.get("message", ""))
        if not any(pattern.search(message) for pattern in AUTH_FAILURE_PATTERNS):
            continue
        match = SOURCE_IP_PATTERN.search(message)
        if not match:
            continue
        try:
            ip = str(ipaddress.ip_address(match.group(1)))
        except ValueError:
            continue
        raw_context = event.get("context")
        host = _safe_context_value(raw_context.get("host")) if isinstance(raw_context, dict) else None
        if not host:
            continue
        by_ip.setdefault(ip, []).append((timestamp, host, f"E{index + 1:04d}"))
    findings = []
    for ip, records in sorted(by_ip.items()):
        records.sort(key=lambda item: (item[0], item[1], item[2]))
        best = []
        left = 0
        for right, (end, _, _) in enumerate(records):
            while records[left][0] < end - timedelta(seconds=window_seconds):
                left += 1
            candidate = records[left:right + 1]
            hosts = {item[1] for item in candidate}
            if len(candidate) >= event_threshold and len(hosts) >= host_threshold:
                if (len(hosts), len(candidate)) > (len({item[1] for item in best}), len(best)):
                    best = candidate
        if not best:
            continue
        hosts = sorted({item[1] for item in best})
        findings.append({
            "rule_id": "HORUS-MHOST-AUTH-001",
            "title": "Falhas de autenticação da mesma origem observadas em múltiplos hosts",
            "severity": "high" if len(hosts) >= 5 else "medium",
            "confidence": 70,
            "source_ip": ip,
            "host_count": len(hosts),
            "observed_hosts": hosts[:50],
            "event_count": len(best),
            "window_start": best[0][0].isoformat(),
            "window_end": best[-1][0].isoformat(),
            "window_seconds": window_seconds,
            "evidence_refs": sorted({item[2] for item in best}),
            "rationale": "A mesma origem apresentou falhas de autenticação em múltiplos hosts dentro da janela observada.",
            "interpretation": "Indício de campanha de autenticação distribuída; não demonstra movimento lateral, comprometimento ou autoria.",
            "human_review_required": True,
            "execution_authorized": False,
        })
    return {"engine": "horus_multi_host_auth_correlator", "finding_count": len(findings),
            "findings": findings, "execution_authorized": False,
            "limitations": ["Hosts sem contexto explícito são ignorados; não são inferidos.",
                            "Correlação por IP e tempo não prova movimento lateral nem causalidade.",
                            "Somente eventos auth com timestamp observado e fuso explícito são usados."]}



def _sigma_event_views(events):
    """Expose only normalized, explicitly observed fields to the restricted Sigma matcher."""
    views = []
    for event in events[:MAX_EVENTS]:
        if not isinstance(event, dict):
            continue
        view = {"source": event.get("source")}
        context = event.get("context")
        if isinstance(context, dict):
            for key in ("username", "process", "pid", "uid", "host"):
                if key in context:
                    view[key] = context[key]
            if "user" in context:
                view["username"] = context["user"]
        message = str(event.get("message", ""))
        if event.get("source") == "auth":
            if any(pattern.search(message) for pattern in AUTH_FAILURE_PATTERNS):
                view["action"] = "failed"
            elif re.search(r"(?i)accepted (?:password|publickey)", message):
                view["action"] = "success"
            user_match = re.search(r"(?i)failed password for (?:invalid user )?([A-Za-z0-9_.@-]{1,64})", message)
            if user_match:
                view["username"] = user_match.group(1)
        elif event.get("source") == "suricata":
            try:
                record = json.loads(message)
            except (TypeError, json.JSONDecodeError):
                record = {}
            for key in ("event_type", "src_ip", "dest_ip", "proto"):
                if key in record and isinstance(record[key], (str, int)):
                    view[key] = record[key]
            alert = record.get("alert")
            if isinstance(alert, dict) and isinstance(alert.get("signature"), str):
                view["rule_id"] = alert["signature"][:128]
        views.append(view)
    return views


def collect_local_telemetry(*,source="all",limit=200,threat_intel_feed=None,sigma_rules_file=None):
    """Collect local telemetry with an optional operator-supplied IOC feed."""
    if source not in {"all","journal","auth","suricata"}: raise ValueError("Fonte inválida.")
    if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=MAX_EVENTS: raise ValueError(f"limit deve ficar entre 1 e {MAX_EVENTS}.")
    selected=("journal","auth","suricata") if source=="all" else (source,)
    collectors={"journal":_journal,"auth":_auth,"suricata":_suricata}; events=[]; warnings=[]
    for name in selected:
        records,error=collectors[name](limit); events.extend(records)
        if error: warnings.append({"source":name,"error":error})
    events=events[-MAX_EVENTS:]
    correlations={"authentication":correlate_auth_failures(events),"cross_source":correlate_auth_suricata(events),"multi_host_auth":correlate_multi_host_auth(events)}
    try:
        from horus_threat_hunt import hunt_auth_failure_then_success
    except ModuleNotFoundError:
        from horus.horus_threat_hunt import hunt_auth_failure_then_success
    correlations["threat_hunt"] = hunt_auth_failure_then_success(events)
    try:
        from horus_threat_hunt import correlate_auth_sequence_suricata
    except ModuleNotFoundError:
        from horus.horus_threat_hunt import correlate_auth_sequence_suricata
    correlations["threat_hunt_cross_source"] = correlate_auth_sequence_suricata(events)
    if sigma_rules_file is not None:
        try:
            try:
                from horus_attack_sigma import parse_sigma_yaml, match_sigma_events, MAX_YAML_BYTES
            except ModuleNotFoundError:
                from horus.horus_attack_sigma import parse_sigma_yaml, match_sigma_events, MAX_YAML_BYTES
            rules_path = Path(sigma_rules_file)
            if not rules_path.is_file() or rules_path.stat().st_size > MAX_YAML_BYTES:
                raise ValueError("Arquivo de regras Sigma ausente ou acima do limite de tamanho.")
            rules = parse_sigma_yaml(rules_path.read_text(encoding="utf-8"))
            correlations["sigma"] = match_sigma_events(_sigma_event_views(events), rules)
        except (OSError, UnicodeError, ValueError) as exc:
            warnings.append({"source":"sigma","error":str(exc)[:240]})
    if threat_intel_feed is not None:
        try:
            from horus_threat_intel import load_feed, match_events, MAX_FEED_BYTES
        except ModuleNotFoundError:
            from horus.horus_threat_intel import load_feed, match_events, MAX_FEED_BYTES
        try:
            feed_path = Path(threat_intel_feed)
            if not feed_path.is_file() or feed_path.stat().st_size > MAX_FEED_BYTES:
                raise ValueError("Feed IOC ausente ou acima do limite de tamanho.")
            intelligence = load_feed(feed_path.read_bytes())
            correlations["threat_intel"] = match_events(events, intelligence)
        except (OSError, ValueError) as exc:
            warnings.append({"source":"threat_intel","error":str(exc)[:240]})
    if "threat_intel" in correlations and "threat_hunt_cross_source" in correlations:
        try:
            from horus_threat_intel import correlate_ioc_with_auth_hunt
        except ModuleNotFoundError:
            from horus.horus_threat_intel import correlate_ioc_with_auth_hunt
        correlations["threat_hunt_ioc"] = correlate_ioc_with_auth_hunt(
            correlations["threat_hunt_cross_source"], correlations["threat_intel"]
        )
    try:
        from horus_attack_sigma import annotate_correlations
    except ModuleNotFoundError:
        from horus.horus_attack_sigma import annotate_correlations
    correlations = annotate_correlations(correlations)
    try:
        from horus_incidents import build_incidents, IncidentStore
    except ModuleNotFoundError:
        from horus.horus_incidents import build_incidents, IncidentStore
    incidents=build_incidents(correlations)
    persistence={"enabled":False,"reason":"persistent store not initialized"}
    try:
        store=IncidentStore()
        persistence=store.ingest(incidents["incidents"])
        persistence["enabled"]=True
        try:
            persistence["recurrence"] = store.recurrence()
        except (OSError, sqlite3.Error, ValueError) as exc:
            persistence["recurrence"] = {"enabled":False,"reason":str(exc)[:240],
                "human_review_required":True,"execution_authorized":False}
    except (OSError, sqlite3.Error) as exc:
        persistence={"enabled":False,"reason":str(exc)[:240],
            "recurrence":{"enabled":False,"reason":"incident store unavailable",
                "human_review_required":True,"execution_authorized":False}}
    return {"collector":"horus_local_read_only","collected_at":datetime.now(timezone.utc).isoformat(),"sources_requested":list(selected),"event_count":len(events),"events":events,"correlations":correlations,"incidents":incidents,"incident_persistence":persistence,"source_warnings":warnings,"execution_authorized":False,"limitations":["Coleta local somente leitura; fontes ausentes/permissões negadas são reportadas.","Não substitui SIEM, EDR, retenção centralizada ou monitoramento contínuo.","Horários auth.log/secure permanecem no texto bruto.","Redação de segredos é best-effort e exige revisão antes de compartilhamento."]}
