"""173 whole-wave operations consumer declaration contracts; no native effects."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector


class OwnedOperations173Manifest(unittest.TestCase):
    def test_release_phase_is_python_only_and_keeps_complete_existing_suites(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python operations do not need Node")):
            rows=collector.commands("release",{"increment":173},{})
        required={"release-tests","bootstrap-tests","optimization-tool-tests","current-state-tests","wave-tool-tests","component-receipt-tests"}
        self.assertTrue(required<={name for name,_,_ in rows})
        for name,argv,_ in rows:
            self.assertIn("unittest",argv)
            self.assertIn("discover",argv)
            self.assertIn("-B",argv)
        self.assertEqual(next(argv for name,argv,_ in rows if name=="optimization-tool-tests")[-2:], ["test_optimization_batch*.py","-v"])

    def test_future_operations_do_not_silently_change_existing_client_suite(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            current=collector.commands("clients",{"increment":172},{})
            later=collector.commands("clients",{"increment":173},{})
        self.assertEqual(current,later)
        self.assertIn("mobile-optimization-tests",[name for name,_,_ in later])

    def test_runtime_still_selects_explicit_node_toolchain(self):
        with patch.object(collector,"node_npm",return_value=["selected-node","selected-npm"])as selected:
            rows=collector.commands("runtime",{"increment":173},{})
        selected.assert_called_once()
        self.assertEqual(rows[0][1][:2],["selected-node","selected-npm"])

if __name__=="__main__":
    unittest.main()
