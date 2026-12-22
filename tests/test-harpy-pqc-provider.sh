#!/usr/bin/env bash
set -Eeuo pipefail

fail() { printf '[FAIL] %s\n' "$1" >&2; exit 1; }
pass() { printf '[PASS] %s\n' "$1"; }

command -v openssl >/dev/null 2>&1 || fail 'openssl executable is missing'
version="$(openssl version | awk '{print $2}')"
[[ "$version" =~ ^([0-9]+)\.([0-9]+) ]] || fail "cannot parse OpenSSL version: $version"
major="${BASH_REMATCH[1]}"
minor="${BASH_REMATCH[2]}"
if (( major < 3 || (major == 3 && minor < 5) )); then
  fail "OpenSSL 3.5 or newer is required for this capability probe; found $version"
fi
pass "OpenSSL $version meets the minimum API generation for this PQC probe"

kem="$(openssl list -kem-algorithms -provider default 2>&1)" || fail 'OpenSSL default provider KEM enumeration failed'
signatures="$(openssl list -signature-algorithms -provider default 2>&1)" || fail 'OpenSSL default provider signature enumeration failed'

grep -qi 'ML-KEM-768' <<<"$kem" || fail 'ML-KEM-768 is not exposed by the OpenSSL default provider'
pass 'ML-KEM-768 is exposed by the OpenSSL default provider'
grep -qi 'ML-DSA-65' <<<"$signatures" || fail 'ML-DSA-65 is not exposed by the OpenSSL default provider'
pass 'ML-DSA-65 is exposed by the OpenSSL default provider'
grep -qi 'SLH-DSA-SHA2-128s' <<<"$signatures" || fail 'SLH-DSA-SHA2-128s is not exposed by the OpenSSL default provider'
pass 'SLH-DSA-SHA2-128s is exposed by the OpenSSL default provider'

printf '%s\n' 'Capability probe passed. This checks algorithm discovery only; it does not validate cryptographic operations, FIPS module validation, protocol interoperability, or production readiness.'