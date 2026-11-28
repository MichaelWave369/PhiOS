# Operation Local Intelligence R0.5 — Shared Intelligence

Source-reviewed PhiServe protocol pilot, using the existing shared single-resident
daemon, not a new model server. PhiServe reference: commit
9c341cdb9dc24a590e78ca0e51a44a958b2844f7, README and shared manager/browser
bridge guides. Review changes since that commit before field execution.

## Operator field pilot

Prepare a trusted local llama-server, a licensed compatible GGUF and a
registered PhiServe alias using the native PhiServe documentation. R0.2
can independently hash the selected checkpoint. R0.2b can review a selected
Ollama manifest when reusing existing model weights. Neither tool binds
the served alias to that checkpoint automatically.

Run a dedicated PhiServe daemon on 127.0.0.1:11435 with its private child
on a different loopback port. Use the native token-authenticated configuration.
Keep the token in a private local file; if browser origin is required by the
selected configuration, use an exact trusted local development origin, not
a public hosted application. Never expose the port on LAN. Do not start
a second daemon or interrupt an existing workload for this test.

Before running, verify the actual process, alias mapping and local service,
disconnect external networking, and ensure no other clients are active.
Start with CPU-first offload settings if hardware capacity is uncertain.
The first request can load weights and consume RAM/VRAM.

From PhiOS:

```powershell
python -m phios.local_shared_inference --model local-assistant
python -m phios.local_shared_inference --model local-assistant --run-live --confirm-dedicated-offline-daemon
python -m pytest tests/test_local_shared_inference.py
```

Replace the example alias with your registered alias. Both flags are
required before any credential prompt or network request. Enter the private
bearer token through hidden input; never place it in a command, chat, Git or
shared logs. No automatic downloads, registration, service startup, tools,
memory writes, remote forwarding, retry or alternate endpoint are requested.

The pilot uses fixed loopback HTTP, bounded JSON responses, native
/api/tags and /api/ps observations, and the documented text-only /api/chat
subset (stream false, temperature and num_predict). It checks that the
selected alias is registered and that no different alias is reported
resident before the run. This preflight is not an atomic lease; other
clients must not be active. It sends two independent public prompts in
sequence (Scout and Skeptic labels) without sharing their chat histories,
checking the exact answer and the reported resident alias after each call.
These are logical test clients, not actual PhiBot or other application sessions.

## Receipt and evidence

Exit 0: SHARED_ALIAS_MATCH_REVIEW_ONLY; exit 3: RESPONSE_MISMATCH;
exit 2: missing opt-in or unqualified service/response. Busy, switching,
unauthorized and other HTTP failures stop the test rather than retrying.
The receipt includes per-client wall time and alias-match flags; it omits
token, alias and raw prompts/answers. Socket timeout is not a total deadline.
The server may ignore requested generation options; no hardware counters
are inferred from them.

Repeated matching alias observations do not establish same-process reuse,
continuous residency, concurrency safety, authentic inference, offline
execution or memory savings. The tool does not independently authenticate
the endpoint before sending the disposable token. Use a trusted dedicated
service. CI uses mock protocol responses, not real model execution.

## Next gate

Use PhiServe's existing benchmark, fieldkit and campaign review tools for
actual hardware and process observations. Then qualify native BrainC,
Think Tank and PocketBrain client paths separately; check current provider
contracts before adding any additional adapters. Do not confuse PhiServe's
limited Ollama compatibility with full parity (num_ctx, tools, think,
format and keep_alive are unsupported in the reviewed contract).
Keep PhiStream research separate from production chat. No new authority
or automatic routing is established.
