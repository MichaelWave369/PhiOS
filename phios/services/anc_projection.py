"""Exact-prefix ANC projection admission for a trusted PhiOS host.

This is not a sandbox or confidentiality guarantee. The host must independently
authorize the input dataset and the semantics of each aggregate disclosure.
"""
from __future__ import annotations

import importlib
import json
import re
from dataclasses import dataclass
from typing import Any

from phios.mandala import AuthorityContext
from phios.services.anc_observation import (
    MAX_CONTEXT,
    MAX_WIRE,
    _bounded,
    _canonical,
    _pairs,
    _reject_constant,
    _sha,
)

PERMISSION = "anc.observation.project"
SOURCE_PIN = "b4af69ddd7dcf9af6818522a097c984ce2d2e2ff"
SCHEMA = "phios.anc.projection.v0.1"
REPORT_SCHEMA = "phi369.anc.snapshot.projection.s1.v1"
_PREFIX = re.compile(r"root(?:/[1-9]){0,3}", re.ASCII)
_SHA = re.compile(r"[0-9a-f]{64}", re.ASCII)
_UINT = re.compile(r"0|[1-9][0-9]{0,80}", re.ASCII)
_SIGNED = re.compile(r"0|-?[1-9][0-9]{0,80}", re.ASCII)
_MAX_SUM = 4096 * (2**256 - 1)


@dataclass(frozen=True, kw_only=True)
class ProjectionInputPin:
    """Trusted host admission of these exact input bytes, not proof of origin."""

    wire_sha256: str
    context_sha256: str

    def __post_init__(self) -> None:
        for value in (self.wire_sha256, self.context_sha256):
            if type(value) is not str or not _SHA.fullmatch(value):
                raise ValueError("independent lowercase input SHA-256 required")


def prefix_permission(prefix: str) -> str:
    if type(prefix) is not str or not _PREFIX.fullmatch(prefix):
        raise ValueError("invalid canonical prefix")
    return f"{PERMISSION}:{prefix}"


def _selection(prefixes: tuple[str, ...]) -> tuple[str, ...]:
    if type(prefixes) is not tuple or not 1 <= len(prefixes) <= 27:
        raise ValueError("one to 27 exact prefixes required")
    for prefix in prefixes:
        prefix_permission(prefix)
    if len(set(prefixes)) != len(prefixes):
        raise ValueError("duplicate projection prefix")
    return tuple(sorted(prefixes))


def _counter(value: Any, maximum: int) -> bool:
    return type(value) is int and 0 <= value <= maximum


def _flow(value: Any) -> int:
    counts = {
        "events", "known_amount_events", "unknown_amount_events",
        "reported_delivered", "reported_not_delivered", "unknown_delivery",
    }
    if type(value) is not dict or set(value) != counts | {"known_amount_sum"}:
        raise RuntimeError("invalid ANC flow fields")
    if not all(_counter(value[k], 4096) for k in counts):
        raise RuntimeError("invalid ANC flow counters")
    if (value["known_amount_events"] + value["unknown_amount_events"] != value["events"]
            or sum(value[k] for k in ("reported_delivered", "reported_not_delivered",
                                      "unknown_delivery")) != value["events"]):
        raise RuntimeError("invalid ANC flow accounting")
    amount = value["known_amount_sum"]
    if type(amount) is not str or not _UINT.fullmatch(amount):
        raise RuntimeError("invalid ANC flow amount")
    total = int(amount)
    known = value["known_amount_events"]
    if not known <= total <= known * (2**256 - 1):
        raise RuntimeError("invalid ANC amount bounds")
    return total


def _validate_row(prefix: str, row: Any) -> None:
    coverage = {"reported_partial_leaves", "unknown_leaves", "unscoped_leaves"}
    directions = {"internal", "incoming", "outgoing"}
    if type(row) is not dict or set(row) != coverage | directions | {
        "capacity", "known_reported_net", "complete"
    }:
        raise RuntimeError("invalid ANC aggregate fields")
    capacity = 9 ** (3 - prefix.count("/"))
    if (type(row["capacity"]) is not int or row["capacity"] != capacity
            or not all(_counter(row[k], capacity) for k in coverage)
            or sum(row[k] for k in coverage) != capacity or row["complete"] is not False):
        raise RuntimeError("invalid ANC aggregate coverage")
    totals = {k: _flow(row[k]) for k in directions}
    if sum(row[k]["events"] for k in directions) > 4096:
        raise RuntimeError("invalid ANC aggregate event count")
    net = row["known_reported_net"]
    if (type(net) is not str or not _SIGNED.fullmatch(net)
            or abs(int(net)) > _MAX_SUM or int(net) != totals["incoming"] - totals["outgoing"]):
        raise RuntimeError("invalid ANC aggregate net")


