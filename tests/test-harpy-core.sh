#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
fail=0
pass() { printf '[PASS] %s\n' "$1"; }
bad() { printf '[FAIL] %s\n' "$1" >&2; fail=1; }

required=(
  "config/package-lists/harpy-core.list.chroot"
  "config/includes.chroot/etc/harpy/release"
  "config/includes.chroot/etc/nftables.conf"
  "config/includes.chroot/etc/sysctl.d/70-harpy-baseline.conf"
  "config/includes.chroot/etc/audit/rules.d/70-harpy-baseline.rules"
  "config/includes.chroot/usr/bin/harpyctl"
  "config/includes.chroot/usr/lib/harpy/harpy-core-health.sh"
  "config/includes.chroot/usr/lib/systemd/system/harpy-core-health.service"
  "config/includes.chroot/usr/lib/systemd/system/harpy-core-health.timer"
  "scripts/configure-live-build.sh"
)
for rel in "${required[@]}"; do
  if [[ -s "$ROOT/$rel" ]]; then pass "$rel exists"; else bad "$rel missing or empty"; fi
done

while IFS= read -r -d '' file; do
  if bash -n "$file"; then pass "bash syntax: ${file#"$ROOT"/}"; else bad "bash syntax: ${file#"$ROOT"/}"; fi
done < <(find "$ROOT/scripts" "$ROOT/tests" "$ROOT/config/includes.chroot/usr" -type f \( -name '*.sh' -o -path '*/usr/bin/harpyctl' \) -print0)

grep -q 'policy drop' "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "firewall has default-deny input/forward policy" || bad "firewall default-deny policy missing"
grep -q 'policy accept' "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "firewall preserves outbound connectivity" || bad "firewall outbound policy missing"
grep -q 'NoNewPrivileges=yes' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.service" && pass "health service has NoNewPrivileges" || bad "health service privilege sandbox missing"
grep -q 'OnUnitActiveSec=6h' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.timer" && pass "health timer repeats every six hours" || bad "health timer interval missing"
! grep -Eq '^-e[[:space:]]+2$' "$ROOT/config/includes.chroot/etc/audit/rules.d/70-harpy-baseline.rules" && pass "audit rules remain editable" || bad "immutable audit flag unexpectedly enabled"

if command -v nft >/dev/null 2>&1 && [[ "$(id -u)" -eq 0 ]]; then
  nft --check --file "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "nftables syntax checked" || bad "nftables syntax check failed"
else
  printf '[INFO] nftables parser check is delegated to the Debian CI job.\n'
fi
if (( fail != 0 )); then echo "HARPY CORE checks failed." >&2; exit 1; fi
echo "HARPY CORE static checks passed."
