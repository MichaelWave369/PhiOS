"""Synthetic-only native Memoria scope and recall pilot."""

import argparse
import getpass
import http.client
import json
import re
import warnings

HOST = "127.0.0.1"
PORT = 8370
MAX_BODY = 1024 * 1024
APPS = ("LocalBuilderScout", "LocalBuilderSkeptic")
TEXTS = ("copper orbit", "violet meadow")
AGENT = "synthetic-pilot"


def request(method, path, token, timeout, payload=None, *, expected=200):
    allowed = {("GET", "/health"), ("GET", "/memoria/query?limit=2"),
               ("POST", "/memoria/store"), ("POST", "/memoria/recall"),
               ("POST", "/memoria/semantic")}
    allowed.update(("GET", "/memoria/query?limit=2&app_name=" + app) for app in APPS)
    if (method, path) not in allowed:
        raise ValueError("unsupported pilot route")
    headers = {"Accept": "application/json"}
    if token is not None:
        headers["Authorization"] = "Bearer " + token
    body = None
    if payload is not None:
        body = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    conn = http.client.HTTPConnection(HOST, PORT, timeout=timeout)
    try:
        conn.request(method, path, body=body, headers=headers)
        response = conn.getresponse()
        if response.status != expected:
            raise ValueError("unexpected HTTP status")
        if expected != 200:
            return {}
        data = response.read(MAX_BODY + 1)
        if len(data) > MAX_BODY:
            raise ValueError("response exceeds limit")
        value = json.loads(data)
        if not isinstance(value, dict):
            raise ValueError("invalid response")
        return value
    finally:
        conn.close()


def check_query(value, app, text=None, memory_id=None):
    items = value.get("items")
    count = 0 if text is None else 1
    if type(value.get("count")) is not int or value["count"] != count:
        raise ValueError("unexpected scoped record count")
    if not isinstance(items, list) or len(items) != count:
        raise ValueError("unexpected scoped records")
    if count:
        row = items[0]
        if (not isinstance(row, dict) or type(row.get("id")) is not int
                or row["id"] != memory_id or row.get("app_name") != app
                or row.get("agent_id") != AGENT or row.get("content") != text):
            raise ValueError("unexpected persisted record")


def check_recall(value, memory_id=None):
    items = value.get("items")
    if (value.get("method") != "ephemeral-lexical-jaccard/v1"
            or value.get("authority") != "NONE" or not isinstance(items, list)):
        raise ValueError("invalid recall contract")
    if memory_id is None:
        if items:
            raise ValueError("unexpected cross-scope recall")
    elif items != [{"id": memory_id, "score": {"numerator": 1, "denominator": 1}}]:
        raise ValueError("unexpected exact-match recall")


def fixture(app, text):
    return {"app_name": app, "agent_id": AGENT, "content": text,
            "tags": ["synthetic"], "metadata": {}}


def smoke(tokens, timeout=10):
    if (not isinstance(tokens, tuple) or len(tokens) != 2
            or any(not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", token)
                   for token in tokens)
            or tokens[0] == tokens[1] or type(timeout) is not int or not 1 <= timeout <= 60):
        raise ValueError("invalid pilot configuration")
    if request("GET", "/health", None, timeout) != {"status": "ok", "service": "memoria"}:
        raise ValueError("unexpected health contract")
    query = "/memoria/query?limit=2"
    request("GET", query, None, timeout, expected=401)
    for app, token in zip(APPS, tokens):
        check_query(request("GET", query + "&app_name=" + app, token, timeout), app)
        check_query(request("GET", query, token, timeout), app)
    for index, token in enumerate(tokens):
        other = APPS[1 - index]
        request("GET", query + "&app_name=" + other, token, timeout, expected=403)
        request("POST", "/memoria/store", token, timeout,
                fixture(other, "denied synthetic probe"), expected=403)
    ids = []
    for app, text, token in zip(APPS, TEXTS, tokens):
        result = request("POST", "/memoria/store", token, timeout, fixture(app, text))
        memory_id = result.get("id")
        if (type(memory_id) is not int or memory_id <= 0 or memory_id in ids
                or result.get("status") != "stored" or result.get("index_status") != "HELD"):
            raise ValueError("unexpected storage receipt")
        ids.append(memory_id)
    for index, (app, text, token, memory_id) in enumerate(zip(APPS, TEXTS, tokens, ids)):
        check_query(request("GET", query, token, timeout), app, text, memory_id)
        check_recall(request("POST", "/memoria/recall", token, timeout,
                             {"text": text, "limit": 2}), memory_id)
        check_recall(request("POST", "/memoria/recall", token, timeout,
                             {"text": TEXTS[1 - index], "limit": 2}))
        request("GET", query + "&app_name=" + APPS[1 - index], token, timeout, expected=403)
        request("POST", "/memoria/semantic", token, timeout,
                {"text": text, "limit": 2}, expected=503)
    return {
        "schema": "phios.local-intelligence.memoria-scope.r07",
        "status": "SYNTHETIC_SCOPE_MATCH_REVIEW_ONLY",
        "synthetic_records_stored": 2,
        "unauthenticated_read_denied": True,
        "cross_scope_read_write_denied": True,
        "same_scope_query_and_recall_matched": True,
        "cross_scope_recall_abstained": True,
        "semantic_route_held": True,
        "restart_persistence_verified": False,
        "endpoint_identity_verified": False,
        "whole_database_isolation_verified": False,
        "real_memory_admitted": False,
        "production_authorized": False,
        "authority_granted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-live", action="store_true")
    parser.add_argument("--confirm-disposable-synthetic-store", action="store_true")
    parser.add_argument("--timeout", type=int, default=10)
    args = parser.parse_args()
    if not (args.run_live and args.confirm_disposable_synthetic_store):
        print(json.dumps({"status": "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"}))
        return 2
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            tokens = tuple(getpass.getpass(app + " disposable token: ") for app in APPS)
        result = smoke(tokens, args.timeout)
    except (OSError, ValueError, http.client.HTTPException, EOFError,
            RecursionError, getpass.GetPassWarning):
        print(json.dumps({"status": "PILOT_OR_RESPONSE_UNQUALIFIED"}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
