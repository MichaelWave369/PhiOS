# EMET Embodiment E9 — PhiOS integrity advisory

Synthetic, read-only, HELD / NONE / BLOCKED. Final planned Embodiment implementation gate; see [central tracker](https://github.com/MichaelWave369/XiPhiOmega/issues/19). The independent PhiOS consumer recognizes precisely the E8 report contract from [XiPhiOmega merged revision](https://github.com/MichaelWave369/XiPhiOmega/tree/16786d24b2d9e83cb090021273c12564cc27c910). It does not import the producer or trust caller-selected source revisions.

## Contract

The frozen canonical byte representation includes seven stage declarations, six native dependency pins and eight explicitly false qualification flags. Exact equality intentionally refuses unknown fields, duplicate keys, noncanonical serialization, integer/Boolean substitution, removed or reordered stages, altered source/dependency revisions, hidden information loss and authority promotion. This narrow version is not a generic JSON interchange parser. A future reviewed version may add a new pinned contract; no automatic migration.

Review emits a separate PhiOS advisory with contract_matched=true, evidence_verified=false, execution_authorized=false, live_ready=false and all eight limitations preserved. A SHA-256 of the minimized input identifies bytes, not their provenance. Anyone can reproduce those bytes without running the tests. Never describe contract match as authenticated execution. Invalid inputs produce a generic non-echoing refusal. No permission, registry, ledger, execution, memory, kernel, UI or service writes. The CLI reads at most 16 KiB plus one byte from a regular non-symlink file; cooperative filesystem assumptions apply, not hostile concurrent filesystem isolation.

## Reproduce

From PhiOS root, Python 3.12:
```sh
python -m unittest discover -s tests -p test_emet_integrity_advisory.py -v
python -m phios.emet_integrity_advisory /path/to/merged-e8-ecosystem.json
```
Exit 3 = valid but HELD, deliberately nonzero. Exit 2 = invalid. Use an E8 report freshly generated at the exact merged XiPhiOmega revision, not its previous PR-head artifact, which declares a different revision. The CI checks out merged XiPhiOmega and its six reviewed native dependency revisions, runs actual E8 generation (not its report template), then invokes the real PhiOS CLI and checks the separate advisory. Only the minimized PhiOS advisory is uploaded. Unit controls include sixteen field mutations and six invalid byte inputs, CLI no-write and non-echo behavior, and size refusal.

## Limits and closure

E9 adds an operator-invoked CLI, not a desktop panel or automatic runtime integration. No production authority, independent trust custody, factual independence, physical erasure, external copy erasure, personal hardware qualification, live runtime integration or integrated cross-platform rerun is established. E8 is Linux-only; E1/E7 dual-platform results remain separately scoped. External review, independent maintainer reproduction and operational governance are still open. All previous research algorithms and existing PhiOS advisory APIs remain unchanged.
