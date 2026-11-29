# Native PhiKernel observation R0

PhiKernel [draft PR #43](https://github.com/MichaelWave369/PhiKernel/pull/43)
contains an original native UEFI/QEMU bootstrap. PhiOS can inspect an explicitly
selected **public normalized observation file** from that candidate with this
optional, offline reader. It does not import PhiKernel/TIEKAT implementation code
or change PhiOS's current Linux substrate, selected adapter or release gates.

## Public source contract

Reviewed source commit: `8d3690336078d7a4d3e4444ba883192d2fda5707`.
Canonical [public schema](https://github.com/MichaelWave369/PhiKernel/blob/8d3690336078d7a4d3e4444ba883192d2fda5707/native/contracts/observation-v1.schema.json)
SHA-256: `86964e379a4f20539d7115a3fa9ab57319d1194561585f76fca64ef2b04a45d2`.
The schema is referenced rather than vendored or substituted for existing NBG-A
or constitutional runtime contracts.

The payload carries exact repository/commit/source/image/serial/firmware hashes,
reported QEMU status, fixed capability observations, authority NONE and an empty
grant list. It contains no command strings, internal state or user-data paths.
The producer's exporter verifies its locally preserved build and VM transcript;
this receiver cannot authenticate those events from an unsigned file.

## Operator command

From the PhiOS checkout or installed package:

```sh
python -m phios.native_observation /absolute/public-observation.json
python -m phios.native_observation /absolute/public-observation.json \
  --expect-commit EXACT_SOURCE_COMMIT --expect-image EXACT_IMAGE_SHA256
```

The optional pins compare operator-supplied identifiers; matching is not producer
authentication. Output is always **REPORTED_UNVERIFIED**, **OBSERVATION_ONLY**,
authority **NONE**, no grants, `native_execution_performed: false`, and
`adapter_changed: false`. The reported native boot is not a claim that the current
PhiOS session runs on that kernel.

Input is bounded to 8 KiB UTF-8 from one operator-selected regular file. Unknown,
duplicate, malformed or missing fields, wrong identity pins, nonfinite values,
integer-for-boolean substitutions, execution/grant instructions and higher
capability/qualification claims are rejected. The reader does not fetch URLs,
probe a daemon, load a model, create files or invoke a shell. It is not a sandbox
or authenticated transport; local file selection is a metadata review operation.
CLI errors omit raw paths/content/OS error details.

## Verification and remaining gates

```sh
python -m unittest discover -s tests -p test_native_observation_r0.py -v
ruff check phios/native_observation.py tests/test_native_observation_r0.py
mypy phios/native_observation.py --ignore-missing-imports
```

Tests use explicitly labeled public-shape fixtures and do not prove a native
machine or producer. A separate cross-repository check can pass an actual normal
VM exporter file through this module; it must still remain unverified here.
That check was executed against the exact published PhiKernel head above: the
kernel booted locally with a fresh nonce, its clean-source exporter produced the
public receipt, and this reader returned `REPORTED_UNVERIFIED` with no authority.
The sanitized [actual intake result](os/evidence/native-observation-r0.json)
preserves the image and serial hashes. This is a real file handoff and an
untrusted report at the receiver, not native execution of the PhiOS desktop.
The native candidate's CPL0 memory/timer probes do not establish user processes,
a scheduler, persistent storage, isolated drivers, networking/graphics, ELF/WASM,
a desktop or local inference. Hardware and release qualification remain false.
The Linux L-track and existing permission/rollback paths remain operational.
