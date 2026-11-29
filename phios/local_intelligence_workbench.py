"""Local Intelligence Workbench: offline catalog and explicit artifact review."""

import argparse
import json
from pathlib import Path

from phios import local_builder_review, local_companion_review, local_genesis_review
from phios import local_intelligence, local_patchforge


# These are operator instructions, never executable input to a shell.
STAGES = (
    ("R0.1", "Capability census", "python -m phios.local_intelligence",
     "Source-reviewed catalog; no device discovery by default"),
    ("R0.2", "Checkpoint inventory",
     'python -m phios.local_checkpoint_inventory --checkpoint "MODEL.gguf"',
     "Explicit file hashing; not a weight validity proof"),
    ("R0.2b", "Ollama blobs",
     'python -m phios.local_ollama_blobs --root "STORE" --manifest "MANIFEST"',
     "Explicit file review; no model load"),
    ("R0.3", "Local chat", "python -m phios.local_chat_smoke --help",
     "Live requires explicit opt-in"),
    ("R0.3b", "PhiBuddy comparison", "python -m phios.local_companion_review suite",
     "Native report required; coding answer needs human review"),
    ("R0.3c", "BrainC conversation", "python -m phios.local_brainc_smoke --help",
     "Disposable native instance required"),
    ("R0.4", "Local Builder", "python -m phios.local_builder_review suite",
     "Restricted expression fixtures"),
    ("R0.4b", "PatchForge", "python -m phios.local_patchforge suite",
     "Synthetic source proposal only"),
    ("R0.4c", "Governed editing", "python -m phios.local_patchforge_apply --help",
     "Separate interactive disposable apply; never called by workbench"),
    ("R0.5", "Shared inference", "python -m phios.local_shared_inference --help",
     "Dedicated daemon and explicit opt-in"),
    ("R0.5b", "Native shared inference", "python -m phios.local_brainc_smoke --help",
     "Explicit PhiServe backend; native field run required"),
    ("R0.6", "Model Forge", "docs/LOCAL_INTELLIGENCE_R06.md",
     "Unreviewed seed; native PhiStream training requires separate approval"),
    ("R0.7", "Memory scope", "python -m phios.local_memory_scope --help",
     "Synthetic disposable store only"),
    ("R0.7b", "Memory continuity", "python -m phios.local_memory_continuity --help",
     "Operator restart and observation comparison"),
    ("R0.8", "Experimental intelligence", "python -m phios.local_genesis_review --help",
     "Finite native receipt review; no intelligence or authority claim"),
)

LIMITS = {
    "builder": local_builder_review.MAX_INPUT,
    "patchforge": local_builder_review.MAX_INPUT,
    "genesis007": local_genesis_review.MAX_BYTES,
    "phibuddy": local_companion_review.MAX_REPORT,
}


def catalog() -> dict:
    census = local_intelligence.census(include_ollama=False)
    return {
        "schema": "phios.local-intelligence.workbench.r09",
        "status": "OFFLINE_CATALOG_REVIEW_ONLY",
        "stages": [
            {"rung": rung, "name": name, "operator_reference": command,
             "boundary": boundary, "field_qualification": "NOT_OBSERVED"}
            for rung, name, command, boundary in STAGES
        ],
        "capability_census": census,
        "supported_offline_review_kinds": sorted(LIMITS),
        "live_probe_requested": False,
        "training_requested": False,
        "memory_write_requested": False,
        "authority_granted": False,
        "production_authorized": False,
    }


def review_artifact(kind: str, raw: bytes, *, model: str | None = None,
                    depth: str | None = None) -> dict:
    if kind not in LIMITS or not isinstance(raw, bytes) or not 0 < len(raw) <= LIMITS[kind]:
        raise ValueError("unsupported artifact or size")
    if kind == "phibuddy":
        if not model or depth not in ("quick", "debate"):
            raise ValueError("explicit PhiBuddy model and depth required")
        result = local_companion_review.review(raw, depth, model)
    else:
        if model is not None or depth is not None:
            raise ValueError("model/depth only accepted for PhiBuddy")
        if kind == "builder":
            result = local_builder_review.review(raw)
        elif kind == "patchforge":
            result = local_patchforge.review(raw)
        else:
            result = local_genesis_review.review(raw)
    if result.get("authority_granted") is not False:
        raise ValueError("unexpected reviewer authority")
    return {
        "schema": "phios.local-intelligence.workbench-review.r09",
        "status": result["status"],
        "kind": kind,
        "native_review": result,
        "live_probe_requested": False,
        "authority_granted": False,
        "production_authorized": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command")
    overview = sub.add_parser("catalog", help="offline qualification ladder and capability inventory")
    overview.add_argument("--format", choices=("json", "text"), default="json")
    inspect = sub.add_parser("review", help="review one explicit local artifact offline")
    inspect.add_argument("--kind", choices=sorted(LIMITS), required=True)
    inspect.add_argument("--file", required=True)
    inspect.add_argument("--model")
    inspect.add_argument("--depth", choices=("quick", "debate"))
    args = parser.parse_args()
    if args.command in (None, "catalog"):
        if getattr(args, "format", "json") == "text":
            print("PHI LOCAL INTELLIGENCE | OFFLINE | FIELD STATUS NOT OBSERVED")
            for rung, name, command, boundary in STAGES:
                print(f"\n{rung} | {name}\n  {command}\n  {boundary}")
            print("\nNo service launched. No authority granted.")
        else:
            print(json.dumps(catalog(), indent=2, allow_nan=False))
        return 0
    try:
        with Path(args.file).open("rb") as stream:
            raw = stream.read(LIMITS[args.kind] + 1)
        result = review_artifact(args.kind, raw, model=args.model, depth=args.depth)
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"status": "UNQUALIFIED_ARTIFACT", "authority_granted": False}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 3 if result["status"] == "FIXTURE_MISMATCH" else 0


if __name__ == "__main__":
    raise SystemExit(main())
