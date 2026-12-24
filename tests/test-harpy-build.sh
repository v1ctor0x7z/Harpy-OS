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
grep -q 'tests/test-antspy.py' "$WORKFLOW"
grep -q 'tests/test-hpm.py' "$WORKFLOW"
grep -q '30 GiB' "$DOCS"
grep -q 'harpy-arsenal-soc.list.chroot' "$ROOT/config/package-lists/harpy-arsenal-soc.list.chroot"
grep -q 'harpy-arsenal' "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal"
grep -q 'horus/horus_core.py' "$ROOT/scripts/configure-live-build.sh"
grep -q 'horus/SOC_PLAYBOOKS.md' "$ROOT/scripts/configure-live-build.sh"
grep -q 'harpy-horus.list.chroot' "$ROOT/config/package-lists/harpy-horus.list.chroot"
test -s "$ROOT/config/includes.chroot/usr/bin/antspy"
test -s "$ROOT/config/includes.chroot/usr/lib/harpy/antspy/antspy.py"
test -s "$ROOT/antspy/antspy.py"
test -s "$ROOT/config/includes.chroot/usr/bin/hpm"
test -s "$ROOT/config/includes.chroot/usr/lib/harpy/hpm/hpm.py"
test -s "$ROOT/hpm/hpm.py"
grep -q 'HPM_LAUNCHER' "$ROOT/scripts/configure-live-build.sh"
grep -q 'chmod 0755 "$HPM_LAUNCHER"' "$ROOT/scripts/configure-live-build.sh"
test -s "$ROOT/winbridge/winbridge.py"
test -s "$ROOT/config/includes.chroot/usr/bin/harpy-winbridge"
grep -q "harpy-winbridge" "$ROOT/scripts/configure-live-build.sh"
grep -q 'ANTSPY_LAUNCHER' "$ROOT/scripts/configure-live-build.sh"
grep -q 'chmod 0755 "$ANTSPY_LAUNCHER"' "$ROOT/scripts/configure-live-build.sh"

echo "HARPY ISO build-path checks passed."
