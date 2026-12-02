"""Explicit183matchingcomponentandactualprobeconsumerdiscovery, historicalphasesunchanged."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Manifest183Tests(unittest.TestCase):
 def test_only183_adds_matching_build_and_experiment_contracts(self):
  old=collector.commands("release",{"increment":182},{})
  current=collector.commands("release",{"increment":183},{})
  names={row[0]for row in current};prior={row[0]for row in old}
  self.assertEqual(names-prior,{"component-plan183-tests","component-builder183-tests","component-validation183-tests","component-experiment183-tests","skill-packaging-contract-tests"})
  self.assertEqual(len(current),26)
  self.assertTrue(all(argv[:2]==[collector.sys.executable,"-B"]for name,argv,cwd in current))
  self.assertEqual([row for row in current if row[0]in prior],old)
 def test_client_and_runtime_execution_remains_original_source_bound(self):
  with patch.object(collector,"node_npm",return_value=["node","npm"]):
   for phase in("clients","runtime"):
    self.assertEqual(collector.commands(phase,{"increment":183},{}),collector.commands(phase,{"increment":182},{}))

if __name__=="__main__":unittest.main()
