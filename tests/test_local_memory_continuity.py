import json

import pytest

from phios import local_memory_continuity as pilot
from phios import local_memory_scope as scope


TOKENS = ("a" * 43, "b" * 43)


def backend(monkeypatch, *, timestamp="2026-01-01T00:00:00", leak=False,
            extra=False, wrong_content=False, duplicate=False, denied=False):
    calls = []

    def request(method, path, token, timeout, payload=None, *, expected=200):
        calls.append((method, path, token, payload, expected))
        if path == "/health":
            return {"status": "ok", "service": "memoria"}
        if token is None:
            assert expected == 401
            return {}
        index = TOKENS.index(token)
        app, text = scope.APPS[index], scope.TEXTS[index]
        mid = 1 if duplicate else index + 1
        if path.startswith("/memoria/query"):
            if "&app_name=" in path and not path.endswith("=" + app):
                assert expected == 403
                if denied:
                    raise ValueError("scope unexpectedly accessible")
                return {}
            row = {"id": mid, "app_name": app, "agent_id": scope.AGENT,
                   "content": "wrong" if wrong_content else text,
                   "timestamp": timestamp, "tags": ["synthetic"], "metadata": {},
                   "encrypted": 0, "importance_score": 0.5}
            return {"count": 2 if extra else 1, "items": [row, row] if extra else [row]}
        assert path == "/memoria/recall"
        items = ([{"id": mid, "score": {"numerator": 1, "denominator": 1}}]
                 if payload["text"] == text or leak else [])
        return {"method": "ephemeral-lexical-jaccard/v1", "authority": "NONE", "items": items}

    monkeypatch.setattr(scope, "request", request)
    return calls


def test_baseline_and_matching_continuity(monkeypatch):
    calls = backend(monkeypatch)
    baseline = pilot.observe(TOKENS)
    assert baseline["status"] == "BASELINE_OBSERVED_REVIEW_ONLY"
    assert baseline["prior_observation_matches"] is None
    result = pilot.observe(TOKENS, expected_sha256=baseline["observation_sha256"])
    assert result["status"] == "CONTINUITY_MATCH_REVIEW_ONLY"
    assert result["prior_observation_matches"] is True
    assert len(result["observation_sha256"]) == 64
    for key in ("memory_write_requested", "restart_independently_verified",
                "same_database_identity_verified", "endpoint_identity_verified",
                "production_authorized", "authority_granted"):
        assert result[key] is False
    assert all(method == "GET" or path == "/memoria/recall"
               for method, path, *_ in calls)
    assert all(secret not in json.dumps(result) for secret in (*TOKENS, *scope.TEXTS))


def test_changed_timestamp_breaks_continuity(monkeypatch):
    backend(monkeypatch)
    digest = pilot.observe(TOKENS)["observation_sha256"]
    backend(monkeypatch, timestamp="2026-01-02T00:00:00")
    result = pilot.observe(TOKENS, expected_sha256=digest)
    assert result["status"] == "CONTINUITY_MISMATCH"
    assert result["prior_observation_matches"] is False


@pytest.mark.parametrize("option", ["leak", "extra", "wrong_content", "duplicate", "denied"])
def test_unqualified_observations(monkeypatch, option):
    backend(monkeypatch, **{option: True})
    with pytest.raises(ValueError):
        pilot.observe(TOKENS)


@pytest.mark.parametrize("tokens,digest", [
    (("short", "short"), None), (TOKENS, "invalid"),
    ((TOKENS[0], TOKENS[0]), None), (TOKENS, "F" * 64),
])
def test_invalid_input_no_network(monkeypatch, tokens, digest):
    calls = backend(monkeypatch)
    with pytest.raises(ValueError):
        pilot.observe(tokens, expected_sha256=digest)
    assert not calls


@pytest.mark.parametrize("flags", [[], ["--run-live"], ["--confirm-disposable-synthetic-store"]])
def test_cli_requires_both_flags(monkeypatch, capsys, flags):
    calls = backend(monkeypatch)
    monkeypatch.setattr("sys.argv", ["continuity", *flags])
    monkeypatch.setattr(pilot.getpass, "getpass", lambda _: pytest.fail("unexpected token prompt"))
    assert pilot.main() == 2
    assert not calls
    assert json.loads(capsys.readouterr().out)["status"] == "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"


def test_cli_mismatch_exit(monkeypatch, capsys):
    backend(monkeypatch)
    tokens = iter(TOKENS)
    monkeypatch.setattr(pilot.getpass, "getpass", lambda _: next(tokens))
    monkeypatch.setattr("sys.argv", ["continuity", "--run-live",
                                    "--confirm-disposable-synthetic-store",
                                    "--expected-sha256", "0" * 64])
    assert pilot.main() == 3
    assert json.loads(capsys.readouterr().out)["status"] == "CONTINUITY_MISMATCH"
