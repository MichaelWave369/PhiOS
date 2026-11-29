"""Opt-in ANC observation service; no payment, promotion or execution effects.

The caller supplies trusted Mandala authority, an independent scope and an
explicit backend. ANC is an optional, locally provisioned trusted dependency.
This is an in-process service, not a hostile-code sandbox.
"""
from __future__ import annotations

import hashlib
import importlib
import json
from typing import Any

from phios.mandala import AuthorityContext

PERMISSION = "anc.observation.analyze"
ANC_SOURCE_PIN = "cfa485ffa5a1be87e8e35bf1ed4486c7e1e08e6c"
SCHEMA = "phios.anc.observation.v0.1"
MAX_WIRE = 2 * 1024 * 1024
MAX_CONTEXT = 32768
MAX_QUERY = 27 * 33 - 1


def _bounded(raw: bytes, maximum: int, *, empty: bool = False) -> None:
    if type(raw) is not bytes or len(raw) > maximum or (not empty and not raw):
        raise ValueError("bounded immutable bytes required")


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate context key")
        out[key] = value
    return out


def _reject_constant(value: str) -> Any:
    raise ValueError("nonfinite context value")


def _canonical(value: Any) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode("ascii")


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def analyze_observation(
    *,
    authority: AuthorityContext,
    backend: str,
    operation: str,
    wire: bytes,
    context: bytes,
    queries: bytes = b"",
) -> dict[str, Any]:
    """Return an unpromoted, request-bound observation report.

    Permission is checked before optional import or processing. AuthorityContext
    must originate in the trusted host, never in a request payload.
    """
    if type(authority) is not AuthorityContext or not authority.allows(PERMISSION):
        raise PermissionError(f"{PERMISSION} permission required")
    if type(backend) is not str or backend not in ("python", "rust"):
        raise ValueError("explicit Python or Rust backend required")
    if type(operation) is not str or operation not in ("snapshot", "relations"):
        raise ValueError("unsupported ANC observation operation")
    _bounded(wire, MAX_WIRE)
    _bounded(context, MAX_CONTEXT)
    _bounded(queries, MAX_QUERY, empty=True)
    if operation == "snapshot" and queries:
        raise ValueError("snapshot does not accept relational queries")
    raw_context = json.loads(
        context.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_reject_constant
    )
    if type(raw_context) is not dict or set(raw_context) != {
        "window_start", "window_end", "as_of", "pockets"
    }:
        raise ValueError("invalid independent scope")
    pockets = raw_context["pockets"]
    if type(pockets) is not list or not 1 <= len(pockets) <= 729:
        raise ValueError("invalid scope size")
    if not queries.isascii():
        raise ValueError("invalid query encoding")
    triples = tuple(tuple(t.split(",")) for t in queries.decode("ascii").split("\n")) if queries else ()
    if len(triples) > 27 or any(len(t) != 3 for t in triples):
        raise ValueError("invalid triple query")
    try:
        contract = importlib.import_module("anc.integrations.economic_pocket_p2")
        api = importlib.import_module("anc.integrations.economic_backend_r7c")
    except ImportError as exc:
        raise RuntimeError("optional ANC backend unavailable") from exc
    ctx = contract.SnapshotContext(
        raw_context["window_start"], raw_context["window_end"],
        raw_context["as_of"], tuple(pockets)
    )
    if operation == "snapshot":
        report = api.analyze_snapshot(wire, context=ctx, backend=backend)
        digest_field = "digest"
    else:
        report = api.analyze_relations(wire, context=ctx, triples=triples, backend=backend)
        digest_field = "snapshot_digest"
    if type(report) is not dict or any(
        report.get(key) is not False for key in
        ("authority_granted", "evidence_verified", "real_funds")
    ):
        raise RuntimeError("unexpected ANC authority flags")
    snapshot_digest = report.get(digest_field)
    if (
        type(snapshot_digest) is not str or len(snapshot_digest) != 64
        or any(c not in "0123456789abcdef" for c in snapshot_digest)
    ):
        raise RuntimeError("invalid ANC snapshot digest")
    if operation == "snapshot":
        if type(report.get("prefixes")) is not dict or len(report["prefixes"]) != 820:
            raise RuntimeError("invalid ANC snapshot report")
    elif report.get("schema") != "phi369.anc.relational.r4b.v1":
        raise RuntimeError("invalid ANC relational report")
    # Local binding receipt, not a signature or proof of backend provenance.
    result = {
        "schema": SCHEMA,
        "backend": backend,
        "operation": operation,
        "reference_source_pin": ANC_SOURCE_PIN,
        "wire_sha256": _sha(wire),
        "context_sha256": _sha(context),
        "queries_sha256": _sha(queries),
        "snapshot_digest": snapshot_digest,
        "report_sha256": _sha(_canonical(report)),
        "promotion_status": "not_promoted",
        "authority_granted": False,
        "evidence_verified": False,
        "real_funds": False,
        "execution_authority": False,
        "payment_authority": False,
        "report": report,
    }
    return result
