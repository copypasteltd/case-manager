"""175 measurement manifests: no process/DB execution or application tuning."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Measurement175Manifest(unittest.TestCase):
    def test_measurement_contracts_are_explicit_and_keep_prior_tool_suites(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python operations do not need Node")):
            prior=collector.commands("release",{"increment":174},{})
            rows=collector.commands("release",{"increment":175},{})
        self.assertEqual([r for r in rows if r[0]!="performance-tool-tests"],prior)
        argv=next(argv for n,argv,_ in rows if n=="performance-tool-tests")
        self.assertIn("unittest",argv);self.assertIn("discover",argv);self.assertIn("-B",argv);self.assertIn("test_performance_measurement175.py",argv)

    def test_unchanged_client_manifest_is_not_silently_tuned(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            before=collector.commands("clients",{"increment":174},{})
            after=collector.commands("clients",{"increment":175},{})
        self.assertEqual(before,after)

    def test_native_selector_is_explicit_bounded_plan_input(self):
        plan={"validation":{"native_packages":["./internal/httpapi","./internal/finance"],"native_selector":"TestOptimization175"}}
        with patch.object(collector,"native_go",return_value="selected-go"):
            rows=collector.commands("native",plan,{})
        self.assertEqual(rows[0][1][0],"selected-go");self.assertIn("-p=1",rows[0][1]);self.assertEqual(rows[0][1][-1],"TestOptimization175")

if __name__=="__main__":unittest.main()
