#!/usr/bin/env python3
"""Static integrity gate for the pinned HARPY PQC ACVP fixtures."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VECTOR_DIR = ROOT / "tests" / "vectors" / "pqc"


def load_fixture(name: str, expected_count: int) -> dict:
    path = VECTOR_DIR / name
    fixture = json.loads(path.read_text(encoding="utf-8"))
    vectors = fixture.get("vectors")
    if not isinstance(vectors, list) or len(vectors) != expected_count:
        raise SystemExit(f"[FAIL] {name}: expected exactly {expected_count} vectors")
    return fixture


def main() -> int:
    keygen = load_fixture("acvp-keygen-kat.json", 18)
    sigver = load_fixture("acvp-signature-verification.json", 30)

    keygen_sets = {vector.get("parameter_set") for vector in keygen["vectors"]}
    if len(keygen_sets) != 18:
        raise SystemExit("[FAIL] ACVP key-generation fixture must cover 18 unique parameter sets")

    sigver_sets = {vector.get("parameter_set") for vector in sigver["vectors"]}
    if len(sigver_sets) != 15:
        raise SystemExit("[FAIL] ACVP signature-verification fixture must cover 15 unique parameter sets")

    for parameter_set in sigver_sets:
        outcomes = {
            vector.get("expected_valid")
            for vector in sigver["vectors"]
            if vector.get("parameter_set") == parameter_set
        }
        if outcomes != {True, False}:
            raise SystemExit(
                f"[FAIL] {parameter_set}: require exactly positive and negative signature cases"
            )

    for vector in sigver["vectors"]:
        if vector.get("signature_interface") != "external" or vector.get("pre_hash") != "pure":
            raise SystemExit(
                f"[FAIL] {vector.get('parameter_set')}: ACVP vector must use external pure-message mode"
            )

    for fixture_name, fixture in (
        ("acvp-keygen-kat.json", keygen),
        ("acvp-signature-verification.json", sigver),
    ):
        upstream = fixture.get("upstream", {})
        commit = upstream.get("commit", "")
        if upstream.get("repository") != "https://github.com/usnistgov/ACVP-Server":
            raise SystemExit(f"[FAIL] {fixture_name}: unexpected ACVP source repository")
        if len(commit) != 40 or any(c not in "0123456789abcdef" for c in commit):
            raise SystemExit(f"[FAIL] {fixture_name}: ACVP source must be pinned to a full commit SHA")

    print(
        "[PASS] ACVP fixture integrity: 18 key-generation vectors, "
        "30 signature-verification vectors, 15 parameter sets with positive/negative cases"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
