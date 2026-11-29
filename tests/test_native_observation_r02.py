"""Intake-only fixtures; these tests never claim native machine execution."""
from __future__ import annotations

import copy
import json
import unittest

from phios.native_observation import (
    OBSERVATIONS_R02, R02_LIMITS, R02_PROFILE, NativeObservationError, inspect_observation,
)


def fixture() -> dict:
    return {
        "schema": "phikernel.native.observation.v2", "repository": "MichaelWave369/PhiKernel",
        "commit": "a" * 40, "source_sha256": "b" * 64, "image_sha256": "c" * 64,
        "serial_sha256": "d" * 64, "firmware_code_sha256": "e" * 64,
        "execution_kind": "QEMU_TCG_EXECUTION", "reported_status": "EMULATION_VERIFIED",
        "authority": "NONE", "grants": [], "observations": dict(OBSERVATIONS_R02),
        "reference_profile": R02_PROFILE, "limits": dict(R02_LIMITS),
    }


class NativeR02ObservationTests(unittest.TestCase):
    def test_reference_report_keeps_the_current_runtime_unaffected(self) -> None:
        result = inspect_observation(json.dumps(fixture()).encode(),
                                     expected_commit="a" * 40, expected_image="c" * 64)
        self.assertEqual(result["schema"], "phios.native-observation.v2")
        self.assertEqual(result["status"], "REPORTED_UNVERIFIED")
        self.assertEqual(result["mode"], "OBSERVATION_ONLY")
        self.assertEqual(result["authority"], "NONE")
        self.assertEqual(result["grants"], [])
        self.assertEqual(result["reported_limits"], R02_LIMITS)
        for key in ("adapter_changed", "native_execution_performed", "producer_authenticated"):
            self.assertIs(result[key], False)

    def test_rejects_every_capability_and_resource_promotion(self) -> None:
        variants = []
        for key in OBSERVATIONS_R02:
            changed = fixture()
            changed["observations"][key] = not changed["observations"][key]
            variants.append(changed)
        for key in R02_LIMITS:
            changed = fixture()
            changed["limits"][key] = "UNBOUNDED"
            variants.append(changed)
        for key, value in (("reference_profile", "HARDWARE"), ("authority", "CONTROL"),
                           ("grants", ["process.create"]), ("execute", "run"),
                           ("schema", "phikernel.native.observation.v1")):
            changed = fixture()
            changed[key] = value
            variants.append(changed)
        changed = fixture()
        changed["limits"]["vcpus"] = True
        variants.append(changed)
        changed = fixture()
        changed["observations"]["user_processes"] = 1
        variants.append(changed)
        for changed in variants:
            with self.subTest(changed=changed), self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())

    def test_rejects_missing_fields_and_duplicate_scope(self) -> None:
        for key in fixture():
            changed = copy.deepcopy(fixture())
            del changed[key]
            with self.subTest(key=key), self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())
        raw = json.dumps(fixture()).encode()
        with self.assertRaises(NativeObservationError):
            inspect_observation(raw.replace(b'"vcpus": 1', b'"vcpus": 1, "vcpus": 1'))
