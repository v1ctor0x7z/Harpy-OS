#!/usr/bin/env bash
# Compile the HARPY EVP adapter and validate selected NIST ACVP SigVer vectors.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

for command_name in cc pkg-config dpkg python3; do
    command -v "$command_name" >/dev/null 2>&1 || {
        echo "Required ACVP verification tool is missing: $command_name" >&2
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
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/acvp_sigver_kat.c" \
    -o "$TMP_DIR/harpy-pqc-acvp-sigver" \
    $(pkg-config --cflags --libs openssl)

HARPY_PQC_ACVP_SIGVER_HELPER="$TMP_DIR/harpy-pqc-acvp-sigver" \
    python3 "$ROOT/tests/test-harpy-pqc-acvp-sigver.py"
