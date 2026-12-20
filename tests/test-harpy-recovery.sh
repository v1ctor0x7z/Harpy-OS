#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
CLI="$ROOT/config/includes.chroot/usr/bin/harpyctl"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
for command in systemctl journalctl findmnt lsblk efibootmgr; do
 cat > "$TMP/$command" <<'STUB'
#!/bin/sh
printf '%s %s\\n' "$(basename "$0")" "$*"
STUB
 chmod 0755 "$TMP/$command"
done
PATH="$TMP:$PATH" "$CLI" recovery > "$TMP/output"
grep -q 'systemctl --failed' "$TMP/output"
grep -q 'journalctl -b -p err..alert' "$TMP/output"
grep -q 'findmnt -n -o SOURCE,FSTYPE,OPTIONS /' "$TMP/output"
grep -q 'lsblk -f' "$TMP/output"
grep -q 'efibootmgr -v' "$TMP/output"
grep -q 'systemd.unit=rescue.target' "$TMP/output"
grep -q 'systemd.unit=emergency.target' "$TMP/output"
grep -q 'does not repair disks or change services' "$TMP/output"
echo "HARPY read-only recovery diagnostics test passed."
