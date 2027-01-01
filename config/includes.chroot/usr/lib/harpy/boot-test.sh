#!/bin/bash
# No login, command input or host disk. Only a fixed test VM gets this output.
set -euo pipefail
grep -Fxq HARPY-Core-Test /sys/class/dmi/id/product_name
test -r /run/live/medium/live/filesystem.squashfs
exec >/dev/ttyS0 2>&1
trap 'echo HARPY_BOOT_FAILED' ERR
echo HARPY_BOOT_STARTED
for attempt in {1..30}; do
    if [[ -n "$(ip -4 route show default)" ]] && systemctl is-active --quiet lightdm.service; then
        break
    fi
    sleep 2
done
systemctl is-active --quiet lightdm.service

# Snapshot systemd state before invoking the DynamicUser health service.
echo HARPY_SYSTEMD_ROOT_BASELINE
for unit in NetworkManager.service nftables.service apparmor.service auditd.service \
    systemd-timesyncd.service harpy-core-health.timer; do
    if state="$(systemctl show --no-pager \
        --property=Id,LoadState,ActiveState,SubState,UnitFileState "$unit" 2>&1)"; then
        while IFS= read -r line; do
            printf 'ROOT_SYSTEMD_STATE %s %s\n' "$unit" "$line"
        done <<< "$state"
    else
        rc=$?
        printf 'ROOT_SYSTEMD_STATE_ERROR unit=%s exit=%s detail=%s\n' "$unit" "$rc" "$state"
    fi
done
for socket in /run/dbus/system_bus_socket /run/systemd/private; do
    if [[ -S "$socket" ]]; then
        printf 'ROOT_SYSTEMD_SOCKET present %s\n' "$socket"
    else
        printf 'ROOT_SYSTEMD_SOCKET absent %s\n' "$socket"
    fi
done

# Preserve the failure reason in serial evidence instead of emitting only a marker.
if ! systemctl start harpy-core-health.service; then
    trap - ERR
    echo "HARPY_HEALTH_SERVICE_STATUS"
    systemctl --no-pager --full status harpy-core-health.service || true
    echo "HARPY_HEALTH_SERVICE_JOURNAL"
    journalctl -b -u harpy-core-health.service --no-pager -n 100 || true
    echo "HARPY_ROOT_SYSTEMD_STATE"
    for unit in NetworkManager.service nftables.service apparmor.service auditd.service \
        systemd-timesyncd.service harpy-core-health.timer; do
        state="$(systemctl is-active "$unit" 2>&1 || true)"
        printf 'HARPY_ROOT_UNIT_STATE %s %s\n' "$unit" "$state"
    done
    enabled="$(systemctl is-enabled harpy-core-health.timer 2>&1 || true)"
    printf 'HARPY_ROOT_TIMER_ENABLED %s\n' "$enabled"
    apparmor_kernel="$(cat /sys/module/apparmor/parameters/enabled 2>/dev/null || echo unavailable)"
    printf 'HARPY_APPARMOR_KERNEL_ENABLED %s\n' "$apparmor_kernel"
    apparmor_enforced="$(aa-status --enforced 2>&1 || true)"
    printf 'HARPY_APPARMOR_ENFORCED %s\n' "$apparmor_enforced"
    echo "HARPY_ROOT_VERIFY_COMPARISON"
    /usr/bin/harpyctl verify --json || true
    echo HARPY_BOOT_FAILED
    exit 1
fi

report="$(/usr/bin/harpyctl verify --json)" || {
    trap - ERR
    printf '%s\n' "$report"
    echo HARPY_BOOT_FAILED
    exit 1
}
printf 'HARPY_BOOT_REPORT %s\n' "$report"
