"""177 compatibility/controlled deployment command contracts; no effects."""
import unittest
from unittest.mock import patch
import run_optimization_batch as collector

class Compatible177Manifest(unittest.TestCase):
    def test_new_contracts_are_complete_and_do_not_remove_prior_steps(self):
        with patch.object(collector,"node_npm",side_effect=AssertionError("Python tools do not require Node")):
            before=collector.commands("release",{"increment":176},{})
            after=collector.commands("release",{"increment":177},{})
        added={"compatible-assembly-tests","owned-deploy-tests","owned-deploy-verification-tests"}
        self.assertEqual([r for r in after if r[0]not in added],before)
        for label,filename in(("compatible-assembly-tests","test_compatible_release177.py"),("owned-deploy-tests","test_owned_deploy177.py"),("owned-deploy-verification-tests","test_verify_owned_deploy177.py")):
            argv=next(v for k,v,_ in after if k==label)
            self.assertIn(filename,argv);self.assertIn("unittest",argv);self.assertIn("-B",argv)

    def test_client_manifest_remains_same_without_automatic_execution(self):
        with patch.object(collector,"node_npm",return_value=["node","npm"]):
            self.assertEqual(collector.commands("clients",{"increment":176},{}),collector.commands("clients",{"increment":177},{}))

if __name__=="__main__":unittest.main()
