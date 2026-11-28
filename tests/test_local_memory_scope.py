"""Synthetic protocol fixtures; no network or real memory stores."""

import json

import pytest

from phios import local_memory_scope as pilot


TOKENS = ("a" * 43, "b" * 43)


def backend(monkeypatch, *, existing=False, leak=False, grant=False):
    records = {app: [] for app in pilot.APPS}
    if existing:
        records[pilot.APPS[0]].append({"id": 7})
    calls = []

    def request(method, path, token, timeout, payload=None, *, expected=200):
        calls.append((method, path, token, payload, expected))
        if path == "/health":
            return {"status": "ok", "service": "memoria"}
        if token is None:
            assert expected == 401
            return {}
        app = pilot.APPS[TOKENS.index(token)]
        if path.startswith("/memoria/query"):
            if "&app_name=" in path and not path.endswith("=" + app):
                assert expected == 403
                if grant:
                    raise ValueError("unexpected HTTP status")
                return {}
            return {"count": len(records[app]), "items": records[app]}
        if path == "/memoria/store":
            if payload["app_name"] != app:
                assert expected == 403
                return {}
            mid = sum(len(rows) for rows in records.values()) + 1
            records[app].append({**payload, "id": mid})
            return {"id": mid, "status": "stored", "index_status": "HELD"}
        if path == "/memoria/semantic":
            assert expected == 503
            return {}
        rows = [row for row in records[app] if row["content"] == payload["text"]]
        if leak and not rows:
            rows = [{"id": 999}]
        return {"method": "ephemeral-lexical-jaccard/v1", "authority": "NONE",
                "items": [{"id": row["id"], "score": {"numerator": 1, "denominator": 1}}
                          for row in rows]}

    monkeypatch.setattr(pilot, "request", request)
    return calls, records


def test_native_synthetic_scope(monkeypatch):
    calls, records = backend(monkeypatch)
    result = pilot.smoke(TOKENS)
    assert result["status"] == "SYNTHETIC_SCOPE_MATCH_REVIEW_ONLY"
    assert result["synthetic_records_stored"] == 2
    assert all(len(rows) == 1 for rows in records.values())
    assert sum(c[1] == "/memoria/store" and c[4] == 403 for c in calls) == 2
    assert not result["production_authorized"]
    assert not result["restart_persistence_verified"]
    assert not result["whole_database_isolation_verified"]
    serialized = json.dumps(result)
    assert all(secret not in serialized for secret in (*TOKENS, *pilot.TEXTS))


@pytest.mark.parametrize("option", ["existing", "grant"])
def test_preflight_rejects_before_positive_writes(monkeypatch, option):
    calls, _ = backend(monkeypatch, **{option: True})
    with pytest.raises(ValueError):
        pilot.smoke(TOKENS)
    assert not any(c[1] == "/memoria/store" and c[4] == 200 for c in calls)


def test_cross_scope_recall_leak_refused(monkeypatch):
    backend(monkeypatch, leak=True)
    with pytest.raises(ValueError):
        pilot.smoke(TOKENS)


@pytest.mark.parametrize("tokens", [("short", "short"), (TOKENS[0], TOKENS[0]), (TOKENS[0],)])
def test_invalid_credentials_no_requests(monkeypatch, tokens):
    calls, _ = backend(monkeypatch)
    with pytest.raises(ValueError):
        pilot.smoke(tokens)
    assert calls == []


@pytest.mark.parametrize("flags", [[], ["--run-live"], ["--confirm-disposable-synthetic-store"]])
def test_opt_in(monkeypatch, capsys, flags):
    calls, _ = backend(monkeypatch)
    monkeypatch.setattr("sys.argv", ["pilot", *flags])
    monkeypatch.setattr(pilot.getpass, "getpass", lambda _: pytest.fail("unexpected input"))
    assert pilot.main() == 2
    assert not calls
    assert json.loads(capsys.readouterr().out)["status"] == "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"


@pytest.mark.parametrize("status", [302, 403, 500])
def test_unexpected_http_status(monkeypatch, status):
    class Connection:
        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("127.0.0.1", 8370, 5)

        def request(self, method, path, body, headers):
            assert headers["Authorization"] == "Bearer " + TOKENS[0]

        def getresponse(self):
            return self

        def close(self):
            pass

    Connection.status = status
    monkeypatch.setattr(pilot.http.client, "HTTPConnection", Connection)
    with pytest.raises(ValueError):
        pilot.request("GET", "/memoria/query?limit=2", TOKENS[0], 5)


def test_unapproved_route():
    with pytest.raises(ValueError):
        pilot.request("DELETE", "/memoria/1", TOKENS[0], 5)
