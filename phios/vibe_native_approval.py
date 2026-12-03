"""R0.5b: authenticated local review evidence, not an execution token.

All operator identity/key, policy, clock and authority event inputs must come
from the trusted PhiOS host. Candidate source and artifact bytes are data.
"""
from __future__ import annotations

import hashlib
import hmac
import re
from dataclasses import asdict, dataclass, fields, replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

from phios.authority_epoch import AuthorityEpoch
from phios.covenant.models import canonical_json, canonical_sha256
from phios.mandala import AuthoritativeAuthorityEvent, AuthorityContext
from phios.vibe_native_admission import (
    MAX_ARTIFACT_BYTES,
    VIBE_NATIVE_REVIEW_PERMISSION,
    VIBE_PRODUCER_COMMIT,
    VibeNativeReviewPolicy,
    evaluate_vibe_native,
)

SCHEMA = "phios.vibe_native_operator_approval.v0.1"
RECEIPT_SCHEMA = "phios.vibe_native_authenticated_review.v0.1"
MAX_AGE = timedelta(minutes=5)
_DIGEST = re.compile(r"[0-9a-f]{64}")


class VibeApprovalError(ValueError):
    """The proposed review cannot cross the authenticated evidence boundary."""


def _time(value: str) -> datetime:
    if not isinstance(value, str) or len(value) > 64:
        raise VibeApprovalError("invalid review timestamp")
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError as exc:
        raise VibeApprovalError("invalid review timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise VibeApprovalError("review timestamp requires timezone")
    return parsed.astimezone(UTC)


def _identity(value: str) -> None:
    if not isinstance(value, str) or not 1 <= len(value) <= 256 or any(
        ord(c) < 32 or ord(c) == 127 for c in value
    ):
        raise VibeApprovalError("invalid operator or principal identity")


def _sha(data: bytes) -> str:
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_ARTIFACT_BYTES:
        raise VibeApprovalError("evidence must be nonempty bounded immutable bytes")
    return hashlib.sha256(data).hexdigest()


def _key(key: bytes) -> None:
    if not isinstance(key, bytes) or len(key) != 32:
        raise VibeApprovalError("a dedicated 32-byte local operator key is required")


@dataclass(frozen=True, slots=True)
class VibeNativeApproval:
    source_sha256: str
    contract_sha256: str
    artifact_sha256: str
    review_receipt_sha256: str
    policy_sha256: str
    authority_epoch_sha256: str
    principal_id: str
    operator_id: str
    approved_at: str
    expires_at: str
    proof_hmac_sha256: str
    schema: str = SCHEMA
    producer_contract_baseline: str = VIBE_PRODUCER_COMMIT
    permission: str = VIBE_NATIVE_REVIEW_PERMISSION

    def __post_init__(self) -> None:
        if (self.schema, self.producer_contract_baseline, self.permission) != (
            SCHEMA, VIBE_PRODUCER_COMMIT, VIBE_NATIVE_REVIEW_PERMISSION
        ):
            raise VibeApprovalError("unsupported approval contract")
        for value in (
            self.source_sha256, self.contract_sha256, self.artifact_sha256,
            self.review_receipt_sha256, self.policy_sha256, self.authority_epoch_sha256,
            self.proof_hmac_sha256,
        ):
            if not isinstance(value, str) or _DIGEST.fullmatch(value) is None:
                raise VibeApprovalError("invalid approval digest")
        _identity(self.operator_id)
        _identity(self.principal_id)
        start, end = _time(self.approved_at), _time(self.expires_at)
        if start.isoformat() != self.approved_at or end.isoformat() != self.expires_at:
            raise VibeApprovalError("approval timestamps must be canonical UTC")
        if not start < end <= start + MAX_AGE:
            raise VibeApprovalError("approval lifetime exceeds its bound")

    def to_dict(self) -> dict[str, str]:
        return asdict(self)

    def body_dict(self) -> dict[str, str]:
        body = self.to_dict()
        del body["proof_hmac_sha256"]
        return body

    @classmethod
    def from_dict(cls, value: object) -> VibeNativeApproval:
        if not isinstance(value, dict) or set(value) != {f.name for f in fields(cls)}:
            raise VibeApprovalError("invalid approval fields")
        if not all(isinstance(item, str) for item in value.values()):
            raise VibeApprovalError("approval fields must be strings")
        return cls(**value)


def _mac(approval: VibeNativeApproval, key: bytes) -> str:
    _key(key)
    # The unique schema and permission provide domain separation.
    return hmac.new(key, canonical_json(approval.body_dict()).encode("utf-8"),
                    hashlib.sha256).hexdigest()


def _epoch(
    *, principal_id: str, policy: VibeNativeReviewPolicy, ceiling: tuple[str, ...],
    events: tuple[AuthoritativeAuthorityEvent, ...], observed_at: str,
) -> AuthorityEpoch:
    return AuthorityEpoch.build(
        principal_id=principal_id, policy_sha256=policy.sha256,
        ceiling=ceiling, events=events, observed_at=observed_at,
    )


def _context(epoch: AuthorityEpoch) -> AuthorityContext:
    context = AuthorityContext(ceiling=epoch.ceiling, grants=epoch.grants)
    if not context.allows(VIBE_NATIVE_REVIEW_PERMISSION):
        raise VibeApprovalError("current authority does not permit Vibe review")
    return context


def issue_vibe_native_approval(
    source: bytes, contract: bytes, artifact: bytes, *,
    policy: VibeNativeReviewPolicy, verifier_path: Path,
    principal_id: str, operator_id: str, operator_key: bytes,
    ceiling: tuple[str, ...], events: tuple[AuthoritativeAuthorityEvent, ...],
    approved_at: str, operator_confirmed: bool,
) -> VibeNativeApproval:
    """Host-only approval issuance after explicit confirmation and native review."""
    if operator_confirmed is not True:
        raise VibeApprovalError("explicit operator confirmation required")
    _key(operator_key)
    _identity(operator_id)
    _identity(principal_id)
    source_sha, contract_sha, artifact_sha = map(_sha, (source, contract, artifact))
    start = _time(approved_at)
    epoch = _epoch(principal_id=principal_id, policy=policy, ceiling=ceiling,
                   events=events, observed_at=start.isoformat())
    authority = _context(epoch)
    end = start + MAX_AGE
    if epoch.next_known_transition_at is not None:
        end = min(end, _time(epoch.next_known_transition_at))
    review = evaluate_vibe_native(contract, artifact, policy=policy,
                                  authority=authority, verifier_path=verifier_path)
    if review["decision"] != "ELIGIBLE":
        raise VibeApprovalError("native evidence is not eligible")
    approval = VibeNativeApproval(
        source_sha256=source_sha, contract_sha256=contract_sha,
        artifact_sha256=artifact_sha, review_receipt_sha256=str(review["receipt_sha256"]),
        policy_sha256=policy.sha256, authority_epoch_sha256=epoch.authority_epoch_sha256,
        principal_id=principal_id, operator_id=operator_id, approved_at=start.isoformat(),
        expires_at=end.isoformat(), proof_hmac_sha256="0" * 64,
    )
    return replace(approval, proof_hmac_sha256=_mac(approval, operator_key))


def evaluate_authenticated_vibe_review(
    source: bytes, contract: bytes, artifact: bytes, *,
    approval: VibeNativeApproval, policy: VibeNativeReviewPolicy, verifier_path: Path,
    principal_id: str, operator_id: str, operator_key: bytes,
    ceiling: tuple[str, ...], events: tuple[AuthoritativeAuthorityEvent, ...],
    evaluated_at: str,
) -> dict[str, object]:
    """Reconstruct authority from fresh host history and recheck the exact bytes.

    Eligibility is descriptive at the supplied trusted observation time; this
    does not consume a nonce, append to a ledger or create an action lease.
    """
    _key(operator_key)
    if not hmac.compare_digest(_mac(approval, operator_key), approval.proof_hmac_sha256):
        raise VibeApprovalError("operator HMAC verification failed")
    if approval.principal_id != principal_id or approval.operator_id != operator_id:
        raise VibeApprovalError("operator or principal binding mismatch")
    now = _time(evaluated_at)
    if not _time(approval.approved_at) <= now < _time(approval.expires_at):
        raise VibeApprovalError("approval is expired or not yet valid")
    if approval.policy_sha256 != policy.sha256:
        raise VibeApprovalError("review policy changed")
    if (approval.source_sha256, approval.contract_sha256, approval.artifact_sha256) != (
        _sha(source), _sha(contract), _sha(artifact)
    ):
        raise VibeApprovalError("review evidence bytes changed")
    # Rebuild the signed observation using the CURRENT authoritative event set.
    # Even a newly known future event invalidates the old epoch.
    prior = _epoch(principal_id=principal_id, policy=policy, ceiling=ceiling,
                   events=events, observed_at=approval.approved_at)
    if prior.authority_epoch_sha256 != approval.authority_epoch_sha256:
        raise VibeApprovalError("authority epoch changed")
    current = _epoch(principal_id=principal_id, policy=policy, ceiling=ceiling,
                     events=events, observed_at=now.isoformat())
    authority = _context(current)
    if (prior.next_known_transition_at is not None
            and now >= _time(prior.next_known_transition_at)):
        raise VibeApprovalError("authority transition invalidates approval")
    if current.authority_context_sha256 != prior.authority_context_sha256:
        raise VibeApprovalError("authority context changed")
    review = evaluate_vibe_native(contract, artifact, policy=policy,
                                  authority=authority, verifier_path=verifier_path)
    if review["decision"] != "ELIGIBLE" or review["receipt_sha256"] != approval.review_receipt_sha256:
        raise VibeApprovalError("native review no longer matches approved receipt")
    receipt: dict[str, object] = {
        "schema": RECEIPT_SCHEMA,
        "approval_sha256": canonical_sha256(approval.to_dict()),
        "source_sha256": approval.source_sha256,
        "contract_sha256": approval.contract_sha256,
        "artifact_sha256": approval.artifact_sha256,
        "review_receipt_sha256": approval.review_receipt_sha256,
        "policy_sha256": policy.sha256,
        "approved_epoch_sha256": approval.authority_epoch_sha256,
        "current_epoch_sha256": current.authority_epoch_sha256,
        "principal_id": principal_id,
        "operator_id": operator_id,
        "evaluated_at": now.isoformat(),
        "expires_at": approval.expires_at,
        "producer_contract_baseline": VIBE_PRODUCER_COMMIT,
        "permission": VIBE_NATIVE_REVIEW_PERMISSION,
        "decision": "AUTHENTICATED_REVIEW_ELIGIBLE",
        "operator_hmac_verified": True,
        "source_semantics_independently_verified": False,
        "publisher_signature_verified": False,
        "ledger_write_performed": False,
        "candidate_executed": False,
        "kernel_admitted": False,
        "operational_authority": False,
        "action_authority": False,
        "execution_authority": False,
    }
    receipt["receipt_sha256"] = canonical_sha256(receipt)
    return receipt
