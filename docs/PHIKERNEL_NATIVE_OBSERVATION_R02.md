# Native PhiKernel R0.2 observation intake

The optional `phios.native_observation` reader now accepts the additive public v2
process-reference contract. Original v1 observations and their stricter original
capability set remain supported. This change continues the already merged #456;
it does not replace Linux, select an adapter or import kernel implementation code.

V2 identifies the fixed x86_64/QEMU single-CPU reference and resource limits. It
can report owned descriptors/stacks, bounded heap, ring-3 processes, preemption,
reclamation, capability IPC, authorized shared memory and capability discovery.
It cannot claim isolated drivers, signed updates, native networking/graphics,
hardware qualification or release readiness. The process-reference observation
does not evaluate the separately tested experimental continuity disk profile;
its persistent-storage flag remains false.

The producer must first validate actual VM logs and exact clean source/image
identity. The receiver inspects unsigned metadata, so output remains
`REPORTED_UNVERIFIED`, `OBSERVATION_ONLY`, authority `NONE`, grants `[]`, and
`adapter_changed: false`. A ring-3 report is not a claim that PhiOS currently runs
on the native kernel. Returned v2 wrapper fields explicitly prefix the reported
reference profile and limits. Pins match identities without authenticating origin.

```sh
python -m phios.native_observation /absolute/observation-v2.json \
  --expect-commit EXACT_KERNEL_COMMIT --expect-image EXACT_IMAGE_SHA256
python -m unittest discover -s tests -p 'test_native_observation*.py' -v
```

The bounded reader performs no network access, writes, model load or runtime
selection. Tests reject every capability flip, unknown/missing field, duplicate
scope, altered resource bound, privilege instruction and integer-for-boolean
substitution. Linux regression and image installation/recovery qualification
remain required on the exact published candidate head. The published schema pin
and actual installed-package intake receipt are recorded after producer publication.

Published producer: [PhiKernel draft #44](https://github.com/MichaelWave369/PhiKernel/pull/44),
source `632b0b65c740daff8d76f9654c53d069bfc5f9ee`.
Canonical [schema v2](https://github.com/MichaelWave369/PhiKernel/blob/632b0b65c740daff8d76f9654c53d069bfc5f9ee/native/contracts/observation-v2.schema.json)
SHA-256 `7a7939097fb9cb12a87f7648aea088073f2d7934023f849488e137af07fceabb`.

The exact published producer passed all nine R0.2 VM cases with clean source,
then exported v2 metadata. A wheel built from this PhiOS candidate was installed
outside the source tree and read that actual exporter file. The sanitized
[intake result](os/evidence/native-observation-r02.json) retained its image/log/source
pins and returned REPORTED_UNVERIFIED, authority NONE and no adapter change.
Eight focused v1/v2 reader tests, Ruff and Mypy passed locally. Full Linux and
image qualification remains a separate exact-head CI gate.
