#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHONDONTWRITEBYTECODE=1 python3 "$ROOT/tests/test-winbridge.py"
python3 -m py_compile "$ROOT/winbridge/winbridge_core.py"
echo "WINBRIDGE source tests passed."
