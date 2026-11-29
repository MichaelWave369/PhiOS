"""S4 actual pinned ANC release-extension integration."""
from __future__ import annotations
import hashlib
import inspect
import json
from dataclasses import asdict

import _anc_native
from anc.integrations.economic_backend_r7c import analyze_snapshot
from validation.economic_mesh_p3 import fixture
from phios.mandala import AuthorityContext
from phios.services import anc_projection as svc

def sha(b):return hashlib.sha256(b).hexdigest()

def run():
    assert _anc_native.DEBUG_ASSERTIONS is False
    assert inspect.isbuiltin(_anc_native.analyze_projection)
    rows=[];denials=0
    for scoped,count in ((9,9),(81,369),(729,4096)):
        wire,ctx=fixture(936,scoped=scoped,count=count)
        context=json.dumps(asdict(ctx)).encode("ascii")
        pin=svc.ProjectionInputPin(wire_sha256=sha(wire),context_sha256=sha(context))
        full=analyze_snapshot(wire,context=ctx,backend="python")
        for q in (("root",),tuple("root/"+str(i) for i in range(1,10)),
                  tuple(reversed(ctx.pockets[:min(27,scoped)]))):
            grants=(svc.PERMISSION,*(svc.prefix_permission(p) for p in q))
            authority=AuthorityContext(ceiling=grants,grants=grants)
            args=dict(authority=authority,input_pin=pin,wire=wire,context=context,prefixes=q)
            values=[svc.project_observation(backend=b,**args) for b in ("python","rust")]
            for v in values:
                r=v["report"]
                assert r["prefixes"]=={p:full["prefixes"][p] for p in q}
                assert r["snapshot_digest"]==full["digest"]
                assert r["requested_prefixes"]==sorted(q)
                assert v["promotion_status"]=="not_promoted"
                assert all(v[k] is False for k in ("authority_granted","evidence_verified",
                    "real_funds","execution_authority","payment_authority"))
            assert values[0]["report_sha256"]==values[1]["report_sha256"]
            rows.append(dict(events=count,prefix_count=len(q),report_sha256=values[0]["report_sha256"]))
            for bad in (dict(authority=AuthorityContext(ceiling=(svc.PERMISSION,),grants=(svc.PERMISSION,))),
                        dict(wire=wire+b" "),dict(context=context+b" ")):
                try:svc.project_observation(backend="rust",**(args|bad))
                except PermissionError:denials+=1
                else:raise AssertionError("unauthorized projection")
    print(json.dumps(dict(schema="phios.anc.projection.s4.acceptance.v1",source_pin=svc.SOURCE_PIN,
        comparisons=rows,denials=denials,authority_granted=False),sort_keys=True,indent=2))

if __name__=="__main__":run()
