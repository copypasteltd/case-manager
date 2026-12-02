"""182 complete existing client validation manifest; no invented native/device result."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Client182Manifest(unittest.TestCase):
    def test_full_client_commands_include_native_adapter_and_current_views(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            prior=collector.commands("clients",{"increment":181},{})
            rows=collector.commands("clients",{"increment":182},{})
        self.assertEqual(rows,prior)
        names={r[0]for r in rows}
        self.assertTrue({"typecheck","web-tests","mobile-tests","mobile-optimization-tests","mobile-navigation-tests","mobile-native-js-tests","mobile-home-tests","mobile-initialization-tests","web-build","weapp-build","douyin-build"}<=names)
        self.assertFalse(any("build:rn"in arg for _,args,_ in rows for arg in args))

    def test_tool_steps_preserve_existing_receipts_and_state_contracts(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python tools need no Node")):
            self.assertEqual(collector.commands("release",{"increment":181},{}),collector.commands("release",{"increment":182},{}))

if __name__=="__main__":unittest.main()