def _validate_report(report: Any, selected: tuple[str, ...]) -> None:
    fields = {"schema", "snapshot_digest", "requested_prefixes", "prefixes",
              "projection_complete", "authority_granted", "evidence_verified", "real_funds"}
    if type(report) is not dict or set(report) != fields:
        raise RuntimeError("invalid ANC projection fields")
    if report["schema"] != REPORT_SCHEMA or any(
        report[k] is not False for k in
        ("projection_complete", "authority_granted", "evidence_verified", "real_funds")
    ):
        raise RuntimeError("invalid ANC projection flags or schema")
    snap = report["snapshot_digest"]
    if type(snap) is not str or not _SHA.fullmatch(snap):
        raise RuntimeError("invalid ANC snapshot digest")
    rows = report["prefixes"]
    if (report["requested_prefixes"] != list(selected) or type(rows) is not dict
            or set(rows) != set(selected)):
        raise RuntimeError("unexpected ANC projection selection")
    for prefix in selected:
        _validate_row(prefix, rows[prefix])


def project_observation(
    *,
    authority: AuthorityContext,
    input_pin: ProjectionInputPin,
    backend: str,
    wire: bytes,
    context: bytes,
    prefixes: tuple[str, ...],
) -> dict[str, Any]:
    """Admit exact requested prefixes; no inherited or wildcard grants.

    Only trusted host code may supply authority and input_pin. Neither may
    be reconstructed from the same untrusted request that supplies the data.
    """
    if type(authority) is not AuthorityContext or not authority.allows(PERMISSION):
        raise PermissionError(f"{PERMISSION} required")
    selected = _selection(prefixes)
    if not all(authority.allows(prefix_permission(p)) for p in selected):
        raise PermissionError("exact projection prefix permission required")
    if type(input_pin) is not ProjectionInputPin:
        raise PermissionError("trusted input pin required")
    if type(backend) is not str or backend not in ("python", "rust"):
        raise ValueError("explicit Python or Rust backend required")
    _bounded(wire, MAX_WIRE)
    _bounded(context, MAX_CONTEXT)
    if _sha(wire) != input_pin.wire_sha256 or _sha(context) != input_pin.context_sha256:
        raise PermissionError("projection input differs from trusted admission")
    raw = json.loads(
        context.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_reject_constant
    )
    if type(raw) is not dict or set(raw) != {"window_start", "window_end", "as_of", "pockets"}:
        raise ValueError("invalid independent context")
    pockets = raw["pockets"]
    if type(pockets) is not list or not 1 <= len(pockets) <= 729:
        raise ValueError("invalid independent scope size")
    try:
        contract = importlib.import_module("anc.integrations.economic_pocket_p2")
        api = importlib.import_module("anc.integrations.economic_projection_s1")
    except ImportError as exc:
        raise RuntimeError("optional ANC projection backend unavailable") from exc
    ctx = contract.SnapshotContext(raw["window_start"], raw["window_end"],
                                   raw["as_of"], tuple(pockets))
    report = api.analyze_projection(wire, context=ctx, prefixes=selected, backend=backend)
    _validate_report(report, selected)
    return {
        "schema": SCHEMA, "backend": backend, "reference_source_pin": SOURCE_PIN,
        "wire_sha256": input_pin.wire_sha256, "context_sha256": input_pin.context_sha256,
        "selection_sha256": _sha(_canonical(list(selected))),
        "report_sha256": _sha(_canonical(report)),
        "snapshot_digest": report["snapshot_digest"],
        "promotion_status": "not_promoted",
        "authority_granted": False, "evidence_verified": False, "real_funds": False,
        "execution_authority": False, "payment_authority": False,
        "report": report,
    }
