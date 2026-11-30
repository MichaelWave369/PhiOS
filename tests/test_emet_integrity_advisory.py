import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from phios.emet_integrity_advisory import expected_report,canonical,review,load_report

def wire(x):
    return canonical(x)+b"\n"

class EmetIntegrityTests(unittest.TestCase):
    def test_held(self):
        raw=wire(expected_report())
        result=review(raw)
        self.assertEqual(result["status"],"HELD")
        self.assertEqual(result["authority"],"NONE")
        self.assertEqual(result["release"],"BLOCKED")
        self.assertTrue(result["contract_matched"])
        for key in ("evidence_verified","execution_authorized","live_ready"):
            self.assertIs(result[key],False)
        self.assertEqual(len(result["stage_declarations"]),7)
        self.assertEqual(len(result["limitations"]),8)
        self.assertTrue(all(x is False for x in result["limitations"].values()))
    def test_promotions_and_drift(self):
        for edit in (
            lambda x:x.update(authority="EXECUTE"),
            lambda x:x.update(status="APPROVED"),
            lambda x:x.update(release="READY"),
            lambda x:x.update(synthetic=1),
            lambda x:x.update(source_revision="0"*40),
            lambda x:x["dependency_revisions"].update(memory="0"*40),
            lambda x:x["stages"].pop(),
            lambda x:x["stages"].append(x["stages"][0]),
            lambda x:x["stages"].reverse(),
            lambda x:x["stages"][1]["observations"].update(fixture_passed=1),
            lambda x:x["stages"][4]["observations"].update(information_lost=0),
            lambda x:x["stages"][0].update(result="ATTESTED"),
            lambda x:x["limitations"].update(physical_erasure_verified=True),
            lambda x:x["limitations"].update(execution_authorized=0),
            lambda x:x.update(payload="not retained"),
            lambda x:x["limitations"].pop("independent_custody_established"),
        ):
            candidate=expected_report()
            edit(candidate)
            with self.assertRaises(ValueError):
                review(wire(candidate))
        for raw in (b"",b"x"*16385,b"{}\n",wire(expected_report())[:-1],
                    b'{"authority":"NONE","authority":"NONE"}\n',
                    json.dumps(expected_report(),indent=2).encode()+b"\n"):
            with self.assertRaises(ValueError):
                review(raw)
    def test_read_only_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"report.json"
            raw=wire(expected_report())
            path.write_bytes(raw)
            result=subprocess.run([sys.executable,"-m","phios.emet_integrity_advisory",str(path)],capture_output=True,check=False)
            self.assertEqual(result.returncode,3)
            self.assertEqual(json.loads(result.stdout)["status"],"HELD")
            self.assertEqual(path.read_bytes(),raw)
            path.write_bytes(b'{"payload":"DO_NOT_ECHO"}')
            result=subprocess.run([sys.executable,"-m","phios.emet_integrity_advisory",str(path)],capture_output=True,check=False)
            self.assertEqual(result.returncode,2)
            self.assertNotIn(b"DO_NOT_ECHO",result.stdout+result.stderr)
            self.assertEqual(json.loads(result.stdout)["authority"],"NONE")
            path.write_bytes(b"x"*16385)
            with self.assertRaises(ValueError):
                load_report(path)

if __name__=="__main__":
    unittest.main()
