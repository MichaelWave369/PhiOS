# Operation Local Intelligence R0.7 — scoped persistent memory

This is a synthetic-only qualification pilot for Memoria's native
application-scoped HTTP API. It does not introduce another memory database,
activate a production memory bridge, or modify any native memory runtime.

## Source-reviewed boundaries

- Memoria 31a4d9a24ecf72ca6b1a5341f8710827b1555cba:
  backend/api.py, backend/access.py, db/storage.py, db/private_recall.py,
  integrations/triad_hooks.py. Native credential and permission checks,
  storage, scoped query and bounded lexical recall are the selected surface.
- PhiMemory9 d897308cb0af166bda9c897eac6ed03d8958577d:
  docs/LIVING_MEMORY_V1.md describes a persistent synthetic proof loop,
  governed lifecycle, consent, withdrawal, and held packet exchange.
- Sovereign Memory Lattice 43f7513c46529167d842a7c195029b03574dc393:
  native packet/council project; the PhiMemory9 proof loop describes the
  held native packet projection, not a qualified store-level exporter.

The existing Living Memory program remains the owner of lifecycle and
cross-system consent research. No real memory migration, SML transfer,
PhiMemory9 expression grant or model-context injection is authorized here.

## Prepare a dedicated synthetic Memoria instance

Use a separate trusted local checkout and Python environment. Follow the
native Memoria setup instructions; review the pinned contract and later
changes before running. Select a new private disposable database path
outside repositories and synced directories. Never point at an existing
vault. Synthetic plaintext is sufficient; no real notes or user data.

Provision two independent random tokens (native secrets.token_urlsafe(32)
format), and configure MEMORIA_API_TOKEN_SHA256 as the native JSON mapping
from exact application name to SHA-256 of each token's ASCII bytes:

- LocalBuilderScout
- LocalBuilderSkeptic

Use the trusted local operator interface or native storage initialization
and set_permission APIs to initialize the fresh database and explicitly
grant both synthetic applications read/write access. Keep the tokens
private and the native permission configuration local. Do not use the
HTTP permission route: it is HELD. Do not copy personal credentials.
Stop any unrelated service on the dedicated port only with separate
operator permission. From Memoria, with the new database and token digest
registry already configured:

```powershell
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8370
```

Verify the database is new, endpoint is trusted, both permissions are
correct, and no other clients are active. The client cannot prove the
whole database is empty or the host is isolated. Never expose a LAN port.

## Run from PhiOS

```powershell
python -m phios.local_memory_scope
python -m phios.local_memory_scope --run-live --confirm-disposable-synthetic-store
python -m pytest tests/test_local_memory_scope.py
```

Both explicit flags are required before requesting credentials or making
any network request. The two disposable bearer tokens are entered through
hidden input. The pilot checks public liveness, missing-token rejection,
empty native scopes, cross-scope read/write rejection, then stores one
fixed synthetic record per application. It verifies scoped query results
and exact lexical recall, checks that the other scope's disjoint phrase
produces no results, and checks the authenticated semantic route remains
HELD. Two attempted cross-scope writes are negative controls; an incorrectly
configured service could accept them, so the disposable restriction matters.

Only the fixed 127.0.0.1:8370 endpoint and approved routes are used. No
redirect following, proxy, retry, model call, arbitrary user text, transfer,
deletion or permission modification. Exit 0 indicates the expected fixture
contract; exit 2 indicates refusal or unqualified responses. A failed run
may leave synthetic records in the disposable store; prepare a new store
before repeating. The receipt contains no tokens, content, memory IDs or
database path. It does not verify cold restart persistence, endpoint
identity, total database isolation, generalized privacy, external copy
retention, or production readiness.

## Next gates

Collect native field receipts. Separately exercise a cold restart of
the disposable store, then examine PhiMemory9's existing withdrawal and
replay protection using its native proof loop. Keep SML and real-memory
admission HELD pending source-owned export and consent qualification.
No automated transfer or durable authorization is introduced by this rung.
