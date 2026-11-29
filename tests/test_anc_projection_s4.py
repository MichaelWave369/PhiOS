from __future__ import annotations

import copy
import hashlib
import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from phios.mandala import AuthorityContext
from phios.services import anc_projection as svc

WIRE = b"{}"
CONTEXT = json.dumps(dict(window_start=100,window_end=200,as_of=210,
                          pockets=["root/1/1/1"])).encode()
PIN = svc.ProjectionInputPin(wire_sha256=hashlib.sha256(WIRE).hexdigest(),
                             context_sha256=hashlib.sha256(CONTEXT).hexdigest())
LEAF = "root/1/1/1"

def auth(*prefixes):
    grants = (svc.PERMISSION, *(svc.prefix_permission(p) for p in prefixes))
    return AuthorityContext(ceiling=grants, grants=grants)

def report():
    flow = dict(events=0,known_amount_events=0,unknown_amount_events=0,
                reported_delivered=0,reported_not_delivered=0,unknown_delivery=0,
                known_amount_sum="0")
    row = dict(capacity=1,reported_partial_leaves=0,unknown_leaves=1,unscoped_leaves=0,
               internal=dict(flow),incoming=dict(flow),outgoing=dict(flow),
               known_reported_net="0",complete=False)
    return dict(schema=svc.REPORT_SCHEMA,snapshot_digest="a"*64,requested_prefixes=[LEAF],
                prefixes={LEAF:row},projection_complete=False,authority_granted=False,
                evidence_verified=False,real_funds=False)

class ProjectionTests(unittest.TestCase):
    def call(self, **kw):
        args=dict(authority=auth(LEAF),input_pin=PIN,backend="rust",
                  wire=WIRE,context=CONTEXT,prefixes=(LEAF,))
        args.update(kw)
        return svc.project_observation(**args)

    def test_gate_before_import(self):
        leaf=svc.prefix_permission(LEAF)
        for authority in (AuthorityContext(),auth(),
                          AuthorityContext(ceiling=(svc.PERMISSION,leaf),grants=(svc.PERMISSION,)),
                          AuthorityContext(ceiling=(svc.PERMISSION,),grants=(svc.PERMISSION,leaf)),
                          AuthorityContext(ceiling=("anc.observation.analyze",),
                                           grants=("anc.observation.analyze",)),
                          auth("root"),auth("root/1"),auth("root/1/1/2")):
            with patch.object(svc.importlib,"import_module",side_effect=AssertionError("import")):
                with self.assertRaises(PermissionError):self.call(authority=authority)

    def test_no_ancestor_sibling_or_mixed_escalation(self):
        with patch.object(svc.importlib,"import_module",side_effect=AssertionError("import")):
            for q in (("root",),("root/1",),("root/1/1/2",),(LEAF,"root")):
                with self.assertRaises(PermissionError):self.call(prefixes=q)

    def test_input_admission(self):
        with patch.object(svc.importlib,"import_module",side_effect=AssertionError("import")):
            for kw in (dict(wire=b'{ }'),dict(context=CONTEXT+b" "),
                       dict(input_pin=None),dict(input_pin={"wire_sha256":PIN.wire_sha256})):
                with self.assertRaises(PermissionError):self.call(**kw)
        with self.assertRaises(ValueError):
            svc.ProjectionInputPin(wire_sha256="A"*64,context_sha256="0"*64)

    def test_bad_requests(self):
        with patch.object(svc.importlib,"import_module",side_effect=AssertionError("import")):
            for kw in (dict(prefixes=()),dict(prefixes=(LEAF,LEAF)),dict(prefixes=("root/*",)),
                       dict(prefixes=("root/0",)),dict(prefixes=[LEAF]),dict(backend="auto"),
                       dict(wire=bytearray(WIRE))):
                with self.assertRaises(ValueError):self.call(**kw)

    def test_success_and_binding(self):
        backend=Mock(return_value=report())
        with patch.object(svc.importlib,"import_module",side_effect=[
            SimpleNamespace(SnapshotContext=lambda *a:object()),
            SimpleNamespace(analyze_projection=backend)]):
            result=self.call()
        backend.assert_called_once()
        self.assertEqual(backend.call_args.kwargs["prefixes"],(LEAF,))
        self.assertEqual(result["wire_sha256"],PIN.wire_sha256)
        self.assertEqual(result["report_sha256"],svc._sha(svc._canonical(report())))
        self.assertEqual(result["selection_sha256"],svc._sha(svc._canonical([LEAF])))
        self.assertIs(result["payment_authority"],False)
        self.assertIs(result["execution_authority"],False)

    def test_malformed_or_extra_output_rejected(self):
        variants=[]
        for key,value in (("authority_granted",True),("projection_complete",True),
                          ("canonical","private"),("snapshot_digest","bad")):
            r=report();r[key]=value;variants.append(r)
        r=report();r["prefixes"]["root"]=copy.deepcopy(r["prefixes"][LEAF]);variants.append(r)
        r=report();r["prefixes"][LEAF]["private"]="extra";variants.append(r)
        r=report();r["prefixes"][LEAF]["incoming"]["raw_events"]=[];variants.append(r)
        r=report();r["prefixes"][LEAF]["capacity"]=True;variants.append(r)
        r=report();r["prefixes"][LEAF]["known_reported_net"]="1";variants.append(r)
        r=report();r["prefixes"][LEAF]["unknown_leaves"]=0;variants.append(r)
        for r in variants:
            with patch.object(svc.importlib,"import_module",side_effect=[
                SimpleNamespace(SnapshotContext=lambda *a:object()),
                SimpleNamespace(analyze_projection=lambda *a,**kw:r)]):
                with self.assertRaises(RuntimeError):self.call()

    def test_missing_backend_and_no_fallback(self):
        with patch.object(svc.importlib,"import_module",side_effect=ImportError("missing")):
            with self.assertRaisesRegex(RuntimeError,"backend unavailable"):self.call()
        backend=Mock(side_effect=ValueError("native rejection"))
        with patch.object(svc.importlib,"import_module",side_effect=[
            SimpleNamespace(SnapshotContext=lambda *a:object()),
            SimpleNamespace(analyze_projection=backend)]):
            with self.assertRaisesRegex(ValueError,"native rejection"):self.call()
        backend.assert_called_once()
        self.assertEqual(backend.call_args.kwargs["backend"],"rust")
