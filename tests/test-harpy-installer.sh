#!/usr/bin/env bash
# Static HARPY INSTALLER tests. Does not launch Calamares or touch disks.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
FAIL=0
pass() { printf '[PASS] %s\n' "$1"; }
bad() { printf '[FAIL] %s\n' "$1" >&2; FAIL=1; }

required=(
  "config/package-lists/harpy-installer.list.chroot"
  "config/includes.chroot/etc/calamares/settings.conf"
  "config/includes.chroot/etc/calamares/modules/partition.conf"
  "config/includes.chroot/etc/calamares/modules/unpackfs.conf"
  "config/includes.chroot/etc/calamares/modules/packages-remove-live.conf"
  "config/includes.chroot/etc/calamares/modules/fstab.conf"
  "config/includes.chroot/etc/calamares/modules/grubcfg.conf"
  "config/includes.chroot/etc/calamares/branding/harpy/branding.desc"
  "config/includes.chroot/usr/bin/harpy-installer"
  "config/includes.chroot/usr/share/applications/harpy-installer.desktop"
  "config/hooks/live/0200-harpy-installer-setup.hook.chroot"
  "docs/HARPY_INSTALLER.md"
  "docs/INSTALLER-TEST-PLAN.md"
)
for rel in "${required[@]}"; do
  if [[ -s "$ROOT/$rel" ]]; then pass "$rel exists"; else bad "$rel missing or empty"; fi
done

bash -n "$ROOT/config/includes.chroot/usr/bin/harpy-installer" && pass "installer launcher Bash syntax" || bad "installer launcher Bash syntax"
sh -n "$ROOT/config/hooks/live/0200-harpy-installer-setup.hook.chroot" && pass "installer hook POSIX shell syntax" || bad "installer hook POSIX shell syntax"

if command -v python3 >/dev/null 2>&1 && python3 -c 'import yaml' >/dev/null 2>&1; then
  python3 "$ROOT/tests/test-harpy-installer.py" && pass "Calamares YAML and installer integration" || bad "Calamares YAML and installer integration"
else
  printf '[INFO] PyYAML unavailable; full YAML validation is performed in GitHub Actions.\n'
fi

if (( FAIL != 0 )); then
  echo "HARPY INSTALLER static tests failed." >&2
  exit 1
fi
echo "HARPY INSTALLER static tests passed."
