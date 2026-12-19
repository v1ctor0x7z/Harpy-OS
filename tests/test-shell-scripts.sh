#!/usr/bin/env bash
# Static syntax check for project shell scripts. Does not execute them.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
command -v bash >/dev/null 2>&1 || { echo "bash is required" >&2; exit 1; }

count=0
while IFS= read -r -d '' file; do
  bash -n "$file"
  printf '[PASS] %s\n' "${file#"$ROOT"/}"
  count=$((count + 1))
done < <(find "$ROOT/scripts" "$ROOT/tests" -type f -name '*.sh' -print0)

echo "Validated $count shell script(s)."
