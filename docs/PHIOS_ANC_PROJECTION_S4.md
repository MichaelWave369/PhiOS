# PhiOS ANC S4 — exact-prefix projection admission

ANC source b4af69ddd7dcf9af6818522a097c984ce2d2e2ff, PR #56 merged, all 37 PR workflows green.
S3 run 46301003123 artifact 15326410389, tested commit
26f24d32ce3fb47c636889772be107eb3f53226e and tree
b35a9ce1576532c7b25288e457a16594a182cec4 match merged tree.
21 reference comparisons, 13 projection checks, 15 legacy integrity
checks, zero observed network requests after initialization.
Report SHA-256 bcd478b82c580f72661006775d09b562ee75c0239e79c6a1601d821fc269ca77.
Rebuilt WASM 362728 bytes SHA-256
afbcec9411275b8be89bdbf4df13748a463c728cc0531815fa2c538fd3892fe5;
matches artifact receipt. Older pins remain historical.

## Host contract

    from phios.services.anc_projection import (
        project_observation, ProjectionInputPin, prefix_permission
    )

    receipt = project_observation(
        authority=trusted_host_authority,
        input_pin=trusted_host_input_pin,
        backend="rust",
        wire=wire_bytes,
        context=independent_context_bytes,
        prefixes=("root/1/1/1",),
    )

New permission anc.observation.project AND exact
anc.observation.project:root/1/1/1 (both ceiling and grant).
Every requested prefix requires its own explicit permission.
No inheritance, wildcard, ancestor, descendant, sibling or partial
success. Root needs its own grant and reveals global aggregates.
Existing R9c full observation permission is separate; a trusted host
must not grant it to projection-only principals. No new default grants.

Trusted host separately admits exact snapshot and independent context
via ProjectionInputPin (SHA-256 of immutable bytes). Neither authority
nor pin may be created from an untrusted request. Check all permissions
and pins before importing ANC. Pin is an input binding, not signed
provenance. Full validation remains mandatory. Host must authorize
aggregate semantics, including cross-boundary flows, unknown coverage
and snapshot digest correlation. Repeated queries can reveal information;
no confidentiality, differential privacy, cumulative budget or
inference protection claim. In-process trusted dependency, no hostile
code isolation, revocation during synchronous call or runtime attestation.

Closed report shape, exact selected row set, bounded counts, decimal
amounts, coverage and net consistency, false authority flags. No raw
events or canonical input returned; closed nested schema rejects extra
fields. Local receipt binds exact input and normalized selection hashes
to report hash. No financial execution, promotion, persistence, network,
automatic installation or shell/MCP registration. Existing service
unchanged. CI uses pinned ANC checkout and actual release wheel;
seven unit tests and nine real report pairs plus 27 permission/pin
rejections. Fresh CI required. S5 efficiency integration research next,
then MuseHub onboarding under separately reviewed instructions.
