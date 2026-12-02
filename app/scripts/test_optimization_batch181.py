"""181 exact delivery tool/caller contract, no actual deployment or credentials."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Compatibility181Manifest(unittest.TestCase):
    def test_three_delivery_tools_are_explicit_without_displacing_prior_checks(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python tools need no Node")):
            prior=collector.commands("release",{"increment":180},{})
            rows=collector.commands("release",{"increment":181},{})
        added={"compatible-assembly181-tests":"test_compatible_release181.py","owned-deploy181-tests":"test_owned_deploy181.py","owned-deploy181-verification-tests":"test_verify_owned_deploy181.py"}
        self.assertEqual([r for r in rows if r[0]not in added],prior)
        for name,test in added.items():
            argv=next(argv for step,argv,_ in rows if step==name)
            self.assertIn("-B",argv);self.assertIn(test,argv)

    def test_client_commands_do_not_invent_new_business_or_APK_execution(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            self.assertEqual(collector.commands("clients",{"increment":180},{}),collector.commands("clients",{"increment":181},{}))

if __name__=="__main__":unittest.main()
