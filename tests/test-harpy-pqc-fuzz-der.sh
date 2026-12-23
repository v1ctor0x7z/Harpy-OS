#!/usr/bin/env bash
# Fuzz bounded DER SubjectPublicKeyInfo import/export using seeded valid keys.
# This target exercises parser and algorithm-binding boundaries, not primitives.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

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

CORPUS_DIR="$TMP_DIR/corpus"
mkdir -m 0700 "$CORPUS_DIR"

cc \
    -std=c11 -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 -O2 \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/fuzz_seedgen.c" \
    -o "$TMP_DIR/harpy-pqc-fuzz-seedgen" \
    $(pkg-config --cflags --libs openssl)

"$TMP_DIR/harpy-pqc-fuzz-seedgen" "$CORPUS_DIR"
seed_count="$(find "$CORPUS_DIR" -maxdepth 1 -type f | wc -l)"
[[ "$seed_count" -eq 18 ]] || {
    echo "Expected 18 valid public-key seeds; got $seed_count." >&2
    exit 1
}

clang-19 \
    -std=c11 -O1 -g \
    -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fno-omit-frame-pointer \
    -fsanitize=fuzzer,address,undefined -fno-sanitize-recover=all \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/fuzz_public_key_import.c" \
    -o "$TMP_DIR/harpy-pqc-der-fuzzer" \
    $(pkg-config --cflags --libs openssl)

ASAN_OPTIONS="detect_leaks=0:halt_on_error=1:strict_string_checks=1" \
UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1" \
    "$TMP_DIR/harpy-pqc-der-fuzzer" \
        -max_total_time="${HARPY_PQC_FUZZ_SECONDS:-20}" \
        -max_len=16384 -timeout=5 -use_value_profile=1 -print_final_stats=1 \
        "$CORPUS_DIR"

echo "HARPY PQC DER import fuzzing completed without sanitizer findings."
