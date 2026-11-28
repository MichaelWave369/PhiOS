import hashlib
import json
from pathlib import Path

import pytest

from phios import local_patchforge as forge
from phios import local_patchforge_apply as apply


SOURCE = (
    "def port_bounds(port):\n"
    "    return 1 <= port <= 65535\n\n"
    "def byte_budget(used, requested, limit):\n"
    "    return used >= 0 and requested >= 0 and limit >= 0 and used + requested <= limit\n\n"
    "def retry_limit(attempts, limit):\n"
    "    return attempts >= 0 and limit >= 0 and attempts < limit\n"
)


def candidate(source=SOURCE, base=forge.BASE_SHA):
    return json.dumps({
        "schema": "phios.patchforge.candidate.r04b",
        "base_sha256": base,
        "source": source,
    }).encode("utf-8")


def approval(raw):
    return "APPLY " + hashlib.sha256(raw).hexdigest()


def test_exact_approved_bytes_in_fresh_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    sentinel = tmp_path / apply.FILENAME
    sentinel.write_bytes(b"untouched")
    raw = candidate()
    result = apply.apply_disposable(raw, approval(raw))
    directory = Path(result["workspace"])
    assert directory.parent == tmp_path
    assert directory != tmp_path
    assert result["status"] == "DISPOSABLE_BYTES_VERIFIED"
    assert result["before_sha256"] == forge.BASE_SHA
    assert result["after_sha256"] == hashlib.sha256(SOURCE.encode()).hexdigest()
    assert result["candidate_sha256"] == hashlib.sha256(raw).hexdigest()
    assert (directory / apply.FILENAME).read_bytes() == SOURCE.encode()
    assert list(directory.iterdir()) == [directory / apply.FILENAME]
    assert sentinel.read_bytes() == b"untouched"
    for key in ("candidate_code_executed", "existing_repository_modified",
                "git_or_remote_action", "persistent_authority_granted"):
        assert result[key] is False
    second = apply.apply_disposable(raw, approval(raw))
    assert second["workspace"] != result["workspace"]


@pytest.mark.parametrize("source,base", [
    (forge.SOURCE, forge.BASE_SHA),
    (SOURCE, "0" * 64),
    (SOURCE + "# comment\n", forge.BASE_SHA),
    (SOURCE.replace("    return", "\treturn"), forge.BASE_SHA),
    ("import os\n" + SOURCE, forge.BASE_SHA),
])
def test_reject_before_workspace_creation(tmp_path, monkeypatch, source, base):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    raw = candidate(source, base)
    with pytest.raises(ValueError):
        apply.apply_disposable(raw, approval(raw))
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("answer", ["yes", "APPLY", "APPLY " + "0" * 64])
def test_approval_required(tmp_path, monkeypatch, answer):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    with pytest.raises(ValueError):
        apply.apply_disposable(candidate(), answer)
    assert list(tmp_path.iterdir()) == []


def test_approval_bound_to_complete_envelope(tmp_path, monkeypatch):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    original = candidate()
    changed = original + b" "
    with pytest.raises(ValueError):
        apply.apply_disposable(changed, approval(original))
    assert list(tmp_path.iterdir()) == []


def test_preview_is_read_only(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    file = tmp_path / "candidate.json"
    raw = candidate()
    file.write_bytes(raw)
    monkeypatch.setattr("sys.argv", ["apply", "--candidate", str(file)])
    assert apply.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "PREVIEW_ONLY"
    assert result["replacement_source"] == SOURCE
    assert file.read_bytes() == raw
    assert list(tmp_path.iterdir()) == [file]


def test_cli_wrong_confirmation(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    file = tmp_path / "candidate.json"
    file.write_bytes(candidate())
    monkeypatch.setattr("sys.argv", ["apply", "--candidate", str(file), "--apply-disposable"])
    monkeypatch.setattr(apply.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr(apply.sys.stdout, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _: "no")
    assert apply.main() == 2
    assert "REFUSED_OR_INCOMPLETE" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == [file]


def test_failed_replace_never_reports_success(tmp_path, monkeypatch):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    raw = candidate()

    def fail(*_args):
        raise OSError("synthetic replacement failure")

    monkeypatch.setattr(apply.os, "replace", fail)
    with pytest.raises(OSError):
        apply.apply_disposable(raw, approval(raw))
    directory, = tmp_path.iterdir()
    assert (directory / apply.FILENAME).read_bytes() == forge.SOURCE.encode()


def test_cli_noninteractive_refuses(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(apply.tempfile, "tempdir", str(tmp_path))
    file = tmp_path / "candidate.json"
    file.write_bytes(candidate())
    monkeypatch.setattr("sys.argv", ["apply", "--candidate", str(file), "--apply-disposable"])
    monkeypatch.setattr(apply.sys.stdin, "isatty", lambda: False)
    monkeypatch.setattr("builtins.input", lambda _: pytest.fail("unexpected input"))
    assert apply.main() == 2
    assert "REFUSED_OR_INCOMPLETE" in capsys.readouterr().out
    assert list(tmp_path.iterdir()) == [file]
