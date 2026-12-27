#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
HEALTH_SCRIPT="$ROOT/config/includes.chroot/usr/lib/harpy/harpy-core-health.sh"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
MOCK_BIN="$TMP/bin"
CALL_LOG="$TMP/systemctl-calls.log"
mkdir -p "$MOCK_BIN"

cat > "$MOCK_BIN/systemctl" <<'MOCK'
#!/usr/bin/env bash
set -Eeuo pipefail
printf '%s\n' "$*" >> "$HARPY_CORE_TEST_CALLS"
[[ "$#" -eq 2 && "$1" == "is-active" ]] || exit 90
case "$2" in
  NetworkManager.service|apparmor.service)
    printf 'active\n'
    ;;
  nftables.service)
    printf 'inactive\n'
    exit 3
    ;;
  auditd.service)
    printf 'failed\n'
    exit 3
    ;;
  *)
    printf 'unknown\n'
    exit 3
    ;;
esac
MOCK
cat > "$MOCK_BIN/hostname" <<'MOCK'
#!/usr/bin/env bash
[[ "$#" -eq 0 ]] || exit 90
printf 'harpy-core-fixture\n'
MOCK
cat > "$MOCK_BIN/uname" <<'MOCK'
#!/usr/bin/env bash
[[ "$#" -eq 1 && "$1" == "-r" ]] || exit 90
printf '6.18.69-harpy-fixture\n'
MOCK
cat > "$MOCK_BIN/findmnt" <<'MOCK'
#!/usr/bin/env bash
[[ "$*" == "-n -o FSTYPE,OPTIONS /" ]] || exit 90
printf 'ext4 rw,relatime\n'
MOCK
cat > "$MOCK_BIN/df" <<'MOCK'
#!/usr/bin/env bash
[[ "$*" == "-hP /" ]] || exit 90
printf 'Filesystem Size Used Avail Use%% Mounted on\n'
printf '/dev/vda1 20G 8G 12G 40%% /\n'
MOCK
chmod 0755 "$MOCK_BIN/"*
output="$(PATH="$MOCK_BIN:$PATH" HARPY_CORE_TEST_CALLS="$CALL_LOG" bash "$HEALTH_SCRIPT")"

grep -Fqx 'HARPY-CORE: Host: harpy-core-fixture' <<<"$output"
grep -Fqx 'HARPY-CORE: Kernel: 6.18.69-harpy-fixture' <<<"$output"
grep -Fqx 'HARPY-CORE: OK: NetworkManager.service is active' <<<"$output"
grep -Fqx 'HARPY-CORE: WARN: nftables.service state is inactive' <<<"$output"
grep -Fqx 'HARPY-CORE: OK: apparmor.service is active' <<<"$output"
grep -Fqx 'HARPY-CORE: WARN: auditd.service state is failed' <<<"$output"
grep -Fqx 'HARPY-CORE: Root filesystem: ext4 rw,relatime' <<<"$output"
grep -Fqx 'HARPY-CORE: Root capacity: 40% used' <<<"$output"
grep -Eq '^HARPY-CORE: Memory: [0-9]+ MiB total$' <<<"$output"
grep -Fqx 'HARPY-CORE: Health report complete; no system settings were changed.' <<<"$output"

cat > "$TMP/expected-systemctl-calls.log" <<'EXPECTED'
is-active NetworkManager.service
is-active nftables.service
is-active apparmor.service
is-active auditd.service
EXPECTED
cmp -s "$TMP/expected-systemctl-calls.log" "$CALL_LOG"
test ! -e "$TMP/harpy-core-state"
printf '[PASS] HARPY CORE health reporter fixture behavior\n'
