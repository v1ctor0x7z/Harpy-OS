#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-memory.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-policy.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-agents.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-hive.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-investigative-context.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-response-plan.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-telemetry.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-incidents.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-threat-intel.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-attack-sigma.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-threat-hunt.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-hardware.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-forensics.py"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-horus-forensics-workbench.py"
for file in \
  "$ROOT/config/package-lists/harpy-horus.list.chroot" \
  "$ROOT/config/includes.chroot/etc/harpy/horus.toml" \
  "$ROOT/config/includes.chroot/usr/bin/horus" \
  "$ROOT/config/includes.chroot/usr/share/applications/horus-ai.desktop" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_core.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_memory.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_policy.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_agents.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_hive.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_investigative_context.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_response_plan.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_telemetry.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_incidents.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_threat_intel.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_attack_sigma.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_threat_hunt.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_hardware.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_forensics.py" \
  "$ROOT/horus/horus_forensics_workbench.py" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/horus_forensics_workbench.py" \
  "$ROOT/config/includes.chroot/usr/bin/horus-forensics" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/SOC_PLAYBOOKS.md" \
  "$ROOT/horus/SOC_PLAYBOOKS.md" \
  "$ROOT/horus/horus_policy.py" \
  "$ROOT/horus/horus_agents.py" \
  "$ROOT/horus/horus_hive.py" \
  "$ROOT/docs/HORUS-HIVE.md" \
  "$ROOT/docs/HORUS-AGENTS.md" \
  "$ROOT/docs/HORUS-POLICY.md" \
  "$ROOT/docs/HORUS-AI.md" \
  "$ROOT/docs/HORUS-ATTACK-SIGMA.md" \
  "$ROOT/docs/HORUS-THREAT-HUNT.md" \
  "$ROOT/docs/HORUS-INCIDENT-PRIORITY.md" \
  "$ROOT/config/includes.chroot/usr/lib/harpy/horus-ai/HORUS-INCIDENT-PRIORITY.md" \
  "$ROOT/docs/HORUS-MEMORY.md"; do
  test -s "$file" || { echo "Missing HORÚS file: $file" >&2; exit 1; }
done
grep -q 'Exec=/usr/bin/harpy-horus-chat' "$ROOT/config/includes.chroot/usr/share/applications/horus-ai.desktop"
grep -q 'provider = "none"' "$ROOT/config/includes.chroot/etc/harpy/horus.toml"
echo "HORÚS image integration checks passed."
