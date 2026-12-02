"""174 full navigation and future evidence consumer manifests; no child execution."""
from pathlib import Path
import json
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class NavigationEvidence174Manifest(unittest.TestCase):
    def test_new_client_suite_is_explicit_and_keeps_original_suites(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            prior=collector.commands("clients",{"increment":173},{})
            rows=collector.commands("clients",{"increment":174},{})
        self.assertNotIn("mobile-navigation-tests",[n for n,_,_ in prior])
        self.assertIn("mobile-navigation-tests",[n for n,_,_ in rows])
        self.assertIn("mobile-native-js-tests",[n for n,_,_ in rows])
        self.assertEqual([r for r in rows if r[0]not in{"mobile-navigation-tests","mobile-native-js-tests"}],prior)
        self.assertIn("test:navigation174",next(argv for n,argv,_ in rows if n=="mobile-navigation-tests"))

    def test_new_python_tools_are_declared_not_implicitly_scanned_or_executed(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python tools do not need Node")):
            prior=collector.commands("release",{"increment":173},{})
            rows=collector.commands("release",{"increment":174},{})
        names={n for n,_,_ in rows};self.assertTrue({"future-attempt-tests","evidence-history-tests","optimization-tool-tests","current-state-tests","wave-tool-tests"}<=names)
        self.assertEqual([r for r in rows if r[0]not in{"future-attempt-tests","evidence-history-tests"}],prior)
        for name in("future-attempt-tests","evidence-history-tests"):
            argv=next(argv for n,argv,_ in rows if n==name);self.assertIn("unittest",argv);self.assertIn("discover",argv);self.assertIn("-B",argv)

    def test_shared_navigation_cases_and_mobile_wrappers_are_all_in_compilation(self):
        app=Path(__file__).resolve().parents[1];web=json.loads((app/"web/tsconfig.json").read_text(encoding="utf-8"));mobile=json.loads((app/"mobile/tsconfig.navigation174-test.json").read_text(encoding="utf-8"))
        for name in("../packages/contracts/src/list-navigation.ts","../packages/contracts/test/list-navigation-cases.ts"):
            self.assertIn(name,web["include"]);self.assertIn(name,mobile["include"])
        for name in("navigation","list-navigation","list-return"):
            self.assertIn("src/platform/"+name+".test.ts",mobile["include"])
            self.assertTrue((app/("mobile/src/platform/"+name+".test.ts")).is_file())
        self.assertIn("./list-navigation",json.loads((app/"packages/contracts/package.json").read_text(encoding="utf-8"))["exports"])

if __name__=="__main__":unittest.main()
