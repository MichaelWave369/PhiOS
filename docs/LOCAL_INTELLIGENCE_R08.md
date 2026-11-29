# Operation Local Intelligence R0.8 — Experimental Intelligence

The first qualification seam is an offline reviewer of native PhiGenesis
007 results, not an LLM, an experimental model server or a new agent.
The other experimental projects remain distinct.

## Source contract

PhiGenesis commit 8eb69d0771d43e8e9c0a53b8a270904dbd505e7b:
experiments/phi_genesis_007.py, docs/phi007.md and
results/phi_genesis_007_summary.json. The reviewed experiment learns and
composes finite affine maps over F31, translates via a coordinate bridge,
and compares against cold and unaligned controls.

In a trusted PhiGenesis checkout at the reviewed commit, generate a new
full result file in a disposable directory (the published summary is
insufficient). The native script can overwrite its output, so use a
fresh path.

```powershell
python experiments/phi_genesis_007.py --seeds 90 --output C:\Private\genesis007-run.json
```

Then, from PhiOS:

```powershell
python -m phios.local_genesis_review --receipt C:\Private\genesis007-run.json
python -m pytest tests/test_local_genesis_review.py
```

No provider, GPU, model download or network access is required by this
reviewer. It reads at most 256 KiB, accepts 1 to 90 seeds, rejects duplicate
JSON keys and requires the complete native receipt with all per-seed rows.
It reconstructs the same seeded environments using Python's PRNG and
explicit 31-entry lookup tables. It enumerates sequence outputs and
coordinate inversion rather than reusing the native affine composition
or inverse implementation. Perfect composed, transferred and cold scores
are expected by the declared affine-family mathematics, not the result of
rerunning the learner. Python PRNG compatibility with the pinned generator
is assumed. It checks every seed's counts, aggregate, rates and declared
acquisition budget. Exit 0 is FINITE_ORACLE_MATCH_REVIEW_ONLY; exit 2 is
unqualified input. It makes no filesystem changes.

The published 90-seed native summary reports 23,490/23,490 predictions
for each aligned or cold method, 812/23,490 for unaligned transfer,
810/810 nonlinear probes detected and 792/810 corruption probes detected.
The latter has 18 misses, retained as a negative result. The independent
table oracle agrees with these published aggregate expectations.
The validation cost is not included in the native observation budget;
no speedup, full-cost efficiency or real-world generalization follows.

## Evidence boundaries

This is independent algorithmic consistency checking, not independent
authorship, scientific replication, source authentication or native
execution attestation. A fabricated but numerically correct receipt can
match. The reviewed source commit is a reference, not a claim that the
input originated from it. Do not equate finite rule-family success with
general intelligence, subjective experience or consciousness.
No production authority or routing is granted.

## Other research lanes

- PhiDevelopmentalIntelligenceMesh: associative retention and corrective
  teaching with explicit cards. Evaluate on held-out worlds and charge
  replay/update costs before comparing methods.
- PhiMicroIntelligence369: real tiny transformer inference over TNY2,
  not a trained PhiOS specialist. Upstream weight provenance and reference
  numerical parity remain separate gates.
- CompAware: functional observation, noisy-state calibration and
  abstention experiments, not a consciousness measurement.
- PhiMemory9 and PhiGenesis Cycle III: existing bounded learning and
  accounted session research retain their own held production gates.

Do not launch or route to these runtimes automatically. Future native
qualification should use their existing interfaces, source-pinned
fixtures, independent baselines, retained failure cases and resource
accounting. R0.9 can expose these qualification surfaces in one
review-only workbench while preserving all experimental holds.
