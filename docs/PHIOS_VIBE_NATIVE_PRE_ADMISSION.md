# Operation Vibe Native R0.5a: PhiOS pre-admission

Producer baseline: MichaelWave369/Vibe at merged commit `b5a0829b5eb13f342be4c8bfeb4d72213831c237` (PR #93, R0.4).

PhiOS evaluates bounded identity artifact evidence using its existing Mandala
AuthorityContext. The trusted host must supply the policy, verifier location
and current authority context. The permission `evidence.vibe.native.review`
must be present in both the ceiling and explicit grants. Default is HOLD.
Policy must explicitly allow the exact contract SHA-256 and artifact SHA-256
pair, and pin the locally reviewed verifier executable bytes. Candidate input
cannot provide or expand host policy. The gate runs only those pinned verifier
bytes in a temporary directory with a timeout. It never runs the candidate.

The native checker validates artifact correspondence to a projection. Neither
hashes nor this receipt prove publisher identity or full Vibe semantics.
The producer commit identifies the reviewed contract baseline, not a runtime
attestation of the binary build. The host is responsible for independently
reviewing the binary and pair before configuring policy. No network-facing
authority broker, signatures, ledger append, persistent registry, executable
loading, kernel admission, or kernel permission grant are introduced.

CI checks out the exact merged Vibe producer, exports its real shared-borrow
contract and Cargo artifact, builds its actual native verifier offline, and
requires positive eligibility plus permission-denial and native-rejection
witnesses. Unit tests cover missing grants, missing ceiling, altered bytes,
unapproved pair, timeout, and non-authority receipts.

Next gate: bind reviewed evidence to authenticated provenance and current
authority epoch before any future execution request. PhiKernel remains
unchanged; no QEMU or native execution witness is claimed here.

## R0.5b: authenticated local review and authority binding

The host-only `phios.vibe_native_approval` API issues a domain-separated
HMAC-SHA256 approval only after explicit operator confirmation, current
permission reconstructed from authoritative grant/revoke events, and successful
R0.5a native review. It binds source, contract, artifact, review receipt,
verifier policy, pinned producer contract baseline, operator, principal and
AuthorityEpoch. The dedicated 32-byte key, identity, clock, ceiling, policy
and complete authoritative event history must be supplied by the trusted host;
never deserialize these as candidate-controlled inputs.

Approval expires within five minutes or the next known authority transition,
whichever comes first. Evaluation reauthenticates the HMAC, checks exact
evidence and policy, reconstructs the signed observation against current
history (including newly known future events), checks current authority and
re-runs the pinned native verifier. Changed policy, revocation, expiry,
tampering and failed re-verification fail closed. A valid receipt is evidence
of eligibility at the trusted observation time, not a bearer token.

Source bytes are authenticated as reviewed bytes, not independently parsed
or proven equivalent to the projection. HMAC proves possession of a shared
local operator key, not publisher identity, asymmetric signatures or build
provenance. The host must provide fresh complete history and trustworthy
time. No key storage, production broker, nonce consumption, replay-resistant
lease, persistence, ledger append, candidate execution or kernel admission is
introduced; repeated evaluations remain non-effectful. A later effect gate
must independently check live authority and consume a scoped request.

Dedicated interop CI uses the real pinned Vibe producer and Rust verifier
for issuance, authenticated recheck and revocation denial. Local unit tests
cover tampering, key mismatch, identity/policy changes and time boundaries.
