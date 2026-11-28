"""PatchForge disposable apply: one explicitly approved synthetic source replacement."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
import sys

from phios.local_builder_review import MAX_INPUT, unique_object
from phios.local_patchforge import BASE_SHA, SOURCE, review


FILENAME = "synthetic_limits.py"


def prepare(raw: bytes) -> tuple[bytes, str, dict]:
    """Re-review the exact envelope and return immutable replacement bytes."""
    receipt = review(raw)
    if receipt["status"] != "FIXTURE_MATCH_REVIEW_ONLY":
        raise ValueError("candidate did not pass every fixture")
    candidate = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    source = candidate["source"]
    # Narrow the apply lane further: no encoding cookies, comments or controls.
    if "#" in source or any(c != "\n" and not 32 <= ord(c) <= 126 for c in source):
        raise ValueError("only printable ASCII source and LF are supported for apply")
    replacement = source.encode("ascii")
    if hashlib.sha256(replacement).hexdigest() != receipt["replacement_source_sha256"]:
        raise ValueError("replacement digest mismatch")
    digest = hashlib.sha256(raw).hexdigest()
    return replacement, digest, receipt


def apply_disposable(raw: bytes, approval: str) -> dict:
    """Create a fresh temporary directory only after exact candidate approval."""
    replacement, digest, receipt = prepare(raw)
    if approval != "APPLY " + digest:
        raise ValueError("exact candidate approval required")
    baseline = SOURCE.encode("ascii")
    if hashlib.sha256(baseline).hexdigest() != BASE_SHA:
        raise ValueError("baseline digest mismatch")
    directory = Path(tempfile.mkdtemp(prefix="phios-patchforge-"))
    target = directory / FILENAME
    staged = directory / "replacement.stage"
    # The directory is new; neither file may already exist.
    with target.open("xb") as stream:
        stream.write(baseline)
    before = target.read_bytes()
    if before != baseline:
        raise OSError("baseline readback mismatch")
    with staged.open("xb") as stream:
        stream.write(replacement)
    if staged.read_bytes() != replacement or target.read_bytes() != baseline:
        raise OSError("pre-replacement verification failed")
    os.replace(staged, target)
    after = target.read_bytes()
    if after != replacement:
        raise OSError("replacement readback mismatch")
    return {
        "schema": "phios.patchforge.disposable-apply.r04c",
        "status": "DISPOSABLE_BYTES_VERIFIED",
        "candidate_sha256": digest,
        "before_sha256": hashlib.sha256(before).hexdigest(),
        "after_sha256": hashlib.sha256(after).hexdigest(),
        "fixture_review": receipt["status"],
        "workspace": str(directory),
        "filename": FILENAME,
        "candidate_code_executed": False,
        "existing_repository_modified": False,
        "git_or_remote_action": False,
        "persistent_authority_granted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", required=True)
    parser.add_argument("--apply-disposable", action="store_true")
    args = parser.parse_args()
    try:
        with Path(args.candidate).open("rb") as stream:
            raw = stream.read(MAX_INPUT + 1)
        replacement, digest, receipt = prepare(raw)
        preview = {
            "status": "PREVIEW_ONLY",
            "candidate_sha256": digest,
            "base_sha256": BASE_SHA,
            "replacement_source": replacement.decode("ascii"),
            "fixture_review": receipt["status"],
        }
        print(json.dumps(preview, indent=2, ensure_ascii=True))
        if not args.apply_disposable:
            return 0
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            raise ValueError("interactive terminal required")
        # The preview and application use the same in-memory envelope.
        approval = input("Type APPLY followed by the complete candidate SHA-256: ")
        result = apply_disposable(raw, approval)
    except (OSError, ValueError, EOFError, RecursionError):
        print(json.dumps({"status": "REFUSED_OR_INCOMPLETE"}))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
