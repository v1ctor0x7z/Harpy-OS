#!/usr/bin/env bash
# Exercise build-iso.sh's workspace guard without running live-build or touching host disks.
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP="$(mktemp -d)"
trap 'rm -rf -- "$TMP"' EXIT
FAKE_ROOT="$TMP/repo"
FAKE_BIN="$TMP/bin"
OUTSIDE="$TMP/outside"
mkdir -p "$FAKE_BIN" "$OUTSIDE"
printf 'preserve this external marker\n' > "$OUTSIDE/marker"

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
# The ISO inspector is stubbed here; this suite covers the workspace guard.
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

setup_workspace() {
  rm -rf -- "$FAKE_ROOT"
  mkdir -p "$FAKE_ROOT/scripts" "$FAKE_ROOT/build/config/package-lists" \
      "$FAKE_ROOT/build/.build/config" "$FAKE_ROOT/logs"
  cp "$ROOT/scripts/build-iso.sh" "$FAKE_ROOT/scripts/build-iso.sh"
  cp "$ROOT/scripts/inspect-iso.py" "$FAKE_ROOT/scripts/inspect-iso.py"
  printf 'live-build binary configuration marker\n' > "$FAKE_ROOT/build/config/binary"
  printf 'python3\n' > "$FAKE_ROOT/build/config/package-lists/harpy-core.list.chroot"
}

run_build() {
  PATH="$FAKE_BIN:$PATH" TEST_ROOT="$FAKE_ROOT" \
      bash "$FAKE_ROOT/scripts/build-iso.sh"
}

expect_rejected() {
  local label="$1"
  if run_build > "$TMP/rejected.log" 2>&1; then
    cat "$TMP/rejected.log" >&2
    echo "build-iso.sh accepted unsafe workspace state: $label" >&2
    exit 1
  fi
  if ! grep -Fq 'Existing live-build output found' "$TMP/rejected.log"; then
    cat "$TMP/rejected.log" >&2
    echo "build-iso.sh rejected $label for an unexpected reason." >&2
    exit 1
  fi
  printf '[PASS] rejected %s\n' "$label"
}

# live-build's real .build metadata directory is expected after lb config.
setup_workspace
if ! run_build > "$TMP/allowed.log" 2>&1; then
  cat "$TMP/allowed.log" >&2
  echo "build-iso.sh rejected a clean configured workspace containing live-build's .build marker." >&2
  exit 1
fi
test -s "$FAKE_ROOT/build/live-image-amd64.hybrid.iso"
test -s "$FAKE_ROOT/build/live-image-amd64.hybrid.iso.sha256"
grep -Fq 'Build completed' "$TMP/allowed.log"
test -d "$FAKE_ROOT/build/.build"
printf '[PASS] accepted legitimate .build configuration metadata\n'

# Unsafe metadata markers and prior build output must be rejected before lb build.
setup_workspace
rm -rf -- "$FAKE_ROOT/build/.build"
ln -s "$OUTSIDE" "$FAKE_ROOT/build/.build"
expect_rejected '.build symlink'

setup_workspace
rm -rf -- "$FAKE_ROOT/build/.build"
printf 'not a directory\n' > "$FAKE_ROOT/build/.build"
expect_rejected '.build non-directory'

setup_workspace
mkdir -p "$FAKE_ROOT/build/chroot"
expect_rejected 'stale chroot directory'

setup_workspace
ln -s "$OUTSIDE" "$FAKE_ROOT/build/chroot"
expect_rejected 'chroot symlink'

setup_workspace
mkdir -p "$FAKE_ROOT/build/binary"
expect_rejected 'stale binary directory'

setup_workspace
ln -s "$OUTSIDE" "$FAKE_ROOT/build/binary"
expect_rejected 'binary symlink'

setup_workspace
printf 'old ISO must remain untouched\n' > "$FAKE_ROOT/build/previous.iso"
expect_rejected 'pre-existing ISO'
grep -Fxq 'old ISO must remain untouched' "$FAKE_ROOT/build/previous.iso"

setup_workspace
ln -s "$OUTSIDE/marker" "$FAKE_ROOT/build/previous.iso"
expect_rejected 'pre-existing ISO symlink'
test -L "$FAKE_ROOT/build/previous.iso"

# A symlinked workspace root is rejected, and its target is not modified.
setup_workspace
mv "$FAKE_ROOT/build" "$FAKE_ROOT/build-real"
ln -s "$FAKE_ROOT/build-real" "$FAKE_ROOT/build"
expect_rejected 'build directory symlink'
test -s "$FAKE_ROOT/build-real/config/binary"
test -d "$FAKE_ROOT/build-real/.build"

# None of the rejection paths may delete or alter data outside the workspace.
grep -Fxq 'preserve this external marker' "$OUTSIDE/marker"
echo '[PASS] all workspace guard cases preserved external data.'
