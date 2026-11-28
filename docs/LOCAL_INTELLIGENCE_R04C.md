# Operation Local Intelligence R0.4c — disposable governed editing

A narrow, operator-controlled application of an R0.4b synthetic source repair.
No production repository or user-selected destination is accepted. This is
not integration with PhiBot's Reality Gate, an agent execution tool, or a
general filesystem sandbox.

## Operator procedure

From PhiOS, after generating and reviewing the synthetic PatchForge candidate:

```powershell
python -m phios.local_patchforge_apply --candidate candidate.json
python -m phios.local_patchforge_apply --candidate candidate.json --apply-disposable
python -m pytest tests/test_local_patchforge_apply.py
```

The first invocation only previews the replacement source (JSON escaped),
the original digest, candidate digest and fixture review status. The second
invocation requires an interactive terminal for both input and output.
Inspect the preview and type APPLY followed by one space and the complete
candidate SHA-256 displayed for this invocation. Do not pipe approval or
delegate it to a model. The CLI cannot authenticate that a human typed it.
The same in-memory candidate bytes are re-reviewed before application.
A changed envelope, even whitespace, requires its own digest confirmation.

The candidate must pass all 263 existing R0.4 fixtures and the R0.4b module
structure review. The apply lane further rejects comments, encoding cookies,
tabs and all other nonprintable ASCII except LF. This is intentionally narrower
than the preview-only R0.4b reviewer.

Only after successful confirmation does the tool create a uniquely named
phios-patchforge-* directory in the system temporary directory. Ensure the
configured system temporary directory is on a trusted local disk, outside
existing repositories and shared/synchronized locations. The tool does not
independently prove that the temporary root or its ancestors are trusted.

It writes the fixed synthetic original, verifies its exact bytes, writes a
new staging file, checks the stage and original again, then replaces the
synthetic file with the stage using os.replace and reads back the exact result.
It reports DISPOSABLE_BYTES_VERIFIED and the original, replacement and
candidate-envelope SHA-256 values plus the local workspace path. No path is
chosen by the candidate. The directory is retained for manual inspection and
cleanup; do not run or import the generated Python file. A failed operation
may leave a partial temporary workspace. No automatic rollback, deletion,
crash durability or hostile same-user filesystem race protection is claimed.

Exit 0 means preview or verified disposable replacement; 2 means refusal
or incomplete operation. This does not establish general correctness,
authentic model authorship, offline inference, or persistent approval.
The digest is not a signature or one-use cryptographic authorization;
repeating explicit confirmation creates a separate disposable directory.
The local workspace path may be sensitive; review before sharing output.

## Next gate

Collect actual operator-observed receipts, then evaluate shared inference
with PhiServe on the same verified local model. Any future production edit
must go through the appropriate native governance path; this exercise
never grants production write, Git, remote or execution authority.
