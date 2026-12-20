#!/usr/bin/python3
"""Read-only hardware inventory and conservative local-model recommendations."""
from __future__ import annotations

import json
import os
import platform
import re
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

GIB = 1024 ** 3
OLLAMA_TAGS_URL = "http://127.0.0.1:11434/api/tags"


def _read_text(path: Path, limit: int = 200_000) -> str:
    try:
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            return handle.read(limit)
    except OSError:
        return ""


def _command(args: list[str], timeout: float = 2.0) -> str:
    """Run a fixed diagnostic utility without a shell; never accept user input."""
    try:
        result = subprocess.run(
            args, check=False, capture_output=True, text=True,
            timeout=timeout, env={**os.environ, "LC_ALL": "C"},
        )
        return result.stdout.strip() if result.returncode == 0 else ""
    except (OSError, subprocess.TimeoutExpired):
        return ""


def _gib(value: int | float | None) -> float | None:
    if value is None or value < 0:
        return None
    return round(value / GIB, 2)


def detect_cpu() -> dict[str, Any]:
    info = _read_text(Path("/proc/cpuinfo"))
    model = ""
    for line in info.splitlines():
        if line.lower().startswith(("model name", "hardware", "processor")) and ":" in line:
            candidate = line.split(":", 1)[1].strip()
            if candidate and not candidate.isdigit():
                model = candidate
                break
    try:
        logical = os.cpu_count() or 1
    except NotImplementedError:
        logical = 1
    physical = None
    try:
        pairs = set()
        current = {}
        for line in info.splitlines() + [""]:
            if not line.strip():
                if "physical id" in current and "core id" in current:
                    pairs.add((current["physical id"], current["core id"]))
                current = {}
            elif ":" in line:
                key, value = line.split(":", 1)
                if key.strip() in {"physical id", "core id"}:
                    current[key.strip()] = value.strip()
        physical = len(pairs) or None
    except Exception:
        pass
    return {"model": model or platform.processor() or "Não identificado",
            "logical_cores": logical, "physical_cores": physical}


def detect_memory() -> dict[str, Any]:
    values = {}
    for line in _read_text(Path("/proc/meminfo")).splitlines():
        match = re.match(r"^(MemTotal|MemAvailable):\s+(\d+)\s+kB", line)
        if match:
            values[match.group(1)] = int(match.group(2)) * 1024
    total = values.get("MemTotal")
    available = values.get("MemAvailable")
    return {"total_bytes": total, "available_bytes": available,
            "total_gib": _gib(total), "available_gib": _gib(available)}


def _nvidia_gpus() -> list[dict[str, Any]]:
    output = _command([
        "nvidia-smi", "--query-gpu=name,memory.total,memory.free",
        "--format=csv,noheader,nounits",
    ], timeout=3.0)
    devices = []
    for line in output.splitlines():
        parts = [part.strip() for part in line.split(",")]
        if len(parts) < 3:
            continue
        try:
            total, free = int(parts[1]) * 1024 ** 2, int(parts[2]) * 1024 ** 2
        except ValueError:
            continue
        devices.append({"name": parts[0], "vendor": "NVIDIA",
                        "vram_bytes": total, "vram_free_bytes": free,
                        "vram_gib": _gib(total), "vram_free_gib": _gib(free)})
    return devices


def detect_gpus() -> list[dict[str, Any]]:
    devices = _nvidia_gpus()
    if devices:
        return devices
    cards = sorted(Path("/sys/class/drm").glob("card[0-9]*"))
    for card in cards:
        device = card / "device"
        vendor_id = _read_text(device / "vendor", 100).strip().lower()
        if not vendor_id:
            continue
        vendor = {"0x10de": "NVIDIA", "0x1002": "AMD", "0x8086": "Intel"}.get(vendor_id, vendor_id)
        name = ""
        product_id = _read_text(device / "device", 100).strip()
        lspci = _command(["lspci", "-s", _read_text(card / "device" / "uevent", 2000).split("PCI_SLOT_NAME=", 1)[-1].splitlines()[0]]
                         ) if "PCI_SLOT_NAME=" in _read_text(card / "device" / "uevent", 2000) else ""
        if lspci:
            name = lspci.split(": ", 1)[-1]
        total_text = _read_text(device / "mem_info_vram_total", 100).strip()
        free_text = _read_text(device / "mem_info_vram_used", 100).strip()
        try:
            total = int(total_text) if total_text else None
            used = int(free_text) if free_text else 0
        except ValueError:
            total, used = None, 0
        if total is not None and total <= 0:
            total = None
        devices.append({
            "name": name or f"{vendor} GPU ({product_id or 'modelo não identificado'})",
            "vendor": vendor, "vram_bytes": total,
            "vram_free_bytes": max(0, total - used) if total is not None else None,
            "vram_gib": _gib(total),
            "vram_free_gib": _gib(max(0, total - used)) if total is not None else None,
        })
    return devices


