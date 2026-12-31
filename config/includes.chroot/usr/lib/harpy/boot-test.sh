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

# Record the system manager's root-visible state before entering the sandbox.
# This lets the serial report distinguish inactive units from inaccessible
# systemd/D-Bus queries performed by the DynamicUser health service.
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

# Exercise the sandboxed unit itself after the boot transaction finishes.
systemctl start harpy-core-health.service
report="$(/usr/bin/harpyctl verify --json)" || { echo "$report"; echo HARPY_BOOT_FAILED; exit 1; }
printf 'HARPY_BOOT_REPORT %s\n' "$report"
