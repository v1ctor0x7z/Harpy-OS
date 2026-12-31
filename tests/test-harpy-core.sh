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
grep -Fqx "destroy table inet harpy_filter" "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "firewall replaces only the HARPY-owned table" || bad "HARPY table-scoped firewall reload missing"
! grep -Fq "flush ruleset" "$ROOT/config/includes.chroot/etc/nftables.conf" && pass "firewall preserves tables owned by other services" || bad "global nftables ruleset flush found"
grep -q 'NoNewPrivileges=yes' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.service" && pass "health service has NoNewPrivileges" || bad "health service privilege sandbox missing"
HEALTH_UNIT="$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.service"
for directive in \
  'DynamicUser=yes' \
  'CapabilityBoundingSet=' \
  'PrivateDevices=yes' \
  'ProtectSystem=strict' \
  'ProtectHome=yes' \
  'ProtectProc=invisible' \
  'ProtectKernelLogs=yes' \
  'ProtectClock=yes' \
  'ProtectHostname=yes' \
  'RestrictRealtime=yes' \
  'RestrictNamespaces=yes' \
  'MemoryDenyWriteExecute=yes' \
  'RestrictAddressFamilies=AF_UNIX' \
  'SystemCallArchitectures=native' \
  'UMask=0077' \
  'RemoveIPC=yes'; do
  grep -Fqx "$directive" "$HEALTH_UNIT" && pass "health service sandbox: $directive" || bad "health service sandbox missing: $directive"
done
! grep -Eq '^[[:space:]]*(User|Group)=rootgrep -q 'OnUnitActiveSec=6h' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.timer" && pass "health timer repeats every six hours" || bad "health timer interval missing"
! grep -Eq '^-e[[:space:]]+2$' "$ROOT/config/includes.chroot/etc/audit/rules.d/70-harpy-baseline.rules" && pass "audit rules remain editable" || bad "immutable audit flag unexpectedly enabled"

LOCALE_HOOK="$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
if awk '/^LC_ALL=C locale-gen$/ { gen=NR } /^LC_ALL=C update-locale / { upd=NR } END { exit !(gen && upd && gen < upd) }' "$LOCALE_HOOK"; then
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
if (( fail != 0 )); then echo "HARPY CORE checks failed." >&2; exit 1; fi
echo "HARPY CORE static checks passed."
 "$HEALTH_UNIT" && pass "health reporter does not run as root" || bad "health reporter root identity found"
grep -q 'OnUnitActiveSec=6h' "$ROOT/config/includes.chroot/usr/lib/systemd/system/harpy-core-health.timer" && pass "health timer repeats every six hours" || bad "health timer interval missing"
! grep -Eq '^-e[[:space:]]+2$' "$ROOT/config/includes.chroot/etc/audit/rules.d/70-harpy-baseline.rules" && pass "audit rules remain editable" || bad "immutable audit flag unexpectedly enabled"

LOCALE_HOOK="$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
if awk '/^LC_ALL=C locale-gen$/ { gen=NR } /^LC_ALL=C update-locale / { upd=NR } END { exit !(gen && upd && gen < upd) }' "$LOCALE_HOOK"; then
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
if (( fail != 0 )); then echo "HARPY CORE checks failed." >&2; exit 1; fi
echo "HARPY CORE static checks passed."
