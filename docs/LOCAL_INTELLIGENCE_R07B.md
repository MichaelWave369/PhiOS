# Operation Local Intelligence R0.7b — memory continuity

This read-only observation pilot extends R0.7 using its existing dedicated
Memoria endpoint and two disposable application credentials. No production
memory store, agent runtime, or cross-system transfer is involved.

## Operator-controlled restart

Complete R0.7 successfully on a newly initialized synthetic plaintext
Memoria database. Keep the same private disposable store and credentials.
Do not run R0.7 again on the populated store. With no other clients active,
run the following from PhiOS:

```powershell
python -m phios.local_memory_continuity --run-live --confirm-disposable-synthetic-store
```

Keep the returned observation_sha256 in your private lab notes. Record the
actual Memoria service process identity locally. Stop only the dedicated
disposable service, verify it has exited and the port is no longer serving,
then restart it using the same native configuration and database path.
Do not change the database or provision new records. After verifying the
new service process and trusted endpoint, run:

```powershell
python -m phios.local_memory_continuity --run-live --confirm-disposable-synthetic-store --expected-sha256 YOUR_BASELINE_DIGEST
```

The pilot requires both flags before any network or credential input.
Enter the same two private disposable tokens at the hidden prompts.
The first observation returns BASELINE_OBSERVED_REVIEW_ONLY. The second
returns CONTINUITY_MATCH_REVIEW_ONLY if the digest agrees, or
CONTINUITY_MISMATCH (exit 3) if it differs. Invalid or unqualified responses
return exit 2. There is no automatic restart, retry, repair, or reseeding.

## What is compared

For each synthetic scope, the observed record must have the exact expected
application, agent, content, tags, empty metadata, plaintext flag, importance
score, a positive distinct integer ID and a bounded timestamp string.
Explicit and implicit scope query results must agree. Missing authentication
and cross-scope reads must be denied, matching lexical recall must return
the expected record, and the other scope's phrase must return no matches.
The selected projection is serialized deterministically and SHA-256 hashed.
The receipt contains neither the original records nor credentials. This
is not a general JSON canonicalization standard or a signed attestation.
No write, semantic, delete or permission request is made; recall is a POST
on the native read-only lexical surface.

A match is evidence of consistent selected API observations, not proof of
a process restart, physical durability, or database identity. A different
service or restored copy could supply identical data. The operator is
responsible for observing the restart and endpoint. No protection against
hostile local processes or sensitive-data use is claimed. This pilot does
not test physical erasure or external copy retention.

## Reuse the native Living Memory research

PhiMemory9's existing Living Memory v1 guide (source-reviewed at
d897308cb0af166bda9c897eac6ed03d8958577d) describes a separately guarded
synthetic store, withdrawal and replay protection, and a native proof loop.
In a reviewed PhiMemory9 checkout and prepared environment, use a new
disposable output directory:

```powershell
python -m phimemory9.living_demo --output ./disposable-continuity-proof
```

The self-contained run explicitly records missing native export. For native
Memoria, SML, XiPhiOmega, PhiGenesis and PhiOS source checks, follow the
exact pinned-source procedure in PhiMemory9's docs/LIVING_MEMORY_V1.md;
do not substitute arbitrary current source or personal stores. The
native advisory remains HELD. Its separate guard protects against certain
memory-only backup restoration cases, not rollback of both stores or
external backups. No new PhiMemory9/SML adapter or real memory transfer
is introduced here.

Run the PhiOS fixture tests with:

```powershell
python -m pytest tests/test_local_memory_continuity.py
```

Tests use injected synthetic responses. Actual restart and hardware field
qualification remain operator tasks.
