"""Public-shape fixtures verify intake only, not a native machine or producer."""
from __future__ import annotations

import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest

from phios.native_observation import (
    MAX_BYTES, OBSERVATIONS, NativeObservationError, inspect_observation, main, read_observation,
)


def fixture() -> dict:
    return {
        "schema": "phikernel.native.observation.v1", "repository": "MichaelWave369/PhiKernel",
        "commit": "a" * 40, "source_sha256": "b" * 64, "image_sha256": "c" * 64,
        "serial_sha256": "d" * 64, "firmware_code_sha256": "e" * 64,
        "execution_kind": "QEMU_TCG_EXECUTION", "reported_status": "EMULATION_VERIFIED",
        "authority": "NONE", "grants": [], "observations": dict(OBSERVATIONS),
    }


class NativeObservationTests(unittest.TestCase):
    def test_valid_file_stays_unverified_and_authority_free(self) -> None:
        value = fixture()
        raw = json.dumps(value).encode()
        result = inspect_observation(raw, expected_commit="a" * 40, expected_image="c" * 64)
        self.assertEqual(result["status"], "REPORTED_UNVERIFIED")
        self.assertEqual(result["authority"], "NONE")
        self.assertEqual(result["grants"], [])
        for field in ("producer_authenticated", "native_execution_performed", "adapter_changed"):
            self.assertIs(result[field], False)
        self.assertEqual(result["reported_observations"], OBSERVATIONS)

    def test_rejects_privilege_runtime_and_hardware_promotions(self) -> None:
        for field, value in (("authority", "CONTROL"), ("grants", ["native.boot"]),
                             ("execute", "arbitrary command"), ("private_state", {}),
                             ("reported_status", "HARDWARE_VERIFIED"),
                             ("execution_kind", "SIMULATED"), ("commit", "wrong")):
            changed = fixture()
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())
        for field in OBSERVATIONS:
            changed = fixture()
            changed["observations"][field] = not changed["observations"][field]
            with self.subTest(field=field), self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())
        changed = fixture()
        changed["observations"]["native_boot"] = 1
        with self.assertRaises(NativeObservationError):
            inspect_observation(json.dumps(changed).encode())

    def test_rejects_duplicates_bad_json_and_bounds(self) -> None:
        raw = json.dumps(fixture()).encode()
        for bad in (b"", b"\xff", b"[]", b'{"schema":1,"schema":2}',
                    raw.replace(b'"authority": "NONE"', b'"authority": NaN'),
                    b"x" * (MAX_BYTES + 1)):
            with self.subTest(bad=bad[:40]), self.assertRaises(NativeObservationError):
                inspect_observation(bad)
        for key in fixture():
            changed = copy.deepcopy(fixture())
            del changed[key]
            with self.subTest(key=key), self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())

    def test_operator_pins_fail_closed(self) -> None:
        raw = json.dumps(fixture()).encode()
        for kwargs in ({"expected_commit": "b" * 40}, {"expected_image": "d" * 64},
                       {"expected_commit": "wrong"}, {"expected_image": "wrong"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(NativeObservationError):
                inspect_observation(raw, **kwargs)

    def test_explicit_file_and_cli_have_no_write_effect(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            source = Path(temp) / "public-observation.json"
            original = json.dumps(fixture()).encode()
            source.write_bytes(original)
            result = read_observation(source)
            self.assertEqual(result["status"], "REPORTED_UNVERIFIED")
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main([str(source)]), 0)
            self.assertEqual(json.loads(output.getvalue())["grants"], [])
            self.assertEqual(source.read_bytes(), original)
            self.assertEqual(list(Path(temp).iterdir()), [source])
            for bad in (Path(temp), Path(temp) / "missing"):
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors):
                    self.assertEqual(main([str(bad)]), 2)
                self.assertNotIn(temp, errors.getvalue())
            try:
                link = Path(temp) / "linked.json"
                link.symlink_to(source)
            except OSError:
                return
            with self.assertRaises(NativeObservationError):
                read_observation(link)
