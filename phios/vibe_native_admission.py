"""Permission-bound Vibe native evidence pre-admission, never execution.

Policy, authority context and verifier location are supplied by the trusted
PhiOS host, not by the candidate. A successful decision is eligibility only.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from phios.covenant.models import canonical_sha256
from phios.mandala import AuthorityContext

VIBE_NATIVE_REVIEW_PERMISSION = "evidence.vibe.native.review"
VIBE_PRODUCER_COMMIT = "b5a0829b5eb13f342be4c8bfeb4d72213831c237"
MAX_ARTIFACT_BYTES = 64 * 1024
MAX_VERIFIER_BYTES = 32 * 1024 * 1024
_SHA256 = re.compile(r"[0-9a-f]{64}")
_PASS = b"PASS: canonical bounded identity artifact (projection only; no execution attestation)"


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _valid_digest(value: str) -> bool:
    return isinstance(value, str) and _SHA256.fullmatch(value) is not None


@dataclass(frozen=True, slots=True)
class VibeNativeReviewPolicy:
    """Host-reviewed verifier binary and exact contract/artifact pairs."""

    verifier_sha256: str
    approved_pairs: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not _valid_digest(self.verifier_sha256):
            raise ValueError("invalid verifier digest")
        if len(self.approved_pairs) > 64:
            raise ValueError("too many approved pairs")
        if any(
            len(pair) != 2 or not all(_valid_digest(value) for value in pair)
            for pair in self.approved_pairs
        ):
            raise ValueError("invalid approved pair")
        if tuple(sorted(set(self.approved_pairs))) != self.approved_pairs:
            raise ValueError("approved pairs must be sorted and unique")

    @property
    def sha256(self) -> str:
        return canonical_sha256({
            "schema": "phios.vibe_native_review_policy.v0.1",
            "producer_contract_baseline": VIBE_PRODUCER_COMMIT,
            "verifier_sha256": self.verifier_sha256,
            "approved_pairs": [list(pair) for pair in self.approved_pairs],
        })


def _read_verifier(path: Path) -> bytes:
    if not path.is_file():
        raise ValueError("verifier must be a regular file")
    with path.open("rb") as stream:
        data = stream.read(MAX_VERIFIER_BYTES + 1)
    if not data or len(data) > MAX_VERIFIER_BYTES:
        raise ValueError("invalid verifier size")
    return data


def _check_native(verifier: bytes, contract: bytes, artifact: bytes) -> bool:
    """Run only host-pinned verifier bytes; candidate Rust is data, never executed."""
    with TemporaryDirectory(prefix="phios-vibe-review-") as temp:
        root = Path(temp)
        binary = root / ("verifier.exe" if os.name == "nt" else "verifier")
        binary.write_bytes(verifier)
        binary.chmod(0o700)
        wire = root / "contract.txt"
        source = root / "artifact.rs"
        wire.write_bytes(contract)
        source.write_bytes(artifact)
        result = subprocess.run(
            [str(binary), str(wire), str(source)],
            cwd=root,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=10,
            check=False,
        )
        return result.returncode == 0 and result.stdout.strip() == _PASS


def evaluate_vibe_native(
    contract: bytes,
    artifact: bytes,
    *,
    policy: VibeNativeReviewPolicy,
    authority: AuthorityContext,
    verifier_path: Path,
) -> dict[str, object]:
    """Evaluate eligibility with current explicit permission and exact reviewed bytes.

    No ledger append, loader, compilation, candidate execution or authority grant.
    The receipt is deterministic evidence, not a signed token or reusable lease.
    """
    if not isinstance(contract, bytes) or not isinstance(artifact, bytes):
        raise TypeError("candidate inputs must be immutable bytes")
    if not 0 < len(contract) <= MAX_ARTIFACT_BYTES or not 0 < len(artifact) <= MAX_ARTIFACT_BYTES:
        raise ValueError("candidate outside bounded size")
    pair = (_digest(contract), _digest(artifact))
    reason = "PERMISSION_DENIED"
    checked = False
    if authority.allows(VIBE_NATIVE_REVIEW_PERMISSION):
        reason = "PAIR_NOT_APPROVED"
        if pair in policy.approved_pairs:
            try:
                verifier = _read_verifier(verifier_path)
                reason = "VERIFIER_DIGEST_MISMATCH"
                if _digest(verifier) == policy.verifier_sha256:
                    checked = True
                    reason = "NATIVE_REJECTED"
                    if _check_native(verifier, contract, artifact):
                        reason = "REVIEW_ELIGIBLE"
            except (OSError, ValueError, subprocess.SubprocessError):
                reason = "VERIFIER_UNAVAILABLE"
    eligible = reason == "REVIEW_ELIGIBLE"
    receipt: dict[str, object] = {
        "schema": "phios.vibe_native_review_receipt.v0.1",
        "producer_contract_baseline": VIBE_PRODUCER_COMMIT,
        "contract_sha256": pair[0],
        "artifact_sha256": pair[1],
        "policy_sha256": policy.sha256,
        "authority_context_sha256": canonical_sha256(authority.to_dict()),
        "permission": VIBE_NATIVE_REVIEW_PERMISSION,
        "decision": "ELIGIBLE" if eligible else "HOLD",
        "reason": reason,
        "native_check_attempted": checked,
        "eligible_for_later_review": eligible,
        "ledger_write_performed": False,
        "candidate_executed": False,
        "operational_authority": False,
        "action_authority": False,
        "execution_authority": False,
        "kernel_admitted": False,
    }
    receipt["receipt_sha256"] = canonical_sha256(receipt)
    return receipt
