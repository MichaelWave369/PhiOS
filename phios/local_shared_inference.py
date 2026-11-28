"""Shared PhiServe protocol pilot; two isolated logical clients, no app integration."""

import argparse
import getpass
import http.client
import json
import re
import time
import warnings

from phios.local_chat_smoke import valid_model

HOST = "127.0.0.1"
PORT = 11435
MAX_BODY = 2 * 1024 * 1024
CLIENTS = (("scout", "PHI-SCOUT-369"), ("skeptic", "PHI-SKEPTIC-369"))


def request(method, path, token, timeout, payload=None):
    if (method, path) not in {
        ("GET", "/health"), ("GET", "/api/tags"), ("GET", "/api/ps"),
        ("POST", "/api/chat"),
    }:
        raise ValueError("unsupported route")
    headers = {"Accept": "application/json", "Authorization": "Bearer " + token}
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    conn = http.client.HTTPConnection(HOST, PORT, timeout=timeout)
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("service request refused")
        data = response.read(MAX_BODY + 1)
        if len(data) > MAX_BODY:
            raise ValueError("response exceeds limit")
        result = json.loads(data)
        if not isinstance(result, dict) or result.get("error"):
            raise ValueError("invalid response")
        return result
    finally:
        conn.close()


def aliases(value):
    rows = value.get("models")
    if not isinstance(rows, list) or len(rows) > 4096:
        raise ValueError("invalid model list")
    names = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("invalid model entry")
        name = row.get("name", row.get("model"))
        if (not isinstance(name, str) or not 0 < len(name) <= 128
                or row.get("name", name) != name or row.get("model", name) != name
                or name in names or row.get("remote_host") or row.get("remote_model")):
            raise ValueError("ambiguous model entry")
        names.append(name)
    return names


def smoke(model, token, timeout=60):
    if (not valid_model(model) or "cloud" in model.lower()
            or not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9._~-]{20,512}", token)
            or type(timeout) is not int or not 1 <= timeout <= 120):
        raise ValueError("invalid pilot configuration")
    request("GET", "/health", token, timeout)
    if model not in aliases(request("GET", "/api/tags", token, timeout)):
        raise ValueError("unregistered model")
    before = aliases(request("GET", "/api/ps", token, timeout))
    if before not in ([], [model]):
        raise ValueError("different resident model; refusing switch")
    observations = []
    for client, marker in CLIENTS:
        started = time.monotonic()
        response = request("POST", "/api/chat", token, timeout, {
            "model": model, "stream": False,
            "messages": [{"role": "user", "content": f"Reply with only {marker}."}],
            "options": {"temperature": 0, "num_predict": 64},
        })
        elapsed = round(time.monotonic() - started, 3)
        message = response.get("message")
        if (response.get("model") != model or response.get("done") is not True
                or response.get("done_reason") not in (None, "stop")
                or not isinstance(message, dict) or message.get("role") != "assistant"
                or message.get("tool_calls") or not isinstance(message.get("content"), str)
                or not 0 < len(message["content"].strip()) <= 512):
            raise ValueError("unqualified chat response")
        resident = aliases(request("GET", "/api/ps", token, timeout))
        if resident != [model]:
            raise ValueError("unexpected reported residency")
        observations.append({
            "logical_client": client, "exact_match": message["content"].strip() == marker,
            "wall_seconds": elapsed, "reported_resident_alias_matches": True,
        })
    passed = all(row["exact_match"] for row in observations)
    return {
        "schema": "phios.local-intelligence.phiserve-shared.r05",
        "status": "SHARED_ALIAS_MATCH_REVIEW_ONLY" if passed else "RESPONSE_MISMATCH",
        "initial_alias_reported_resident": before == [model],
        "clients": observations,
        "native_companion_integration_verified": False,
        "process_reuse_verified": False,
        "offline_execution_verified": False,
        "gpu_execution_verified": False,
        "memory_savings_verified": False,
        "authority_granted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--run-live", action="store_true")
    parser.add_argument("--confirm-dedicated-offline-daemon", action="store_true")
    args = parser.parse_args()
    if not (args.run_live and args.confirm_dedicated_offline_daemon):
        print(json.dumps({"status": "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"}))
        return 2
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            token = getpass.getpass("Private PhiServe bearer token: ")
        result = smoke(args.model, token, args.timeout)
    except (OSError, ValueError, http.client.HTTPException, EOFError,
            RecursionError, getpass.GetPassWarning):
        print(json.dumps({"status": "SERVICE_OR_RESPONSE_UNQUALIFIED"}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] == "SHARED_ALIAS_MATCH_REVIEW_ONLY" else 3


if __name__ == "__main__":
    raise SystemExit(main())
