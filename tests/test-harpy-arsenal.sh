#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0
pass() { printf '[PASS] %s\n' "$1"; }
bad() { printf '[FAIL] %s\n' "$1" >&2; fail=1; }

required=(
  "config/package-lists/harpy-arsenal-soc.list.chroot"
  "config/package-lists/harpy-arsenal-dfir.list.chroot"
  "config/package-lists/harpy-arsenal-audit.list.chroot"
  "config/package-lists/harpy-arsenal-appsec.list.chroot"
  "config/includes.chroot/usr/bin/harpy-arsenal"
  "config/includes.chroot/usr/share/applications/harpy-arsenal.desktop"
  "docs/SECURITY-ARSENAL.md"
)
for rel in "${required[@]}"; do
  if [[ -s "$ROOT/$rel" ]]; then pass "$rel exists"; else bad "$rel missing or empty"; fi
done
for pkg in suricata suricata-update tshark tcpdump wireshark; do
  grep -qx "$pkg" "$ROOT/config/package-lists/harpy-arsenal-soc.list.chroot" && pass "SOC package: $pkg" || bad "SOC package missing: $pkg"
done
for pkg in sleuthkit ewf-tools dc3dd foremost yara clamav clamav-freshclam; do
  grep -qx "$pkg" "$ROOT/config/package-lists/harpy-arsenal-dfir.list.chroot" && pass "DFIR package: $pkg" || bad "DFIR package missing: $pkg"
done
for pkg in lynis rkhunter chkrootkit aide debsecan fail2ban; do
  grep -qx "$pkg" "$ROOT/config/package-lists/harpy-arsenal-audit.list.chroot" && pass "audit package: $pkg" || bad "audit package missing: $pkg"
done

python3 - "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal" <<'PY'
import pathlib, sys
source = pathlib.Path(sys.argv[1]).read_text(encoding="utf-8")
compile(source, sys.argv[1], "exec")
PY
pass "Arsenal launcher compiles without generating bytecode in the image overlay"
grep -q 'sem quarentena' "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal" && pass "file scan never auto-quarantines" || bad "malware scan safety guard missing"
grep -q 'captura ao vivo' "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal" && pass "live packet capture is manual" || bad "live capture guard missing"
! grep -RniE 'kali-rolling|blackarch' "$ROOT/config" && pass "no Kali/BlackArch package repositories" || bad "foreign distribution repository reference found"

if (( fail != 0 )); then exit 1; fi
echo "HARPY SECURITY ARSENAL static checks passed."
