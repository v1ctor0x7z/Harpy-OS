#!/usr/bin/env bash
# Verify an experimental HARPY ML-DSA-65 release manifest and its one artifact.
# The caller must obtain the public key from an independently trusted source.
set -Eeuo pipefail

usage() {
  echo "Usage: $0 MANIFEST SIGNATURE PUBLIC_KEY ARTIFACT" >&2
  exit 64
}
[[ "$#" -eq 4 ]] || usage
manifest="$1"
signature="$2"
public_key="$3"
artifact="$4"

for file in "$manifest" "$signature" "$public_key" "$artifact"; do
  [[ -f "$file" && -r "$file" ]] || {
    echo "Required readable file not found: $file" >&2
    exit 66
  }
done
command -v openssl >/dev/null 2>&1 || {
  echo "OpenSSL is required." >&2
  exit 69
}
command -v sha256sum >/dev/null 2>&1 || {
  echo "sha256sum is required." >&2
  exit 69
}
if ! openssl version | awk '{split($2,v,"."); exit !(v[1] > 3 || (v[1] == 3 && v[2] >= 5))}'; then
  echo "OpenSSL 3.5 or newer is required." >&2
  exit 69
fi

# This v1 encoding is deliberately fixed-order and ASCII-only. Signature
# verification covers the exact bytes; no parser-side reserialization occurs.
if LC_ALL=C grep -q $'\r' "$manifest"; then
  echo "CRLF/CR is not permitted in the canonical manifest." >&2
  exit 65
fi
if [[ "$(tail -c 1 "$manifest" | od -An -t x1 | tr -d ' \n')" != "0a" ]]; then
  echo "Manifest must end with one LF newline." >&2
  exit 65
fi
mapfile -t lines < "$manifest"
[[ "${#lines[@]}" -eq 7 ]] || {
  echo "Manifest v1 must contain exactly seven lines." >&2
  exit 65
}
[[ "${lines[0]}" == "format=HARPY-MANIFEST-v1" ]] || { echo "Unsupported manifest format." >&2; exit 65; }
[[ "${lines[1]}" == "product=HARPY-OS" ]] || { echo "Unexpected product identity." >&2; exit 65; }
[[ "${lines[2]}" =~ ^architecture=(amd64|arm64)$ ]] || { echo "Unsupported architecture field." >&2; exit 65; }
[[ "${lines[3]}" =~ ^release=[A-Za-z0-9._+-]{1,96}$ ]] || { echo "Invalid release field." >&2; exit 65; }
[[ "${lines[4]}" =~ ^sequence=[1-9][0-9]{0,19}$ ]] || { echo "Invalid monotonic sequence field." >&2; exit 65; }
[[ "${lines[5]}" =~ ^artifact=[A-Za-z0-9._+-]{1,128}$ ]] || { echo "Invalid artifact filename." >&2; exit 65; }
[[ "${lines[6]}" =~ ^sha256=[a-f0-9]{64}$ ]] || { echo "Invalid SHA-256 field." >&2; exit 65; }

manifest_artifact="${lines[5]#artifact=}"
[[ "$manifest_artifact" != "." && "$manifest_artifact" != ".." ]] || {
  echo "Invalid artifact filename." >&2
  exit 65
}
[[ "$(basename -- "$artifact")" == "$manifest_artifact" ]] || {
  echo "Artifact filename does not match the signed manifest." >&2
  exit 65
}

key_description_output="$(openssl pkey -pubin -in "$public_key" -text_pub -noout 2>/dev/null)"
key_description="${key_description_output%%
[[ "$key_description" == "ML-DSA-65 Public-Key:" ]] || {
  echo "Trust key must be an ML-DSA-65 public key." >&2
  exit 65
}
openssl pkey -pubin -in "$public_key" -pubcheck -noout >/dev/null

openssl pkeyutl -verify -in "$manifest" -pubin -inkey "$public_key" \
  -sigfile "$signature" -pkeyopt context-string:HARPY-RELEASE-MANIFEST-v1
echo "HARPY_PQC_MANIFEST_SIGNATURE=VALID"

expected_hash="${lines[6]#sha256=}"
actual_hash="$(sha256sum "$artifact" | awk '{print $1}')"
[[ "$actual_hash" == "$expected_hash" ]] || {
  echo "Artifact SHA-256 does not match the signed manifest." >&2
  exit 1
}
echo "HARPY_PQC_ARTIFACT_SHA256=VALID"
\n'*}"
[[ "$key_description" == "ML-DSA-65 Public-Key:" ]] || {
  echo "Trust key must be an ML-DSA-65 public key." >&2
  exit 65
}
openssl pkey -pubin -in "$public_key" -pubcheck -noout >/dev/null

openssl pkeyutl -verify -in "$manifest" -pubin -inkey "$public_key" \
  -sigfile "$signature" -pkeyopt context-string:HARPY-RELEASE-MANIFEST-v1
echo "HARPY_PQC_MANIFEST_SIGNATURE=VALID"

expected_hash="${lines[6]#sha256=}"
actual_hash="$(sha256sum "$artifact" | awk '{print $1}')"
[[ "$actual_hash" == "$expected_hash" ]] || {
  echo "Artifact SHA-256 does not match the signed manifest." >&2
  exit 1
}
echo "HARPY_PQC_ARTIFACT_SHA256=VALID"
