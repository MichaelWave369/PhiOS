from __future__ import annotations

import json
import unittest
from unittest.mock import patch

from phios.mandala import AuthorityContext
from phios.services import anc_observation as svc

ALLOW = AuthorityContext(ceiling=(svc.PERMISSION,), grants=(svc.PERMISSION,))
CONTEXT = json.dumps(dict(window_start=100, window_end=200, as_of=210,
                          pockets=["root/1/1/1"])).encode()


class ANCObservationTests(unittest.TestCase):
    def call(self, **overrides):
        args = dict(authority=ALLOW, backend="python", operation="snapshot",
                    wire=b"{}", context=CONTEXT)
        args.update(overrides)
        return svc.analyze_observation(**args)

    def test_permission_before_import(self):
        for auth in (AuthorityContext(), AuthorityContext(ceiling=(svc.PERMISSION,)),
                     AuthorityContext(grants=(svc.PERMISSION,)),
                     AuthorityContext(ceiling=("ledger.report.read",), grants=("ledger.report.read",))):
            with patch.object(svc.importlib, "import_module", side_effect=AssertionError("import")):
                with self.assertRaises(PermissionError):
                    self.call(authority=auth, wire=b"")
        with self.assertRaises(PermissionError):
            self.call(authority={"grants": [svc.PERMISSION]})

    def test_invalid_inputs_before_import(self):
        for args in (dict(backend="auto"), dict(operation="pay"), dict(wire=bytearray(b"x")),
                     dict(wire=b"x"*(svc.MAX_WIRE+1)), dict(context=b"{}"),
                     dict(context=b'{"pockets":[],"pockets":[]}'), dict(queries=b"x"),
                     dict(operation="relations", queries=b"\xff"),
                     dict(operation="relations", queries=b"root/1/1/1")):
            with patch.object(svc.importlib, "import_module", side_effect=AssertionError("import")):
                with self.assertRaises((ValueError, UnicodeError)):
                    self.call(**args)

    def test_missing_backend_is_explicit(self):
        with patch.object(svc.importlib, "import_module", side_effect=ImportError("missing")):
            with self.assertRaisesRegex(RuntimeError, "backend unavailable"):
                self.call(backend="rust")

    def test_report_authority_rejected(self):
        from types import SimpleNamespace
        contract = SimpleNamespace(SnapshotContext=lambda *args: object())
        for report in ({}, {"authority_granted": True, "evidence_verified": False,
                            "real_funds": False}):
            api = SimpleNamespace(analyze_snapshot=lambda *args, **kw: report)
            with patch.object(svc.importlib, "import_module", side_effect=[contract, api]):
                with self.assertRaisesRegex(RuntimeError, "authority flags"):
                    self.call()

    def test_native_failure_not_retried(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        backend = Mock(side_effect=ValueError("native rejection"))
        contract = SimpleNamespace(SnapshotContext=lambda *args: object())
        api = SimpleNamespace(analyze_snapshot=backend)
        with patch.object(svc.importlib, "import_module", side_effect=[contract, api]):
            with self.assertRaisesRegex(ValueError, "native rejection"):
                self.call(backend="rust")
        backend.assert_called_once()
        self.assertEqual(backend.call_args.kwargs["backend"], "rust")
