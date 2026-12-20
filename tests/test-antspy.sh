#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-antspy.py"
for file in \
  "$ROOT/antspy/antspy_core.py" \
  "$ROOT/config/includes.chroot/usr/bin/antspy" \
  "$ROOT/config/includes.chroot/usr/bin/antspy-gui" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/antspy/antspy_core.py" \
  "$ROOT/config/includes.chroot/usr/share/applications/antspy.desktop" \
  "$ROOT/config/package-lists/harpy-antspy.list.chroot" \
  "$ROOT/docs/ANTSPY.md"; do
  test -s "$file" || { echo "Missing ANTSPY file: $file" >&2; exit 1; }
done
grep -q 'Exec=/usr/bin/antspy-gui' "$ROOT/config/includes.chroot/usr/share/applications/antspy.desktop"
grep -q '^zenity
grep -q 'chmod 0755 /usr/bin/antspy' "$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
grep -q 'chmod 0755 /usr/bin/antspy-gui' "$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
echo "ANTSPY image integration checks passed."
 "$ROOT/config/package-lists/harpy-antspy.list.chroot"
sh -n "$ROOT/config/includes.chroot/usr/bin/antspy-gui"
grep -q 'chmod 0755 /usr/bin/antspy' "$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
echo "ANTSPY image integration checks passed."
