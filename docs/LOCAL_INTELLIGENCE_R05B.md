# Operation Local Intelligence R0.5b — native shared-inference clients

R0.5b extends the existing R0.3c BrainC native pilot to explicitly select
PhiServe, without replacing any application adapter or changing production
routing. The existing Ollama default remains supported.

Source-reviewed references (main snapshots):
- BrainC b77a73ed3b431b3fdd783e774ddb0e0aa6fca06e: api/core/inference.py,
  api/core/health.py, api/routes/chat.py.
- Think Tank b0180823ba0c7ffe0842cb0c1999497226ba1d9d:
  docs/PHISERVE_PROVIDER.md and docs/PROVIDERS.md.
- PocketBrain 30c6a2b1acbddf20a0c968aba145f7c85c1a6632:
  src/providers/phiServeProvider.ts.

## BrainC native PhiServe pilot

Use a trusted dedicated PhiServe daemon and an actual locally registered
GGUF alias, as in R0.5. Review the checkpoint/alias association independently.
Use the disposable BrainC installation, private access token, cached
embeddings, empty memory store, offline network and isolated account described
in R0.3c. Never use a personal account or existing database.

Before starting the dedicated BrainC app on port 8369, explicitly set:

```powershell
$env:BRAINC_INFERENCE_BACKEND = "phiserve"
$env:PHISERVE_BASE_URL = "http://127.0.0.1:11435"
$env:PHISERVE_TOKEN_FILE = "C:\Private\phiserve-token.txt"
$env:PHISERVE_MODEL = "local-assistant"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
python -m uvicorn api.main:app --host 127.0.0.1 --port 8369
```

Replace the token-file path and model alias with the actual values. Keep
the PhiServe bearer token separate from the BrainC account access token.
Set the disposable BrainC account model preference explicitly to the same
registered alias, and leave its custom system override empty. BrainC's
native PhiServe adapter supplies its own tracked identity prompt.
Do not authorize tools or attach private memories.

From PhiOS:

```powershell
python -m phios.local_brainc_smoke --backend phiserve --model local-assistant --run-live --confirm-disposable-offline
python -m pytest tests/test_local_brainc_smoke.py
```

Both opt-ins remain required. Hidden credential input requests the BrainC
access token, not the PhiServe bearer token. The preflight requires
exactly the selected runtime's readiness section and rejects a conflicting
or failed runtime section. It verifies the expected catalog entry, zero
reported stored messages, matching preference and empty pilot history.
It then uses the native chat and persisted-history endpoints with tools
disabled, and checks the selected runtime again after the conversation.
This detects conflicting reported backend identity before and after chat;
it does not observe the server's individual upstream calls. A change
during the run may already have persisted public test messages. Start a
new disposable instance after failure. No retry or fallback is introduced.

The PhiServe receipt uses schema phios.local-intelligence.brainc-smoke.r05b
and records the reported backend. The existing Ollama receipt schema and
CLI default are preserved, with additional observation fields.
All original uncertainty flags remain false. No actual process reuse,
offline execution, GPU execution, trusted endpoint identity or isolated
filesystem is proven. The CLI only checks application-level observations.

## Think Tank and PocketBrain: separate manual field gates

Think Tank already supports LOCAL_MODEL_BACKEND=phiserve, PHISERVE_BASE_URL,
PHISERVE_TOKEN_FILE and PHISERVE_MODEL in the local Node bridge. Follow its
native provider guide, using a trusted same-device configuration. The token
stays server-side. Explicitly select only the local PhiServe seat; do not
enable cloud seats, external evidence acquisition, tools or effect grants.
Use a public prompt and require actual LIVE provider execution rather than
browser simulation. Record the native result and operator-observed daemon
state; reject missing tokens and stopped daemon responses without fallback.
This rung does not automate Think Tank or change its provider.

PocketBrain has a native browser adapter for same-device PhiServe and
text-only chat/NDJSON. Use a fresh local browser profile, no private memory,
a locally served reviewed build, and the exact authorized local development
origin. Do not authorize the shared public GitHub Pages origin for this
pilot. Select the PhiServe bridge, explicit alias and private token in
settings; check real connection, completion, streamed completion and
interrupt behavior with only public input. The adapter supplies memory
context in its request, so never reuse an existing private browser store.
Browser local-network permissions and CORS may cause refusal; do not
bypass them or expose a LAN port. The current fetch implementation has no
explicit redirect refusal; keep the daemon trusted and do not consider
this a hardened credential transport. Stop and review any redirects or
unexpected destination. The adapter is source-reviewed, not field-tested.

Keep the three pilots separate, sequential and on the same selected alias.
Only after collecting native receipts and actual process/hardware observations
should an operator compare residency and timing. No automatic routing,
memory sharing, integration grant or comparative hardware claim is made.
