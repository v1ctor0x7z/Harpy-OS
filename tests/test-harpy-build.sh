#!/usr/bin/env bash
# Guard the real ISO build path against privilege and artifact regressions.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/scripts/build-iso.sh"
WORKFLOW="$ROOT/.github/workflows/harpy-iso-build.yml"
DOCS="$ROOT/docs/BUILD.md"

for file in "$BUILD" "$WORKFLOW" "$DOCS"; do
    [[ -s "$file" ]] || { echo "Missing required build file: $file" >&2; exit 1; }
done

grep -q 'command -v sudo' "$BUILD"
grep -q 'sudo lb build' "$BUILD"
grep -q 'sudo chown -R --no-dereference' "$BUILD"
grep -q '! -L "$hook"' "$ROOT/scripts/configure-live-build.sh"
grep -q '30 \* 1024 \* 1024' "$BUILD"
grep -q 'sha256sum' "$BUILD"
grep -q 'timeout-minutes: 240' "$WORKFLOW"
grep -q -- '--privileged' "$WORKFLOW"
grep -q 'github.workspace' "$WORKFLOW"
grep -q '30 \* 1024 \* 1024' "$WORKFLOW"
grep -q 'actions/upload-artifact@v4' "$WORKFLOW"
grep -q '30 GiB' "$DOCS"
test -s "$ROOT/config/package-lists/harpy-arsenal-soc.list.chroot"
grep -qx 'suricata' "$ROOT/config/package-lists/harpy-arsenal-soc.list.chroot"
grep -q 'def main' "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal"
grep -q 'scan-file' "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal"
grep -q 'horus/horus_core.py' "$ROOT/scripts/configure-live-build.sh"
grep -q 'horus/SOC_PLAYBOOKS.md' "$ROOT/scripts/configure-live-build.sh"
test -s "$ROOT/config/package-lists/harpy-horus.list.chroot"
grep -qx 'python3' "$ROOT/config/package-lists/harpy-horus.list.chroot"
grep -qx 'python3-sympy' "$ROOT/config/package-lists/harpy-horus.list.chroot"
grep -q 'cp -a "$SOURCE_CONFIG/package-lists/\."' "$ROOT/scripts/configure-live-build.sh"

# Documentation must not contain literal escaped newlines that collapse checklist items.
if grep -Fq '\n- [x]' "$ROOT/docs/ROADMAP.md" "$ROOT/docs/STATUS.md" || \
   grep -Fq '\n- [ ]' "$ROOT/docs/ROADMAP.md" "$ROOT/docs/STATUS.md"; then
    echo "Malformed escaped newline found in project status documentation." >&2
    exit 1
fi

echo "HARPY ISO build-path checks passed."
