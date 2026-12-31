#!/usr/bin/env bash
# Source and isolated fixture checks. No network, disk installation or VM required.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
export PYTHONDONTWRITEBYTECODE=1
echo "HARPY CORE self-test"
for suite in shell-scripts harpy-core harpy-installer harpy-build build-iso-workspace harpy-hde harpy-arsenal horus; do
    bash "tests/test-$suite.sh"
done
python3 tests/test-antspy.py
python3 tests/test-hpm.py
python3 tests/test-core-runtime.py
if command -v systemd-analyze >/dev/null; then
    systemd-analyze verify config/includes.chroot/usr/lib/systemd/system/harpy-*
else
    echo "[SKIP] systemd-analyze not available"
fi
echo "Source self-test complete. Run the separate ISO and VM checks before use."
