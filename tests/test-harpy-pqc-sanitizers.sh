#!/usr/bin/env bash
# Run the complete EVP adapter functional suite under ASan and UBSan.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

for command_name in cc pkg-config dpkg; do
    command -v "$command_name" >/dev/null 2>&1 || {
        echo "Required sanitizer tool is missing: $command_name" >&2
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

echo "[INFO] Building HARPY PQC adapter with AddressSanitizer and UndefinedBehaviorSanitizer"
cc \
    -std=c11 \
    -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 -O1 -g \
    -fno-omit-frame-pointer \
    -fsanitize=address,undefined -fno-sanitize-recover=all \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/test_adapter.c" \
    -o "$TMP_DIR/test-harpy-pqc-adapter-sanitized" \
    $(pkg-config --cflags --libs openssl)

ASAN_OPTIONS="detect_leaks=1:halt_on_error=1:strict_string_checks=1" \
UBSAN_OPTIONS="halt_on_error=1:print_stacktrace=1" \
    "$TMP_DIR/test-harpy-pqc-adapter-sanitized"

echo "AddressSanitizer and UndefinedBehaviorSanitizer adapter suite passed."
