"""Actual pinned ANC Python and release-extension conformance in PhiOS."""
from __future__ import annotations
import hashlib
import inspect
import itertools
import json
from dataclasses import asdict

import _anc_native
from anc.integrations.economic_backend_r7c import analyze_snapshot, analyze_relations
from validation.economic_mesh_p3 import fixture
from phios.mandala import AuthorityContext
from phios.services.anc_observation import analyze_observation, PERMISSION, ANC_SOURCE_PIN

def run():
    assert _anc_native.DEBUG_ASSERTIONS is False
    assert inspect.isbuiltin(_anc_native.analyze_snapshot)
    assert inspect.isbuiltin(_anc_native.analyze_relations)
    authority = AuthorityContext(ceiling=(PERMISSION,), grants=(PERMISSION,))
    rows = []
    for scoped, count in ((9,9),(81,369),(729,4096)):
        wire, ctx = fixture(936,scoped=scoped,count=count)
        context = json.dumps(asdict(ctx)).encode("ascii")
        triples = tuple(itertools.islice(itertools.permutations(ctx.pockets[:6],3),27))
        query_bytes = "\n".join(",".join(t) for t in triples).encode("ascii")
        for op in ("snapshot","relations"):
            q = b"" if op=="snapshot" else query_bytes
            expected = (analyze_snapshot(wire,context=ctx,backend="python") if op=="snapshot"
                        else analyze_relations(wire,context=ctx,triples=triples,backend="python"))
            values = [analyze_observation(authority=authority,backend=b,operation=op,
                        wire=wire,context=context,queries=q) for b in ("python","rust")]
            for result in values:
                assert result["report"]==expected
                assert result["wire_sha256"]==hashlib.sha256(wire).hexdigest()
                assert result["context_sha256"]==hashlib.sha256(context).hexdigest()
                assert result["queries_sha256"]==hashlib.sha256(q).hexdigest()
                assert result["reference_source_pin"]==ANC_SOURCE_PIN
                assert result["promotion_status"]=="not_promoted"
                assert all(result[k] is False for k in ("authority_granted","evidence_verified",
                    "real_funds","execution_authority","payment_authority"))
            assert values[0]["report_sha256"]==values[1]["report_sha256"]
            rows.append(dict(events=count,operation=op,report_sha256=values[0]["report_sha256"]))
    for backend in ("python","rust"):
        try:
            analyze_observation(authority=authority,backend=backend,operation="snapshot",
                                wire=b"{}",context=context)
        except ValueError:pass
        else:raise AssertionError("invalid observation accepted")
    print(json.dumps(dict(schema="phios.anc.r9c.acceptance.v1",source_pin=ANC_SOURCE_PIN,
                         comparisons=rows,rejected=2,authority_granted=False),indent=2))

if __name__=="__main__":run()
