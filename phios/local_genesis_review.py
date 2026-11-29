"""Offline independent-algorithm review of native PhiGenesis 007 finite receipts."""

import argparse
import hashlib
import json
from pathlib import Path
import random

from phios.local_builder_review import unique_object

P = 31
MAX_BYTES = 256 * 1024
MAX_SEEDS = 90
LENGTHS = (2, 3, 4, 5, 6, 7, 8, 9, 12)
ACCURACY = ("composed", "transferred", "cold", "unaligned")
DETECTION = ("nonlinear_detected", "corrupted_detected")
FIELDS = (*ACCURACY, *DETECTION, "cases")
SOURCE_COMMIT = "8eb69d0771d43e8e9c0a53b8a270904dbd505e7b"


def oracle(seed: int) -> dict[str, int]:
    """Enumerate explicit lookup tables, not learned coefficients or composition."""
    rng = random.Random(seed)
    tables = []
    for _ in range(4):
        a, b = rng.randrange(1, P), rng.randrange(P)
        tables.append([(a * x + b) % P for x in range(P)])
    bridge = tables[3]
    reverse = [bridge.index(x) for x in range(P)]
    anchors = rng.sample(range(P), 2)
    heldout = [x for x in range(P) if x not in anchors]
    sequences = [tuple(rng.randrange(3) for _ in range(k)) for k in LENGTHS]
    counts = dict.fromkeys(FIELDS, 0)
    for sequence in sequences:
        mapping = list(range(P))
        for index in sequence:
            mapping = [tables[index][value] for value in mapping]
        receiver = [bridge[mapping[reverse[x]]] for x in range(P)]
        for x in heldout:
            counts["cases"] += 1
            # For the declared affine family, two distinct anchors identify
            # both maps uniquely. Expected perfect predictions are a theorem
            # of the fixture, not an executed learner result.
            for key in ("composed", "transferred", "cold"):
                counts[key] += 1
            counts["unaligned"] += int(mapping[x] == receiver[x])
        probe = rng.choice(heldout)
        nonlinear = (receiver[probe] + (probe - anchors[0]) * (probe - anchors[1])) % P
        corrupted = (receiver[probe] + probe) % P
        counts["nonlinear_detected"] += int(nonlinear != receiver[probe])
        counts["corrupted_detected"] += int(corrupted != receiver[probe])
    return counts


def exact_counts(value, expected):
    return (isinstance(value, dict) and set(value) == set(expected)
            and all(type(value[key]) is int and value[key] == number
                    for key, number in expected.items()))


def exact_rates(value, expected):
    return (isinstance(value, dict) and set(value) == set(expected)
            and all(type(value[key]) in (int, float) and value[key] == number
                    for key, number in expected.items()))


def review(raw: bytes) -> dict:
    if not isinstance(raw, bytes) or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid receipt size")
    report = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    if (not isinstance(report, dict) or set(report) != {
        "seeds", "composites_per_seed", "totals", "accuracy", "detection",
        "observations_per_seed", "per_seed",
    }):
        raise ValueError("full native receipt required")
    seeds = report["seeds"]
    if (type(seeds) is not int or not 1 <= seeds <= MAX_SEEDS
            or type(report["composites_per_seed"]) is not int
            or report["composites_per_seed"] != len(LENGTHS)
            or not isinstance(report["per_seed"], list)
            or len(report["per_seed"]) != seeds):
        raise ValueError("invalid native workload")
    rows = [oracle(seed) for seed in range(seeds)]
    totals = {key: sum(row[key] for row in rows) for key in FIELDS}
    if not all(exact_counts(observed, expected)
               for observed, expected in zip(report["per_seed"], rows)):
        raise ValueError("seed-level mismatch")
    if not exact_counts(report["totals"], totals):
        raise ValueError("aggregate mismatch")
    if not exact_rates(report["accuracy"], {key: totals[key] / totals["cases"] for key in ACCURACY}):
        raise ValueError("accuracy mismatch")
    if not exact_rates(report["detection"], {key: totals[key] / (seeds * len(LENGTHS)) for key in DETECTION}):
        raise ValueError("detection mismatch")
    if not exact_counts(report["observations_per_seed"], {
        "sender_primitives": 6, "bridge_pairs": 2, "cold_composites": 18,
    }):
        raise ValueError("observation budget mismatch")
    return {
        "schema": "phios.local-intelligence.genesis007-review.r08",
        "status": "FINITE_ORACLE_MATCH_REVIEW_ONLY",
        "reference_source_commit": SOURCE_COMMIT,
        "receipt_sha256": hashlib.sha256(raw).hexdigest(),
        "seeds": seeds,
        "composites": seeds * len(LENGTHS),
        "heldout_pairs": totals["cases"],
        "matched_prediction_counts": {key: totals[key] for key in ACCURACY},
        "corruption_probe_misses": seeds * len(LENGTHS) - totals["corrupted_detected"],
        "validation_cost_accounted": False,
        "native_execution_verified": False,
        "independent_source_authentication": False,
        "general_intelligence_proven": False,
        "consciousness_inferred": False,
        "production_authorized": False,
        "authority_granted": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--receipt", required=True)
    args = parser.parse_args()
    try:
        with Path(args.receipt).open("rb") as stream:
            result = review(stream.read(MAX_BYTES + 1))
    except (OSError, ValueError, RecursionError):
        print(json.dumps({"status": "UNQUALIFIED_NATIVE_RECEIPT"}))
        return 2
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
