#!/usr/bin/env bash
# Run a bounded informational benchmark of each supported HARPY PQC parameter set.
# Results are comparative CI observations, not release performance guarantees.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

for command_name in cc pkg-config dpkg; do
    command -v "$command_name" >/dev/null 2>&1 || {
        echo "Required benchmark tool is missing: $command_name" >&2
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

cc \
    -std=c11 \
    -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 -O2 \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/benchmark.c" \
    -o "$TMP_DIR/harpy-pqc-benchmark" \
    $(pkg-config --cflags --libs openssl)

BENCH_ITERATIONS="${HARPY_PQC_BENCH_ITERATIONS:-2}"
if [[ -n "${HARPY_PQC_BENCH_OUTPUT:-}" ]]; then
    output_directory="$(dirname -- "$HARPY_PQC_BENCH_OUTPUT")"
    mkdir -p "$output_directory"
    HARPY_PQC_BENCH_ITERATIONS="$BENCH_ITERATIONS" \
        "$TMP_DIR/harpy-pqc-benchmark" | tee "$HARPY_PQC_BENCH_OUTPUT"
else
    HARPY_PQC_BENCH_ITERATIONS="$BENCH_ITERATIONS" \
        "$TMP_DIR/harpy-pqc-benchmark"
fi
