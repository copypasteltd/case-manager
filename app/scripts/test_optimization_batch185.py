"""185 advisory-impact contracts are explicitly collected; historical phases stay unchanged."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Manifest185Tests(unittest.TestCase):
 def test_only185_adds_impact_contract_group(self):
  before=collector.commands("release",{"increment":184},{})
  after=collector.commands("release",{"increment":185},{})
  old={row[0]for row in before};new=[row for row in after if row[0]not in old]
  self.assertEqual(len(before),26);self.assertEqual(len(after),27)
  self.assertEqual([row[0]for row in new],["ci-impact185-tests"])
  self.assertEqual([row for row in after if row[0]in old],before)
  self.assertEqual(new[0][1],[collector.sys.executable,"-B","-m","unittest","discover","-s","app/scripts","-p","test_ci_impact*185.py","-v"])
 def test_plan_is_not_an_execution_phase_or_implicit_step_selector(self):
  with self.assertRaises(ValueError),patch.object(collector,"native_go",return_value="go"):
   collector.commands("impact",{"increment":185},{})
  with patch.object(collector,"node_npm",return_value=["node","npm"]):
   for phase in("clients","runtime"):
    self.assertEqual(collector.commands(phase,{"increment":185},{}),collector.commands(phase,{"increment":184},{}))
 def test_native_selectors_are_not_pruned_by_the_impact_catalog(self):
  with patch.object(collector,"native_go",return_value="go"):
   before=collector.commands("native",{"increment":184,"validation":{"native_packages":["./..."],"native_selector":"TestOriginal"}},{})
   after=collector.commands("native",{"increment":185,"validation":{"native_packages":["./..."],"native_selector":"TestOriginal"}},{})
  self.assertEqual(before,after)

if __name__=="__main__":unittest.main()
