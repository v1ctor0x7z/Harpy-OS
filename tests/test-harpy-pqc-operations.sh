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

# FIPS 203 requires same-length invalid ciphertexts to use implicit rejection:
# decapsulation still returns a secret, but it must not equal the encapsulated secret.
python3 - <<'PY'
from pathlib import Path
ciphertext = bytearray(Path("mlkem-ciphertext.bin").read_bytes())
ciphertext[0] ^= 0x01
Path("mlkem-tampered-ciphertext.bin").write_bytes(ciphertext)
PY
openssl pkeyutl -provider default -decap -inkey mlkem-recipient.pem \
  -in mlkem-tampered-ciphertext.bin -secret mlkem-secret-tampered.bin
if cmp -s mlkem-secret-sender.bin mlkem-secret-tampered.bin; then
  fail 'ML-KEM altered ciphertext recovered the original shared secret'
fi
pass 'ML-KEM altered ciphertext follows implicit rejection with a different shared secret'

# Wrong-length ciphertexts fail input validation before implicit rejection.
head -c -1 mlkem-ciphertext.bin > mlkem-malformed-ciphertext.bin
expect_failure 'ML-KEM rejects a ciphertext with an invalid length' \
  openssl pkeyutl -provider default -decap -inkey mlkem-recipient.pem \
  -in mlkem-malformed-ciphertext.bin -secret mlkem-secret-malformed.bin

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
openssl genpkey -provider default -algorithm ML-DSA-65 -out mldsa-other.pem
openssl pkey -provider default -in mldsa-other.pem -pubout -out mldsa-other-public.pem
expect_failure 'ML-DSA-65 rejects verification with an unrelated public key' \
  openssl pkeyutl -provider default -verify -pubin -inkey mldsa-other-public.pem \
  -in message.bin -sigfile mldsa.sig -pkeyopt context-string:HARPY-PQC-TEST
python3 - <<'PY'
from pathlib import Path
signature = bytearray(Path("mldsa.sig").read_bytes())
signature[len(signature) // 2] ^= 0x01
Path("mldsa-tampered.sig").write_bytes(signature)
PY
expect_failure 'ML-DSA-65 rejects a modified signature' \
  openssl pkeyutl -provider default -verify -pubin -inkey mldsa-public.pem \
  -in message.bin -sigfile mldsa-tampered.sig -pkeyopt context-string:HARPY-PQC-TEST

# Exercise the strongest standardized ML-DSA parameter set as well.
openssl genpkey -provider default -algorithm ML-DSA-87 -out mldsa87.pem
openssl pkey -provider default -in mldsa87.pem -pubout -out mldsa87-public.pem
openssl pkeyutl -provider default -sign -inkey mldsa87.pem -in message.bin -out mldsa87.sig
openssl pkeyutl -provider default -verify -pubin -inkey mldsa87-public.pem \
  -in message.bin -sigfile mldsa87.sig
pass 'ML-DSA-87 signature verifies'
expect_failure 'ML-DSA-87 rejects a modified message' \
  openssl pkeyutl -provider default -verify -pubin -inkey mldsa87-public.pem \
  -in altered-message.bin -sigfile mldsa87.sig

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
openssl genpkey -provider default -algorithm SLH-DSA-SHA2-128s -out slhdsa-other.pem
openssl pkey -provider default -in slhdsa-other.pem -pubout -out slhdsa-other-public.pem
expect_failure 'SLH-DSA-SHA2-128s rejects verification with an unrelated public key' \
  openssl pkeyutl -provider default -verify -pubin -inkey slhdsa-other-public.pem \
  -in message.bin -sigfile slhdsa.sig
python3 - <<'PY'
from pathlib import Path
signature = bytearray(Path("slhdsa.sig").read_bytes())
signature[len(signature) // 2] ^= 0x01
Path("slhdsa-tampered.sig").write_bytes(signature)
PY
expect_failure 'SLH-DSA-SHA2-128s rejects a modified signature' \
  openssl pkeyutl -provider default -verify -pubin -inkey slhdsa-public.pem \
  -in message.bin -sigfile slhdsa-tampered.sig

# Exercise the highest FIPS 205 SHA2 small-signature security category.
openssl genpkey -provider default -algorithm SLH-DSA-SHA2-256s -out slhdsa256.pem
openssl pkey -provider default -in slhdsa256.pem -pubout -out slhdsa256-public.pem
openssl pkeyutl -provider default -sign -inkey slhdsa256.pem -in message.bin -out slhdsa256.sig
openssl pkeyutl -provider default -verify -pubin -inkey slhdsa256-public.pem \
  -in message.bin -sigfile slhdsa256.sig
pass 'SLH-DSA-SHA2-256s signature verifies'
expect_failure 'SLH-DSA-SHA2-256s rejects a modified message' \
  openssl pkeyutl -provider default -verify -pubin -inkey slhdsa256-public.pem \
  -in altered-message.bin -sigfile slhdsa256.sig

# Also exercise ML-KEM-1024, the highest FIPS 203 security category.
openssl genpkey -provider default -algorithm ML-KEM-1024 -out mlkem1024.pem
openssl pkey -provider default -in mlkem1024.pem -pubout -out mlkem1024-public.pem
openssl pkeyutl -provider default -encap -pubin -inkey mlkem1024-public.pem \
  -out mlkem1024-ciphertext.bin -secret mlkem1024-sender.bin
openssl pkeyutl -provider default -decap -inkey mlkem1024.pem \
  -in mlkem1024-ciphertext.bin -secret mlkem1024-recipient.bin
cmp -s mlkem1024-sender.bin mlkem1024-recipient.bin || fail 'ML-KEM-1024 shared secrets differ'
pass 'ML-KEM-1024 encapsulation and decapsulation derive the same shared secret'

printf '%s\n' 'All functional smoke tests passed. This does not establish NIST CAVP validation, FIPS 140 module validation, side-channel resistance, independent interoperability, or production readiness.'
