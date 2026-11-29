import json

import pytest

from phios import local_independence_field as field


MODEL = "qwen3:4b"


def backend(monkeypatch, *, before="UNVERIFIED", after="UNVERIFIED",
            changed=False, chat_status="LOOPBACK_CHAT_MATCH_REVIEW_ONLY", failed=False):
    calls = []
    inventories = iter([
        {"status": "API_REPORTED", "models": [
            {"name": MODEL, "declared_bytes": 100, "location": before}]},
        {"status": "API_REPORTED", "models": [
            {"name": MODEL, "declared_bytes": 101 if changed else 100, "location": after}]},
    ])

    def probe():
        calls.append("inventory")
        return next(inventories)

    def smoke(model, timeout):
        assert (model, timeout) == (MODEL, 120)
        calls.append("chat")
        if failed:
            raise ValueError("synthetic failure")
        return {"status": chat_status, "authority_granted": False}

    def gpu():
        calls.append("gpu")
        return {"status": "unavailable", "devices": []}

    monkeypatch.setattr(field.local_intelligence, "probe_ollama", probe)
    monkeypatch.setattr(field.local_chat_smoke, "smoke", smoke)
    monkeypatch.setattr(field.gpu_observer, "observe", gpu)
    return calls


def test_field_campaign_reuses_native_probes(monkeypatch):
    calls = backend(monkeypatch)
    result = field.campaign(MODEL, observe_gpu=True)
    assert calls == ["inventory", "gpu", "chat", "gpu", "inventory"]
    assert result["status"] == "FIELD_CHAT_MATCH_REVIEW_ONLY"
    assert result["catalog_entry_matches"] is True
    assert result["selected_model"] == MODEL
    assert result["gpu_before"]["status"] == "unavailable"
    for key in ("offline_execution_verified", "checkpoint_identity_verified",
                "gpu_execution_verified", "peak_vram_verified",
                "native_companion_integration_verified", "production_authorized",
                "authority_granted"):
        assert result[key] is False


def test_gpu_not_called_by_default(monkeypatch):
    calls = backend(monkeypatch)
    assert field.campaign(MODEL)["gpu_before"] is None
    assert calls == ["inventory", "chat", "inventory"]


def test_cloud_refused_before_inference(monkeypatch):
    calls = backend(monkeypatch, before="CLOUD_REFERENCE")
    assert field.campaign(MODEL)["status"] == "INVENTORY_UNQUALIFIED"
    assert calls == ["inventory"]


@pytest.mark.parametrize("kwargs", [{"changed": True}, {"after": "CLOUD_REFERENCE"}])
def test_catalog_drift_not_success(monkeypatch, kwargs):
    backend(monkeypatch, **kwargs)
    result = field.campaign(MODEL)
    assert result["status"] == "CATALOG_CONTINUITY_UNQUALIFIED"
    assert result["catalog_entry_matches"] is False
    assert result["chat"]["status"] == "LOOPBACK_CHAT_MATCH_REVIEW_ONLY"


@pytest.mark.parametrize("kwargs,status", [
    ({"chat_status": "RESPONSE_MISMATCH"}, "RESPONSE_MISMATCH"),
    ({"failed": True}, "BACKEND_OR_RESPONSE_UNQUALIFIED"),
])
def test_chat_failures_retained(monkeypatch, kwargs, status):
    calls = backend(monkeypatch, **kwargs)
    assert field.campaign(MODEL)["status"] == status
    assert calls == ["inventory", "chat", "inventory"]


@pytest.mark.parametrize("flags", [[], ["--run-live"], ["--confirm-offline-local-service"]])
def test_no_network_without_both_flags(monkeypatch, capsys, flags):
    calls = backend(monkeypatch)
    monkeypatch.setattr("sys.argv", ["field", "--observe-gpu", *flags])
    assert field.main() == 2
    assert not calls
    assert json.loads(capsys.readouterr().out)["status"] == "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"


def test_invalid_model_no_probe(monkeypatch):
    calls = backend(monkeypatch)
    with pytest.raises(ValueError):
        field.campaign("qwen3:cloud")
    assert not calls


@pytest.mark.parametrize("status,code", [
    ("LOOPBACK_CHAT_MATCH_REVIEW_ONLY", 0), ("RESPONSE_MISMATCH", 3),
])
def test_cli_exit(monkeypatch, capsys, status, code):
    backend(monkeypatch, chat_status=status)
    monkeypatch.setattr("sys.argv", ["field", "--run-live", "--confirm-offline-local-service"])
    assert field.main() == code
    assert json.loads(capsys.readouterr().out)["authority_granted"] is False
