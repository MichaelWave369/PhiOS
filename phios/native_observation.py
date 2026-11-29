"""Operator-selected public Native PhiKernel receipt reader, with no runtime effects.

An unsigned file cannot authenticate its producer or demonstrate native execution.
This module accepts the public observation v1/v2/v3 shapes and reports them as unverified.
It never imports PhiKernel, probes a service, selects an adapter or grants authority.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any

MAX_BYTES = 8192
HASH = re.compile(r"[0-9a-f]{64}\Z")
COMMIT = re.compile(r"[0-9a-f]{40}\Z")
OBSERVATIONS = {
    "native_boot": True,
    "firmware_handoff": True,
    "supervisor_page_faults": True,
    "timer_interrupts": True,
    "user_processes": False,
    "persistent_storage": False,
    "native_network": False,
    "native_graphics": False,
    "hardware_qualified": False,
    "release_qualified": False,
}
OBSERVATIONS_R02 = {
    **OBSERVATIONS, "user_processes": True, "owned_descriptors": True,
    "guarded_kernel_stacks": True, "bounded_kernel_heap": True,
    "preemptive_scheduler": True, "resource_reclamation": True,
    "capability_ipc": True, "authorized_shared_memory": True,
    "capability_discovery": True, "native_driver_isolation": False,
    "signed_updates": False,
}
R02_PROFILE = "X86_64_QEMU_R02_PROCESS_REFERENCE"
R02_LIMITS = {
    "vcpus": 1, "processes": 8, "kernel_heap_slabs": 128,
    "kernel_slab_bytes": 256, "user_heap_pages": 4,
    "message_bytes": 64, "queue_messages": 4, "starvation_ticks": 8,
    "clock_unit": "APIC_TICK",
}


R03_PROFILE = "X86_64_QEMU_R03_STORAGE_DRIVER_REFERENCE"
R03_LIMITS = {
    "vcpus": 1,
    "process_slots": 8,
    "filesystem_nodes": 32,
    "file_bytes": 32768,
    "name_bytes": 48,
    "path_bytes": 256,
    "path_depth": 8,
    "queue_messages": 4,
    "ipc_payload_bytes": 512,
    "open_file_handles": 32,
    "dma_pages": 32,
    "device_functions": 1,
    "component_image_bytes": 65536,
    "driver_restart_budget": 1,
    "rollback_ticket_bytes": 192,
    "clock_unit": "APIC_TICK",
}
R03_SCOPE = {
    "signing_root": "PUBLIC_DEVELOPMENT_TEST_ROOT",
    "update": "USER_APPLICATION_CHANNEL_ONLY",
    "recovery": "SEPARATE_READ_ONLY_REFERENCE_BOOT_IMAGE",
    "hardware": "VIRTUAL_REFERENCE_ONLY",
    "required_executions": 13,
}
OBSERVATIONS_R03 = {
    "native_boot": True,
    "firmware_handoff": True,
    "supervisor_page_faults": True,
    "timer_interrupts": True,
    "user_processes": True,
    "persistent_storage": True,
    "native_network": False,
    "native_graphics": False,
    "hardware_qualified": False,
    "release_qualified": False,
    "native_filesystem": True,
    "storage_service_isolation": True,
    "user_driver_service": True,
    "iommu_dma_denial": True,
    "interrupt_remapping": True,
    "driver_fault_recovery": True,
    "signed_component_updates": True,
    "rollback_replay_denial": True,
    "disk_replay_denial": True,
    "readonly_recovery": True,
    "kernel_image_updates": False,
    "production_signing_keys": False,
    "model_in_kernel": False,
}

FIELDS = {
    "schema", "repository", "commit", "source_sha256", "image_sha256", "serial_sha256",
    "firmware_code_sha256", "execution_kind", "reported_status", "authority", "grants",
    "observations",
}


class NativeObservationError(ValueError):
    """The selected file is outside the bounded public observation contract."""


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise NativeObservationError("duplicate JSON field")
        result[key] = value
    return result


def _nonfinite(_value: str) -> None:
    raise NativeObservationError("nonfinite JSON value")


def inspect_observation(
    raw: bytes, *, expected_commit: str | None = None, expected_image: str | None = None,
) -> dict[str, Any]:
    """Validate metadata and return an authority-free, explicitly unverified report."""
    if type(raw) is not bytes or len(raw) > MAX_BYTES:
        raise NativeObservationError("observation size bound")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique,
                           parse_constant=_nonfinite)
    except (UnicodeError, json.JSONDecodeError, RecursionError) as exc:
        raise NativeObservationError("invalid observation JSON") from exc
    if type(value) is not dict:
        raise NativeObservationError("observation must be an object")
    r02 = value.get("schema") == "phikernel.native.observation.v2"
    r03 = value.get("schema") == "phikernel.native.observation.v3"
    bounded = r02 or r03
    if set(value) != FIELDS | ({"reference_profile", "limits"} if bounded else set()) | ({"scope"} if r03 else set()):
        raise NativeObservationError("unexpected observation fields")
    if (type(value["schema"]) is not str
            or value["schema"] not in {"phikernel.native.observation.v1", "phikernel.native.observation.v2", "phikernel.native.observation.v3"}
            or value["repository"] != "MichaelWave369/PhiKernel"):
        raise NativeObservationError("unsupported observation source")
    if type(value["commit"]) is not str or not COMMIT.fullmatch(value["commit"]):
        raise NativeObservationError("invalid source commit")
    for field in ("source_sha256", "image_sha256", "serial_sha256", "firmware_code_sha256"):
        if type(value[field]) is not str or not HASH.fullmatch(value[field]):
            raise NativeObservationError("invalid observation hash")
    if (value["execution_kind"] != "QEMU_TCG_EXECUTION"
            or value["reported_status"] != "EMULATION_VERIFIED"):
        raise NativeObservationError("unsupported execution claim")
    if value["authority"] != "NONE" or value["grants"] != []:
        raise NativeObservationError("observation cannot carry authority")
    observed = value["observations"]
    expected_observations = OBSERVATIONS_R03 if r03 else OBSERVATIONS_R02 if r02 else OBSERVATIONS
    if bounded:
        limits = value["limits"]
        expected_limits = R03_LIMITS if r03 else R02_LIMITS
        expected_profile = R03_PROFILE if r03 else R02_PROFILE
        if (value["reference_profile"] != expected_profile or type(limits) is not dict
                or set(limits) != set(expected_limits)
                or any(type(limits[k]) is not type(v) or limits[k] != v
                       for k, v in expected_limits.items())):
            raise NativeObservationError("unsupported native reference bounds")
    if r03:
        scope = value["scope"]
        if (type(scope) is not dict or set(scope) != set(R03_SCOPE)
                or any(type(scope[k]) is not type(v) or scope[k] != v for k, v in R03_SCOPE.items())):
            raise NativeObservationError("unsupported update, key or recovery scope")
    if type(observed) is not dict or set(observed) != set(expected_observations):
        raise NativeObservationError("unexpected capability observations")
    if any(type(observed[k]) is not bool or observed[k] is not expected
           for k, expected in expected_observations.items()):
        raise NativeObservationError("unsupported capability promotion")
    if expected_commit is not None:
        if not COMMIT.fullmatch(expected_commit) or value["commit"] != expected_commit:
            raise NativeObservationError("source commit does not match operator pin")
    if expected_image is not None:
        if not HASH.fullmatch(expected_image) or value["image_sha256"] != expected_image:
            raise NativeObservationError("image does not match operator pin")
    report = {
        "schema": "phios.native-observation.v3" if r03 else "phios.native-observation.v2" if r02 else "phios.native-observation.v1",
        "status": "REPORTED_UNVERIFIED",
        "mode": "OBSERVATION_ONLY",
        "producer_authenticated": False,
        "native_execution_performed": False,
        "adapter_changed": False,
        "authority": "NONE",
        "grants": [],
        "reported_source": {
            k: value[k] for k in ("repository", "commit", "source_sha256", "image_sha256",
                                 "serial_sha256", "firmware_code_sha256")
        },
        "reported_status": value["reported_status"],
        "reported_observations": dict(observed),
    }
    if bounded:
        report.update(reported_reference_profile=value["reference_profile"],
                      reported_limits=dict(value["limits"]))
    if r03:
        report["reported_scope"] = dict(value["scope"])
    return report


def read_observation(
    source: Path, *, expected_commit: str | None = None, expected_image: str | None = None,
) -> dict[str, Any]:
    """Read one explicitly selected regular file; never inventory disks or connect."""
    if source.is_symlink() or not source.is_file():
        raise NativeObservationError("select a regular observation file")
    with source.open("rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    return inspect_observation(raw, expected_commit=expected_commit, expected_image=expected_image)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--expect-commit")
    parser.add_argument("--expect-image")
    args = parser.parse_args(argv)
    try:
        report = read_observation(args.source, expected_commit=args.expect_commit,
                                  expected_image=args.expect_image)
    except (OSError, NativeObservationError):
        # Do not copy source paths, source contents or raw OS errors into logs.
        print('{"status":"REJECTED","authority":"NONE"}', file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
