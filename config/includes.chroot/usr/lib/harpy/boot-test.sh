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

# Preserve the failure reason in serial evidence instead of emitting only a marker.
if ! systemctl start harpy-core-health.service; then
    trap - ERR
    echo "HARPY_HEALTH_SERVICE_STATUS"
    systemctl --no-pager --full status harpy-core-health.service || true
    echo "HARPY_HEALTH_SERVICE_JOURNAL"
    journalctl -b -u harpy-core-health.service --no-pager -n 100 || true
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
