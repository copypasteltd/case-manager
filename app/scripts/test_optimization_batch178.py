"""178 bounded validation tool contract; no native execution."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Validation178Manifest(unittest.TestCase):
    def test_validation_tool_preserves_all_prior_steps(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python checks need no Node")):
            prior=collector.commands("release",{"increment":177},{})
            rows=collector.commands("release",{"increment":178},{})
        self.assertEqual([row for row in rows if row[0]!="validation178-tool-tests"],prior)
        args=next(argv for name,argv,_ in rows if name=="validation178-tool-tests")
        self.assertIn("-B",args);self.assertIn("test_validation178.py",args)

    def test_native_selection_is_explicit_and_bounded(self):
        plan={"validation":{"native_packages":["./internal/httpapi","./internal/platform"],"native_selector":"TestOptimization178"}}
        with patch.object(collector,"native_go",return_value="reviewed-go"):
            rows=collector.commands("native",plan,{})
        self.assertEqual(rows[0][1][0],"reviewed-go");self.assertEqual(rows[0][1][-1],"TestOptimization178");self.assertIn("-p=1",rows[0][1])

if __name__=="__main__":unittest.main()
