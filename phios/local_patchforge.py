"""PatchForge: review a full synthetic source replacement without running it."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
from typing import cast

from phios.local_builder_review import MAX_INPUT, TASKS, review as review_repairs, unique_object

MAX_SOURCE = 4096
SOURCE = "".join(
    f"def {task['id']}({', '.join(cast(tuple[str, ...], task['parameters']))}):\n"
    f"    return {task['buggy']}\n\n"
    for task in TASKS
)
BASE_SHA = hashlib.sha256(SOURCE.encode("utf-8")).hexdigest()


def suite():
    return {
        "schema": "phios.patchforge.task.r04b",
        "filename": "synthetic_limits.py",
        "base_sha256": BASE_SHA,
        "source": SOURCE,
        "requirements": [
            {"id": task["id"], "requirement": task["requirement"]} for task in TASKS
        ],
        "instruction": (
            "Return JSON only with schema phios.patchforge.candidate.r04b, "
            "base_sha256 copied exactly, and source containing the complete repaired "
            "Python module. Keep exactly the three named functions in their original order "
            "with identical parameter names. Each body must contain a single return "
            "expression using parameter names, integer constants from -65536 to 65536, "
            "addition, subtraction, comparisons and strict Boolean and/or/not. "
            "No imports, calls, decorators, annotations, defaults, or other statements."
        ),
    }


def extract_repairs(source):
    if (not isinstance(source, str) or not 0 < len(source) <= MAX_SOURCE
            or not source.isascii() or "\r" in source or "\x00" in source):
        raise ValueError("invalid source")
    try:
        module = ast.parse(source, mode="exec", type_comments=True)
    except SyntaxError as exc:
        raise ValueError("invalid source syntax") from exc
    if module.type_ignores or len(module.body) != len(TASKS):
        raise ValueError("unexpected module structure")
    repairs = []
    for node, task in zip(module.body, TASKS):
        if (not isinstance(node, ast.FunctionDef) or node.name != task["id"]
                or node.decorator_list or node.returns is not None or node.type_comment
                or getattr(node, "type_params", [])
                or len(node.body) != 1 or not isinstance(node.body[0], ast.Return)
                or node.body[0].value is None):
            raise ValueError("unexpected function structure")
        args = node.args
        if (args.posonlyargs or args.kwonlyargs or args.vararg or args.kwarg
                or args.defaults or args.kw_defaults
                or tuple(arg.arg for arg in args.args) != task["parameters"]
                or any(arg.annotation is not None or arg.type_comment for arg in args.args)):
            raise ValueError("unexpected function parameters")
        expression = ast.get_source_segment(source, node.body[0].value)
        if expression is None:
            raise ValueError("missing return expression")
        repairs.append({"id": task["id"], "expression": expression})
    return repairs


def review(raw):
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_INPUT:
        raise ValueError("invalid candidate size")
    candidate = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if (not isinstance(candidate, dict)
            or set(candidate) != {"schema", "base_sha256", "source"}
            or candidate["schema"] != "phios.patchforge.candidate.r04b"
            or candidate["base_sha256"] != BASE_SHA):
        raise ValueError("invalid candidate or stale base")
    source = candidate["source"]
    repairs = extract_repairs(source)
    result = review_repairs(json.dumps({
        "schema": "phios.local-builder.candidate.r04",
        "repairs": repairs,
    }).encode("utf-8"))
    baseline = review_repairs(json.dumps({
        "schema": "phios.local-builder.candidate.r04",
        "repairs": [{"id": task["id"], "expression": task["buggy"]} for task in TASKS],
    }).encode("utf-8"))
    return {
        "schema": "phios.patchforge.review.r04b",
        "status": result["status"],
        "base_sha256": BASE_SHA,
        "candidate_sha256": hashlib.sha256(raw).hexdigest(),
        "replacement_source_sha256": hashlib.sha256(source.encode("utf-8")).hexdigest(),
        "tasks": [
            {**after, "baseline_passed": before["passed"]}
            for before, after in zip(baseline["tasks"], result["tasks"])
        ],
        "candidate_code_executed": False,
        "source_file_written": False,
        "repository_modified": False,
        "general_correctness_verified": False,
        "model_origin_verified": False,
        "authority_granted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("suite")
    inspect = sub.add_parser("review")
    inspect.add_argument("--candidate", required=True)
    args = parser.parse_args()
    if args.command == "suite":
        print(json.dumps(suite(), indent=2))
        return 0
    try:
        with Path(args.candidate).open("rb") as stream:
            receipt = review(stream.read(MAX_INPUT + 1))
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"status": "INVALID_CANDIDATE"}))
        return 2
    print(json.dumps(receipt, indent=2, allow_nan=False))
    return 0 if receipt["status"] == "FIXTURE_MATCH_REVIEW_ONLY" else 3


if __name__ == "__main__":
    raise SystemExit(main())
