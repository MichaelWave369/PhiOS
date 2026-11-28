# Operation Local Intelligence R0.4b — PatchForge

Proposal-only repair of a complete synthetic Python module. This extends
R0.4's three integer-predicate tasks into a source-level workflow without
running model-generated Python or giving any agent file-write authority.

## Operator exercise

From PhiOS:

```powershell
python -m phios.local_patchforge suite
python -m phios.local_patchforge review --candidate candidate.json
python -m pytest tests/test_local_patchforge.py
```

Give the suite JSON to a qualified local collaborator in an isolated chat
with tools disabled. The suite includes a fixed buggy source module, its
SHA-256, and the three task requirements. Request the complete replacement
module encoded as JSON. Save only the response in a new disposable directory,
as UTF-8 without BOM. Record any manual removal of Markdown fences; do not
correct answers before measuring. The synthetic filename is a label, never
a filesystem destination.

The candidate envelope has exactly three fields: schema
(phios.patchforge.candidate.r04b), base_sha256 (copied from the suite),
and source (the complete replacement as a JSON string with escaped newlines).

## Review protocol

The base digest must match the built-in fixture. The replacement is limited
to 4096 ASCII characters and LF line endings. Parse the module as data;
require exactly the original three functions in order with the original
parameter names and a single return expression each. Reject imports,
decorators, async functions, additional statements, defaults, annotations,
variadic arguments, type comments and unsupported expression grammar.
Use one-line return expressions. R0.4's existing bounded AST interpreter
scores the extracted expressions against the same 263 deterministic
inputs. It does not compile, import or execute the replacement module.

The receipt compares the baseline and candidate fixture counts and records
the base, complete candidate envelope and replacement source SHA-256.
No source text or file paths are emitted. Exit 0 means all fixtures match,
3 means fixture mismatch, 2 means invalid or unreadable candidate. No
filesystem writes or subprocesses are performed by the reviewer.

## Collaboration and authorization

Scout/Patch/Skeptic is a proposed human-orchestrated workflow. No automatic
Agentora/PhiBot adapter, independent reviewer verdict, or real model run
is included. Operators may manually pass the same public fixture between
qualified local collaborators, keeping their separate proposals and receipts.
The digest is not a signature or an authorization. Passing the same public
finite fixtures does not prove correctness beyond them, offline inference,
or authorship. Existing PhiBot Reality Gate grants are not accepted here.

Next: design a separately reviewed human-approved apply seam restricted to
a newly created disposable workspace with exact before/after digest binding;
never promote this receipt to authority or apply to a production repo.
