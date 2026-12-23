#!/usr/bin/env bash
# Disposable self-tests for standardized PQC primitives exposed by OpenSSL.
# This is an interoperability/availability test, not production key management.
set -Eeuo pipefail
umask 077
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"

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

# FIPS 204 ML-DSA-65: sign and verify, then require tampering to fail.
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

# Exercise the repository verifier and require it to reject a modified artifact.
printf '%s\n' 'HARPY kernel artifact fixture' > "$tmp/harpy-kernel.bin"
artifact_hash="$(sha256sum "$tmp/harpy-kernel.bin" | awk '{print $1}')"
{
  printf '%s\n' 'format=HARPY-MANIFEST-v1'
  printf '%s\n' 'product=HARPY-OS'
  printf '%s\n' 'architecture=amd64'
  printf '%s\n' 'release=6.18.69-harpy-exp1'
  printf '%s\n' 'sequence=1'
  printf '%s\n' 'artifact=harpy-kernel.bin'
  printf 'sha256=%s\n' "$artifact_hash"
} > "$tmp/release.manifest"
openssl pkeyutl -sign -in "$tmp/release.manifest" -inkey "$tmp/mldsa-private.pem" \
  -out "$tmp/release.manifest.sig" -pkeyopt "context-string:$context"
bash "$ROOT/scripts/harpy-pqc-verify-manifest.sh" "$tmp/release.manifest" \
  "$tmp/release.manifest.sig" "$tmp/mldsa-public.pem" "$tmp/harpy-kernel.bin"
printf '%s\n' 'modified artifact bytes' >> "$tmp/harpy-kernel.bin"
if bash "$ROOT/scripts/harpy-pqc-verify-manifest.sh" "$tmp/release.manifest" \
  "$tmp/release.manifest.sig" "$tmp/mldsa-public.pem" "$tmp/harpy-kernel.bin" \
  >"$tmp/artifact-tamper.log" 2>&1; then
  echo "Manifest verifier accepted a modified artifact." >&2
  exit 1
fi
echo "HARPY_PQC_MANIFEST_VERIFIER=PASS"
echo "HARPY_PQC_ARTIFACT_TAMPER_REJECTED=PASS"
printf '%s\n' 'HARPY kernel artifact fixture' > "$tmp/harpy-kernel.bin"

openssl genpkey -algorithm ML-DSA-65 -out "$tmp/wrong-private.pem"
openssl pkey -in "$tmp/wrong-private.pem" -pubout -out "$tmp/wrong-public.pem"
if bash "$ROOT/scripts/harpy-pqc-verify-manifest.sh" "$tmp/release.manifest" \
  "$tmp/release.manifest.sig" "$tmp/wrong-public.pem" "$tmp/harpy-kernel.bin" \
  >"$tmp/wrong-key.log" 2>&1; then
  echo "Manifest verifier accepted an untrusted signing key." >&2
  exit 1
fi
echo "HARPY_PQC_WRONG_KEY_REJECTED=PASS"

# FIPS 203 ML-KEM-768: encapsulation and decapsulation must yield equal secrets.
# This is not a production KDF/AEAD protocol.
openssl genpkey -algorithm ML-KEM-768 -out "$tmp/mlkem-private.pem"
openssl pkey -in "$tmp/mlkem-private.pem" -pubout -out "$tmp/mlkem-public.pem"
openssl pkeyutl -encap -pubin -inkey "$tmp/mlkem-public.pem" \
  -out "$tmp/mlkem-ciphertext.bin" -secret "$tmp/mlkem-encapsulated-secret.bin"
openssl pkeyutl -decap -inkey "$tmp/mlkem-private.pem" \
  -in "$tmp/mlkem-ciphertext.bin" -secret "$tmp/mlkem-decapsulated-secret.bin"
cmp "$tmp/mlkem-encapsulated-secret.bin" "$tmp/mlkem-decapsulated-secret.bin"
echo "HARPY_PQC_ML_KEM_768=PASS"

# FIPS 205 SLH-DSA is capability-detected and never silently marked as passed.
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
