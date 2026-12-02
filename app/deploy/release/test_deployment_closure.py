"""Exercise the installed tool boundary and all real worker consumers, natively."""
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

import catalog
from controller import Coordinator, Paths
from test_native_release import Fixture

APP = Path(__file__).resolve().parents[2]


class InstalledToolTests(unittest.TestCase):
    def test_standalone_packaged_controller_has_its_dependency_closure(self):
        spec = importlib.util.spec_from_file_location('batch167_packager', APP / 'scripts/build_production_release.py')
        packager = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(packager)
        with tempfile.TemporaryDirectory() as temporary:
            tools = Path(temporary) / 'release-tools'
            packager.copy_release_tools(tools)
            # The child has no repository or ambient PYTHONPATH on its path.
            # Run the actual CLI help, which must import before parsing options.
            program = ('import runpy,sys;sys.path.insert(0,sys.argv[1]);'
                       'sys.argv=[sys.argv[1]+"/controller.py","--help"];'
                       'runpy.run_path(sys.argv[0],run_name="__main__")')
            child = subprocess.run([sys.executable, '-I', '-B', '-c', program, str(tools)],
                                   cwd=temporary, capture_output=True, text=True, timeout=30)
            self.assertEqual(child.returncode, 0, child.stderr)
            self.assertIn('activate', child.stdout)
            self.assertIn('recover', child.stdout)
            self.assertIn('diagnose', child.stdout)
            self.assertIn('repair-forward', child.stdout)
            self.assertEqual({path.name for path in tools.iterdir()}, set(catalog.RELEASE_TOOLS))
            self.assertIn('pg_native.py', catalog.RELEASE_TOOLS)
            for name in catalog.RELEASE_TOOLS:
                self.assertEqual((tools / name).read_bytes(), (APP / 'deploy/release' / name).read_bytes())
            broker = subprocess.run([sys.executable, '-I', '-B', str(tools / 'broker_service.py'), '--help'],
                                    cwd=temporary, capture_output=True, text=True, timeout=30)
            self.assertEqual(broker.returncode, 0, broker.stderr)
            self.assertIn('serve', broker.stdout)
            # Both dependencies must really be needed in an isolated installed tree.
            for name in ('telegram_config.py', 'pg_native.py'):
                source = (tools / name).read_bytes()
                (tools / name).unlink()
                missing = subprocess.run([sys.executable, '-I', '-B', '-c', program, str(tools)],
                                         cwd=temporary, capture_output=True, text=True, timeout=30)
                self.assertNotEqual(missing.returncode, 0)
                self.assertIn(Path(name).stem, missing.stderr)
                (tools / name).write_bytes(source)

    def test_bootstrap_shared_pg_dependency_is_complete_in_an_isolated_source_layout(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            bootstrap = root / 'deploy/bootstrap/local_server.py'
            helper = root / 'deploy/release/pg_native.py'
            for source, destination in ((APP / 'deploy/bootstrap/local_server.py', bootstrap),
                                        (APP / 'deploy/release/pg_native.py', helper)):
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(source.read_bytes())
            result = subprocess.run([sys.executable, '-I', '-B', str(bootstrap), '--help'],
                                    cwd=temporary, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('--intranet-http', result.stdout)
            helper.unlink()
            missing = subprocess.run([sys.executable, '-I', '-B', str(bootstrap), '--help'],
                                     cwd=temporary, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn('pg_native', missing.stderr)

    def test_broker_checks_catalog_before_import_and_every_declared_helper(self):
        import ast
        source = (APP / 'deploy/release/broker_service.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        calls = [(index, node) for index, node in enumerate(main.body) if isinstance(node, ast.Expr)
                 and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Name)
                 and node.value.func.id == 'trusted_source']
        self.assertTrue(calls)
        imported = next(index for index, node in enumerate(main.body) if isinstance(node, ast.ImportFrom) and node.module == 'catalog')
        self.assertLess(calls[0][0], imported)
        loop = next(node for node in main.body if isinstance(node, ast.For) and isinstance(node.iter, ast.Name)
                    and node.iter.id == 'RELEASE_TOOLS')
        self.assertTrue(any(isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                            and isinstance(node.value.func, ast.Name) and node.value.func.id == 'trusted_source'
                            for node in loop.body))

    def test_every_dispatched_background_worker_has_one_controlled_unit(self):
        # Read dispatch consumers, independent of the catalog's declared count.
        main = (APP / 'backend/cmd/platform/main.go').read_text(encoding='utf-8')
        declared = {value for value in re.findall(r'"(worker-[a-z-]+)"', main) if not value.endswith('-')}
        for mode in ('verify', 'promote', 'replica', 'restore'):
            declared.update(f'worker-{mode}-{size}' for size in ('small', 'large'))
        commands = [entry[1] for entry in catalog.SERVICES.values() if entry[1] and entry[1].startswith('worker-')]
        self.assertEqual(len(commands), len(set(commands)))
        self.assertEqual(set(commands), declared)


class InstalledDiagnosisTests(Fixture):
    def test_isolated_installed_cli_is_readonly_without_linux_or_effect_substitutes(self):
        from test_operations173 import tree
        identity, _, configuration = self.installed()
        for name in ('api', 'notification'):
            (self.paths.units / catalog.unit(name)).write_bytes(
                (self.paths.root / 'releases' / identity / 'systemd' / catalog.unit(name)).read_bytes())
        (self.paths.units / 'copypaste-db.service').write_text('unproven external DB unit')
        tools = self.base / 'installed-tools'
        tools.mkdir()
        for name in catalog.RELEASE_TOOLS:
            (tools / name).write_bytes((APP / 'deploy/release' / name).read_bytes())
        program = """
import json, pathlib, sys
sys.path.insert(0, sys.argv[1])
import controller
base = pathlib.Path(sys.argv[2])
paths = controller.Paths(*[base / p for p in ('installation','configuration','state','units')], base / 'nginx.conf')
class ReadPointers:
    def get(self, pointer):
        if pointer.is_symlink(): return pointer.resolve(strict=True)
        return pathlib.Path(json.loads(pointer.read_bytes())['target']) if pointer.exists() else None
    def replace(self, *args): raise AssertionError('no pointer writes')
def refuse(*args, **kwargs): raise AssertionError('no mutation or process effects')
assert controller.UNIT_PROPERTIES == ('LoadState','ActiveState','SubState','Result','FragmentPath','DropInPaths','After','Requires','NeedDaemonReload')
class SyntheticObservation:
    def observe_units(self, names, deadline):
        rows = {}
        for name in names:
            path = paths.units / name
            text = path.read_text()
            rows[name] = dict(LoadState='loaded', ActiveState='active', SubState='running', Result='success',
                FragmentPath=str(path), DropInPaths='', NeedDaemonReload=sys.argv[5],
                **{key: ' '.join(line.split('=',1)[1] for line in text.splitlines() if line.startswith(key+'='))
                   for key in ('After','Requires')})
        return rows
    def database_ready(self, environment, deadline): return True
    def api_ready(self, configuration, deadline): return True
coordinator = controller.Coordinator(paths, SyntheticObservation() if len(sys.argv)>5 else object(), strict=False, pointers=ReadPointers())
coordinator.locked = coordinator.recover = coordinator.execute = refuse
controller.atomic_json = controller.os.umask = refuse
controller.Coordinator = lambda **kwargs: coordinator
controller.main(['diagnose','--expected-current',sys.argv[3],'--configuration',sys.argv[4]])
"""
        def invoke(needs_reload=None):
            command = [sys.executable, '-I', '-B', '-c', program, str(tools), str(self.base), identity, configuration]
            return subprocess.run([*command, *([needs_reload] if needs_reload is not None else [])],
                                  cwd=tools, capture_output=True, text=True, timeout=30)
        before = tree(self.base)
        child = invoke()
        self.assertEqual(child.returncode, 0, child.stderr)
        value = json.loads(child.stdout)
        self.assertEqual(value['state'], 'unknown')
        self.assertFalse(value['writes'])
        self.assertEqual(value['before'], value['after'])
        self.assertEqual(tree(self.base), before)
        self.assertEqual({path.name for path in tools.iterdir()}, set(catalog.RELEASE_TOOLS))
        self.assertNotIn('postgresql://', child.stdout)
        self.assertNotIn('CP_DATABASE_URL', child.stdout)
        for needs_reload in ('no', 'yes'):
            before = tree(self.base)
            child = invoke(needs_reload)
            self.assertEqual(child.returncode, 0, child.stderr)
            value = json.loads(child.stdout)
            self.assertEqual(value['state'], 'unknown')
            self.assertEqual(value['units'][catalog.unit('api')]['identity'],
                             'selected-manifest' if needs_reload == 'no' else 'unknown')
            self.assertEqual(value['units'][catalog.unit('api')]['NeedDaemonReload'], needs_reload)
            self.assertEqual(value['database_unit_basis'], 'unknown')
            if needs_reload == 'yes':
                self.assertIn('review-manager-unit-load', value['manual_steps'])
            self.assertEqual(value['before'], value['after'])
            self.assertEqual(tree(self.base), before)
        (self.paths.state / 'maintenance').write_text('closed')
        before = tree(self.base)
        child = invoke()
        self.assertEqual(child.returncode, 0, child.stderr)
        self.assertEqual(json.loads(child.stdout)['state'], 'recover-required')
        self.assertEqual(tree(self.base), before)


class OriginalCleanupReleaseTests(Fixture):
    def test_cleanup_is_configuration_bound_and_uses_a_separate_identity(self):
        root = self.configuration('cleanup')
        descriptor = json.loads((root / 'deployment.json').read_text())
        descriptor['units'].append('original-cleanup')
        (root / 'deployment.json').write_text(json.dumps(descriptor))
        (root / 'original-cleanup.env').write_text(
            'CP_ENV=production\nCP_DATABASE_URL=postgres://retirer:fixture@db.example.invalid/company?sslmode=verify-full\n'
            'CP_ORIGINAL_CLEANUP_PROVIDERS=oss,r2\nCP_R2_CLEANUP_EXCLUSIVE_NAMESPACE=true\n')
        checked, _ = self.coordinator.configuration('cleanup')
        self.assertIn('original-cleanup', checked['units'])
        before = checked['configuration_sha256']
        with (root / 'original-cleanup.env').open('a') as output:
            output.write('CP_ORIGINAL_CLEANUP_OSS_BUCKET=another-fixture\n')
        after, _ = self.coordinator.configuration('cleanup')
        self.assertNotEqual(before, after['configuration_sha256'])
        unit = catalog.render('original-cleanup')
        self.assertIn('User=copypaste-retire', unit)
        self.assertIn('ExecStart=/opt/copypaste/current/bin/platform worker-original-cleanup', unit)
        self.assertIn('EnvironmentFile=/etc/copypaste/active/original-cleanup.env', unit)
        self.assertNotIn('CP_CURSOR_KEY', unit)
        self.assertNotEqual(catalog.SERVICES['original-cleanup'][0], catalog.SERVICES['original-observation'][0])


if __name__ == '__main__':
    unittest.main()
