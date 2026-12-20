#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DOCTOR="$ROOT/config/includes.chroot/usr/bin/harpy-pqc-doctor"
SELFTEST="$ROOT/config/includes.chroot/usr/bin/harpy-pqc-self-test"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/bin"
cat > "$TMP/bin/openssl" <<'MOCK'
#!/usr/bin/env bash
case " $* " in
  *" version "*) echo "OpenSSL 3.5.0 test build" ;;
  *" -providers "*) echo "Providers: default" ;;
  *" -kem-algorithms "*) printf '%s\n' '  ML-KEM-512 @ default' '  ML-KEM-768 @ default' ;;
  *" -signature-algorithms "*) printf '%s\n' '  ML-DSA-65 @ default' '  SLH-DSA-SHA2-128f @ default' ;;
  *) exit 1 ;;
esac
MOCK
chmod +x "$TMP/bin/openssl"

OUTPUT="$(PATH="$TMP/bin:/usr/bin:/bin" bash "$DOCTOR")"
grep -Fq '[DISPONÍVEL] ML-KEM-768 (NIST FIPS 203)' <<<"$OUTPUT"
grep -Fq '[DISPONÍVEL] ML-DSA-65 (NIST FIPS 204)' <<<"$OUTPUT"
grep -Fq '[DISPONÍVEL] SLH-DSA (NIST FIPS 205)' <<<"$OUTPUT"
grep -Fq 'TLS híbrido: não verificado' <<<"$OUTPUT"

bash -n "$SELFTEST"
grep -Fq 'mktemp -d /dev/shm/harpy-pqc-selftest.' "$SELFTEST"
grep -Fq 'SLH-DSA-SHA2-128s' "$SELFTEST"
grep -Fq 'ML-KEM-768' "$SELFTEST"

printf '%s\n' 'HARPY PQC static tests: PASS'
