"""Read-only EMET E8 advisory consumer. Never grants or attests execution."""
import argparse
import hashlib
import json
from pathlib import Path

SOURCE_REVISION = "16786d24b2d9e83cb090021273c12564cc27c910"
MAX_BYTES = 16384

def expected_report():
    # Independent consumer contract, frozen at the reviewed E8 merge.
    return {
        "schema":"xpo.emet.ecosystem.e8.v1",
        "synthetic":True, "authority":"NONE", "status":"HELD", "release":"BLOCKED",
        "source_revision":SOURCE_REVISION,
        "dependency_revisions":{
            "memory":"d6e5ab1bead458d9af37636d2e81782bf4314276",
            "genesis-e3":"e5996fd680ad39f051f31659a20f8d546f1c0991",
            "genesis-e6":"a58b4d25509d96c1c7a502cb82009def1f42a55a",
            "mesh-e3":"0687f10970989194d4af554d9b189c7ce8a1ad15",
            "mesh-e4":"7912d5bab40effb621906833f0ab83bad511018f",
            "altermath":"919f3ec1fedb0f447d8bbec56cf9bccb7a4eecc8",
        },
        "stages":[
            dict(id=i,name=n,coverage=c,observations=o,result="FIXTURE_PASSED")
            for i,n,c,o in (
                ("E1","reference-lab","single-host regeneration",{"reference_records":213}),
                ("E2","memory-witness","native fixture",{"fixture_passed":True}),
                ("E3","execution-coverage","native fixture",{"fixture_passed":True}),
                ("E4","declared-lineage","native fixture and Python oracle",{"records":9,"refusals":6}),
                ("E5","semantic-continuity","native fixture and Python oracle",
                 {"preserved":5648,"information_lost":2032,"refusals":9}),
                ("E6","fragment-recovery","native fixture and Python oracle",{"matched":9,"refusals":22}),
                ("E7","governed-forgetting","native fixture, minimized report",{"scenarios":10}),
            )
        ],
        "limitations":{key:False for key in (
            "execution_authorized","independent_custody_established",
            "independent_observation_established","physical_erasure_verified",
            "external_copy_erasure_verified","live_integration_verified",
            "personal_hardware_verified","cross_platform_rerun_in_this_report")},
        "integrity":"self-reported execution summary; not authenticated attestation",
    }

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")

def review(raw):
    """Accept only exact canonical E8 bytes; all declarations remain untrusted."""
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise ValueError("invalid report size or type")
    expected = expected_report()
    # Exact-byte contract avoids duplicate keys, type coercion and hidden fields.
    # No untrusted JSON parser or echo is necessary for this frozen version.
    if raw != canonical(expected)+b"\n":
        raise ValueError("report differs from frozen E8 contract")
    return dict(schema="phios-emet-integrity-advisory/v1",status="HELD",authority="NONE",
                release="BLOCKED",synthetic=True,contract_matched=True,
                evidence_verified=False,execution_authorized=False,live_ready=False,
                source_revision=SOURCE_REVISION,report_sha256=hashlib.sha256(raw).hexdigest(),
                stage_declarations=expected["stages"],limitations=expected["limitations"],
                reason="unsigned_fixture_declarations_require_independent_review")

def load_report(path):
    path=Path(path)
    if path.is_symlink() or not path.is_file():
        raise ValueError("regular report file required")
    with path.open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:
        raise ValueError("report size")
    return raw

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    try:
        result=review(load_report(args.report))
    except (OSError,ValueError,TypeError):
        print(json.dumps(dict(status="INVALID",authority="NONE",release="BLOCKED",
                              evidence_verified=False,execution_authorized=False,
                              reason="invalid_emet_advisory")))
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 3

if __name__=="__main__":
    raise SystemExit(main())
