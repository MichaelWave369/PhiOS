"""Intake fixtures only: no native execution or authenticated producer claims."""
from __future__ import annotations
import json
import unittest
from phios.native_observation import (
    OBSERVATIONS_R03, R03_LIMITS, R03_PROFILE, R03_SCOPE,
    NativeObservationError, inspect_observation,
)


def fixture() -> dict:
    return {"schema": "phikernel.native.observation.v3", "repository": "MichaelWave369/PhiKernel",
            "commit": "a" * 40, "source_sha256": "b" * 64, "image_sha256": "c" * 64,
            "serial_sha256": "d" * 64, "firmware_code_sha256": "e" * 64,
            "execution_kind": "QEMU_TCG_EXECUTION", "reported_status": "EMULATION_VERIFIED",
            "authority": "NONE", "grants": [], "reference_profile": R03_PROFILE,
            "limits": dict(R03_LIMITS), "scope": dict(R03_SCOPE), "observations": dict(OBSERVATIONS_R03)}


class NativeR03ObservationTests(unittest.TestCase):
    def test_report_keeps_unsigned_receipt_and_component_scope_unverified(self):
        report = inspect_observation(json.dumps(fixture()).encode(), expected_commit="a" * 40, expected_image="c" * 64)
        self.assertEqual(report["schema"], "phios.native-observation.v3")
        self.assertEqual(report["status"], "REPORTED_UNVERIFIED")
        self.assertEqual(report["authority"], "NONE")
        self.assertEqual(report["grants"], [])
        self.assertEqual(report["reported_scope"], R03_SCOPE)
        for field in ("adapter_changed", "producer_authenticated", "native_execution_performed"):
            self.assertIs(report[field], False)

    def test_every_capability_scope_and_resource_promotion_is_rejected(self):
        for field, mapping in (("observations", OBSERVATIONS_R03), ("limits", R03_LIMITS), ("scope", R03_SCOPE)):
            for key, value in mapping.items():
                changed = fixture()
                changed[field][key] = not value if type(value) is bool else "UNBOUNDED"
                with self.subTest(field=field, key=key), self.assertRaises(NativeObservationError):
                    inspect_observation(json.dumps(changed).encode())
        for field, value in (("authority", "CONTROL"), ("grants", ["update"]), ("execute", True)):
            changed = fixture()
            changed[field] = value
            with self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())

    def test_missing_fields_duplicates_and_integer_boolean_confusion_are_rejected(self):
        for field in fixture():
            changed = fixture()
            del changed[field]
            with self.subTest(field=field), self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())
        for field, key, value in (("limits", "vcpus", True), ("scope", "required_executions", True),
                                  ("observations", "signed_component_updates", 1)):
            changed = fixture()
            changed[field][key] = value
            with self.assertRaises(NativeObservationError):
                inspect_observation(json.dumps(changed).encode())
        raw = json.dumps(fixture()).replace('"scope": {', '"scope": {}, "scope": {').encode()
        with self.assertRaises(NativeObservationError):
            inspect_observation(raw)


if __name__ == "__main__":
    unittest.main()
