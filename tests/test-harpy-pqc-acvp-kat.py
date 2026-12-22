#!/usr/bin/env python3
"""Run selected, commit-pinned NIST ACVP key-generation sample vectors."""
from __future__ import annotations

import hmac
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "vectors" / "pqc" / "acvp-keygen-kat.json"
EXPECTED = {
    "ML-KEM-768": {"algorithm": "ML-KEM-768", "seed_bytes": 64, "public_bytes": 1184},
    "ML-DSA-65": {"algorithm": "ML-DSA-65", "seed_bytes": 32, "public_bytes": 1952},
    "SLH-DSA-SHA2-128s": {
        "algorithm": "SLH-DSA-SHA2-128s",
        "seed_bytes": 48,
        "public_bytes": 32,
    },
}


def fail(message: str) -> "NoReturn":
    print(f"[FAIL] {message}", file=sys.stderr)
    raise SystemExit(1)


def main() -> int:
    helper_value = os.environ.get("HARPY_PQC_ACVP_KEYGEN_HELPER")
    if not helper_value:
        fail("HARPY_PQC_ACVP_KEYGEN_HELPER must point to the compiled EVP helper")
    helper = pathlib.Path(helper_value)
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

    vectors = fixture.get("vectors")
    if fixture.get("schema_version") != 1 or not isinstance(vectors, list):
        fail("unsupported or malformed KAT fixture schema")

    seen: set[str] = set()
    for vector in vectors:
        parameter_set = vector.get("parameter_set")
        if parameter_set not in EXPECTED or parameter_set in seen:
            fail(f"unexpected or duplicate parameter set: {parameter_set}")
        seen.add(parameter_set)

        spec = EXPECTED[parameter_set]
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
        for key in ("prompt_blob_sha", "expected_results_blob_sha"):
            if not re.fullmatch(r"[0-9a-f]{40}", source.get(key, "")):
                fail(f"{parameter_set}: missing or invalid pinned source blob SHA")
        for key in ("prompt_path", "expected_results_path"):
            path = source.get(key, "")
            if not isinstance(path, str) or not path.startswith("gen-val/json-files/"):
                fail(f"{parameter_set}: source path is outside the ACVP vector directory")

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
            if not hmac.compare_digest(actual_public, expected_public):
                fail(f"{parameter_set}: derived public key does not match the pinned NIST ACVP vector")

        print(
            f"[PASS] {parameter_set} tcId={vector.get('tc_id')} "
            f"public key exactly matches the pinned ACVP expected result"
        )

    if seen != set(EXPECTED):
        fail("KAT fixture is missing one or more required parameter sets")
    print(
        "NIST ACVP key-generation sample-vector checks passed. "
        "This is not a complete ACVP session, CAVP validation, FIPS 140 module validation, "
        "interoperability assessment, or production-readiness approval."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