def detect_disk() -> dict[str, Any]:
    try:
        usage = shutil.disk_usage("/")
        return {"mount": "/", "total_bytes": usage.total, "free_bytes": usage.free,
                "total_gib": _gib(usage.total), "free_gib": _gib(usage.free)}
    except OSError:
        return {"mount": "/", "total_bytes": None, "free_bytes": None,
                "total_gib": None, "free_gib": None}


def detect_ollama() -> dict[str, Any]:
    try:
        request = urllib.request.Request(OLLAMA_TAGS_URL, headers={"Accept": "application/json"})
        with urllib.request.urlopen(request, timeout=1.5) as response:
            data = json.loads(response.read(500_000).decode("utf-8"))
        models = [item.get("name", "") for item in data.get("models", [])
                  if isinstance(item, dict) and item.get("name")]
        return {"installed": shutil.which("ollama") is not None,
                "running": True, "endpoint": "127.0.0.1:11434",
                "models": models}
    except (OSError, ValueError, urllib.error.URLError, TimeoutError):
        return {"installed": shutil.which("ollama") is not None,
                "running": False, "endpoint": "127.0.0.1:11434", "models": []}


def recommend_profile(memory: dict[str, Any], gpus: list[dict[str, Any]]) -> dict[str, Any]:
    ram = memory.get("total_gib") or 0
    vram_values = [gpu.get("vram_gib") for gpu in gpus if gpu.get("vram_gib")]
    vram = max(vram_values, default=0)
    if vram >= 20 and ram >= 32:
        name, label, model_class = "advanced", "Avançado", "até 30B quantizado (dependente do runtime)"
        reason = "GPU com VRAM ampla e RAM suficiente; valide o consumo real do modelo."
    elif vram >= 8 and ram >= 16:
        name, label, model_class = "balanced_gpu", "Equilibrado com GPU", "até 8B quantizado"
        reason = "Aceleração por GPU disponível; limite a escolha à VRAM livre."
    elif ram >= 32:
        name, label, model_class = "balanced_cpu", "Equilibrado em CPU", "até 8B quantizado (inferência mais lenta)"
        reason = "RAM permite modelos compactos sem depender de VRAM dedicada."
    elif ram >= 16:
        name, label, model_class = "economical", "Econômico", "até 3B–4B quantizado"
        reason = "Priorize modelos pequenos para preservar memória do sistema."
    elif ram >= 8:
        name, label, model_class = "light", "Leve", "1B–3B quantizado"
        reason = "Memória limitada; use contexto curto e modelos pequenos."
    else:
        name, label, model_class = "minimal", "Mínimo", "modelo remoto opcional ou modelo local muito pequeno"
        reason = "RAM insuficiente para recomendar com segurança um modelo local de uso geral."
    if vram and vram < 8:
        model_class += "; VRAM baixa, considere execução em CPU"
    return {"id": name, "label": label, "model_class": model_class,
            "reason": reason, "detected_ram_gib": ram,
            "largest_detected_vram_gib": vram}


def hardware_report() -> dict[str, Any]:
    cpu = detect_cpu()
    memory = detect_memory()
    gpus = detect_gpus()
    disk = detect_disk()
    ollama = detect_ollama()
    profile = recommend_profile(memory, gpus)
    return {
        "schema_version": 1,
        "system": {"os": platform.platform(), "architecture": platform.machine()},
        "cpu": cpu, "memory": memory, "gpus": gpus, "disk": disk,
        "ollama": ollama, "recommendation": profile,
        "notes": [
            "Detecção somente de leitura; nenhum pacote ou modelo foi instalado.",
            "Estimativas são conservadoras. Confirme VRAM livre, quantização e contexto antes de baixar um modelo.",
            "Nenhum dado de hardware é enviado para serviços online por este módulo.",
        ],
    }


if __name__ == "__main__":
    print(json.dumps(hardware_report(), ensure_ascii=False, indent=2))
