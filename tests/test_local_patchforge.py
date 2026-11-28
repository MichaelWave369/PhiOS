import hashlib
import json

import pytest

from phios import local_patchforge as lab


CORRECT = (
    "def port_bounds(port):\n"
    "    return 1 <= port <= 65535\n\n"
    "def byte_budget(used, requested, limit):\n"
    "    return used >= 0 and requested >= 0 and limit >= 0 and used + requested <= limit\n\n"
    "def retry_limit(attempts, limit):\n"
    "    return attempts >= 0 and limit >= 0 and attempts < limit\n"
)


def candidate(source=CORRECT, **changes):
    return json.dumps({
        "schema": "phios.patchforge.candidate.r04b",
        "base_sha256": lab.BASE_SHA,
        "source": source,
        **changes,
    }).encode("utf-8")


def test_complete_repair():
    raw = candidate()
    result = lab.review(raw)
    assert result["status"] == "FIXTURE_MATCH_REVIEW_ONLY"
    assert result["base_sha256"] == hashlib.sha256(lab.SOURCE.encode()).hexdigest()
    assert result["candidate_sha256"] == hashlib.sha256(raw).hexdigest()
    assert result["replacement_source_sha256"] == hashlib.sha256(CORRECT.encode()).hexdigest()
    assert [row["total"] for row in result["tasks"]] == [11, 216, 36]
    assert all(row["passed"] == row["total"] for row in result["tasks"])
    assert all(row["baseline_passed"] < row["passed"] for row in result["tasks"])
    for key in ("candidate_code_executed", "source_file_written", "repository_modified",
                "general_correctness_verified", "model_origin_verified", "authority_granted"):
        assert result[key] is False
    assert "return " not in json.dumps(result)


def test_unchanged_original_fails():
    result = lab.review(candidate(lab.SOURCE))
    assert result["status"] == "FIXTURE_MISMATCH"
    assert all(row["passed"] == row["baseline_passed"] for row in result["tasks"])


@pytest.mark.parametrize("source", [
    "import os\n" + CORRECT,
    "print('test')\n" + CORRECT,
    "@decorator\n" + CORRECT,
    CORRECT.replace("def port_bounds", "async def port_bounds"),
    CORRECT.replace("port_bounds(port)", "port_bounds(port=1)"),
    CORRECT.replace("port_bounds(port)", "port_bounds(port: int)"),
    CORRECT.replace("port_bounds(port)", "port_bounds(port, /)"),
    CORRECT.replace("port_bounds(port)", "port_bounds(*port)"),
    CORRECT.replace("port_bounds(port)", "port_bounds(other)"),
    CORRECT.replace("port_bounds(port)", "port_bounds(port) -> bool"),
    CORRECT.replace("    return 1", "    x = 0\n    return 1"),
    CORRECT.replace("1 <= port <= 65535", "__import__('os')"),
    CORRECT.replace("1 <= port <= 65535", "port.real > 0"),
    CORRECT.replace("1 <= port <= 65535", "True"),
    CORRECT + "\n# type: ignore\n",
    CORRECT + "\ndef extra():\n    return 1\n",
    CORRECT + "\x00",
    CORRECT.replace("\n", "\r\n"),
    CORRECT + "# " + "x" * lab.MAX_SOURCE,
    "",
])
def test_unapproved_source(source):
    with pytest.raises(ValueError):
        lab.review(candidate(source))


def test_wrong_base_and_envelope():
    for raw in (candidate(base_sha256="0" * 64), candidate(extra=True),
                candidate(schema="wrong"), b'{"source":"a","source":"b"}'):
        with pytest.raises(ValueError):
            lab.review(raw)


def test_suite_is_source_pinned():
    task = lab.suite()
    assert task["base_sha256"] == lab.BASE_SHA
    assert task["source"] == lab.SOURCE
    assert len(task["requirements"]) == 3


def test_cli_does_not_write_candidate(tmp_path, monkeypatch, capsys):
    path = tmp_path / "candidate.json"
    raw = candidate()
    path.write_bytes(raw)
    monkeypatch.setattr("sys.argv", ["patchforge", "review", "--candidate", str(path)])
    assert lab.main() == 0
    assert json.loads(capsys.readouterr().out)["status"] == "FIXTURE_MATCH_REVIEW_ONLY"
    assert path.read_bytes() == raw
    assert list(tmp_path.iterdir()) == [path]
