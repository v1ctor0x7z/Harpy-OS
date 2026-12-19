#!/usr/bin/env bash
# Read-only HARPY CORE health report. Intended for a systemd oneshot unit.
set -u

log() { printf 'HARPY-CORE: %s\n' "$*"; }

unit_state() {
    local unit="$1" state
    if ! command -v systemctl >/dev/null 2>&1; then
        log "INFO: systemctl is unavailable; cannot inspect $unit"
        return 0
    fi
    state="$(systemctl is-active "$unit" 2>/dev/null || true)"
    if [[ "$state" == "active" ]]; then
        log "OK: $unit is active"
    else
        log "WARN: $unit state is ${state:-unknown}"
    fi
}

log "Starting read-only health report"
log "Host: $(hostname 2>/dev/null || printf unknown)"
log "Kernel: $(uname -r 2>/dev/null || printf unknown)"
unit_state NetworkManager.service
unit_state nftables.service
unit_state apparmor.service
unit_state auditd.service

if command -v findmnt >/dev/null 2>&1; then
    log "Root filesystem: $(findmnt -n -o FSTYPE,OPTIONS / 2>/dev/null || printf unavailable)"
fi
if command -v df >/dev/null 2>&1; then
    log "Root capacity: $(df -hP / 2>/dev/null | awk 'NR==2 {print $5 " used"}' || true)"
fi
if [[ -r /proc/meminfo ]]; then
    log "Memory: $(awk '/MemTotal:/ {printf "%.0f MiB total", $2/1024}' /proc/meminfo)"
fi
log "Health report complete; no system settings were changed."
