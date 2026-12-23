#!/usr/bin/env bash
# Disposable self-tests for standardized PQC primitives exposed by OpenSSL.
# This is an interoperability/availability test, not production key management.
set -Eeuo pipefail
umask 077

if ! command -v openssl >/dev/null 2>&1; then
  echo "OpenSSL is required for HARPY PQC self-tests." >&2
  exit 1
fi

version="$(openssl version)"
printf 'HARPY_PQC_OPENSSL=%s\n' "$version"
if ! openssl version | awk '{split($2,v,"."); exit !(v[1] > 3 || (v[1] == 3 && v[2] >= 5))}'; then
  echo "OpenSSL 3.5 or newer is required for the built-in ML-DSA/ML-KEM test profile." >&2
  exit 1
fi

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
printf '%s\n' 'HARPY OS experimental release manifest fixture' > "$tmp/manifest.txt"
printf '%s\n' 'kernel=6.18.69-harpy-exp1' >> "$tmp/manifest.txt"
context='HARPY-RELEASE-MANIFEST-v1'

# FIPS 204 ML-DSA-65: generate an ephemeral key, sign a raw manifest,
# verify it with the public key, and reject a modified manifest.
openssl genpkey -algorithm ML-DSA-65 -out "$tmp/mldsa-private.pem"
openssl pkey -in "$tmp/mldsa-private.pem" -pubout -out "$tmp/mldsa-public.pem"
openssl pkeyutl -sign -in "$tmp/manifest.txt" -inkey "$tmp/mldsa-private.pem" \
  -out "$tmp/manifest.mldsa.sig" -pkeyopt "context-string:$context"
openssl pkeyutl -verify -in "$tmp/manifest.txt" -pubin -inkey "$tmp/mldsa-public.pem" \
  -sigfile "$tmp/manifest.mldsa.sig" -pkeyopt "context-string:$context"
cp "$tmp/manifest.txt" "$tmp/manifest-tampered.txt"
printf '%s\n' 'tampered=true' >> "$tmp/manifest-tampered.txt"
if openssl pkeyutl -verify -in "$tmp/manifest-tampered.txt" -pubin \
  -inkey "$tmp/mldsa-public.pem" -sigfile "$tmp/manifest.mldsa.sig" \
  -pkeyopt "context-string:$context" >"$tmp/tamper-check.log" 2>&1; then
  echo "ML-DSA accepted a modified manifest." >&2
  exit 1
fi
echo "HARPY_PQC_ML_DSA_65=PASS"
echo "HARPY_PQC_ML_DSA_TAMPER_REJECTED=PASS"

# FIPS 203 ML-KEM-768: encapsulate to the recipient public key and verify
# that decapsulation recovers the same shared secret. The KEM output is
# test material only; this does not define a production KDF/AEAD protocol.
openssl genpkey -algorithm ML-KEM-768 -out "$tmp/mlkem-private.pem"
openssl pkey -in "$tmp/mlkem-private.pem" -pubout -out "$tmp/mlkem-public.pem"
openssl pkeyutl -encap -pubin -inkey "$tmp/mlkem-public.pem" \
  -out "$tmp/mlkem-ciphertext.bin" -secret "$tmp/mlkem-encapsulated-secret.bin"
openssl pkeyutl -decap -inkey "$tmp/mlkem-private.pem" \
  -in "$tmp/mlkem-ciphertext.bin" -secret "$tmp/mlkem-decapsulated-secret.bin"
cmp "$tmp/mlkem-encapsulated-secret.bin" "$tmp/mlkem-decapsulated-secret.bin"
echo "HARPY_PQC_ML_KEM_768=PASS"

# SLH-DSA (FIPS 205) is attempted independently. If the distro's OpenSSL
# build does not expose the algorithm, report that gap without pretending
# it passed or blocking the ML-DSA/ML-KEM engineering baseline.
if openssl genpkey -algorithm SLH-DSA-SHA2-128s -out "$tmp/slhdsa-private.pem" \
  >"$tmp/slhdsa-keygen.log" 2>&1; then
  openssl pkey -in "$tmp/slhdsa-private.pem" -pubout -out "$tmp/slhdsa-public.pem"
  openssl pkeyutl -sign -in "$tmp/manifest.txt" -inkey "$tmp/slhdsa-private.pem" \
    -out "$tmp/manifest.slhdsa.sig"
  openssl pkeyutl -verify -in "$tmp/manifest.txt" -pubin -inkey "$tmp/slhdsa-public.pem" \
    -sigfile "$tmp/manifest.slhdsa.sig"
  echo "HARPY_PQC_SLH_DSA_SHA2_128S=PASS"
else
  echo "HARPY_PQC_SLH_DSA_SHA2_128S=NOT_AVAILABLE"
  cat "$tmp/slhdsa-keygen.log" >&2
fi

echo "HARPY_PQC_SELFTEST=PASS"
