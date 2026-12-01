"""Pure native-CI/PG contracts: isolated files and process doubles, no live PG."""
import importlib.util
import io
import json
import os
from pathlib import Path
from types import SimpleNamespace
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / 'deploy/release'))
import controller
import native_ci_release as ci
import pg_native as pg


def bootstrap_module():
    spec = importlib.util.spec_from_file_location('native_ci_bootstrap_contract', APP / 'deploy/bootstrap/local_server.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SharedPsqlContractTests(unittest.TestCase):
    uri = 'postgresql://fixture%20user:p%27ass%25%2B@127.0.0.1:29432/fixture%20db?sslmode=verify-full&connect_timeout=7'

    def test_three_consumers_share_one_core_and_explicit_fields(self):
        bootstrap = bootstrap_module()
        expected = {'PGHOST': '127.0.0.1', 'PGPORT': '29432', 'PGUSER': 'fixture user',
                    'PGPASSWORD': "p'ass%+", 'PGDATABASE': 'fixture db', 'PGSSLMODE': 'verify-full', 'PGCONNECT_TIMEOUT': '7'}
        self.assertIs(controller.shared_psql_environment, pg.psql_environment)
        self.assertIs(bootstrap.shared_psql_environment, pg.psql_environment)
        self.assertIs(ci.psql_environment, pg.psql_environment)
        for consumer in (pg.psql_environment, controller.psql_environment, bootstrap.psql_environment):
            self.assertEqual(consumer(self.uri), expected)
            with self.assertRaises((pg.PgNativeError, controller.ReleaseError, bootstrap.BootstrapError)) as caught:
                consumer(self.uri + '&host=unreviewed')
            self.assertNotIn("p'ass%+", str(caught.exception))
            self.assertNotIn(self.uri, str(caught.exception))

    def test_legacy_uri_omissions_are_explicit_not_ambient_libpq_fallbacks(self):
        with patch.dict(os.environ, {'PGPORT': '6432', 'PGPASSWORD': 'ambient-only', 'PGHOST': 'other', 'PGSERVICE': 'other'}):
            env = pg.psql_environment('postgresql://fixture@db.invalid/company?sslmode=verify-full')
        self.assertEqual((env['PGPORT'], env['PGPASSWORD'], env['PGHOST']), ('5432', '', 'db.invalid'))
        self.assertNotIn('PGSERVICE', env)
        clean = pg.native_environment(env)
        self.assertEqual(clean, {**pg.NATIVE_ENVIRONMENT, **env})
        self.assertEqual(clean['HOME'], '/nonexistent')

    def test_tls_policy_and_explicit_loopback_intranet_preserve_current_modes(self):
        base = 'postgresql://fixture:synthetic@127.0.0.1:29432/company?sslmode=disable'
        with self.assertRaises(pg.PgNativeError):
            pg.psql_environment(base)
        self.assertEqual(pg.psql_environment(base, allow_intranet=True)['PGSSLMODE'], 'disable')
        self.assertEqual(pg.psql_environment(base.replace('127.0.0.1', '[::1]'), allow_intranet=True)['PGHOST'], '::1')
        for connection, tls in ((base.replace('127.0.0.1', '192.168.196.204'), None),
                                (base.replace('127.0.0.1', 'localhost'), None),
                                (base, {'PGSSLROOTCERT': '/synthetic/ca.pem'}),
                                (base + '&sslcert=%2Fsynthetic.pem', None)):
            with self.subTest(connection=connection, tls=tls), self.assertRaises(pg.PgNativeError):
                pg.psql_environment(connection, tls, allow_intranet=True)
        verified = pg.psql_environment(self.uri + '&sslrootcert=%2Ffrom-uri.pem', {'PGSSLROOTCERT': '/fallback.pem'})
        self.assertEqual(verified['PGSSLROOTCERT'], '/from-uri.pem')

    def test_invalid_uri_matrix_rejects_overrides_and_secret_echo(self):
        base = 'postgresql://fixture:synthetic-only@db.invalid:29432/company?sslmode=verify-full'
        invalid = [base + '&' + value for value in ('host=other', 'hostaddr=127.0.0.2', 'port=5432', 'user=root',
                   'password=other', 'dbname=other', 'service=other', 'options=x', 'unknown=x', 'sslmode=verify-full',
                   'ssl%6dode=verify-full', 'sslcert=', 'application_name=%00', 'application_name=%FF',
                   'application_name=%ZZ', 'connect_timeout=0', 'sslrootcert=a&sslrootcert=b')]
        invalid += [base.replace('db.invalid', value) for value in ('db.invalid,other.invalid', '%2Fsocket', '')]
        invalid += [base.replace(':29432', ':' + value) for value in ('0', '65536', 'bad', '')]
        invalid += [base.replace('/company?', '/host%3Dother?'), base + '#fragment', '\n' + base,
                    base.replace('fixture:synthetic-only@', ''), base.replace('/company?', '/?')]
        for index, connection in enumerate(invalid):
            with self.subTest(index=index), self.assertRaises(pg.PgNativeError) as caught:
                pg.psql_environment(connection)
            self.assertNotIn(connection, str(caught.exception))
            self.assertNotIn('synthetic-only', str(caught.exception))

    def test_clean_runner_and_native_environment_remove_pg_loaders_and_injections(self):
        values = {'PATH': '/runner/bin', 'LANG': 'C', 'CI': 'true', 'PGHOST': 'other', 'PGPASSWORD': 'other',
                  'PGDATABASEURI': 'other', 'PGSERVICEFILE': 'other', 'LD_PRELOAD': 'other', 'LD_LIBRARY_PATH': '/old14',
                  'DYLD_INSERT_LIBRARIES': 'other', 'PYTHONPATH': 'other', 'CP_DATABASE_URL': 'other',
                  'OPENAI_API_KEY': 'other', 'VITE_SECRET': 'other', 'TARO_APP_SECRET': 'other'}
        self.assertEqual(ci.child_env_from(values), {'PATH': '/runner/bin', 'LANG': 'C', 'CI': 'true'})
        self.assertEqual(pg.native_environment(), pg.NATIVE_ENVIRONMENT)
        for extra in ({'PGSERVICE': 'bad'}, {'PGOPTIONS': 'bad'}, {'PGDATABASE': 'bad\nvalue'}):
            with self.assertRaises(pg.PgNativeError):
                pg.native_environment(extra)
        for extra in ({'LD_PRELOAD': '/unreviewed'}, {'LD_LIBRARY_PATH': 'relative'}):
            with self.assertRaises(pg.PgNativeError):
                pg.native_environment(loader_environment=extra)

    def test_ci_database_identity_requires_its_generated_nondefault_port_and_password(self):
        uri = 'postgresql://postgres:synthetic-only@127.0.0.1:29432/postgres?sslmode=disable'
        env = ci.ci_psql_environment(uri, 29432, 'synthetic-only')
        self.assertEqual((env['PGPORT'], env['PGPASSWORD'], env['PGDATABASE']), ('29432', 'synthetic-only', 'postgres'))
        for connection, port, password in ((uri, 5432, 'synthetic-only'), (uri, 29433, 'synthetic-only'),
                                           (uri, 29432, 'wrong'), (uri.replace(':synthetic-only', ''), 29432, ''),
                                           (uri.replace('/postgres?', '/other?'), 29432, 'synthetic-only')):
            with self.subTest(port=port), self.assertRaises(controller.ReleaseError):
                ci.ci_psql_environment(connection, port, password)


class NativeCiProcessContracts(unittest.TestCase):
    def test_role_setup_passes_only_literal_libpq_fields_not_uri_or_password_argv(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            pg_bin, private = root / 'pg/bin', root / 'private'
            pg_bin.mkdir(parents=True)
            private.mkdir()
            for name in ('postgres', 'initdb', 'pg_ctl', 'psql'):
                (pg_bin / name).write_bytes(b'synthetic executable metadata only')
            calls = []
            def native_run(command, name, env=None, cwd=ci.ROOT, stdin=None, **kwargs):
                calls.append((command, name, env, stdin, kwargs))
                if name == 'test-role':
                    (private / 'test-role.log').write_text('29432:postgres:postgres\n')
                return {'name': name, 'exit_code': 0}
            with patch.object(ci, 'PRIVATE', private), patch.object(ci, 'native_run', side_effect=native_run), \
                    patch.object(ci.subprocess, 'check_output', return_value=b'postgres (PostgreSQL) 18.6') as version, \
                    patch.object(ci.socket, 'socket') as socket_factory, patch.object(ci, 'read_toolchain') as inspect:
                socket_factory.return_value.__enter__.return_value.getsockname.return_value = ('127.0.0.1', 29432)
                environment = ci.postgres(pg_bin)
            inspect.assert_not_called()
            self.assertEqual(version.call_args.kwargs['env'], pg.NATIVE_ENVIRONMENT)
            command, _, env, sql, options = calls[-1]
            self.assertTrue(options['native'])
            self.assertEqual(env['PGHOST'], '127.0.0.1')
            self.assertEqual(env['PGPORT'], '29432')
            self.assertEqual(env['PGUSER'], env['PGDATABASE'])
            self.assertEqual(env['PGUSER'], 'postgres')
            self.assertTrue(env['PGPASSWORD'])
            self.assertNotIn(env['PGPASSWORD'], ' '.join(command))
            self.assertNotIn(environment['CP_TEST_ADMIN_URL'], ' '.join(command))
            self.assertEqual(env['PGSSLMODE'], 'disable')
            self.assertNotIn('PGDATABASEURI', env)
            receipt = json.loads((private / 'pg-target.json').read_bytes())
            self.assertTrue(receipt['actual_destination_checked'])
            self.assertFalse(receipt['linkage_observed'])

    def test_process_failures_do_not_echo_uri_password_or_subprocess_arguments(self):
        secret = 'postgresql://fixture:synthetic-private@127.0.0.1:29432/company'
        with tempfile.TemporaryDirectory() as temporary, patch.object(ci, 'PRIVATE', Path(temporary)):
            for index, failure in enumerate((subprocess.TimeoutExpired([secret], 1, output=secret), OSError(secret))):
                with patch.object(ci.subprocess, 'run', side_effect=failure), self.assertRaises(controller.ReleaseError) as caught:
                    ci.native_run(['/synthetic/psql'], 'failed-' + str(index), {'PGPASSWORD': secret}, stdin=b'synthetic')
                self.assertNotIn(secret, str(caught.exception))
                self.assertNotIn('synthetic-private', str(caught.exception))

    def test_partial_init_cleanup_never_probes_or_starts_an_unstarted_cluster(self):
        with tempfile.TemporaryDirectory() as temporary:
            private = Path(temporary)
            (private / 'cluster.json').write_text(json.dumps({'data': str(private / 'postgres-data'),
                                                           'pg_bin': str(private / 'pg'), 'start_requested': False}))
            with patch.object(ci, 'PRIVATE', private), patch.object(ci.subprocess, 'run') as process:
                receipt = ci.cleanup()
            self.assertFalse(receipt['cluster_started'])
            self.assertTrue(receipt['stopped'])
            process.assert_not_called()

    def test_ci_failure_before_backend_still_runs_owned_cleanup(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / 'app'
            app.mkdir()
            private, artifacts = app / '.local/ci-native/private', app / '.local/ci-native/artifacts'
            with patch.object(ci, 'APP', app), patch.object(ci, 'ROOT', root), patch.object(ci, 'PRIVATE', private), \
                    patch.object(ci, 'ARTIFACTS', artifacts), patch.object(ci, 'PYTHON_SUITES', {}), \
                    patch.object(ci.sys, 'platform', 'linux'), patch.object(ci.os, 'geteuid', return_value=1001, create=True), \
                    patch.object(ci.os, 'umask'), patch.object(ci.subprocess, 'check_output', side_effect=[b'', b'v22.23.4']), \
                    patch.object(ci, 'native_run'), patch.object(ci, 'native_python_proof', return_value={}), \
                    patch.object(ci, 'postgres', side_effect=controller.ReleaseError('synthetic setup refusal')), \
                    patch.object(ci, 'cleanup', return_value={'stopped': True}) as cleanup:
                with self.assertRaises(controller.ReleaseError):
                    ci.run_ci(root / 'pg')
            cleanup.assert_called_once()


if __name__ == '__main__':
    unittest.main()
