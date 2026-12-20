#!/usr/bin/env bash
set -Eeuo pipefail

# Verify the official Linux kernel release tarball before it enters a build.
# The signature is over the uncompressed tar stream, per kernel.org guidance.
VERSION="${KERNEL_VERSION:-6.18.69}"
ARCHIVE="${1:-linux-${VERSION}.tar.xz}"
SIGNATURE="${2:-linux-${VERSION}.tar.sign}"
EXPECTED_FINGERPRINT="${KERNEL_SIGNER_FINGERPRINT:-647F28654894E3BD457199BE38DBBDC86092693E}"

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
command -v gpg >/dev/null || die "gpg is required"
command -v xz >/dev/null || die "xz is required"
command -v sha256sum >/dev/null || die "sha256sum is required"
[[ -s "$ARCHIVE" ]] || die "archive missing or empty: $ARCHIVE"
[[ -s "$SIGNATURE" ]] || die "signature missing or empty: $SIGNATURE"

EXPECTED_FINGERPRINT="$(printf '%s' "$EXPECTED_FINGERPRINT" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
[[ "$EXPECTED_FINGERPRINT" =~ ^[0-9A-F]{40}$ ]] || die "expected signer fingerprint must be a full 40-hex primary fingerprint"

status_file="$(mktemp)"
log_file="$(mktemp)"
trap 'rm -f "$status_file" "$log_file"' EXIT

# Import via kernel.org WKD (TLS-authenticated by GnuPG), unless key already exists.
if ! gpg --batch --list-keys "$EXPECTED_FINGERPRINT" >/dev/null 2>&1; then
  gpg --batch --locate-keys gregkh@kernel.org >/dev/null
fi

# Kernel.org signs the uncompressed .tar stream, not the .tar.xz bytes.
if ! xz -t "$ARCHIVE"; then die "XZ archive integrity check failed"; fi
if ! xz -cd "$ARCHIVE" | gpg --batch --status-fd=1 --verify "$SIGNATURE" - >"$status_file" 2>"$log_file"; then
  cat "$log_file" >&2
  die "OpenPGP release signature verification failed"
fi

PRIMARY_FINGERPRINT="$(awk '$2=="VALIDSIG" { if (NF >= 12 && $NF ~ /^[0-9A-Fa-f]{40}$/) print toupper($NF); else print toupper($3) }' "$status_file" | tail -n1)"
[[ "$PRIMARY_FINGERPRINT" == "$EXPECTED_FINGERPRINT" ]] || die "signature is valid but primary signer fingerprint does not match the pinned kernel.org maintainer key"
grep -q 'VALIDSIG' "$status_file" || die "GnuPG did not report a valid signature"

DIGEST="$(sha256sum "$ARCHIVE" | awk '{print $1}')"
printf 'KERNEL_VERSION=%s\n' "$VERSION"
printf 'KERNEL_SIGNER_FINGERPRINT=%s\n' "$PRIMARY_FINGERPRINT"
printf 'KERNEL_ARCHIVE_SHA256=%s\n' "$DIGEST"
printf 'SOURCE_VERIFICATION=PASS\n'
cat "$log_file"
