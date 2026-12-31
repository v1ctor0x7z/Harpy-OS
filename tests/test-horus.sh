#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus.py"
for pair in \
  "horus/horus_core.py config/includes.chroot/usr/lib/harpy/horus-ai/horus_core.py" \
  "horus/SOC_PLAYBOOKS.md config/includes.chroot/usr/lib/harpy/horus-ai/SOC_PLAYBOOKS.md"; do
  read -r source overlay <<< "$pair"
  cmp -s "$ROOT/$source" "$ROOT/$overlay" || {
    echo "HORÚS source/ISO overlay drift: $source != $overlay" >&2
    exit 1
  }
done
for file in \
  "$ROOT/config/package-lists/harpy-horus.list.chroot" \
  "$ROOT/config/includes.chroot/etc/harpy/horus.toml" \
  "$ROOT/config/includes.chroot/usr/bin/horus" \
  "$ROOT/config/includes.chroot/usr/share/applications/horus-ai.desktop" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_core.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/SOC_PLAYBOOKS.md" \
  "$ROOT/horus/SOC_PLAYBOOKS.md" \
  "$ROOT/docs/HORUS-AI.md"; do
  test -s "$file" || { echo "Missing HORÚS file: $file" >&2; exit 1; }
done
grep -q 'Exec=x-terminal-emulator -e /usr/bin/horus chat' "$ROOT/config/includes.chroot/usr/share/applications/horus-ai.desktop"
grep -q 'provider = "none"' "$ROOT/config/includes.chroot/etc/harpy/horus.toml"
echo "HORÚS image integration checks passed."
