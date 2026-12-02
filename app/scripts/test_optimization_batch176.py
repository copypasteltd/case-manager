"""176 explicit measured optimization contracts; never execute native tools here."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Optimization176Manifest(unittest.TestCase):
    def test_complete_python_tool_manifest_preserves_prior_checks(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("No Node dependency for Python tool checks")):
            before=collector.commands("release",{"increment":175},{})
            after=collector.commands("release",{"increment":176},{})
        self.assertEqual([r for r in after if r[0]!="optimization-measurement-tool-tests"],before)
        row=next(r for r in after if r[0]=="optimization-measurement-tool-tests")
        self.assertIn("test_performance_measurement176.py",row[1]);self.assertIn("-B",row[1]);self.assertIn("unittest",row[1])

    def test_unchanged_four_client_checks_stay_available_without_relabeling(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            self.assertEqual(collector.commands("clients",{"increment":175},{}),collector.commands("clients",{"increment":176},{}))

    def test_fresh_native_optimization_selection_is_plan_bound(self):
        selector="Test(Optimization17[56]|FileProjection|ReportContent|SubscriptionProjection)"
        plan={"validation":{"native_packages":["./internal/httpapi","./internal/finance","./internal/files","./internal/jobqueue"],"native_selector":selector}}
        with patch.object(collector,"native_go",return_value="selected-native-go"):
            rows=collector.commands("native",plan,{})
        self.assertEqual(rows[0][1][0],"selected-native-go");self.assertEqual(rows[0][1][-1],selector);self.assertIn("-p=1",rows[0][1]);self.assertIn("./internal/files",rows[0][1])

if __name__=="__main__":unittest.main()
