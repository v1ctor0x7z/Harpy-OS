#!/usr/bin/env bash
# Build a pinned, independent liboqs implementation in a temporary directory
# and run bidirectional interoperability tests against the HARPY OpenSSL EVP adapter.
set -Eeuo pipefail
umask 077

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

readonly OQS_REPOSITORY="https://github.com/open-quantum-safe/liboqs.git"
readonly OQS_COMMIT="53cad902c0e2b9104de2497c0cf2c86d1f6a2b83"
readonly OQS_SOURCE="$TMP_DIR/liboqs-src"
readonly OQS_BUILD="$TMP_DIR/liboqs-build"
readonly OQS_PREFIX="$TMP_DIR/liboqs-install"

for command_name in git cmake ninja cc pkg-config; do
    command -v "$command_name" >/dev/null 2>&1 || {
        echo "Required build tool is missing: $command_name" >&2
        exit 1
    }
done

pkg-config --exists openssl || {
    echo "OpenSSL development files (pkg-config module: openssl) are required." >&2
    exit 1
}
OPENSSL_VERSION="$(pkg-config --modversion openssl)"
if ! dpkg --compare-versions "$OPENSSL_VERSION" ge 3.5 2>/dev/null; then
    echo "OpenSSL 3.5 or newer is required; found $OPENSSL_VERSION." >&2
    exit 1
fi

echo "[INFO] Fetching liboqs at immutable commit $OQS_COMMIT"
git init "$OQS_SOURCE"
git -C "$OQS_SOURCE" remote add origin "$OQS_REPOSITORY"
git -C "$OQS_SOURCE" fetch --depth=1 origin "$OQS_COMMIT"
git -C "$OQS_SOURCE" checkout --detach FETCH_HEAD
ACTUAL_COMMIT="$(git -C "$OQS_SOURCE" rev-parse HEAD)"
[[ "$ACTUAL_COMMIT" == "$OQS_COMMIT" ]] || {
    echo "liboqs source pin mismatch: expected $OQS_COMMIT, got $ACTUAL_COMMIT" >&2
    exit 1
}

# Disable OpenSSL inside liboqs so this is a genuinely independent implementation
# rather than a second wrapper around the same OpenSSL cryptographic provider.
cmake -S "$OQS_SOURCE" -B "$OQS_BUILD" -G Ninja \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX="$OQS_PREFIX" \
    -DOQS_BUILD_ONLY_LIB=ON \
    -DOQS_DIST_BUILD=ON \
    -DOQS_USE_OPENSSL=OFF \
    -DOQS_MINIMAL_BUILD="KEM_ml_kem_512;KEM_ml_kem_768;KEM_ml_kem_1024;SIG_ml_dsa_44;SIG_ml_dsa_65;SIG_ml_dsa_87;SIG_slh_dsa_pure_sha2_128s;SIG_slh_dsa_pure_sha2_128f;SIG_slh_dsa_pure_sha2_192s;SIG_slh_dsa_pure_sha2_192f;SIG_slh_dsa_pure_sha2_256s;SIG_slh_dsa_pure_sha2_256f;SIG_slh_dsa_pure_shake_128s;SIG_slh_dsa_pure_shake_128f;SIG_slh_dsa_pure_shake_192s;SIG_slh_dsa_pure_shake_192f;SIG_slh_dsa_pure_shake_256s;SIG_slh_dsa_pure_shake_256f"

cmake --build "$OQS_BUILD" --parallel 4
cmake --install "$OQS_BUILD"

OQS_CONFIG_FILE="$(find "$OQS_PREFIX" -type f -path '*/oqs/oqsconfig.h' -print -quit)"
[[ -n "$OQS_CONFIG_FILE" ]] || {
    echo "Pinned liboqs build did not install oqsconfig.h." >&2
    exit 1
}
if grep -Eq '^[[:space:]]*#define[[:space:]]+OQS_USE_OPENSSL[[:space:]]+1' "$OQS_CONFIG_FILE"; then
    echo "Independent liboqs build unexpectedly enabled OpenSSL." >&2
    exit 1
fi

OQS_PC_FILE="$(find "$OQS_PREFIX" -type f -name liboqs.pc -print -quit)"
[[ -n "$OQS_PC_FILE" ]] || {
    echo "Pinned liboqs build did not install liboqs.pc." >&2
    exit 1
}
export PKG_CONFIG_PATH="$(dirname "$OQS_PC_FILE")${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
pkg-config --exists liboqs openssl || {
    echo "pkg-config cannot resolve the independent liboqs and OpenSSL dependencies." >&2
    exit 1
}
echo "[INFO] OpenSSL: $(pkg-config --modversion openssl); liboqs: $(pkg-config --modversion liboqs)"
echo "[INFO] liboqs built with OQS_USE_OPENSSL=OFF at $ACTUAL_COMMIT"

cc \
    -std=c11 \
    -Wall -Wextra -Wpedantic -Werror \
    -Wconversion -Wshadow -Wformat=2 \
    -fstack-protector-strong -D_FORTIFY_SOURCE=2 -O2 \
    -I"$ROOT/include" \
    "$ROOT/src/pqc/pqc.c" "$ROOT/tests/pqc/test_liboqs_interop.c" \
    -o "$TMP_DIR/test-harpy-pqc-liboqs-interop" \
    $(pkg-config --cflags --libs --static liboqs openssl)

"$TMP_DIR/test-harpy-pqc-liboqs-interop"
