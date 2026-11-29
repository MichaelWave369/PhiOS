"""Operator-controlled local Ollama field acceptance, using existing PhiOS probes."""

import argparse
import http.client
import json

from phios import gpu_observer, local_chat_smoke, local_intelligence


def selected_entry(model: str) -> dict:
    inventory = local_intelligence.probe_ollama()
    if inventory["status"] != "API_REPORTED":
        raise ValueError("inventory unavailable")
    matches = [row for row in inventory["models"] if row["name"] == model]
    if len(matches) != 1 or matches[0]["location"] != "UNVERIFIED":
        raise ValueError("selected model missing or cloud-hinted")
    return matches[0]


def campaign(model: str, timeout: int = 120, *, observe_gpu: bool = False) -> dict:
    if (not local_chat_smoke.valid_model(model) or "cloud" in model.lower()
            or type(timeout) is not int or not 1 <= timeout <= 120):
        raise ValueError("invalid field configuration")
    report: dict = {
        "schema": "phios.local-intelligence.independence-field.r01",
        "status": "INVENTORY_UNQUALIFIED",
        "selected_model": model,
        "inventory_before": None,
        "inventory_after": None,
        "catalog_entry_matches": None,
        "chat": None,
        "gpu_before": None,
        "gpu_after": None,
        "offline_operator_confirmation_required_by_cli": True,
        "offline_execution_verified": False,
        "checkpoint_identity_verified": False,
        "gpu_execution_verified": False,
        "peak_vram_verified": False,
        "native_companion_integration_verified": False,
        "production_authorized": False,
        "authority_granted": False,
    }
    try:
        report["inventory_before"] = selected_entry(model)
    except (OSError, ValueError, http.client.HTTPException, RecursionError):
        return report
    if observe_gpu:
        report["gpu_before"] = gpu_observer.observe()
    try:
        report["chat"] = local_chat_smoke.smoke(model, timeout)
        report["status"] = report["chat"]["status"]
    except (OSError, ValueError, http.client.HTTPException, RecursionError):
        report["status"] = "BACKEND_OR_RESPONSE_UNQUALIFIED"
    if observe_gpu:
        report["gpu_after"] = gpu_observer.observe()
    try:
        report["inventory_after"] = selected_entry(model)
        report["catalog_entry_matches"] = (
            report["inventory_before"] == report["inventory_after"]
        )
    except (OSError, ValueError, http.client.HTTPException, RecursionError):
        report["catalog_entry_matches"] = False
    if report["catalog_entry_matches"] is not True:
        report["status"] = "CATALOG_CONTINUITY_UNQUALIFIED"
    elif report["status"] == "LOOPBACK_CHAT_MATCH_REVIEW_ONLY":
        report["status"] = "FIELD_CHAT_MATCH_REVIEW_ONLY"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", default="qwen3:4b")
    parser.add_argument("--timeout", type=int, default=120)
    parser.add_argument("--run-live", action="store_true")
    parser.add_argument("--confirm-offline-local-service", action="store_true")
    parser.add_argument("--observe-gpu", action="store_true",
                        help="optional trusted local nvidia-smi snapshots")
    args = parser.parse_args()
    if not (args.run_live and args.confirm_offline_local_service):
        print(json.dumps({"status": "NOT_RUN_EXPLICIT_OPT_IN_REQUIRED",
                          "authority_granted": False}))
        return 2
    try:
        result = campaign(args.model, args.timeout, observe_gpu=args.observe_gpu)
    except ValueError:
        print(json.dumps({"status": "INVALID_FIELD_CONFIGURATION",
                          "authority_granted": False}))
        return 2
    print(json.dumps(result, indent=2, ensure_ascii=True, allow_nan=False))
    if result["status"] == "FIELD_CHAT_MATCH_REVIEW_ONLY":
        return 0
    return 3 if result["status"] == "RESPONSE_MISMATCH" else 2


if __name__ == "__main__":
    raise SystemExit(main())
