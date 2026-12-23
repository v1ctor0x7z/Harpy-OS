#!/usr/bin/env python3
"""Run selected, commit-pinned NIST ACVP signature-verification cases."""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from typing import NoReturn

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "vectors" / "pqc" / "acvp-signature-verification.json"
HELPER_ALGORITHMS = {
    "ML-DSA-44": {"algorithm": "ML-DSA-44", "revision": "FIPS204", "public_bytes": 1312,
        "prompt": "gen-val/json-files/ML-DSA-sigVer-FIPS204/prompt.json", "expected": "gen-val/json-files/ML-DSA-sigVer-FIPS204/expectedResults.json"},
    "ML-DSA-65": {"algorithm": "ML-DSA-65", "revision": "FIPS204", "public_bytes": 1952,
        "prompt": "gen-val/json-files/ML-DSA-sigVer-FIPS204/prompt.json", "expected": "gen-val/json-files/ML-DSA-sigVer-FIPS204/expectedResults.json"},
    "ML-DSA-87": {"algorithm": "ML-DSA-87", "revision": "FIPS204", "public_bytes": 2592,
        "prompt": "gen-val/json-files/ML-DSA-sigVer-FIPS204/prompt.json", "expected": "gen-val/json-files/ML-DSA-sigVer-FIPS204/expectedResults.json"},
    "SLH-DSA-SHA2-128s": {"algorithm": "SLH-DSA-SHA2-128s", "revision": "FIPS205", "public_bytes": 32,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHA2-192s": {"algorithm": "SLH-DSA-SHA2-192s", "revision": "FIPS205", "public_bytes": 48,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHA2-256s": {"algorithm": "SLH-DSA-SHA2-256s", "revision": "FIPS205", "public_bytes": 64,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHA2-128f": {"algorithm": "SLH-DSA-SHA2-128f", "revision": "FIPS205", "public_bytes": 32,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHA2-192f": {"algorithm": "SLH-DSA-SHA2-192f", "revision": "FIPS205", "public_bytes": 48,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHA2-256f": {"algorithm": "SLH-DSA-SHA2-256f", "revision": "FIPS205", "public_bytes": 64,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHAKE-128s": {"algorithm": "SLH-DSA-SHAKE-128s", "revision": "FIPS205", "public_bytes": 32,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHAKE-192s": {"algorithm": "SLH-DSA-SHAKE-192s", "revision": "FIPS205", "public_bytes": 48,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHAKE-256s": {"algorithm": "SLH-DSA-SHAKE-256s", "revision": "FIPS205", "public_bytes": 64,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHAKE-128f": {"algorithm": "SLH-DSA-SHAKE-128f", "revision": "FIPS205", "public_bytes": 32,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHAKE-192f": {"algorithm": "SLH-DSA-SHAKE-192f", "revision": "FIPS205", "public_bytes": 48,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"},
    "SLH-DSA-SHAKE-256f": {"algorithm": "SLH-DSA-SHAKE-256f", "revision": "FIPS205", "public_bytes": 64,
        "prompt": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/prompt.json", "expected": "gen-val/json-files/SLH-DSA-sigVer-FIPS205/expectedResults.json"}
}


def fail(message: str) -> NoReturn:
    print(f"[FAIL] {message}", file=sys.stderr)
    raise SystemExit(1)


def decode_hex(name: str, value: object, *, allow_empty: bool = False) -> bytes:
    if not isinstance(value, str):
        fail(f"{name}: expected a hexadecimal string")
    if value == "" and allow_empty:
        return b""
    if not re.fullmatch(r"(?:[0-9A-F]{2})+", value):
        fail(f"{name}: invalid uppercase hex encoding")
    return bytes.fromhex(value)


def main() -> int:
    helper_value = os.environ.get("HARPY_PQC_ACVP_SIGVER_HELPER")
    if not helper_value:
        fail("HARPY_PQC_ACVP_SIGVER_HELPER must point to the compiled verification helper")
    helper = pathlib.Path(helper_value).resolve()
    if not helper.is_file() or not os.access(helper, os.X_OK):
        fail("compiled ACVP signature-verification helper is missing or not executable")

    try:
        fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read signature-verification fixture: {exc}")

    upstream = fixture.get("upstream", {})
    commit = upstream.get("commit", "")
    if upstream.get("repository") != "https://github.com/usnistgov/ACVP-Server":
        fail("fixture does not point to the official NIST ACVP repository")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        fail("fixture upstream commit is not an immutable Git SHA")
    if fixture.get("schema_version") != 1:
        fail("unsupported signature-verification fixture schema")

    vectors = fixture.get("vectors")
    if not isinstance(vectors, list) or len(vectors) != 30:
        fail("expected exactly 30 selected signature-verification cases")

    seen: dict[str, set[bool]] = {name: set() for name in HELPER_ALGORITHMS}
    for vector in vectors:
        if not isinstance(vector, dict):
            fail("each signature-verification vector must be an object")
        parameter_set = vector.get("parameter_set")
        if parameter_set not in HELPER_ALGORITHMS:
            fail(f"unsupported parameter set: {parameter_set}")
        spec = HELPER_ALGORITHMS[parameter_set]
        if vector.get("algorithm") != ("ML-DSA" if parameter_set.startswith("ML-DSA") else "SLH-DSA"):
            fail(f"{parameter_set}: incorrect algorithm family")
        if vector.get("revision") != spec["revision"]:
            fail(f"{parameter_set}: unexpected FIPS revision")
        if vector.get("signature_interface") != "external" or vector.get("pre_hash") != "pure":
            fail(f"{parameter_set}: vector is not an external pure-message signature case")
        if spec["algorithm"] != parameter_set:
            fail(f"{parameter_set}: helper algorithm mapping is not exact")

        tc_id = vector.get("tc_id")
        valid = vector.get("expected_valid")
        if not isinstance(tc_id, int) or tc_id <= 0 or not isinstance(valid, bool):
            fail(f"{parameter_set}: invalid ACVP test-case metadata")
        if valid in seen[parameter_set]:
            fail(f"{parameter_set}: duplicate accept/reject expectation")
        seen[parameter_set].add(valid)

        source = vector.get("source", {})
        if not isinstance(source, dict):
            fail(f"{parameter_set}: invalid source provenance object")
        if source.get("prompt_path") != spec["prompt"]:
            fail(f"{parameter_set}: unexpected ACVP prompt path")
        if source.get("expected_results_path") != spec["expected"]:
            fail(f"{parameter_set}: unexpected ACVP expected-results path")
        for key in ("prompt_blob_sha", "expected_results_blob_sha"):
            value = source.get(key, "")
            if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{40}", value):
                fail(f"{parameter_set}: missing or invalid pinned source blob SHA")

        public_key = decode_hex("public_key_hex", vector.get("public_key_hex"))
        message = decode_hex("message_hex", vector.get("message_hex"), allow_empty=True)
        context = decode_hex("context_hex", vector.get("context_hex", ""), allow_empty=True)
        signature = decode_hex("signature_hex", vector.get("signature_hex"))
        if len(public_key) != spec["public_bytes"]:
            fail(f"{parameter_set}: public-key length mismatch")
        if len(message) > 16384:
            fail(f"{parameter_set}: test message exceeds the helper input bound")
        if len(context) > 255:
            fail(f"{parameter_set}: context string exceeds the FIPS limit")
        if not signature or len(signature) > 65536:
            fail(f"{parameter_set}: invalid signature length")

        # All vectors and all written files are public test inputs, never production key material.
        with tempfile.TemporaryDirectory(prefix="harpy-pqc-sigver-") as temp_dir:
            temp = pathlib.Path(temp_dir)
            files = {
                "public": temp / "public-key.bin",
                "message": temp / "message.bin",
                "context": temp / "context.bin",
                "signature": temp / "signature.bin",
            }
            files["public"].write_bytes(public_key)
            files["message"].write_bytes(message)
            files["context"].write_bytes(context)
            files["signature"].write_bytes(signature)
            for path in files.values():
                os.chmod(path, 0o600)

            env = os.environ.copy()
            env["HARPY_ACVP_TC_ID"] = str(tc_id)
            expected = "accept" if valid else "reject"
            try:
                completed = subprocess.run(
                    [str(helper), spec["algorithm"], str(files["public"]),
                     str(files["message"]), str(files["context"]),
                     str(files["signature"]), expected],
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    env=env,
                )
            except subprocess.TimeoutExpired:
                fail(f"{parameter_set} tcId={tc_id}: verification timed out")
            if completed.returncode != 0:
                detail = completed.stderr.strip() or completed.stdout.strip() or "no diagnostic"
                fail(f"{parameter_set} tcId={tc_id}: {detail}")
            print(completed.stdout.strip())

    for parameter_set, outcomes in seen.items():
        if outcomes != {True, False}:
            fail(f"{parameter_set}: fixture must contain one accepted and one rejected signature")

    print(
        "All 30 selected NIST ACVP signature-verification cases passed. "
        "This is not a complete ACVP session, CAVP validation, FIPS 140 module validation, "
        "side-channel evaluation, interoperability assessment, or production-readiness approval."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
