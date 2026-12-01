"""CI suite discovery/evidence contracts; never invoke the full native CI job."""
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import native_ci_release as ci


class NativeCiDiscoveryTests(unittest.TestCase):
    def test_all_release_and_bootstrap_sources_and_new_tool_suites_are_inventoried(self):
        for name in ('release', 'bootstrap'):
            rows = ci.python_suite_inventory(name)
            self.assertEqual({Path(row['path']).name for row in rows}, {path.name for path in ci.PYTHON_SUITES[name].glob('test_*.py')})
            self.assertTrue(all(row['selected'] for row in rows))
        scripts = {Path(row['path']).name: row for row in ci.python_suite_inventory('scripts')}
        for name in ('test_native_ci_pg.py', 'test_native_ci_toolchain.py', 'test_native_ci_discovery.py',
                     'test_development_wave.py', 'test_native_runtime_release.py'):
            self.assertTrue(scripts[name]['selected'])
        self.assertFalse(scripts['test_backend.py']['selected'])
        self.assertIn('deferred', scripts['test_backend.py']['disposition'])

    def test_non_unittest_scenario_is_not_imported_or_claimed_as_executed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            directory = root / 'scripts'
            directory.mkdir()
            (directory / 'test_ci_synthetic_tool.py').write_text('import unittest\nclass Tool(unittest.TestCase):\n def test_one(self): pass\n')
            (directory / 'test_ci_synthetic_scenario.py').write_text('raise RuntimeError("scenario must not be imported")\n')
            with patch.object(ci, 'ROOT', root), patch.object(ci, 'PYTHON_SUITES', {'scripts': directory}):
                rows = ci.python_suite_inventory('scripts')
            self.assertEqual([row['module'] for row in rows if row['selected']], ['test_ci_synthetic_tool'])
            self.assertEqual([row['module'] for row in rows if not row['selected']], ['test_ci_synthetic_scenario'])

    def test_per_test_skip_failure_and_pass_evidence_remain_distinct(self):
        class Synthetic(unittest.TestCase):
            def test_pass(self):
                pass
            def test_skip(self):
                self.skipTest('synthetic-private-skip-reason')
            def test_fail(self):
                self.fail('synthetic-private-failure')
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(Synthetic)
        result = unittest.TextTestRunner(stream=io.StringIO(), resultclass=ci.EvidenceResult).run(suite)
        states = {identifier.rsplit('.', 1)[-1]: row for identifier, row in result.outcomes.items()}
        self.assertEqual({name: row['state'] for name, row in states.items()},
                         {'test_pass': 'pass', 'test_skip': 'skip', 'test_fail': 'failure'})
        self.assertIn('skip_reason_sha256', states['test_skip'])
        self.assertNotIn('synthetic-private-skip-reason', str(states))
        self.assertNotIn('synthetic-private-failure', str(states))

    def test_linux_proof_requires_exact_discovered_ids_and_no_skip_or_portable_claim(self):
        ids = [*ci.LINUX_REQUIRED_TESTS, ci.POSIX_REQUIRED_TEST]
        evidence = {'suite': 'release', 'platform': 'linux', 'all_discovered_passed': True,
                    'discovery_errors': False, 'discovered_count': len(ids), 'tests_run': len(ids),
                    'outcomes': [{'id': identifier, 'state': 'pass'} for identifier in ids]}
        proof = ci.native_python_proof(evidence)
        self.assertTrue(proof['native_pointer_operations_tested'])
        self.assertFalse(proof['systemd_service_execution_tested'])
        for changed in ({**evidence, 'platform': 'win32'}, {**evidence, 'tests_run': 0},
                        {**evidence, 'outcomes': evidence['outcomes'][:-1]},
                        {**evidence, 'outcomes': [{'id': ids[0], 'state': 'skip'}, *evidence['outcomes'][1:]]},
                        {**evidence, 'discovery_errors': True}):
            with self.subTest(changed=changed), self.assertRaises(ci.ReleaseError):
                ci.native_python_proof(changed)

    def test_invalid_suite_never_starts_a_process(self):
        with patch.object(ci.subprocess, 'run') as child:
            with self.assertRaises(ci.ReleaseError):
                ci.python_suite_inventory('unknown')
        child.assert_not_called()


if __name__ == '__main__':
    unittest.main()
