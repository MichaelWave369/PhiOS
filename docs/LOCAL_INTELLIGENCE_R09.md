# Operation Local Intelligence R0.9 — Unified Workbench

The initial workbench is a local CLI, not a new desktop application,
inference service or autonomous agent. It brings together the existing
R0.1–R0.8 qualification ladder and four actual offline artifact reviewers
without duplicating their validation logic.

## Launch

From a PhiOS checkout or installed Python package:

```powershell
python -m phios.local_intelligence_workbench catalog --format text
python -m phios.local_intelligence_workbench catalog
python -m phios.local_intelligence_workbench --help
```

The text catalog lists the 15 existing qualification increments, manual
operator command references and their boundaries. The default JSON catalog
also includes the offline R0.1 capability registry. All field status is
NOT_OBSERVED; no machine scan, model loading or CI lookup is performed.

## Actual offline review

Select a single explicit local input. Use the original native artifact,
not a screenshot, summary or prior review receipt.

```powershell
python -m phios.local_intelligence_workbench review --kind builder --file candidate.json
python -m phios.local_intelligence_workbench review --kind patchforge --file replacement.json
python -m phios.local_intelligence_workbench review --kind genesis007 --file genesis007-run.json
python -m phios.local_intelligence_workbench review --kind phibuddy --file crew-quick.jsonl --model qwen3:4b --depth quick
```

The CLI dispatches to existing R0.4, R0.4b, R0.8 and R0.3b reviewers.
Native size limits, expected schemas and validation semantics remain intact.
The native result is returned inside a new workbench-review envelope.
A valid PhiBuddy report can contain incorrect answers and still require
manual review. A valid finite Genesis report is not proof of its origin.
Exit 0 means the selected review completed without a fixture mismatch;
exit 3 preserves the Builder/PatchForge mismatch; exit 2 is invalid or
unqualified input. No result constitutes authorization.

The operator selects ordinary trusted local artifact files; there is no
recursive scan, arbitrary shell dispatch, network access, output-file
creation, automatic restart, training, memory write or edit capability.
Do not pass special devices, FIFOs or untrusted filesystem mounts. The
workbench neither validates local filesystem isolation nor authenticates
the selected artifacts.

## Field acceptance path

Use the listed native commands and corresponding rung documentation for
live actions. They retain their separate explicit opt-ins and isolation
requirements. The workbench does not execute these references or infer
that an app is installed or usable. Prioritize the actual RTX/Windows
field runs: checkpoint, direct local conversation, native companions,
shared inference, synthetic repair and disposable memory continuity.
Record failures alongside results. Only then consider a reviewed desktop
surface, evidence imports and additional native provider integration.

```powershell
python -m pytest tests/test_local_intelligence_workbench.py
```

The initial CLI is an integration milestone, not a claim that the whole
local intelligence ecosystem is live, secure, trained or production-ready.
