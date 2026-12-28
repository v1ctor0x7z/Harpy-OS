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
# Exercise the sandboxed unit itself after the boot transaction finishes.
systemctl start harpy-core-health.service
report="$(/usr/bin/harpyctl verify --json)" || { echo "$report"; echo HARPY_BOOT_FAILED; exit 1; }
printf 'HARPY_BOOT_REPORT %s\n' "$report"
