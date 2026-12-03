"""184runtime-readclientclosure;no new dependency or device/API acceptance inferred."""
from pathlib import Path
import json
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Manifest184Tests(unittest.TestCase):
 def test_current_runtime_clients_use_full_declared_client_checks(self):
  with patch.object(collector,"node_npm",return_value=["node","npm"]):
   old=collector.commands("clients",{"increment":183},{})
   current=collector.commands("clients",{"increment":184},{})
  self.assertEqual(current,old)
  self.assertEqual({r[0]for r in current},{"typecheck","web-tests","mobile-tests","mobile-optimization-tests","mobile-navigation-tests","mobile-native-js-tests","mobile-home-tests","mobile-initialization-tests","web-build","weapp-build","douyin-build"})
  self.assertFalse(any("build:rn"in arg for _,args,_ in current for arg in args))
 def test_tool_contracts_and_no_deployment_default_are_retained(self):
  self.assertEqual(collector.commands("release",{"increment":184},{}),collector.commands("release",{"increment":183},{}))
  self.assertEqual(len(collector.commands("release",{"increment":184},{})),26)
 def test_mobile_runtime_contract_and_actual_hook_cases_are_in_real_commands(self):
  app=Path(__file__).resolve().parents[1]
  manifest=json.loads((app/"mobile/package.json").read_text(encoding="utf-8"))
  self.assertIn("runtime-readiness.test.js",manifest["scripts"]["test:optimization172"])
  self.assertIn("runtime-readiness184.test.cjs",manifest["scripts"]["test:native-js"])

if __name__=="__main__":unittest.main()
