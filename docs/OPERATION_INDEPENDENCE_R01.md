# Operation Independence R0.1 — first physical field campaign

This is the first operator field-acceptance kit following Local Intelligence
R0.9. It composes existing PhiOS inventory, two-turn chat smoke and optional
GPU Observatory probes; it does not create a new model runtime.

## Windows pilot

Use a trusted local PhiOS checkout at the merged R0.1 field-kit revision
and its existing Python environment. Start the already-installed trusted
Ollama service yourself, bound to loopback. Confirm no other workloads are
using the selected model or competing for GPU resources. Disconnect
external networking before the approved test; loopback remains available.
Do not install or download anything implicitly.

From PhiOS:

```powershell
ollama list
python -m phios.local_independence_field --help
python -m phios.local_independence_field --model qwen3:4b --run-live --confirm-offline-local-service
```

Use qwen3:4b only if it is actually registered; otherwise select an exact
installed local alias, preferably a small model. The default is a suggested
pilot configuration, not an observation of the operator machine.

For optional NVIDIA snapshots, independently verify the trusted nvidia-smi
executable on PATH, then add --observe-gpu to the same command. The
existing GPU Observatory issues its fixed read-only query before and after
chat. It does not alter GPU settings or identify the inference process.
Do not interpret total-device memory use as model-exclusive VRAM or the
two snapshots as peak memory.

Both live confirmation flags are required before any request. No model
pull, service startup, cloud fallback, tool execution, memory write,
installation or training is requested. The campaign checks the selected
catalog entry before and after running the existing bounded public
two-turn test. It retains the nested chat result if catalog continuity
later fails. It rejects cloud-hinted or missing aliases before chat.
The native chat smoke rechecks model selection before requesting inference.
No additional inference retry is attempted.

## Field result

- FIELD_CHAT_MATCH_REVIEW_ONLY (exit 0): the selected catalog entry
  matched on both observations and the two exact public responses matched.
- RESPONSE_MISMATCH (exit 3): the response did not match the public task.
- INVENTORY_UNQUALIFIED, BACKEND_OR_RESPONSE_UNQUALIFIED,
  CATALOG_CONTINUITY_UNQUALIFIED or invalid configuration (exit 2):
  stop and investigate, rather than silently switch providers.
- Optional GPU observation may report unavailable without invalidating
  the independent chat test.

A thinking model may spend its token budget before producing the exact
answer; preserve such failures. Socket timeouts are not total wall-time
deadlines. No automatic retry, thinking-mode override or changed test
is introduced.

The JSON report prints the exact model alias, selected catalog entry,
native timing and token counters, and optional GPU device/driver metadata.
Review before sharing; no raw generated responses, prompts, credentials
or personal memories are included. Save a local copy using your normal
operator tools if desired.

Matching catalog metadata does not prove checkpoint identity, offline
execution, GPU execution, peak VRAM or native companion integration.
A separate manifest/blob check and independent process observation are
needed for those claims. The CLI confirmation is operator-declared, not
a network isolation mechanism. Use only a trusted local service.

CI uses synthetic injected probe responses. No actual Windows machine
or physical GPU has been exercised by this change.

## Next field gate

Review the actual operator result before choosing the next model or
changing the chat test. Use the original Local Intelligence R0.2b
checkpoint/blob tools as appropriate, then qualify native PhiBuddy and
BrainC on disposable local state. Do not promote a fixture test or
a generated receipt to action authority.
