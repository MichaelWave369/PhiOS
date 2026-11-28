import json

import pytest

from phios import local_shared_inference as pilot


MODEL = "local-assistant"
TOKEN = "private-test-token-123456789"


def backend(monkeypatch, *, initial=(), registered=(MODEL,), wrong=False):
    calls = []
    resident = list(initial)

    def request(method, path, token, timeout, payload=None):
        assert token == TOKEN
        calls.append((method, path, payload))
        if path == "/health":
            return {"status": "ok"}
        if path in ("/api/tags", "/api/ps"):
            return {"models": [{"name": name, "model": name}
                               for name in (registered if path == "/api/tags" else resident)]}
        resident[:] = [MODEL]
        marker = pilot.CLIENTS[sum(c[0] == "POST" for c in calls) - 1][1]
        return {"model": MODEL, "done": True, "done_reason": "stop",
                "message": {"role": "assistant", "content": "wrong" if wrong else marker}}

    monkeypatch.setattr(pilot, "request", request)
    return calls


def test_shared_alias_with_separate_prompts(monkeypatch):
    calls = backend(monkeypatch)
    result = pilot.smoke(MODEL, TOKEN)
    assert result["status"] == "SHARED_ALIAS_MATCH_REVIEW_ONLY"
    assert not result["initial_alias_reported_resident"]
    posts = [payload for method, _, payload in calls if method == "POST"]
    assert len(posts) == 2
    for payload, (_, marker) in zip(posts, pilot.CLIENTS):
        assert payload == {
            "model": MODEL, "stream": False,
            "messages": [{"role": "user", "content": f"Reply with only {marker}."}],
            "options": {"temperature": 0, "num_predict": 64},
        }
    assert all(row["reported_resident_alias_matches"] for row in result["clients"])
    for key in ("native_companion_integration_verified", "process_reuse_verified",
                "offline_execution_verified", "gpu_execution_verified",
                "memory_savings_verified", "authority_granted"):
        assert result[key] is False
    assert TOKEN not in json.dumps(result)


def test_wrong_answer_is_not_success(monkeypatch):
    backend(monkeypatch, wrong=True)
    assert pilot.smoke(MODEL, TOKEN)["status"] == "RESPONSE_MISMATCH"


@pytest.mark.parametrize("kwargs", [{"registered": ()}, {"initial": ("other",)}])
def test_preflight_refusal_no_chat(monkeypatch, kwargs):
    calls = backend(monkeypatch, **kwargs)
    with pytest.raises(ValueError):
        pilot.smoke(MODEL, TOKEN)
    assert not any(call[0] == "POST" for call in calls)


@pytest.mark.parametrize("value", [
    {}, {"models": [None]}, {"models": [{"name": "a", "model": "b"}]},
    {"models": [{"name": "a"}, {"name": "a"}]},
    {"models": [{"name": "a", "remote_host": "remote"}]},
])
def test_invalid_model_list(value):
    with pytest.raises(ValueError):
        pilot.aliases(value)


@pytest.mark.parametrize("flags", [[], ["--run-live"], ["--confirm-dedicated-offline-daemon"]])
def test_cli_requires_opt_in(monkeypatch, capsys, flags):
    calls = backend(monkeypatch)
    monkeypatch.setattr("sys.argv", ["pilot", "--model", MODEL, *flags])
    monkeypatch.setattr(pilot.getpass, "getpass", lambda _: pytest.fail("unexpected token prompt"))
    assert pilot.main() == 2
    assert not calls
    assert json.loads(capsys.readouterr().out)["status"] == "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"


@pytest.mark.parametrize("status,body", [
    (302, b""), (409, b""), (429, b""), (503, b""),
    (200, b"invalid"), (200, b"x" * (pilot.MAX_BODY + 1)),
])
def test_http_fail_closed(monkeypatch, status, body):
    class Connection:
        def __init__(self, host, port, timeout):
            assert (host, port, timeout) == ("127.0.0.1", 11435, 5)

        def request(self, method, path, body, headers):
            assert headers["Authorization"] == "Bearer " + TOKEN

        def getresponse(self):
            return self

        def read(self, length):
            assert length == pilot.MAX_BODY + 1
            return body[:length]

        def close(self):
            pass

    Connection.status = status
    monkeypatch.setattr(pilot.http.client, "HTTPConnection", Connection)
    with pytest.raises(ValueError):
        pilot.request("GET", "/api/ps", TOKEN, 5)


def test_no_arbitrary_routes():
    with pytest.raises(ValueError):
        pilot.request("POST", "/api/pull", TOKEN, 5)
