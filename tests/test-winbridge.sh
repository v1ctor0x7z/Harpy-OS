#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-winbridge.py"
test -s "$ROOT/winbridge/winbridge_core.py"
test -s "$ROOT/config/includes.chroot/usr/bin/winbridge"
test -s "$ROOT/config/includes.chroot/usr/lib/harpy/winbridge/winbridge_core.py"
test -s "$ROOT/config/package-lists/harpy-winbridge.list.chroot"
cmp -s "$ROOT/winbridge/winbridge_core.py" "$ROOT/config/includes.chroot/usr/lib/harpy/winbridge/winbridge_core.py"
python3 -m py_compile "$ROOT/config/includes.chroot/usr/bin/winbridge"
grep -q '^wine$' "$ROOT/config/package-lists/harpy-winbridge.list.chroot"
grep -q 'chmod 0755 /usr/bin/winbridge' "$ROOT/config/hooks/live/0100-harpy-core-setup.hook.chroot"
echo "WINBRIDGE image integration checks passed."
