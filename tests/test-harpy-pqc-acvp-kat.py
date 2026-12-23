#!/usr/bin/env python3
"""Compare provider key generation with commit-pinned NIST ACVP test cases."""
from __future__ import annotations

import hmac
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from typing import NoReturn

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "vectors" / "pqc" / "acvp-keygen-kat.json"
EXPECTED = {
    "ML-KEM-512": {
        "algorithm": "ML-KEM-512", "revision": "FIPS203",
        "seed_bytes": 64, "public_bytes": 800,
        "prompt_path": "gen-val/json-files/ML-KEM-keyGen-FIPS203/prompt.json",
        "expected_path": "gen-val/json-files/ML-KEM-keyGen-FIPS203/expectedResults.json",
    },
    "ML-KEM-768": {
        "algorithm": "ML-KEM-768", "revision": "FIPS203",
        "seed_bytes": 64, "public_bytes": 1184,
        "prompt_path": "gen-val/json-files/ML-KEM-keyGen-FIPS203/prompt.json",
        "expected_path": "gen-val/json-files/ML-KEM-keyGen-FIPS203/expectedResults.json",
    },
    "ML-KEM-1024": {
        "algorithm": "ML-KEM-1024", "revision": "FIPS203",
        "seed_bytes": 64, "public_bytes": 1568,
        "prompt_path": "gen-val/json-files/ML-KEM-keyGen-FIPS203/prompt.json",
        "expected_path": "gen-val/json-files/ML-KEM-keyGen-FIPS203/expectedResults.json",
    },
    "ML-DSA-44": {
        "algorithm": "ML-DSA-44", "revision": "FIPS204",
        "seed_bytes": 32, "public_bytes": 1312,
        "prompt_path": "gen-val/json-files/ML-DSA-keyGen-FIPS204/prompt.json",
        "expected_path": "gen-val/json-files/ML-DSA-keyGen-FIPS204/expectedResults.json",
    },
    "ML-DSA-65": {
        "algorithm": "ML-DSA-65", "revision": "FIPS204",
        "seed_bytes": 32, "public_bytes": 1952,
        "prompt_path": "gen-val/json-files/ML-DSA-keyGen-FIPS204/prompt.json",
        "expected_path": "gen-val/json-files/ML-DSA-keyGen-FIPS204/expectedResults.json",
    },
    "ML-DSA-87": {
        "algorithm": "ML-DSA-87", "revision": "FIPS204",
        "seed_bytes": 32, "public_bytes": 2592,
        "prompt_path": "gen-val/json-files/ML-DSA-keyGen-FIPS204/prompt.json",
        "expected_path": "gen-val/json-files/ML-DSA-keyGen-FIPS204/expectedResults.json",
    },
    "SLH-DSA-SHA2-128s": {
        "algorithm": "SLH-DSA-SHA2-128s", "revision": "FIPS205",
        "seed_bytes": 48, "public_bytes": 32,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHA2-192s": {
        "algorithm": "SLH-DSA-SHA2-192s", "revision": "FIPS205",
        "seed_bytes": 72, "public_bytes": 48,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHA2-256s": {
        "algorithm": "SLH-DSA-SHA2-256s", "revision": "FIPS205",
        "seed_bytes": 96, "public_bytes": 64,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHA2-128f": {
        "algorithm": "SLH-DSA-SHA2-128f", "revision": "FIPS205",
        "seed_bytes": 48, "public_bytes": 32,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHA2-192f": {
        "algorithm": "SLH-DSA-SHA2-192f", "revision": "FIPS205",
        "seed_bytes": 72, "public_bytes": 48,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHA2-256f": {
        "algorithm": "SLH-DSA-SHA2-256f", "revision": "FIPS205",
        "seed_bytes": 96, "public_bytes": 64,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHAKE-128s": {
        "algorithm": "SLH-DSA-SHAKE-128s", "revision": "FIPS205",
        "seed_bytes": 48, "public_bytes": 32,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHAKE-128f": {
        "algorithm": "SLH-DSA-SHAKE-128f", "revision": "FIPS205",
        "seed_bytes": 48, "public_bytes": 32,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHAKE-192s": {
        "algorithm": "SLH-DSA-SHAKE-192s", "revision": "FIPS205",
        "seed_bytes": 72, "public_bytes": 48,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHAKE-192f": {
        "algorithm": "SLH-DSA-SHAKE-192f", "revision": "FIPS205",
        "seed_bytes": 72, "public_bytes": 48,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHAKE-256s": {
        "algorithm": "SLH-DSA-SHAKE-256s", "revision": "FIPS205",
        "seed_bytes": 96, "public_bytes": 64,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    },
    "SLH-DSA-SHAKE-256f": {
        "algorithm": "SLH-DSA-SHAKE-256f", "revision": "FIPS205",
        "seed_bytes": 96, "public_bytes": 64,
        "prompt_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/prompt.json",
        "expected_path": "gen-val/json-files/SLH-DSA-keyGen-FIPS205/expectedResults.json",
    }
}


