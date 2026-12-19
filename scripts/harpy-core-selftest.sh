#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
echo "HARPY CORE self-test"
bash "$ROOT/tests/test-shell-scripts.sh"
bash "$ROOT/tests/test-harpy-core.sh"
bash "$ROOT/tests/test-harpy-installer.sh"
echo "Self-test complete. No system changes were made."
