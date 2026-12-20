#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
SELFTEST="$ROOT/config/includes.chroot/usr/bin/harpy-pqc-self-test"

command -v openssl >/dev/null 2>&1 || { echo "OpenSSL is required for HARPY PQC runtime tests" >&2; exit 1; }
bash -n "$SELFTEST"
OUTPUT="$(bash "$SELFTEST")"
grep -Fq 'ML-KEM-768: encapsulamento/decapsulamento e segredo compartilhado coincidem.' <<<"$OUTPUT"
grep -Fq 'ML-DSA-65 (FIPS 204): assinatura válida aceita e mensagem alterada rejeitada.' <<<"$OUTPUT"
grep -Fq 'SLH-DSA-SHA2-128s (FIPS 205): assinatura válida aceita e mensagem alterada rejeitada.' <<<"$OUTPUT"
grep -Fq 'TLS 1.3: grupo híbrido X25519MLKEM768 negociado em loopback.' <<<"$OUTPUT"
grep -Fq 'TLS 1.3: downgrade para peer clássico-only rejeitado sob política híbrida estrita.' <<<"$OUTPUT"
grep -Fq 'não valida certificação FIPS 140' <<<"$OUTPUT"
printf '%s\n' "$OUTPUT"
printf '%s\n' 'HARPY PQC runtime tests: PASS'
