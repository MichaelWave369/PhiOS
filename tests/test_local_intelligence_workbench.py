import json

import pytest

from phios import local_builder_review, local_intelligence_workbench as lab


def test_catalog_covers_ladder_without_network(monkeypatch):
    monkeypatch.setattr(lab.local_intelligence, "probe_ollama",
                        lambda: pytest.fail("unexpected network probe"))
    result = lab.catalog()
    assert result["status"] == "OFFLINE_CATALOG_REVIEW_ONLY"
    assert len(result["stages"]) == 15
    assert len({stage["rung"] for stage in result["stages"]}) == 15
    assert all(stage["field_qualification"] == "NOT_OBSERVED" for stage in result["stages"])
    assert result["capability_census"]["ollama"]["status"] == "NOT_CHECKED"
    assert result["supported_offline_review_kinds"] == sorted(lab.LIMITS)
    assert not result["authority_granted"]
    assert not result["production_authorized"]


def candidate():
    repairs = [
        {"id": task["id"], "expression": task["buggy"]}
        for task in local_builder_review.TASKS
    ]
    return json.dumps({
        "schema": "phios.local-builder.candidate.r04",
        "repairs": repairs,
    }).encode()


def test_real_builder_mismatch_preserved():
    raw = candidate()
    result = lab.review_artifact("builder", raw)
    assert result["status"] == "FIXTURE_MISMATCH"
    assert result["native_review"] == local_builder_review.review(raw)
    assert not result["authority_granted"]


@pytest.mark.parametrize("kind,module", [
    ("builder", "local_builder_review"),
    ("patchforge", "local_patchforge"),
    ("genesis007", "local_genesis_review"),
])
def test_explicit_review_dispatch(monkeypatch, kind, module):
    def review(raw):
        assert raw == b"fixture"
        return {"status": "TEST_ONLY", "authority_granted": False}

    monkeypatch.setattr(getattr(lab, module), "review", review)
    assert lab.review_artifact(kind, b"fixture")["status"] == "TEST_ONLY"


def test_phibuddy_requires_and_forwards_context(monkeypatch):
    def review(raw, depth, model):
        assert (raw, depth, model) == (b"fixture", "quick", "qwen3:4b")
        return {"status": "TEST_ONLY", "authority_granted": False}

    monkeypatch.setattr(lab.local_companion_review, "review", review)
    with pytest.raises(ValueError):
        lab.review_artifact("phibuddy", b"fixture")
    assert lab.review_artifact("phibuddy", b"fixture", model="qwen3:4b",
                               depth="quick")["status"] == "TEST_ONLY"


@pytest.mark.parametrize("kind,raw,kwargs", [
    ("live", b"fixture", {}),
    ("builder", b"", {}),
    ("builder", b"x" * (lab.LIMITS["builder"] + 1), {}),
    ("builder", b"fixture", {"model": "unexpected"}),
    ("patchforge", b"fixture", {"depth": "quick"}),
])
def test_unsupported_inputs(kind, raw, kwargs):
    with pytest.raises(ValueError):
        lab.review_artifact(kind, raw, **kwargs)


def test_authority_boundary(monkeypatch):
    monkeypatch.setattr(lab.local_builder_review, "review",
                        lambda _: {"status": "TEST_ONLY", "authority_granted": True})
    with pytest.raises(ValueError):
        lab.review_artifact("builder", b"fixture")


def test_cli_preserves_mismatch_and_does_not_write(tmp_path, monkeypatch, capsys):
    path = tmp_path / "candidate.json"
    raw = candidate()
    path.write_bytes(raw)
    monkeypatch.setattr("sys.argv", ["workbench", "review", "--kind", "builder",
                                    "--file", str(path)])
    assert lab.main() == 3
    assert json.loads(capsys.readouterr().out)["status"] == "FIXTURE_MISMATCH"
    assert path.read_bytes() == raw
    path.write_bytes(b"invalid")
    assert lab.main() == 2
    assert json.loads(capsys.readouterr().out)["status"] == "UNQUALIFIED_ARTIFACT"
