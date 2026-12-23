#!/usr/bin/env bash
# Coverage-guided fuzzing for HARPY PQC DER public-key import.
# Fuzzer binary and its generated corpus stay in a private temporary directory.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
CORPUS_DIR="$TMP_DIR/corpus"
ARTIFACT_DIR="${HARPY_PQC_FUZZ_ARTIFACT_DIR:-$TMP_DIR/artifacts}"
ARTIFACT_DIR="${HARPY_PQC_FUZZ_ARTIFACT_DIR:-$TMP_DIR/artifacts}"

for command_name in cc clang-19 pkg-config dpkg; do
    command -v "$command_name" >/dev/null 2>&1 || {
        echo "Required fuzzing tool is missing: $command_name" >&2
        exit 1
    }
done

pkg-config --exists openssl || {
    echo "OpenSSL development files are required." >&2
    exit 1
}
OPENSSL_VERSION="$(pkg-config --modversion openssl)"
if ! dpkg --compare-versions "$OPENSSL_VERSION" ge 3.5 2>/dev/null; then
    echo "OpenSSL 3.5 or newer is required; found $OPENSSL_VERSION." >&2
    exit 1
fi

mkdir -m 0700 "$CORPUS_DIR"
mkdir -p "$ARTIFACT_DIR"
chmod 0700 "$ARTIFACT_DIR"
mkdir -p "$ARTIFACT_DIR"
chmod 0700 "$ARTIFACT_DIR"

cc \
    -std=c11 -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 -O2 \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/der_seed_corpus.c" \
    -o "$TMP_DIR/harpy-pqc-der-seed" \
    $(pkg-config --cflags --libs openssl)

clang-19 \
    -std=c11 -O1 -g \
    -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 \
    -fno-omit-frame-pointer \
    -fsanitize=fuzzer,address,undefined -fno-sanitize-recover=all \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/fuzz_der_import.c" \
    -o "$TMP_DIR/harpy-pqc-der-fuzzer" \
    $(pkg-config --cflags --libs openssl)

"$TMP_DIR/harpy-pqc-der-seed" "$CORPUS_DIR"
seed_count="$(find "$CORPUS_DIR" -maxdepth 1 -type f | wc -l)"
[[ "$seed_count" -eq 108 ]] || {
    echo "Expected 108 DER corpus files; got $seed_count." >&2
    exit 1
}

FUZZ_RUNS="${HARPY_PQC_FUZZ_RUNS:-20000}"
case "$FUZZ_RUNS" in
    ''|*[!0-9]*)
        echo "HARPY_PQC_FUZZ_RUNS must be a positive integer." >&2
        exit 1
        ;;
esac
if (( 10#$FUZZ_RUNS == 0 || 10#$FUZZ_RUNS > 1000000 )); then
    echo "HARPY_PQC_FUZZ_RUNS must be between 1 and 1000000." >&2
    exit 1
fi

echo "[INFO] Fuzzing DER import for all 18 algorithm identifiers (runs=$FUZZ_RUNS, seeds=$seed_count)"
(
    cd "$TMP_DIR"
    ASAN_OPTIONS="detect_leaks=1:halt_on_error=1:strict_string_checks=1" \
    UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1" \
        "$TMP_DIR/harpy-pqc-der-fuzzer" \
            -seed=20261223 \
            -runs="$FUZZ_RUNS" \
            -max_len=8193 \
            -timeout=5 \
            -rss_limit_mb=1024 \
            -artifact_prefix="$ARTIFACT_DIR/" \
            -print_final_stats=1 \
            "$CORPUS_DIR"
)

echo "HARPY PQC DER import fuzzing completed without sanitizer or crash findings."
