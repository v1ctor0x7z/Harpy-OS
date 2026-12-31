#!/usr/bin/env bash
# Exercise build-iso.sh's workspace guard without running live-build or touching host disks.
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
FAKE_ROOT="$TMP/repo"
FAKE_BIN="$TMP/bin"
mkdir -p "$FAKE_ROOT/scripts" "$FAKE_ROOT/build/config/package-lists" \
    "$FAKE_ROOT/build/.build/config" "$FAKE_ROOT/logs" "$FAKE_BIN"
cp "$ROOT/scripts/build-iso.sh" "$FAKE_ROOT/scripts/build-iso.sh"
cp "$ROOT/scripts/inspect-iso.py" "$FAKE_ROOT/scripts/inspect-iso.py"
printf 'live-build binary configuration marker\n' > "$FAKE_ROOT/build/config/binary"
printf 'python3\n' > "$FAKE_ROOT/build/config/package-lists/harpy-core.list.chroot"

cat > "$FAKE_BIN/lb" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
case "${1:-}" in
  config) exit 0 ;;
  build)
    printf 'test-only ISO fixture\n' > "$TEST_ROOT/build/live-image-amd64.hybrid.iso"
    exit 0
    ;;
  *) echo "unexpected lb command: ${1:-}" >&2; exit 2 ;;
esac
SH
cat > "$FAKE_BIN/sudo" <<'SH'
#!/usr/bin/env bash
set -Eeuo pipefail
exec "$@"
SH
cat > "$FAKE_BIN/python3" <<'SH'
#!/usr/bin/env bash
# The ISO inspector is stubbed here; this test covers the workspace gate only.
exit 0
SH
cat > "$FAKE_BIN/df" <<'SH'
#!/usr/bin/env bash
printf 'Filesystem 1024-blocks Used Available Capacity Mounted on\n'
printf 'testfs 1000000000 0 1000000000 0%% /\n'
SH
for tool in unsquashfs xorriso dpkg-query; do
  cat > "$FAKE_BIN/$tool" <<'SH'
#!/usr/bin/env bash
exit 0
SH
done
chmod 0755 "$FAKE_BIN/"*

if ! PATH="$FAKE_BIN:$PATH" TEST_ROOT="$FAKE_ROOT" \
    bash "$FAKE_ROOT/scripts/build-iso.sh" > "$TMP/allowed.log" 2>&1; then
  cat "$TMP/allowed.log" >&2
  echo "build-iso.sh rejected a clean configured workspace containing live-build's .build marker." >&2
  exit 1
fi
test -s "$FAKE_ROOT/build/live-image-amd64.hybrid.iso"
test -s "$FAKE_ROOT/build/live-image-amd64.hybrid.iso.sha256"
grep -q 'Build completed' "$TMP/allowed.log"

# A real leftover chroot is stale build output and must still be rejected.
rm -f "$FAKE_ROOT/build/live-image-amd64.hybrid.iso" \
      "$FAKE_ROOT/build/live-image-amd64.hybrid.iso.sha256"
mkdir -p "$FAKE_ROOT/build/chroot"
if PATH="$FAKE_BIN:$PATH" TEST_ROOT="$FAKE_ROOT" \
    bash "$FAKE_ROOT/scripts/build-iso.sh" > "$TMP/rejected.log" 2>&1; then
  echo "build-iso.sh accepted an existing chroot directory." >&2
  exit 1
fi
grep -q 'Existing live-build output found' "$TMP/rejected.log"
echo "[PASS] build-iso workspace guard allows .build config metadata and rejects stale chroot output."
