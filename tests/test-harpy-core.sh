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
  "tests/test-harpy-core-health.sh"
  "config/includes.chroot/etc/default/locale"
  "config/includes.chroot/etc/default/keyboard"
  "config/includes.chroot/etc/locale.gen"
  "config/hooks/live/0100-harpy-core-setup.hook.chroot"
  "scripts/configure-live-build.sh"
)
grep -qx "python3" "$ROOT/config/package-lists/harpy-core.list.chroot" || { echo "Python 3 runtime is required by HPM and ANTSPY." >&2; exit 1; }

for rel in "${required[@]}"; do
  if [[ -s "$ROOT/$rel" ]]; then pass "$rel exists"; else bad "$rel missing or empty"; fi
done

while IFS= read -r -d '' file; do
  if bash -n "$file"; then pass "bash syntax: ${file#"$ROOT"/}"; else bad "bash syntax: ${file#"$ROOT"/}"; fi
done < <(find "$ROOT/scripts" "$ROOT/tests" "$ROOT/config/includes.chroot/usr" -type f \( -name '*.sh' -o -path '*/usr/bin/harpyctl' \) -print0)

sh -n "$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot" && pass "POSIX shell syntax: core live-build hook" || bad "POSIX shell syntax: core live-build hook"
[[ -x "$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot" ]] && pass "live-build hook is executable" || bad "live-build hook is not executable"
grep -q -- '--uefi-secure-boot enable' "$ROOT/scripts/configure-live-build.sh" && pass "Secure Boot build option is configured" || bad "Secure Boot build option missing"
grep -q -- '--firmware-binary true' "$ROOT/scripts/configure-live-build.sh" && pass "firmware included in binary image configuration" || bad "firmware binary inclusion missing"
grep -q 'SOURCE_HOOKS/.' "$ROOT/scripts/configure-live-build.sh" && pass "live-build hooks are staged" || bad "live-build hooks are not staged"

grep -q -- '--binary-image iso-hybrid' "$ROOT/scripts/configure-live-build.sh" && pass "live-build uses supported binary-image option" || bad "live-build binary-image option is invalid"
grep -q -- '--architecture amd64' "$ROOT/scripts/configure-live-build.sh" && pass "live-build uses supported architecture option" || bad "live-build architecture option is invalid"
grep -q -- '--debian-installer none' "$ROOT/scripts/configure-live-build.sh" && pass "live-build correctly disables Debian Installer" || bad "live-build Debian Installer setting is invalid"
! grep -Eq -- '--binary-images|--architectures|--debian-installer false' "$ROOT/scripts/configure-live-build.sh" && pass "no obsolete live-build option spellings" || bad "obsolete live-build options found"

grep -q 'policy drop' "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "firewall has default-deny input/forward policy" || bad "firewall default-deny policy missing"
grep -q 'policy accept' "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "firewall preserves outbound connectivity" || bad "firewall outbound policy missing"
grep -q 'NoNewPrivileges=yes' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.service" && pass "health service has NoNewPrivileges" || bad "health service privilege sandbox missing"
HEALTH_UNIT="$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.service"
grep -qx 'DynamicUser=yes' "$HEALTH_UNIT" && pass "health reporter uses a transient unprivileged identity" || bad "health reporter must use DynamicUser"
grep -qx 'ProtectSystem=strict' "$HEALTH_UNIT" && pass "health reporter filesystem is read-only" || bad "health reporter filesystem sandbox missing"
grep -qx 'ProtectProc=invisible' "$HEALTH_UNIT" && pass "health reporter cannot inspect other users' processes" || bad "health reporter process visibility restriction missing"
grep -qx 'PrivateDevices=yes' "$HEALTH_UNIT" && pass "health reporter has private devices" || bad "health reporter device isolation missing"
grep -qx 'CapabilityBoundingSet=' "$HEALTH_UNIT" && pass "health reporter has no Linux capabilities" || bad "health reporter capability set is not empty"
grep -qx 'RestrictAddressFamilies=AF_UNIX' "$HEALTH_UNIT" && pass "health reporter is restricted to local sockets" || bad "health reporter network family restriction missing"
grep -qx 'MemoryDenyWriteExecute=yes' "$HEALTH_UNIT" && pass "health reporter denies writable executable memory" || bad "health reporter W^X restriction missing"
grep -q 'OnUnitActiveSec=6h' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.timer" && pass "health timer repeats every six hours" || bad "health timer interval missing"
! grep -Eq '^-e[[:space:]]+2$' "$ROOT/config/includes.chroot/etc/audit/rules.d/70-harpy-baseline.rules" && pass "audit rules remain editable" || bad "immutable audit flag unexpectedly enabled"

LOCALE_HOOK="$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
LOCALE_GEN_LINE="$(grep -nE '^[[:space:]]*LC_ALL=C locale-gen([[:space:]]|$)' "$LOCALE_HOOK" | head -n1 | cut -d: -f1 || true)"
UPDATE_LOCALE_LINE="$(grep -nE '^[[:space:]]*LC_ALL=C update-locale([[:space:]]|$)' "$LOCALE_HOOK" | head -n1 | cut -d: -f1 || true)"
if [[ -n "$LOCALE_GEN_LINE" && -n "$UPDATE_LOCALE_LINE" && "$LOCALE_GEN_LINE" -lt "$UPDATE_LOCALE_LINE" ]]; then
  pass "UTF-8 locale is generated before update-locale"
else
  bad "locale generation must precede update-locale"
fi
grep -qF "pt_BR.UTF-8 UTF-8" "$ROOT/config/includes.chroot/etc/locale.gen" && pass "Brazilian Portuguese locale is enabled" || bad "pt_BR.UTF-8 is not enabled in locale.gen"
grep -qx "locales" "$ROOT/config/package-lists/harpy-core.list.chroot" && pass "Debian locales package is included" || bad "Debian locales package is missing"

if command -v nft >/dev/null 2>&1 && [[ "$(id -u)" -eq 0 ]]; then
  nft --check --file "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "nftables syntax checked" || bad "nftables syntax check failed"
else
  printf '[INFO] nftables parser check is delegated to the Debian CI job.\n'
fi
if bash "$ROOT/tests/test-harpy-core-health.sh"; then pass "health report behavior tests"; else bad "health report behavior tests"; fi

if (( fail != 0 )); then echo "HARPY CORE checks failed." >&2; exit 1; fi
echo "HARPY CORE static checks passed."
