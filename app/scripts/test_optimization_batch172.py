"""172 full consumer manifest contracts; no process, network, build or tests are launched."""
import unittest
from unittest.mock import patch
from pathlib import Path
import json
import run_optimization_batch as collector

class Optimization172Manifest(unittest.TestCase):
    def test_new_projection_suite_is_declared_for_new_wave_only(self):
        with patch.object(collector, "node_npm", return_value=["node", "npm"]):
            old=collector.commands("clients", {"increment":171}, {})
            current=collector.commands("clients", {"increment":172}, {})
        self.assertNotIn("mobile-optimization-tests", [n for n,_,_ in old])
        self.assertIn("mobile-optimization-tests", [n for n,_,_ in current])
        command=next(command for n,command,_ in current if n=="mobile-optimization-tests")
        self.assertIn("test:optimization172",command)
        self.assertTrue({"typecheck","web-tests","mobile-tests","web-build","weapp-build","douyin-build"}<={n for n,_,_ in current})

    def test_shared_client_wrappers_and_source_cases_are_complete(self):
        app=Path(__file__).resolve().parents[1]
        names=("runtime-capabilities","run-evidence","file-draft-stage","file-lifecycle-evidence","office-capabilities","project-template-coverage")
        config=json.loads((app/"mobile/tsconfig.optimization172-test.json").read_text(encoding="utf-8"))
        for name in names:
            self.assertTrue((app/("packages/contracts/src/"+name+".ts")).is_file())
            self.assertTrue((app/("packages/contracts/test/"+name+"-cases.ts")).is_file())
            self.assertTrue((app/("web/src/"+name+".test.ts")).is_file())
            self.assertIn("src/platform/"+name+".test.ts",config["include"])
            self.assertIn("../packages/contracts/test/"+name+"-cases.ts",config["include"])

    def test_web_composite_lists_reused_receipt_validator_closure(self):
        app=Path(__file__).resolve().parents[1]
        config=json.loads((app/"web/tsconfig.json").read_text(encoding="utf-8"))
        for name in ("mutation-validation","deliverable-submission","task-dependency","task-creation","concern-mutation","oa-text","mutation","oa-request","post-write","fixed-delivery-navigation"):
            self.assertIn("../packages/contracts/src/"+name+".ts",config["include"])

    def test_complete_collector_suite_discovery_keeps_prior_contracts(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            rows=collector.commands("release",{"increment":172},{})
        entry=next(command for name,command,_ in rows if name=="optimization-tool-tests")
        self.assertEqual(entry[entry.index("-p")+1],"test_optimization_batch*.py")
        self.assertIn("release-tests",[name for name,_,_ in rows])

if __name__=="__main__":unittest.main()