def fail(message: str) -> NoReturn:
    print(f"[FAIL] {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    helper_value = os.environ.get("HARPY_PQC_ACVP_KEYGEN_HELPER")
    if not helper_value:
        fail("HARPY_PQC_ACVP_KEYGEN_HELPER must point to the compiled EVP helper")
    helper = pathlib.Path(helper_value).resolve()
    if not helper.is_file() or not os.access(helper, os.X_OK):
        fail("compiled EVP helper is missing or not executable")

    try:
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read KAT fixture: {exc}")

    upstream = fixture.get("upstream", {})
    commit = upstream.get("commit", "")
    if upstream.get("repository") != "https://github.com/usnistgov/ACVP-Server":
        fail("fixture does not point to the expected NIST ACVP repository")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        fail("fixture upstream commit is not an immutable Git SHA")
    if fixture.get("schema_version") != 1:
        fail("unsupported KAT fixture schema")

    vectors = fixture.get("vectors")
    if not isinstance(vectors, list):
        fail("KAT vectors must be a JSON array")

    seen: set[str] = set()
    for vector in vectors:
        if not isinstance(vector, dict):
            fail("each KAT vector must be an object")
        parameter_set = vector.get("parameter_set")
        if parameter_set not in EXPECTED or parameter_set in seen:
            fail(f"unexpected or duplicate parameter set: {parameter_set}")
        seen.add(parameter_set)

        spec = EXPECTED[parameter_set]
        if vector.get("revision") != spec["revision"]:
            fail(f"{parameter_set}: standard revision does not match the allowlist")
        tc_id = vector.get("tc_id")
        if not isinstance(tc_id, int) or tc_id <= 0:
            fail(f"{parameter_set}: invalid ACVP test-case identifier")

        seed_hex = vector.get("seed_hex", "")
        public_hex = vector.get("expected_public_key_hex", "")
        if not isinstance(seed_hex, str) or not re.fullmatch(r"(?:[0-9A-F]{2})+", seed_hex):
            fail(f"{parameter_set}: invalid test seed encoding")
        if not isinstance(public_hex, str) or not re.fullmatch(r"(?:[0-9A-F]{2})+", public_hex):
            fail(f"{parameter_set}: invalid expected public-key encoding")

        seed = bytes.fromhex(seed_hex)
        expected_public = bytes.fromhex(public_hex)
        if len(seed) != spec["seed_bytes"]:
            fail(f"{parameter_set}: test seed length mismatch")
        if len(expected_public) != spec["public_bytes"]:
            fail(f"{parameter_set}: expected public-key length mismatch")

        source = vector.get("source", {})
        if not isinstance(source, dict):
            fail(f"{parameter_set}: provenance metadata must be an object")
        if source.get("prompt_path") != spec["prompt_path"]:
            fail(f"{parameter_set}: unexpected ACVP prompt path")
        if source.get("expected_results_path") != spec["expected_path"]:
            fail(f"{parameter_set}: unexpected ACVP expected-results path")
        for key in ("prompt_blob_sha", "expected_results_blob_sha"):
            value = source.get(key, "")
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
                fail(f"{parameter_set}: missing or invalid pinned source blob SHA")

        # NIST test seeds are deterministic public test inputs, never production keys.
        # The provider-generated private key stays in memory and is freed on process exit.
        with tempfile.TemporaryDirectory(prefix="harpy-pqc-acvp-") as temp_dir:
            seed_path = pathlib.Path(temp_dir) / "public-test-seed.bin"
            public_path = pathlib.Path(temp_dir) / "derived-public-key.bin"
            seed_path.write_bytes(seed)
            os.chmod(seed_path, 0o600)

            try:
                completed = subprocess.run(
                    [str(helper), spec["algorithm"], str(seed_path), str(public_path)],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                )
            except subprocess.TimeoutExpired:
                fail(f"{parameter_set}: EVP key generation timed out")
            if completed.returncode != 0:
                detail = completed.stderr.strip() or completed.stdout.strip() or "no provider diagnostic"
                fail(f"{parameter_set}: EVP key-generation helper failed: {detail}")
            if not public_path.is_file():
                fail(f"{parameter_set}: helper did not produce a public key")
            actual_public = public_path.read_bytes()
            if len(actual_public) != spec["public_bytes"]:
                fail(f"{parameter_set}: provider returned a public key of unexpected length")
            if not hmac.compare_digest(actual_public, expected_public):
                fail(f"{parameter_set}: derived public key does not match the pinned ACVP expected result")

        print(
            f"[PASS] {parameter_set} tcId={tc_id} "
            "public key exactly matches the pinned NIST ACVP expected result"
        )

    if seen != set(EXPECTED):
        fail("KAT fixture is missing one or more required parameter sets")
    print(
        "Selected NIST ACVP deterministic key-generation checks passed. "
        "This is not a complete ACVP session, CAVP validation, FIPS 140 module validation, "
        "interoperability assessment, side-channel evaluation, or production-readiness approval."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
