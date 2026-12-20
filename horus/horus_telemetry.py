#!/usr/bin/python3
"""Bounded read-only local SOC telemetry collection for HORUS AI."""
from __future__ import annotations
import json, os, re, shutil, subprocess
from datetime import datetime, timezone
from pathlib import Path
MAX_EVENTS=500
MAX_LINE_BYTES=32768
MAX_FILE_BYTES=2_000_000
SECRET_PATTERNS=((re.compile(r"(?i)(authorization\s*:\s*bearer\s+)[A-Za-z0-9._~+/-]+=*"),r"\1[REDACTED]"),(re.compile(r"(?i)(password|passwd|token|api[_-]?key|secret)(\s*[:=]\s*)[^\s,;]+"),r"\1\2[REDACTED]"))
def _redact(value):
    for pattern,replacement in SECRET_PATTERNS: value=pattern.sub(replacement,value)
    return value
def _event(source,raw,timestamp=None):
    return {"source":source,"timestamp":timestamp or datetime.now(timezone.utc).isoformat(),"message":_redact(raw[:MAX_LINE_BYTES])}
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
        events.append(_event("journal",str(item.get("MESSAGE","")),str(timestamp) if timestamp else None))
    return events,None
def _tail_lines(path,limit):
    try:
        with path.open("rb") as handle:
            handle.seek(0,os.SEEK_END); handle.seek(max(0,handle.tell()-MAX_FILE_BYTES)); raw=handle.read(MAX_FILE_BYTES)
    except OSError: return []
    return [line.decode("utf-8",errors="replace")[:MAX_LINE_BYTES] for line in raw.splitlines()[-limit:]]
def _auth(limit):
    for path in (Path("/var/log/auth.log"),Path("/var/log/secure")):
        lines=_tail_lines(path,limit)
        if lines: return [_event("auth",line) for line in lines],None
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
def collect_local_telemetry(*,source="all",limit=200):
    if source not in {"all","journal","auth","suricata"}: raise ValueError("Fonte inválida.")
    if not isinstance(limit,int) or isinstance(limit,bool) or not 1<=limit<=MAX_EVENTS: raise ValueError(f"limit deve ficar entre 1 e {MAX_EVENTS}.")
    selected=("journal","auth","suricata") if source=="all" else (source,)
    collectors={"journal":_journal,"auth":_auth,"suricata":_suricata}; events=[]; warnings=[]
    for name in selected:
        records,error=collectors[name](limit); events.extend(records)
        if error: warnings.append({"source":name,"error":error})
    events=events[-MAX_EVENTS:]
    return {"collector":"horus_local_read_only","collected_at":datetime.now(timezone.utc).isoformat(),"sources_requested":list(selected),"event_count":len(events),"events":events,"source_warnings":warnings,"execution_authorized":False,"limitations":["Coleta local somente leitura; fontes ausentes/permissões negadas são reportadas.","Não substitui SIEM, EDR, retenção centralizada ou monitoramento contínuo.","Horários auth.log/secure permanecem no texto bruto.","Redação de segredos é best-effort e exige revisão antes de compartilhamento."]}
