"""Independent finite oracle fixtures and native report rejection controls."""

import hashlib
import json

import pytest

from phios import local_genesis_review as lab


def native_fixture(seeds=1):
    rows = [lab.oracle(seed) for seed in range(seeds)]
    totals = {key: sum(row[key] for row in rows) for key in lab.FIELDS}
    return {
        "seeds": seeds, "composites_per_seed": 9, "totals": totals,
        "accuracy": {key: totals[key] / totals["cases"] for key in lab.ACCURACY},
        "detection": {key: totals[key] / (9 * seeds) for key in lab.DETECTION},
        "observations_per_seed": {"sender_primitives": 6, "bridge_pairs": 2, "cold_composites": 18},
        "per_seed": rows,
    }


def test_pinned_native_summary():
    # Published PhiGenesis 007 summary at the pinned source commit.
    assert native_fixture(90)["totals"] == {
        "composed": 23490, "transferred": 23490, "cold": 23490,
        "unaligned": 812, "nonlinear_detected": 810,
        "corrupted_detected": 792, "cases": 23490,
    }


def test_seed_zero_reference():
    assert lab.oracle(0) == {
        "composed": 261, "transferred": 261, "cold": 261,
        "unaligned": 29, "nonlinear_detected": 9,
        "corrupted_detected": 9, "cases": 261,
    }


def test_full_receipt_review():
    raw = json.dumps(native_fixture(90)).encode()
    result = lab.review(raw)
    assert result["status"] == "FINITE_ORACLE_MATCH_REVIEW_ONLY"
    assert result["receipt_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["heldout_pairs"] == 23490
    assert result["corruption_probe_misses"] == 18
    for key in ("validation_cost_accounted", "native_execution_verified",
                "independent_source_authentication", "general_intelligence_proven",
                "consciousness_inferred", "production_authorized", "authority_granted"):
        assert result[key] is False


@pytest.mark.parametrize("field,value", [
    ("seeds", True), ("seeds", 91), ("composites_per_seed", 8),
    ("accuracy", {"composed": True}), ("detection", {}),
    ("observations_per_seed", {"sender_primitives": 0}),
    ("per_seed", []), ("totals", {}),
])
def test_bad_reports(field, value):
    report = native_fixture()
    report[field] = value
    with pytest.raises(ValueError):
        lab.review(json.dumps(report).encode())


def test_seed_mismatch_even_with_correct_aggregate():
    report = native_fixture(2)
    report["per_seed"][0]["unaligned"] += 1
    report["per_seed"][1]["unaligned"] -= 1
    with pytest.raises(ValueError):
        lab.review(json.dumps(report).encode())


def test_summary_without_raw_rows_refused():
    report = native_fixture()
    del report["per_seed"]
    with pytest.raises(ValueError):
        lab.review(json.dumps(report).encode())


@pytest.mark.parametrize("raw", [b"", b"bad", b"\xff", b"x" * (lab.MAX_BYTES + 1),
                                  b'{"seeds":1,"seeds":2}'])
def test_invalid_bytes(raw):
    with pytest.raises(ValueError):
        lab.review(raw)


def test_cli(tmp_path, monkeypatch, capsys):
    path = tmp_path / "receipt.json"
    raw = json.dumps(native_fixture()).encode()
    path.write_bytes(raw)
    monkeypatch.setattr("sys.argv", ["review", "--receipt", str(path)])
    assert lab.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "FINITE_ORACLE_MATCH_REVIEW_ONLY"
    assert path.read_bytes() == raw
    path.write_bytes(b"bad")
    assert lab.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "UNQUALIFIED_NATIVE_RECEIPT"
