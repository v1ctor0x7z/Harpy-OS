#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-chatgpt-plan.py"
python3 -m py_compile "$ROOT/horus/chatgpt_plan.py" "$ROOT/horus/horus_core.py"
for file in \
  "$ROOT/config/package-lists/harpy-horus.list.chroot" \
  "$ROOT/config/includes.chroot/etc/harpy/horus.toml" \
  "$ROOT/config/includes.chroot/usr/bin/horus" \
  "$ROOT/config/includes.chroot/usr/share/applications/horus-ai.desktop" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_core.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/chatgpt_plan.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/SOC_PLAYBOOKS.md" \
  "$ROOT/horus/SOC_PLAYBOOKS.md" \
  "$ROOT/horus/chatgpt_plan.py" \
  "$ROOT/docs/HORUS-AI.md" \
  "$ROOT/docs/CHATGPT-PLAN-INTEGRATION.md"; do
  test -s "$file" || { echo "Missing HORÚS file: $file" >&2; exit 1; }
done
grep -q 'Exec=x-terminal-emulator -e /usr/bin/horus chat' "$ROOT/config/includes.chroot/usr/share/applications/horus-ai.desktop"
grep -q 'provider = "none"' "$ROOT/config/includes.chroot/etc/harpy/horus.toml"
grep -q 'chatgpt-plan' "$ROOT/horus/horus_core.py"
echo "HORÚS image integration checks passed."
