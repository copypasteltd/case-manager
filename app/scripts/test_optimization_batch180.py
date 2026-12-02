"""180 explicit metadata-projection/source collector command contracts."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Projection180Manifest(unittest.TestCase):
    def test_projection_tool_contract_preserves_all_prior_steps(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python tools need no Node")):
            before=collector.commands("release",{"increment":179},{})
            rows=collector.commands("release",{"increment":180},{})
        self.assertEqual([row for row in rows if row[0]!="validation180-tool-tests"],before)
        argv=next(argv for name,argv,_ in rows if name=="validation180-tool-tests")
        self.assertIn("-B",argv);self.assertIn("test_validation180.py",argv)

    def test_projection_native_packages_and_selector_are_exact_plan_inputs(self):
        selector="Test(ReportExportProjection|Optimization180)"
        plan={"validation":{"native_packages":["./internal/finance","./internal/httpapi"],"native_selector":selector}}
        with patch.object(collector,"native_go",return_value="pinned-go"):
            argv=collector.commands("native",plan,{})[0][1]
        self.assertEqual(argv[0],"pinned-go");self.assertEqual(argv[-1],selector);self.assertIn("-p=1",argv);self.assertIn("./internal/finance",argv);self.assertIn("./internal/httpapi",argv)

    def test_no_client_retest_or_android_build_invented(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            self.assertEqual(collector.commands("clients",{"increment":179},{}),collector.commands("clients",{"increment":180},{}))

if __name__=="__main__":unittest.main()
