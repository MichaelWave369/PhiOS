# PhiOS ANC R9c — optional read-only observation service

ANC source pin cfa485ffa5a1be87e8e35bf1ed4486c7e1e08e6c (R9b,
33 successful workflows). R9b artifact 15289866824, run 46210487644,
tested commit c6b8dfe85f90f12cc92fad1db096806e5fa23936 matches
merged tree f554ea1408346a54b45688c21740a3fabbe10336.

R9b phase medians on Ubuntu, milliseconds, 4096 events:
snapshot observation 27.83, materialization 5.56, serialization 6.78;
relations observation 25.15, graph build 6.83, materialization 8.47,
serialization 2.25. Native report sizes 1773165 and 440945 bytes.
At 9 events full snapshot is still 529032 bytes (all 820 prefixes).
These are overlapping phase/binding experiments, not additive across
interfaces. All median process RSS high-water increases were zero;
setup established high-water marks before calls. Cannot infer equal
memory or isolated allocator volume. Retain original artifact; future
measurement should use independent per-call current RSS sampling.

## Host contract

    from phios.services.anc_observation import analyze_observation

    receipt = analyze_observation(
        authority=host_authority,
        backend="rust",
        operation="snapshot",
        wire=wire_bytes,
        context=independent_scope_bytes,
    )

Require existing Mandala AuthorityContext with both ceiling and grant
anc.observation.analyze. Never infer grants from request data. Deny before
optional ANC import, with no default permission. Only trusted host code
may construct authority; this is not an untrusted IPC/API endpoint.
Explicit python/rust selection; unavailable or rejected native request
does not retry. Relations accepts bounded R7b canonical triple bytes.
Returned report is unpromoted, nonauthorizing, local request/output
hash-bound. Hashes are not signatures or proof of truth or provenance.
reference_source_pin documents qualified source, not runtime attestation.
CI checks exact checkout and actual installed release wheel. Host must
provision trusted ANC package and extension independently; no automatic
install or dependency addition, no runtime download or persistence.
No shell/MCP registration, daemon, native OS image, real funds, ledger
writes, payment authorization or signing. In-process trusted dependency
can execute host code: no OS isolation, hard deadlines or revocation
during synchronous call. Mandala grant is checked at admission only.
Existing PhiOS features unchanged. Separate CI runs five unit tests
before ANC checkout and six real report pairs + two rejected snapshots
after compiling the pinned source. No production readiness claim.

Next R9d: record cross-repo conformance and limitations in ANC architecture
package after integration CI and merge. Independent review outstanding.
