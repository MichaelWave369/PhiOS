# Operation Local Intelligence R0.6 — Model Forge engineering seed

This rung provides a small original synthetic behavior dataset for the
existing PhiStream Model Forge, not a second training engine. No training
or GPU inference is executed by PhiOS. Source-reviewed Forge reference:
PhiStream commit a9ca0c9c77585b8b5e01f629a718dbf41456e125,
phistream/model_forge.py, phistream/forge_curate.py,
docs/PHI_MODEL_FORGE_R01.md through R05 and the Windows pilot script.

## Dataset

research/model_forge/local_builder_seed.jsonl contains 18 training examples
and 9 public evaluation examples, two train and one eval per topic:
authority, hardware, performance, models, security, source, XR, deployment,
and style. The rows use the native Forge example.v1 schema and distinct
phi-601 through phi-627 IDs. Original synthetic text is offered as a
CC0-1.0 candidate fixture under the existing Forge convention; the operator
must review the source and rights before training. Every row is
seed-unreviewed, not human-approved. No private chat logs, credentials,
customer data, model weights or repository dumps are included.

The public evaluation rows are mechanics fixtures, not an independent
blind holdout. Their answers are published, and related concepts occur
in both splits. Exact prompt uniqueness cannot prove semantic independence.
Before measuring real quality, create a larger, separately authored private
holdout that is not used for training, prompt selection or tuning. Keep
the base and adapter evaluation settings matched, and account for any
prompted specialist comparison separately.

## Native field procedure

Use a trusted checkout of PhiStream, a separate training environment,
and the actual pinned cached checkpoint. Read its native setup and field
guides before executing anything. Run these commands from PhiStream,
replacing paths with actual absolute paths. Create a private output
directory outside both repositories first.

```powershell
$Seed = "C:\Repos\PhiOS\research\model_forge\local_builder_seed.jsonl"
$Root = "C:\Private\forge-builder-r06"
$Data = Join-Path $Root "reviewed.jsonl"
$Revision = "REPLACE_WITH_VERIFIED_CACHED_COMMIT_SHA"
python -m phistream.model_forge --dataset $Seed
python -m phistream.forge_curate --dataset $Seed --output $Data
.\scripts\phi_forge_windows_pilot.ps1 -Stage cuda -Dataset $Data -OutputRoot $Root
.\scripts\phi_forge_windows_pilot.ps1 -Stage audit-tokens -Dataset $Data -OutputRoot $Root -Revision $Revision -MaxLength 256
```

The curate command requires individual human decisions and never changes
the public seed. The token audit uses the actual cached tokenizer; do not
truncate examples to force a pass. Increase the reviewed context budget
only if necessary and if hardware capacity permits. The intended native
default is Qwen/Qwen3-4B-Instruct-2507. Confirm its license, exact cached
revision and actual free memory. On a 12 GB GPU, QLoRA compatibility and
peak memory remain unmeasured; use a smaller compatible cached model if
needed with the native explicit override and identical evaluation settings.
Do not assume the user's Ollama GGUF is a Transformers training checkpoint.
Do not silently stop other applications or install dependencies.

Only after all prerequisites and explicit training consent, a mechanics
run can use the native staged pilot. The following is an example, not a
command executed by this PR:

```powershell
.\scripts\phi_forge_windows_pilot.ps1 -Stage train -Dataset $Data -OutputRoot $Root -Revision $Revision -Steps 8 -MaxLength 256 -ApproveTraining
.\scripts\phi_forge_windows_pilot.ps1 -Stage eval-base -Dataset $Data -OutputRoot $Root -Revision $Revision
.\scripts\phi_forge_windows_pilot.ps1 -Stage eval-adapter -Dataset $Data -OutputRoot $Root -Revision $Revision
.\scripts\phi_forge_windows_pilot.ps1 -Stage field-report -Dataset $Data -OutputRoot $Root
.\scripts\phi_forge_windows_pilot.ps1 -Stage blind-review -Dataset $Data -OutputRoot $Root
```

Do not use -AllowModelDownload unless separately approved. Use new output
paths for each experiment. If token audit, training, dependencies or
memory fit fail, stop and diagnose rather than silently substituting a
model or backend. Keep raw generations and the blind-review key private;
grade before unblinding. The public seed can check mechanics only, not
generalization or superiority. For a genuine prompted-vs-trained comparison
use a matched, independently reviewed method prompt and evaluation design;
the existing Nine Mind specialist runner is not automatically a Local
Builder runner.

## Acceptance

PhiOS fixture tests verify row shape, unapproved status, normalized
prompt uniqueness and topic balance without importing GPU packages.
The native PhiStream loader and curator remain the actual field gate.
No training receipt, model weights, CUDA measurement or adapter is
created by this PR. A PEFT adapter cannot be treated as a GGUF or
automatically registered in PhiServe. Any later conversion, serving,
deployment or permission change requires its own review.
