"""R0.5b approval binding, authority freshness, and real native replay."""
import hashlib
import os
from dataclasses import replace
from pathlib import Path

import pytest

from phios import vibe_native_admission as admission
from phios.covenant.models import canonical_sha256
from phios.mandala import AuthoritativeAuthorityEvent, AuthorityEventKind
from phios.vibe_native_approval import (
    VibeApprovalError,
    VibeNativeApproval,
    evaluate_authenticated_vibe_review,
    issue_vibe_native_approval,
)

PERMISSION = admission.VIBE_NATIVE_REVIEW_PERMISSION
START = "2026-12-03T19:00:00+00:00"
NOW = "2026-12-03T19:01:00+00:00"
KEY = b"k" * 32


def _hash(data):
    return hashlib.sha256(data).hexdigest()


def _event(kind=AuthorityEventKind.GRANT, sequence=1, effective_at=START, expires_at=None):
    return AuthoritativeAuthorityEvent(
        event_id=f"event-{sequence}", sequence=sequence, kind=kind,
        permission=PERMISSION, authority_source="test:operator",
        effective_at=effective_at, expires_at=expires_at,
    )


def _args(binary, contract, artifact):
    return dict(
        policy=admission.VibeNativeReviewPolicy(
            _hash(binary.read_bytes()), ((_hash(contract), _hash(artifact)),)
        ),
        verifier_path=binary, principal_id="si:test", operator_id="operator:test",
        operator_key=KEY, ceiling=(PERMISSION,), events=(_event(),),
    )


@pytest.fixture
def setup(tmp_path, monkeypatch):
    binary = tmp_path / "verifier"
    binary.write_bytes(b"trusted-verifier-fixture")
    monkeypatch.setattr(admission, "_check_native", lambda *args: True)
    evidence = (b"source fixture", b"contract fixture", b"artifact fixture")
    kwargs = _args(binary, *evidence[1:])
    approval = issue_vibe_native_approval(
        *evidence, **kwargs, approved_at=START, operator_confirmed=True,
    )
    return evidence, kwargs, approval


def test_authenticated_review_and_roundtrip(setup):
    evidence, kwargs, approval = setup
    assert VibeNativeApproval.from_dict(approval.to_dict()) == approval
    receipt = evaluate_authenticated_vibe_review(
        *evidence, **kwargs, approval=approval, evaluated_at=NOW,
    )
    assert receipt["decision"] == "AUTHENTICATED_REVIEW_ELIGIBLE"
    assert receipt["operator_hmac_verified"] is True
    for key in (
        "candidate_executed", "kernel_admitted", "ledger_write_performed",
        "operational_authority", "action_authority", "execution_authority",
        "source_semantics_independently_verified", "publisher_signature_verified",
    ):
        assert receipt[key] is False
    assert receipt["source_sha256"] == _hash(evidence[0])
    claimed = receipt.pop("receipt_sha256")
    assert claimed == canonical_sha256(receipt)


@pytest.mark.parametrize("changed", [
    "source", "contract", "artifact", "key", "operator", "principal", "policy",
    "revoked", "future_event", "ceiling", "expired", "future_approval", "proof",
])
def test_invalid_approval_never_runs_native_verifier(setup, monkeypatch, changed):
    evidence, kwargs, approval = setup
    evidence = list(evidence)
    now = NOW
    if changed in ("source", "contract", "artifact"):
        evidence[("source", "contract", "artifact").index(changed)] += b"changed"
    elif changed == "key":
        kwargs["operator_key"] = b"x" * 32
    elif changed == "operator":
        kwargs["operator_id"] = "operator:other"
    elif changed == "principal":
        kwargs["principal_id"] = "si:other"
    elif changed == "policy":
        kwargs["policy"] = replace(kwargs["policy"], approved_pairs=())
    elif changed in ("revoked", "future_event"):
        when = NOW if changed == "revoked" else "2026-12-03T19:03:00+00:00"
        kwargs["events"] += (_event(AuthorityEventKind.REVOKE, 2, when),)
    elif changed == "ceiling":
        kwargs["ceiling"] = ()
        kwargs["events"] = ()
    elif changed == "expired":
        now = "2026-12-03T19:05:00+00:00"
    elif changed == "future_approval":
        now = "2026-12-03T18:59:59+00:00"
    elif changed == "proof":
        approval = replace(approval, proof_hmac_sha256="0" * 64)

    def forbidden(*args):
        pytest.fail("invalid approval must not access verifier")

    monkeypatch.setattr(admission, "_read_verifier", forbidden)
    with pytest.raises(VibeApprovalError):
        evaluate_authenticated_vibe_review(*evidence, **kwargs, approval=approval,
                                           evaluated_at=now)


def test_expiry_is_bounded_by_known_transition(setup):
    evidence, kwargs, _ = setup
    kwargs["events"] = (_event(expires_at=NOW),)
    approval = issue_vibe_native_approval(
        *evidence, **kwargs, approved_at=START, operator_confirmed=True,
    )
    assert approval.expires_at == NOW
    with pytest.raises(VibeApprovalError, match="expired"):
        evaluate_authenticated_vibe_review(*evidence, **kwargs, approval=approval,
                                           evaluated_at=NOW)


def test_issuance_requires_confirmation_and_current_permission(setup):
    evidence, kwargs, _ = setup
    with pytest.raises(VibeApprovalError, match="confirmation"):
        issue_vibe_native_approval(*evidence, **kwargs, approved_at=START,
                                  operator_confirmed=False)
    kwargs["events"] = ()
    with pytest.raises(VibeApprovalError, match="does not permit"):
        issue_vibe_native_approval(*evidence, **kwargs, approved_at=START,
                                  operator_confirmed=True)


def test_recheck_rejects_changed_verifier(setup):
    evidence, kwargs, approval = setup
    kwargs["verifier_path"].write_bytes(b"tampered")
    with pytest.raises(VibeApprovalError, match="no longer matches"):
        evaluate_authenticated_vibe_review(*evidence, **kwargs, approval=approval,
                                           evaluated_at=NOW)


def test_wire_rejects_extra_fields_and_wrong_types(setup):
    _, _, approval = setup
    for value in (
        {**approval.to_dict(), "execution_authority": True},
        {**approval.to_dict(), "operator_id": True},
        {**approval.to_dict(), "schema": "other"},
    ):
        with pytest.raises(VibeApprovalError):
            VibeNativeApproval.from_dict(value)


def test_real_pinned_vibe_authenticated_review():
    root = os.environ.get("PHIOS_VIBE_WITNESS_DIR")
    if not root:
        pytest.skip("real producer witness required by dedicated interop workflow")
    directory = Path(root)
    binary = directory / "verifier"
    evidence = tuple((directory / name).read_bytes() for name in (
        "project/intent.vibe", "contract.txt", "artifact.rs",
    ))
    kwargs = _args(binary, *evidence[1:])
    approval = issue_vibe_native_approval(
        *evidence, **kwargs, approved_at=START, operator_confirmed=True,
    )
    receipt = evaluate_authenticated_vibe_review(
        *evidence, **kwargs, approval=approval, evaluated_at=NOW,
    )
    assert receipt["decision"] == "AUTHENTICATED_REVIEW_ELIGIBLE"
    assert receipt["execution_authority"] is False
    kwargs["events"] += (_event(AuthorityEventKind.REVOKE, 2, NOW),)
    with pytest.raises(VibeApprovalError, match="authority epoch changed"):
        evaluate_authenticated_vibe_review(*evidence, **kwargs, approval=approval,
                                           evaluated_at=NOW)
