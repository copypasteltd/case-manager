"""179 actual-consumer observation command contracts; no native effects."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Observer179Manifest(unittest.TestCase):
    def test_observer_tool_contract_preserves_all_prior_steps(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python tools need no Node")):
            before=collector.commands("release",{"increment":178},{})
            rows=collector.commands("release",{"increment":179},{})
        self.assertEqual([row for row in rows if row[0]!="validation179-tool-tests"],before)
        argv=next(argv for name,argv,_ in rows if name=="validation179-tool-tests")
        self.assertIn("-B",argv);self.assertIn("test_validation179.py",argv);self.assertIn("unittest",argv)

    def test_three_native_packages_and_explicit_selector_are_plan_bound(self):
        selector="Test(ConsumerObserver|Optimization179|NotificationObservation|ConsumerLag)"
        plan={"validation":{"native_packages":["./internal/jobqueue","./internal/httpapi","./cmd/platform"],"native_selector":selector}}
        with patch.object(collector,"native_go",return_value="pinned-go"):
            rows=collector.commands("native",plan,{})
        self.assertEqual(rows[0][1][0],"pinned-go");self.assertEqual(rows[0][1][-1],selector);self.assertIn("-p=1",rows[0][1]);self.assertIn("./cmd/platform",rows[0][1])

    def test_client_manifest_unchanged_without_relabelling_old_checks(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            self.assertEqual(collector.commands("clients",{"increment":178},{}),collector.commands("clients",{"increment":179},{}))

if __name__=="__main__":unittest.main()
