#!/usr/bin/env bash
# Fixture tests for safe, deterministic Kconfig comparison.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TOOL="$ROOT/scripts/harpy-kernel-config-diff.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

cat > "$TMP/debian.config" <<'EOF'
CONFIG_MODULES=y
CONFIG_MODULE_SIG=y
# CONFIG_DEBUG_INFO is not set
CONFIG_OLD_OPTION=m
EOF

cat > "$TMP/harpy.config" <<'EOF'
CONFIG_MODULES=y
CONFIG_MODULE_SIG_FORCE=y
CONFIG_DEBUG_INFO=y
CONFIG_NEW_OPTION=m
EOF

out="$("$TOOL" "$TMP/debian.config" "$TMP/harpy.config")"
grep -q 'Added symbols:   2' <<<"$out"
grep -q 'Removed symbols: 1' <<<"$out"
grep -q 'Changed symbols: 2' <<<"$out"
grep -q 'CONFIG_NEW_OPTION=m' <<<"$out"
grep -q 'CONFIG_OLD_OPTION=m' <<<"$out"
grep -q 'CONFIG_MODULE_SIG=n -> FORCE=y' <<<"$out" && {
  echo "Unexpected malformed changed-symbol output." >&2
  exit 1
} || true
grep -q 'CONFIG_MODULE_SIG=y -> n' <<<"$out" && {
  echo "Unexpected malformed changed-symbol output." >&2
  exit 1
} || true
grep -q 'CONFIG_MODULE_SIG_FORCE=n -> y' <<<"$out"
grep -q 'CONFIG_DEBUG_INFO=n -> y' <<<"$out"

if "$TOOL" "$TMP/missing" "$TMP/harpy.config" >/dev/null 2>&1; then
  echo "Expected missing input to fail." >&2
  exit 1
fi

sh -n "$TOOL"
echo '[PASS] HARPY kernel config-diff fixture tests'
