#!/usr/bin/env bash
# Functional smoke tests for the OpenSSL 3.5+ default-provider PQC operations.
# These are integration smoke tests, not NIST CAVP validation or a FIPS certification.
set -Eeuo pipefail
umask 077

fail() { printf '[FAIL] %s\n' "$1" >&2; exit 1; }
pass() { printf '[PASS] %s\n' "$1"; }
expect_failure() {
  local description="$1"; shift
  if "$@" >/dev/null 2>&1; then
    fail "$description (unexpectedly succeeded)"
  fi
  pass "$description"
}

command -v openssl >/dev/null 2>&1 || fail 'openssl executable is missing'
version="$(openssl version | awk '{print $2}')"
[[ "$version" =~ ^([0-9]+)\.([0-9]+) ]] || fail "cannot parse OpenSSL version: $version"
major="${BASH_REMATCH[1]}"
minor="${BASH_REMATCH[2]}"
if (( major < 3 || (major == 3 && minor < 5) )); then
  fail "OpenSSL 3.5 or newer is required; found $version"
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"

printf '%s\n' 'HARPY PQC functional smoke test payload' > message.bin
cp message.bin altered-message.bin
printf '%s\n' 'tamper' >> altered-message.bin

# ML-KEM-768: key generation, public-key export, encapsulation and decapsulation.
openssl genpkey -provider default -algorithm ML-KEM-768 -out mlkem-recipient.pem
openssl pkey -provider default -in mlkem-recipient.pem -pubout -out mlkem-recipient-public.pem
openssl pkeyutl -provider default -encap -pubin -inkey mlkem-recipient-public.pem \
  -out mlkem-ciphertext.bin -secret mlkem-secret-sender.bin
openssl pkeyutl -provider default -decap -inkey mlkem-recipient.pem \
  -in mlkem-ciphertext.bin -secret mlkem-secret-recipient.bin
cmp -s mlkem-secret-sender.bin mlkem-secret-recipient.bin || fail 'ML-KEM sender/recipient shared secrets differ'
pass 'ML-KEM-768 encapsulation and decapsulation derive the same shared secret'

# A different private key must not recover the sender's shared secret.
openssl genpkey -provider default -algorithm ML-KEM-768 -out mlkem-other.pem
openssl pkeyutl -provider default -decap -inkey mlkem-other.pem \
  -in mlkem-ciphertext.bin -secret mlkem-secret-wrong-recipient.bin
if cmp -s mlkem-secret-sender.bin mlkem-secret-wrong-recipient.bin; then
  fail 'ML-KEM wrong-recipient key produced the sender shared secret'
fi
pass 'ML-KEM wrong-recipient key does not recover the sender shared secret'

# ML-DSA-65: sign/verify, message-tamper rejection, and context binding.
openssl genpkey -provider default -algorithm ML-DSA-65 -out mldsa.pem
openssl pkey -provider default -in mldsa.pem -pubout -out mldsa-public.pem
openssl pkeyutl -provider default -sign -inkey mldsa.pem -in message.bin \
  -out mldsa.sig -pkeyopt context-string:HARPY-PQC-TEST
openssl pkeyutl -provider default -verify -pubin -inkey mldsa-public.pem \
  -in message.bin -sigfile mldsa.sig -pkeyopt context-string:HARPY-PQC-TEST
pass 'ML-DSA-65 valid signature verifies'
expect_failure 'ML-DSA-65 rejects a modified message' \
  openssl pkeyutl -provider default -verify -pubin -inkey mldsa-public.pem \
  -in altered-message.bin -sigfile mldsa.sig -pkeyopt context-string:HARPY-PQC-TEST
expect_failure 'ML-DSA-65 rejects a mismatched context string' \
  openssl pkeyutl -provider default -verify -pubin -inkey mldsa-public.pem \
  -in message.bin -sigfile mldsa.sig -pkeyopt context-string:OTHER-CONTEXT

# SLH-DSA-SHA2-128s: independent hash-based signature family.
openssl genpkey -provider default -algorithm SLH-DSA-SHA2-128s -out slhdsa.pem
openssl pkey -provider default -in slhdsa.pem -pubout -out slhdsa-public.pem
openssl pkeyutl -provider default -sign -inkey slhdsa.pem -in message.bin -out slhdsa.sig
openssl pkeyutl -provider default -verify -pubin -inkey slhdsa-public.pem \
  -in message.bin -sigfile slhdsa.sig
pass 'SLH-DSA-SHA2-128s valid signature verifies'
expect_failure 'SLH-DSA-SHA2-128s rejects a modified message' \
  openssl pkeyutl -provider default -verify -pubin -inkey slhdsa-public.pem \
  -in altered-message.bin -sigfile slhdsa.sig

printf '%s\n' 'All functional smoke tests passed. This does not establish NIST CAVP validation, FIPS 140 module validation, side-channel resistance, independent interoperability, or production readiness.'
