"""Exercise the batch runner guard without executing builds or services."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
import run_gap_closure_batch as batch

class GapClosureBatchTests(unittest.TestCase):
    def test_build_children_never_inherit_business_or_model_secrets(self):
        with patch.dict(batch.os.environ,{'CP_DATABASE_URL':'synthetic-private','OPENAI_API_KEY':'synthetic-private','PATH':'synthetic-path'},clear=True):
            env=batch.environment()
        self.assertNotIn('CP_DATABASE_URL',env)
        self.assertNotIn('OPENAI_API_KEY',env)
        self.assertEqual(env['CI'],'true')

    def test_only_declared_node22_minor15_or_newer_is_accepted(self):
        with tempfile.TemporaryDirectory() as temporary:
            node=Path(temporary)/('node.exe' if batch.os.name=='nt' else 'bin/node')
            npm=node.parent/'node_modules/npm/bin/npm-cli.js' if batch.os.name=='nt' else node.parent.parent/'lib/node_modules/npm/bin/npm-cli.js'
            npm.parent.mkdir(parents=True);npm.write_text('// synthetic')
            for version in ('v20.20.2','v22.10.0','v24.21.0','unexpected'):
                with patch.object(batch.shutil,'which',return_value=str(node)),patch.object(batch.subprocess,'check_output',return_value=version.encode()):
                    with self.assertRaises(ValueError): batch.node_npm({'PATH':'synthetic'})
            with patch.object(batch.shutil,'which',return_value=str(node)),patch.object(batch.subprocess,'check_output',return_value=b'v22.23.4'):
                self.assertEqual(batch.node_npm({'PATH':'synthetic'}),[str(node),str(npm)])

    def test_changed_source_is_refused_before_test_process(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary);evidence=directory/'evidence';evidence.mkdir()
            (evidence/'freeze-code-initial.json').write_text(json.dumps({'source_file_sha256':{'app/code':'old'},'tests_executed':False}))
            fake=SimpleNamespace(evidence=evidence,plan=lambda:{},binding=lambda names:{'app/code':'changed'},sources=lambda:['app/code'])
            with patch.object(batch,'Wave',return_value=fake),patch.object(batch.subprocess,'run') as process:
                with self.assertRaises(ValueError): batch.execute('release','initial')
            process.assert_not_called()

    def test_partial_cleanup_does_not_start_or_touch_other_clusters(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory=Path(temporary)
            with patch.object(batch.subprocess,'run') as process:
                self.assertEqual(batch.cleanup_cluster(directory,{}),{'started':False,'stopped':True})
            process.assert_not_called()

    def test_native_cluster_setup_pins_loopback_coordinates_without_password_in_argv(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);pg=root/'pg';pg.mkdir();directory=root/'fixture';directory.mkdir()
            calls=[]
            def child(command,**kwargs):
                calls.append((command,kwargs));return SimpleNamespace(returncode=0)
            with patch.object(batch.sys,'platform','linux'),patch.object(batch.os,'geteuid',return_value=1000,create=True),patch.object(batch.subprocess,'check_output',return_value=b'postgres (PostgreSQL) 18.6'),patch.object(batch.subprocess,'run',side_effect=child):
                config=batch.native_cluster(directory,pg,{'PATH':'synthetic'})
            command,kwargs=calls[-1]
            self.assertEqual(command[1:9],['-h','127.0.0.1','-p',str(json.loads((directory/'cluster-owner.json').read_text())['port']),'-U','postgres','-d','postgres'])
            self.assertNotIn('PGDATABASE',kwargs['env'])
            self.assertNotIn(kwargs['env']['PGPASSWORD'],' '.join(command))
            self.assertTrue(config['CP_TEST_ADMIN_URL'].startswith('postgresql://postgres:'))
            self.assertFalse((directory/'init-password').exists())

    def test_native_go_resolves_reviewed_project_executable_not_parent_path(self):
        with tempfile.TemporaryDirectory() as temporary:
            app=Path(temporary)/'app'
            go=app/'.tools/go/bin'/('go.exe' if batch.os.name=='nt' else 'go')
            go.parent.mkdir(parents=True);go.write_bytes(b'synthetic executable identity only')
            with patch.object(batch,'APP',app),patch.object(batch.shutil,'which',return_value='unrelated-go'):
                self.assertEqual(batch.native_go({'PATH':'synthetic'}),str(go))

    def test_cleanup_failure_preserves_original_error_and_report(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);evidence=root/'evidence';evidence.mkdir()
            (evidence/'freeze-code-initial.json').write_text(json.dumps({'source_file_sha256':{},'tests_executed':False}))
            fake=SimpleNamespace(evidence=evidence,private=root/'private',plan=lambda:{'validation':{'native_selector':'TestSynthetic'}},binding=lambda names:{},sources=lambda:[],digest=lambda value:'a'*64)
            with patch.object(batch,'ROOT',root),patch.object(batch,'Wave',return_value=fake),patch.object(batch,'node_npm',return_value=['node','npm']),patch.object(batch,'native_cluster',side_effect=ValueError('synthetic-fixture-error')),patch.object(batch,'cleanup_cluster',side_effect=RuntimeError('synthetic-cleanup-error')):
                with self.assertRaisesRegex(ValueError,'synthetic-fixture-error'): batch.execute('native','initial')
            report=json.loads((evidence/'native-initial.json').read_text())
            self.assertFalse(report['passed']);self.assertFalse(report['tests_executed'])
            self.assertFalse(report['native_cleanup']['stopped'])
            self.assertEqual(report['runner_error_type'],'ValueError')

    def test_node_preflight_failure_is_recorded_without_test_execution(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);evidence=root/'evidence';evidence.mkdir()
            (evidence/'freeze-code-initial.json').write_text(json.dumps({'source_file_sha256':{},'tests_executed':False}))
            fake=SimpleNamespace(evidence=evidence,private=root/'private',plan=lambda:{'validation':{'native_selector':'TestSynthetic'}},binding=lambda names:{},sources=lambda:[],digest=lambda value:'a'*64)
            with patch.object(batch,'ROOT',root),patch.object(batch,'Wave',return_value=fake),patch.object(batch,'node_npm',side_effect=ValueError('synthetic-node-missing')),patch.object(batch.subprocess,'run') as process:
                with self.assertRaisesRegex(ValueError,'synthetic-node-missing'): batch.execute('release','initial')
            process.assert_not_called()
            report=json.loads((evidence/'release-initial.json').read_text())
            self.assertFalse(report['passed']);self.assertFalse(report['tests_executed'])
            self.assertEqual(report['steps'],[])

if __name__=='__main__': unittest.main()
