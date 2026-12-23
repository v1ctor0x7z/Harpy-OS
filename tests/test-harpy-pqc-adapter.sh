#!/usr/bin/env bash
# Build and run the HARPY PQC EVP adapter test suite in an isolated temp dir.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

command -v cc >/dev/null 2>&1 || {
    echo "A C compiler (cc) is required." >&2
    exit 1
}
command -v pkg-config >/dev/null 2>&1 || {
    echo "pkg-config is required to locate OpenSSL." >&2
    exit 1
}
pkg-config --exists openssl || {
    echo "OpenSSL development files (pkg-config module: openssl) are required." >&2
    exit 1
}

OPENSSL_VERSION="$(pkg-config --modversion openssl)"
if ! dpkg --compare-versions "$OPENSSL_VERSION" ge 3.5 2>/dev/null; then
    echo "OpenSSL 3.5 or newer is required; found $OPENSSL_VERSION." >&2
    exit 1
fi

echo "[INFO] Building HARPY PQC adapter against OpenSSL $OPENSSL_VERSION"
cc \
    -std=c11 \
    -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 -O2 \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/test_adapter.c" \
    -o "$TMP_DIR/test-harpy-pqc-adapter" \
    $(pkg-config --cflags --libs openssl)

"$TMP_DIR/test-harpy-pqc-adapter"
