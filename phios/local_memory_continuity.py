"""Read-only native Memoria continuity observations across operator restarts."""

import argparse
import getpass
import hashlib
import http.client
import json
import re
import warnings

from phios import local_memory_scope as scope


def observe(tokens, timeout=10, expected_sha256=None):
    if (not isinstance(tokens, tuple) or len(tokens) != 2
            or any(not isinstance(token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", token)
                   for token in tokens)
            or tokens[0] == tokens[1] or type(timeout) is not int or not 1 <= timeout <= 60):
        raise ValueError("invalid pilot configuration")
    if expected_sha256 is not None and (
        not isinstance(expected_sha256, str)
        or not re.fullmatch(r"[0-9a-f]{64}", expected_sha256)
    ):
        raise ValueError("invalid prior observation digest")
    if scope.request("GET", "/health", None, timeout) != {"status": "ok", "service": "memoria"}:
        raise ValueError("unexpected health contract")
    query = "/memoria/query?limit=2"
    scope.request("GET", query, None, timeout, expected=401)
    observations = []
    ids = set()
    for index, (app, text, token) in enumerate(zip(scope.APPS, scope.TEXTS, tokens)):
        value = scope.request("GET", query, token, timeout)
        items = value.get("items")
        if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
            raise ValueError("expected exactly one synthetic record")
        row = items[0]
        mid = row.get("id")
        timestamp = row.get("timestamp")
        if (type(mid) is not int or not 1 <= mid <= 2**63 - 1 or mid in ids
                or not isinstance(timestamp, str) or not 1 <= len(timestamp) <= 128
                or row.get("tags") != ["synthetic"] or row.get("metadata") != {}
                or type(row.get("encrypted")) is not int or row["encrypted"] != 0
                or type(row.get("importance_score")) not in (int, float)
                or row["importance_score"] != 0.5):
            raise ValueError("unexpected synthetic record metadata")
        ids.add(mid)
        scope.check_query(value, app, text, mid)
        named = scope.request("GET", query + "&app_name=" + app, token, timeout)
        scope.check_query(named, app, text, mid)
        if named != value:
            raise ValueError("inconsistent named and implicit scope")
        scope.request("GET", query + "&app_name=" + scope.APPS[1 - index],
                      token, timeout, expected=403)
        scope.check_recall(scope.request("POST", "/memoria/recall", token, timeout,
                                        {"text": text, "limit": 2}), mid)
        scope.check_recall(scope.request("POST", "/memoria/recall", token, timeout,
                                        {"text": scope.TEXTS[1 - index], "limit": 2}))
        observations.append({
            "app": app, "id": mid, "agent": scope.AGENT, "content": text,
            "timestamp": timestamp, "tags": ["synthetic"], "metadata": {},
            "encrypted": 0, "importance_score": 0.5,
        })
    canonical = json.dumps(observations, ensure_ascii=True, sort_keys=True,
                           separators=(",", ":"), allow_nan=False).encode("utf-8")
    digest = hashlib.sha256(canonical).hexdigest()
    matched = None if expected_sha256 is None else expected_sha256 == digest
    status = ("BASELINE_OBSERVED_REVIEW_ONLY" if matched is None else
              "CONTINUITY_MATCH_REVIEW_ONLY" if matched else "CONTINUITY_MISMATCH")
    return {
        "schema": "phios.local-intelligence.memoria-continuity.r07b",
        "status": status,
        "observation_sha256": digest,
        "prior_observation_matches": matched,
        "synthetic_record_count": 2,
        "scope_and_recall_checks_matched": True,
        "memory_write_requested": False,
        "restart_independently_verified": False,
        "same_database_identity_verified": False,
        "endpoint_identity_verified": False,
        "production_authorized": False,
        "authority_granted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-live", action="store_true")
    parser.add_argument("--confirm-disposable-synthetic-store", action="store_true")
    parser.add_argument("--expected-sha256")
    parser.add_argument("--timeout", type=int, default=10)
    args = parser.parse_args()
    if not (args.run_live and args.confirm_disposable_synthetic_store):
        print(json.dumps({"status": "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED"}))
        return 2
    try:
        if args.expected_sha256 is not None and not re.fullmatch(r"[0-9a-f]{64}", args.expected_sha256):
            raise ValueError("invalid prior digest")
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            tokens = tuple(getpass.getpass(app + " disposable token: ") for app in scope.APPS)
        result = observe(tokens, args.timeout, args.expected_sha256)
    except (OSError, ValueError, http.client.HTTPException, EOFError,
            RecursionError, getpass.GetPassWarning):
        print(json.dumps({"status": "PILOT_OR_RESPONSE_UNQUALIFIED"}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 3 if result["status"] == "CONTINUITY_MISMATCH" else 0


if __name__ == "__main__":
    raise SystemExit(main())
