"""Pure collector contracts: no build, database, network or child process is started."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import run_optimization_batch as collector


class OptimizationBatchContracts(unittest.TestCase):
    def test_full_client_manifest_covers_shared_home_and_initialization(self):
        with patch.object(collector, 'node_npm', return_value=['fixed-node', 'fixed-npm']):
            rows = collector.commands('clients', {}, {})
        self.assertEqual([n for n, _, _ in rows], ['typecheck', 'web-tests', 'mobile-tests', 'mobile-home-tests', 'mobile-initialization-tests', 'web-build', 'weapp-build', 'douyin-build'])
        self.assertTrue(all(command[:2] == ['fixed-node', 'fixed-npm'] for _, command, _ in rows))

    def test_release_manifest_discovers_all_scoped_tools_without_executing_ci(self):
        with patch.object(collector, 'node_npm', return_value=['node', 'npm']):
            rows = collector.commands('release', {}, {})
        patterns = [command[command.index('-p') + 1] for _, command, _ in rows]
        self.assertIn('test_*.py', patterns)
        self.assertIn('test_native_ci_*.py', patterns)
        self.assertIn('test_current_state.py', patterns)
        self.assertIn('test_static_assets.py', patterns)
        self.assertIn('test_component_receipts.py', patterns)
        self.assertTrue(all('-m' in command and 'unittest' in command for _, command, _ in rows))
        self.assertFalse(any('run_ci' in str(command) for _, command, _ in rows))

    def test_native_selection_is_explicit_plan_data(self):
        plan = {'validation': {'native_packages': ['./internal/httpapi', './internal/platform'], 'native_selector': 'TestControlledOnly'}}
        with patch.object(collector, 'node_npm', return_value=['node', 'npm']), patch.object(collector, 'native_go', return_value='fixed-go'):
            rows = collector.commands('native', plan, {})
        self.assertEqual(rows[0][1][0], 'fixed-go')
        self.assertIn('./internal/httpapi', rows[0][1])
        self.assertEqual(rows[0][1][-1], 'TestControlledOnly')

    def test_missing_fixture_owner_cleanup_is_a_noop(self):
        with tempfile.TemporaryDirectory() as value:
            invoked = []
            self.assertEqual(collector.windows_cleanup(Path(value), lambda *a, **k: invoked.append(a)), {'started': False, 'stopped': True})
            self.assertEqual(invoked, [])

    def test_unknown_phase_refused_before_a_command_is_returned(self):
        with patch.object(collector, 'node_npm', return_value=['node', 'npm']), patch.object(collector, 'native_go', return_value='go'):
            with self.assertRaisesRegex(ValueError, 'Unknown'):
                collector.commands('unapproved', {}, {})


if __name__ == '__main__':
    unittest.main()
