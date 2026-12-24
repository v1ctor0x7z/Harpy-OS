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
grep -q 'realpath' "$WORKFLOW"
grep -q -- '--volume "$WORKSPACE:/workspace:rw"' "$WORKFLOW"
grep -q 'test -d /workspace/.git' "$WORKFLOW"
grep -q 'docker run --rm --volume "$WORKSPACE:/workspace:ro" debian:trixie bash' "$WORKFLOW"
grep -q 'docker run --rm --privileged -e DEBIAN_FRONTEND=noninteractive --volume "$WORKSPACE:/workspace:rw" -w /workspace debian:trixie bash' "$WORKFLOW"
grep -q 'iso-build-container.log' "$WORKFLOW"
grep -q 'chown "$BUILD_UID:$BUILD_GID" /workspace/logs' "$WORKFLOW"
grep -q '30 GiB' "$DOCS"
test -s "$ROOT/config/package-lists/harpy-arsenal-soc.list.chroot"
grep -qx 'suricata' "$ROOT/config/package-lists/harpy-arsenal-soc.list.chroot"
grep -q 'HARPY SECURITY ARSENAL' "$ROOT/config/includes.chroot/usr/bin/harpy-arsenal"
test -s "$ROOT/antspy/antspy.py"
test -s "$ROOT/hpm/hpm.py"
test -s "$ROOT/config/includes.chroot/usr/bin/antspy"
test -s "$ROOT/config/includes.chroot/usr/bin/hpm"
grep -q 'for launcher in antspy hpm harpy-arsenal' "$ROOT/scripts/configure-live-build.sh"
grep -q 'chmod 0755 "$path"' "$ROOT/scripts/configure-live-build.sh"
grep -qx 'python3' "$ROOT/config/package-lists/harpy-core.list.chroot"
grep -q 'horus/horus_core.py' "$ROOT/scripts/configure-live-build.sh"
grep -q 'horus/SOC_PLAYBOOKS.md' "$ROOT/scripts/configure-live-build.sh"
test -s "$ROOT/config/package-lists/harpy-horus.list.chroot"
grep -qx 'python3-sympy' "$ROOT/config/package-lists/harpy-horus.list.chroot"

echo "HARPY ISO build-path checks passed."
