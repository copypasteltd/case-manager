"""Portable contract/negative tests; never launch PostgreSQL/systemd or use SSH."""
import base64
from contextlib import ExitStack, contextmanager
import hashlib
import hmac
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import stat
import tempfile
import traceback
import unittest
from unittest import mock
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

SPEC = importlib.util.spec_from_file_location('local_bootstrap', Path(__file__).with_name('local_server.py'))
b = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(b)
PUBLIC_ACCESS_CHAIN = b.public_access_chain
SECURE_CHAIN = b.secure_chain
PRIVATE = {'app': 'a' * 64, 'migrator': 'b' * 64, 'cursor': 'c' * 64,
           'mfa': base64.b64encode(b'd' * 32).decode()}


class InventoryEffects:
    def __init__(self, account=None, group=False, unit='not-found', listening=''):
        self.existing_account, self.existing_group = account, group
        self.unit, self.listening, self.calls = unit, listening, []

    def account(self, name):
        return self.existing_account

    def group_exists(self, name):
        return self.existing_group

    def run(self, args, **kwargs):
        self.calls.append((args, kwargs))
        if args[0] == '/usr/bin/systemctl':
            return 0, self.unit + '\n'
        if args[0] == '/usr/bin/ss':
            return 0, self.listening
        raise AssertionError('Unexpected command: ' + str(args))


@contextmanager
def isolated_paths():
    with tempfile.TemporaryDirectory() as temporary, ExitStack() as stack:
        root = Path(temporary)
        for name, relative in (('STATE', 'state'), ('DB', 'database'), ('TLS', 'tls'),
                               ('CONFIG', 'etc/configurations/local-server-169'), ('UNIT', 'units/copypaste-db.service'),
                               ('RELEASE_ROOT', 'release-root'), ('RELEASE_STATE', 'release-state')):
            stack.enter_context(mock.patch.object(b, name, root / relative))
        stack.enter_context(mock.patch.object(b, 'secure_chain'))
        stack.enter_context(mock.patch.object(b, 'public_access_chain'))
        stack.enter_context(mock.patch.object(b, 'UNIT_DIRECTORIES', (root / 'units', root / 'runtime-units')))
        yield root


class ApplyEffects(InventoryEffects):
    """Only fake process I/O; actual host system tools are never invoked."""
    def __init__(self):
        super().__init__()
        self.accounts, self.sql, self.fail_ca_user = {}, [], None

    def account(self, name):
        return self.accounts.get(name)

    def add_account(self, name):
        info = b.STATE.stat()
        self.accounts[name] = {'uid': info.st_uid, 'gid': info.st_gid, 'home': '/nonexistent',
                               'shell': '/usr/sbin/nologin', 'owner': b.OWNER}
        return self.accounts[name]

    def run(self, args, **kwargs):
        self.calls.append((args, kwargs))
        if args[0] == '/usr/bin/ss':
            return 0, ''
        if args[0] == '/usr/bin/systemctl':
            if '--property=FragmentPath' in args:
                return 0, 'FragmentPath=' + str(b.UNIT) + '\nDropInPaths=\n'
            if '--property=LoadState' in args:
                return 0, 'not-found\n'
            return 0, ''
        if args[0] == '/usr/bin/openssl':
            if '-out' in args:
                Path(args[args.index('-out') + 1]).write_bytes(b'synthetic-certificate-or-key')
            return 0, ''
        if args[0] == '/usr/sbin/runuser':
            user = args[2]
            if '/usr/bin/test' in args:
                path = Path(args[-1])
                if path == b.TLS / 'ca.pem':
                    if user == self.fail_ca_user:
                        raise b.BootstrapError('Synthetic service CA read refusal.')
                    return 0, ''
                return (0 if path == b.TLS / 'postgres/server.key' and user == 'copypaste-db' else 1), ''
            if '--version' in args:
                return 0, 'PostgreSQL 18.6\n'
            if str(b.PG / 'bin/initdb') in args:
                data = b.DB / 'data'
                data.mkdir(mode=0o700)
                for name in ('postgresql.conf', 'pg_hba.conf', 'pg_ident.conf'):
                    (data / name).write_bytes(b'fresh synthetic initdb output')
                return 0, ''
        if kwargs.get('data') is not None:
            sql = kwargs['data'].decode()
            self.sql.append(sql)
            if "json_build_object('major'" in sql:
                tls = (b.DB / 'data/postgresql.conf').read_text()
                return 0, json.dumps({'major': 18, 'ssl': 'off' if 'ssl = off' in tls else 'on', 'port': '18432', 'listen': '127.0.0.1'})
            if 'FROM pg_roles' in sql:
                return 0, json.dumps([{'role': name, 'super': False, 'createdb': False, 'createrole': False,
                                     'bypass': False, 'replication': False, 'login': True}
                                    for name in ('copypaste_app', 'copypaste_migrator')])
            if 'pg_available_extension_versions' in sql:
                return 0, 't\n'
            if 'FROM pg_stat_ssl' in sql:
                return 0, kwargs['env']['PGUSER'] + (':false\n' if kwargs['env']['PGSSLMODE'] == 'disable' else ':true\n')
            return 0, '1\n' if sql == 'SELECT 1;' else ''
        raise AssertionError('Unexpected fake command.')


@contextmanager
def fake_apply():
    with isolated_paths() as root, ExitStack() as stack:
        (root / 'units').mkdir()
        for name in ('chown', 'fchown'):
            stack.enter_context(mock.patch.object(b.os, name, create=True))
        def fixture_write(path, data, mode=0o600, uid=0, gid=0):
            with Path(path).open('xb') as stream:
                stream.write(data)
            Path(path).chmod(mode)
        def fixture_receipt(path, value):
            path.write_bytes(b.canonical(value))
            path.chmod(0o600)
        stack.enter_context(mock.patch.object(b, 'write_new', side_effect=fixture_write))
        stack.enter_context(mock.patch.object(b, 'replace_receipt', side_effect=fixture_receipt))
        stack.enter_context(mock.patch.object(b.sys, 'platform', 'linux'))
        stack.enter_context(mock.patch.object(b.os, 'geteuid', return_value=0, create=True))
        stack.enter_context(mock.patch.object(b.Bootstrap, 'prerequisites', return_value={'postgres_binaries_sha256': {'postgres': 'a'*64}, 'systemd_major': 249}))
        @contextmanager
        def no_host_lock():
            yield
        effects = ApplyEffects()
        bootstrap = b.Bootstrap(effects)
        bootstrap.locked = no_host_lock
        yield bootstrap, effects


class LocalBootstrapTests(unittest.TestCase):
    def test_configuration_is_exact_controller_file_set_and_no_broker(self):
        files = b.configurations(PRIVATE)
        self.assertEqual(set(files), {'deployment.json', 'migration.env', 'api.env', 'notification.env',
                                     'subscription.env', 'report-export.env', 'telegram-ingress.json'})
        config = json.loads(files['deployment.json'])
        self.assertEqual(config['units'], ['api', 'notification', 'subscription', 'report-export'])
        self.assertEqual(config['hostname'], '192.168.196.204')
        self.assertEqual(config['listen_address'], '192.168.196.204')
        self.assertEqual((config['https_port'], config['api_port'], config['http_port']), (18443, 18440, None))
        self.assertEqual(json.loads(files['telegram-ingress.json']), [])

    def test_private_env_runtime_and_migration_same_db_different_user(self):
        files = b.configurations(PRIVATE)
        env = lambda name: dict(line.split('=', 1) for line in files[name].decode().splitlines())
        api, migration = env('api.env'), env('migration.env')
        self.assertEqual(api['CP_HTTP_ADDR'], '127.0.0.1:18440')
        self.assertEqual(api['CP_PUBLIC_ORIGIN'], 'https://192.168.196.204:18443')
        runtime = urlsplit(api['CP_DATABASE_URL'])
        migrate = urlsplit(migration['CP_MIGRATION_DATABASE_URL'])
        self.assertEqual((runtime.hostname, runtime.port, runtime.path), (migrate.hostname, migrate.port, migrate.path))
        self.assertEqual((runtime.username, migrate.username), ('copypaste_app', 'copypaste_migrator'))
        self.assertEqual(parse_qs(runtime.query)['sslmode'], ['verify-full'])
        self.assertEqual(parse_qs(runtime.query)['sslrootcert'], ['/etc/ssl/copypaste/ca.pem'])
        self.assertNotIn(chr(92), parse_qs(runtime.query)['sslrootcert'][0])
        self.assertNotIn(chr(92), parse_qs(migrate.query)['sslrootcert'][0])
        self.assertNotIn('CP_MIGRATION_DATABASE_URL', api)
        for name in ('notification.env', 'subscription.env', 'report-export.env'):
            self.assertEqual(set(env(name)), {'CP_ENV', 'CP_DATABASE_URL'})
        for key in b.DISABLED:
            self.assertEqual(api[key], 'disabled')
        self.assertNotIn('CP_TELEGRAM_INGRESS', api)
        self.assertEqual(len(base64.b64decode(api['CP_MFA_KEY'])), 32)

    def test_fixed_database_identity_rejects_sql_and_uri_injection(self):
        for user, password in (('postgres', 'a'*64), ('copypaste_app', 'a'*63 + "'"), ('copypaste_app', 'a'*63 + '\n')):
            with self.assertRaises(b.BootstrapError):
                b.connection(user, password)

    def test_scram_contains_no_plaintext_and_verifies_independently(self):
        password, salt = 'sample-only-not-a-real-password', b'sample-salt-12345'
        verifier = b.scram(password, salt)
        self.assertNotIn(password, verifier)
        algorithm, iterations_and_salt, keys = verifier.split('$')
        self.assertEqual(algorithm, 'SCRAM-SHA-256')
        iterations, salt64 = iterations_and_salt.split(':')
        stored64, server64 = keys.split(':')
        salted = hashlib.pbkdf2_hmac('sha256', password.encode(), base64.b64decode(salt64), int(iterations))
        stored = hashlib.sha256(hmac.new(salted, b'Client Key', hashlib.sha256).digest()).digest()
        self.assertEqual(base64.b64decode(stored64), stored)
        self.assertEqual(base64.b64decode(server64), hmac.new(salted, b'Server Key', hashlib.sha256).digest())

    def test_roles_have_no_admin_privileges_and_plaintext_not_in_sql(self):
        sql = b.database_sql(PRIVATE)
        for secret in PRIVATE.values():
            self.assertNotIn(secret, sql)
        self.assertEqual(sql.count('NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS'), 2)
        self.assertIn('OWNER copypaste_migrator', sql)
        self.assertIn('SCRAM-SHA-256$', sql)
        self.assertNotIn('ALTER ROLE', sql)
        self.assertNotIn('DROP', sql)
        self.assertNotIn('ALTER DEFAULT PRIVILEGES', b.grants_sql())
        self.assertNotIn('ON TABLES', b.grants_sql())
        self.assertNotIn('ON SEQUENCES', b.grants_sql())
        self.assertNotIn('GRANT ALL', b.grants_sql())
        self.assertEqual([line for line in b.grants_sql().splitlines() if line.startswith('GRANT')],
                         ['GRANT USAGE ON SCHEMA public TO copypaste_app;'])

    def test_owned_database_service_never_starts_global_postgres(self):
        unit, config, access = b.db_unit().decode(), b.postgres_config().decode(), b.hba().decode()
        self.assertIn('/opt/copypaste/tools/pgsql18.6/bin/postgres -D /var/lib/copypaste-db/data', unit)
        self.assertIn('User=copypaste-db', unit)
        self.assertIn('RequiresMountsFor=/var/lib/copypaste-db /opt/copypaste/tools/pgsql18.6 /etc/ssl/copypaste', unit)
        self.assertIn("unix_socket_directories = '/var/lib/copypaste-db/socket'", config)
        self.assertIn("ssl_cert_file = '/etc/ssl/copypaste/postgres/server.pem'", config)
        self.assertIn("ssl_key_file = '/etc/ssl/copypaste/postgres/server.key'", config)
        self.assertNotIn(chr(92), unit + config)
        self.assertNotIn('postgresql.service', unit)
        self.assertNotIn('/var/lib/postgresql', unit)
        self.assertIn("listen_addresses = '127.0.0.1'", config)
        self.assertIn('port = 18432', config)
        self.assertIn('ssl = on', config)
        self.assertNotIn('trust', access)
        self.assertIn('peer map=copypaste_bootstrap', access)
        self.assertEqual(access.count('hostssl copypaste '), 2)
        self.assertIn('host all all 0.0.0.0/0 reject', access)

    def test_plan_is_read_only_and_contains_no_secret_material(self):
        with isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={'pg': 'metadata'}):
            effects = InventoryEffects()
            plan = b.Bootstrap(effects).plan()
            self.assertEqual(plan['status'], 'fresh')
            self.assertFalse(plan['writes'])
            self.assertEqual(len(plan['plan_sha256']), 64)
            self.assertFalse(b.STATE.exists())
            for secret in PRIVATE.values():
                self.assertNotIn(secret, json.dumps(plan))
            self.assertTrue(all(call[0][0] in ('/usr/bin/systemctl', '/usr/bin/ss') for call in effects.calls))

    def test_unknown_existing_directory_is_not_adopted(self):
        with isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
            b.DB.mkdir()
            marker = b.DB / 'unrelated'
            marker.write_text('preserve')
            with self.assertRaises(b.BootstrapError):
                b.Bootstrap(InventoryEffects()).plan()
            self.assertEqual(marker.read_text(), 'preserve')

    def test_existing_account_group_unit_or_port_is_refused(self):
        cases = [InventoryEffects(account={'uid': 900}), InventoryEffects(group=True),
                 InventoryEffects(unit='loaded'),
                 InventoryEffects(listening='LISTEN 0 128 127.0.0.1:18432 0.0.0.0:*\n'),
                 InventoryEffects(listening='LISTEN 0 128 [::]:18443 [::]:*\n')]
        for effects in cases:
            with self.subTest(effects=effects), isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
                with self.assertRaises(b.BootstrapError):
                    b.Bootstrap(effects).plan()
                self.assertFalse(b.STATE.exists())

    def test_incomplete_receipt_is_preserved_and_not_resumed(self):
        with isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
            b.STATE.mkdir()
            receipt = b.STATE / 'receipt.json'
            raw = b.canonical({'owner': b.OWNER, 'phase': 'incomplete'})
            receipt.write_bytes(raw)
            with self.assertRaises(b.BootstrapError):
                b.Bootstrap(InventoryEffects()).plan()
            self.assertEqual(receipt.read_bytes(), raw)

    def test_apply_requires_explicit_plan_and_confirmation_before_effects(self):
        bootstrap = b.Bootstrap(mock.Mock())
        for digest, confirmation in ((None, True), ('x'*64, True), ('a'*64, False)):
            with self.assertRaises(b.BootstrapError):
                bootstrap.apply(digest, confirmation)
        bootstrap.effects.assert_not_called()

    def test_changed_plan_refuses_before_creating_any_target(self):
        @contextmanager
        def no_lock():
            yield
        with isolated_paths(), mock.patch.object(b.sys, 'platform', 'linux'), mock.patch.object(b.os, 'geteuid', return_value=0, create=True):
            bootstrap = b.Bootstrap(InventoryEffects())
            bootstrap.locked = no_lock
            bootstrap.plan = lambda: {'status': 'fresh', 'plan_sha256': 'a'*64}
            with self.assertRaises(b.BootstrapError):
                bootstrap.apply('b'*64, True)
            self.assertFalse(b.STATE.exists())

    def test_sensitive_subprocess_failure_never_echoes_stderr_or_argv(self):
        result = subprocess.CompletedProcess([], 1, stdout=b'', stderr=b'private-password-or-dsn')
        with mock.patch.object(b.subprocess, 'run', return_value=result):
            with self.assertRaises(b.BootstrapError) as error:
                b.NativeEffects().run(['/command', 'private-argument'])
        self.assertNotIn('private', str(error.exception))

    def test_psql_password_stays_in_environment_not_arguments(self):
        effects = mock.Mock()
        effects.run.return_value = (0, 'ok')
        connection = b.connection('copypaste_app', PRIVATE['app'])
        b.Bootstrap(effects).psql('copypaste', 'SELECT 1;', runtime=connection)
        args, kwargs = effects.run.call_args
        self.assertNotIn(PRIVATE['app'], str(args))
        self.assertNotIn(connection, str(args))
        self.assertEqual(kwargs['env'], {'PGHOST': '127.0.0.1', 'PGPORT': '18432', 'PGUSER': 'copypaste_app',
                                         'PGPASSWORD': PRIVATE['app'], 'PGDATABASE': 'copypaste',
                                         'PGSSLMODE': 'verify-full', 'PGSSLROOTCERT': '/etc/ssl/copypaste/ca.pem',
                                         'PGCONNECT_TIMEOUT': '5'})
        self.assertEqual(kwargs['data'], b'SELECT 1;')

    def test_certificate_generation_keeps_ca_and_db_keys_separate(self):
        with isolated_paths():
            b.STATE.mkdir()
            b.TLS.mkdir()
            calls = []
            class CertificateEffects:
                def run(self, args, **kwargs):
                    calls.append(args)
                    if '-out' in args:
                        Path(args[args.index('-out') + 1]).write_bytes(b'synthetic-only')
                    return 0, ''
            def fixture_write(path, data, *args, **kwargs):
                Path(path).write_bytes(data)
            with mock.patch.object(b, 'write_new', side_effect=fixture_write), mock.patch.object(b.os, 'chown', create=True):
                b.Bootstrap(CertificateEffects()).certificates({'uid': 999, 'gid': 999})
            self.assertIn(b'IP:192.168.196.204', (b.STATE / 'https.ext').read_bytes())
            self.assertIn(b'IP:127.0.0.1,DNS:localhost', (b.STATE / 'postgres.ext').read_bytes())
            self.assertTrue((b.TLS / 'private/ca.key').exists())
            self.assertTrue((b.TLS / 'postgres/server.key').exists())
            self.assertTrue(any('-verify_ip' in call and '192.168.196.204' in call for call in calls))
            self.assertTrue(any('-verify_hostname' in call and 'localhost' in call for call in calls))
            self.assertFalse(any('update-ca-certificates' in str(call) for call in calls))

    def test_database_verification_refuses_missing_pg_trgm(self):
        bootstrap = b.Bootstrap(mock.Mock())
        roles = [{'role': name, 'super': False, 'createdb': False, 'createrole': False,
                  'bypass': False, 'replication': False, 'login': True}
                 for name in ('copypaste_app', 'copypaste_migrator')]
        bootstrap.psql = mock.Mock(side_effect=[
            (0, json.dumps({'major': 18, 'ssl': 'on', 'port': '18432', 'listen': '127.0.0.1'})),
            (0, json.dumps(roles)), (0, 'f\n')])
        with self.assertRaises(b.BootstrapError):
            bootstrap.verify_database(PRIVATE)
        self.assertEqual(bootstrap.psql.call_count, 3)

    def test_fresh_rejects_controller_pointers_state_and_other_configuration(self):
        for kind in ('current', 'active', 'controller', 'other-config'):
            with self.subTest(kind=kind), isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
                target = {'current': b.RELEASE_ROOT / 'current', 'active': b.CONFIG.parent.parent / 'active',
                          'controller': b.RELEASE_STATE / 'pending.json', 'other-config': b.CONFIG.parent / 'other/deployment.json'}[kind]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text('preserve-existing-owner')
                with self.assertRaises(b.BootstrapError):
                    b.Bootstrap(InventoryEffects()).plan()
                self.assertEqual(target.read_text(), 'preserve-existing-owner')
                self.assertFalse(b.STATE.exists())

    def test_fresh_refuses_unit_dropins_even_when_unit_is_not_found(self):
        for name in b.unit_names():
            with self.subTest(name=name), isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
                directory = b.UNIT_DIRECTORIES[0] / (name + '.d')
                directory.mkdir(parents=True)
                (directory / 'override.conf').write_text('[Service]\nExecStart=/unrelated-command\n')
                with self.assertRaises(b.BootstrapError):
                    b.Bootstrap(InventoryEffects()).plan()
                self.assertFalse(b.STATE.exists())

    def test_effective_unit_fragment_or_dropin_change_is_refused(self):
        for output in ('FragmentPath=/unrelated.service\nDropInPaths=\n',
                       'FragmentPath=' + str(b.UNIT) + '\nDropInPaths=/unknown.conf\n'):
            effects = mock.Mock()
            effects.run.return_value = (0, output)
            with isolated_paths(), self.assertRaises(b.BootstrapError):
                b.Bootstrap(effects).verify_effective_db_unit()

    def test_public_dependency_mode_refuses_private_ancestor_before_writes(self):
        with tempfile.TemporaryDirectory() as temporary, mock.patch.object(b, 'secure_chain'):
            root = Path(temporary)
            target = root / 'tools/postgres'
            target.parent.mkdir()
            target.write_bytes(b'synthetic executable')
            def modes(path):
                return SimpleNamespace(st_mode=(stat.S_IFREG | 0o755) if path == target else
                                       (stat.S_IFDIR | (0o700 if path == target.parent else 0o755)))
            with mock.patch.object(Path, 'lstat', modes), self.assertRaises(b.BootstrapError):
                PUBLIC_ACCESS_CHAIN(target, executable=True)
            def public_modes(path):
                return SimpleNamespace(st_mode=(stat.S_IFREG | 0o755) if path == target else stat.S_IFDIR | 0o755)
            with mock.patch.object(Path, 'lstat', public_modes):
                PUBLIC_ACCESS_CHAIN(target, executable=True)

    def test_successful_apply_and_complete_receipt_replay_do_not_restart_or_recreate(self):
        with fake_apply() as (bootstrap, effects):
            planned = bootstrap.plan()
            self.assertEqual(planned['status'], 'fresh')
            result = bootstrap.apply(planned['plan_sha256'], True)
            self.assertEqual(result['status'], 'prepared')
            receipt = (b.STATE / 'receipt.json').read_bytes()
            value = json.loads(receipt)
            self.assertEqual(value['phase'], 'complete')
            self.assertEqual(set(value['users']), set(b.USERS))
            self.assertEqual(set(p.name for p in b.CONFIG.iterdir()), set(b.configurations(PRIVATE)))
            self.assertTrue(all(not any(key in statement for key in ('ALTER DEFAULT PRIVILEGES', 'GRANT ALL')) for statement in effects.sql))
            self.assertEqual([args for args, _ in effects.calls if args[:2] == ['/usr/bin/systemctl', 'start']],
                             [['/usr/bin/systemctl', 'start', 'copypaste-db.service']])
            self.assertTrue(any(args[0] == '/usr/sbin/runuser' and '--version' in args for args, _ in effects.calls))
            self.assertEqual(result['application_units_started'], [])
            before = len(effects.calls)
            replay_plan = bootstrap.plan()
            self.assertEqual(replay_plan['status'], 'already_prepared')
            replay = bootstrap.apply(replay_plan['plan_sha256'], True)
            self.assertEqual(replay['status'], 'already_prepared')
            self.assertEqual((b.STATE / 'receipt.json').read_bytes(), receipt)
            self.assertFalse(any(args[:2] in (['/usr/bin/systemctl', 'start'], ['/usr/bin/systemctl', 'enable']) for args, _ in effects.calls[before:]))
            (b.CONFIG / 'api.env').write_bytes(b'changed')
            with self.assertRaises(b.BootstrapError):
                bootstrap.plan()

    def test_as_user_ca_refusal_prevents_database_initialization_or_start(self):
        with fake_apply() as (bootstrap, effects):
            effects.fail_ca_user = 'copypaste-api'
            planned = bootstrap.plan()
            with self.assertRaises(b.BootstrapError):
                bootstrap.apply(planned['plan_sha256'], True)
            self.assertEqual(json.loads((b.STATE / 'receipt.json').read_bytes())['phase'], 'incomplete')
            self.assertFalse(any('initdb' in str(args) and '--version' not in args for args, _ in effects.calls))
            self.assertFalse(any(args[:2] == ['/usr/bin/systemctl', 'start'] for args, _ in effects.calls))

    def test_apply_rechecks_controller_state_after_reviewed_plan(self):
        with fake_apply() as (bootstrap, effects):
            planned = bootstrap.plan()
            b.RELEASE_STATE.mkdir()
            (b.RELEASE_STATE / 'current.json').write_text('retain')
            with self.assertRaises(b.BootstrapError):
                bootstrap.apply(planned['plan_sha256'], True)
            self.assertFalse(b.STATE.exists())
            self.assertEqual((b.RELEASE_STATE / 'current.json').read_text(), 'retain')

    def test_cli_unexpected_failure_has_no_traceback_or_secret(self):
        output = io.StringIO()
        with mock.patch.object(b.Bootstrap, 'plan', side_effect=RuntimeError('private-secret')), mock.patch.object(b.sys, 'stderr', output):
            self.assertEqual(b.main(['plan']), 1)
        self.assertNotIn('private-secret', output.getvalue())
        self.assertFalse(json.loads(output.getvalue())['secrets_printed'])


class RuntimePsqlBoundaryTests(unittest.TestCase):
    # Synthetic references only: no existing configuration, database or secret.
    uri = ('postgresql://fixture%20user:p%27ass%25%2B%40%3A%2F%24%60%5C@127.0.0.1:18432/fixture%20db'
           '?sslmode=verify-full&sslrootcert=%2Fsynthetic%20tls%2Fca%27%25.pem'
           '&sslcert=%2Fsynthetic%2Fclient.pem&sslkey=%2Fsynthetic%2Fclient.key'
           '&ssl_min_protocol_version=TLSv1.2&ssl_max_protocol_version=TLSv1.3'
           '&application_name=bootstrap%20probe%2B&connect_timeout=7')
    expected = {'PGHOST': '127.0.0.1', 'PGPORT': '18432', 'PGUSER': 'fixture user',
                'PGPASSWORD': "p'ass%+@:/$\x60\\", 'PGDATABASE': 'fixture db', 'PGSSLMODE': 'verify-full',
                'PGSSLROOTCERT': "/synthetic tls/ca'%.pem", 'PGSSLCERT': '/synthetic/client.pem',
                'PGSSLKEY': '/synthetic/client.key', 'PGSSLMINPROTOCOLVERSION': 'TLSv1.2',
                'PGSSLMAXPROTOCOLVERSION': 'TLSv1.3', 'PGAPPNAME': 'bootstrap probe+', 'PGCONNECT_TIMEOUT': '7'}

    def test_runtime_destination_and_percent_decoded_values_are_explicit_not_conninfo(self):
        effects = mock.Mock()
        effects.run.return_value = (0, 'ok')
        self.assertEqual(b.Bootstrap(effects).psql('fixture db', 'SELECT 1;', runtime=self.uri), (0, 'ok'))
        args, kwargs = effects.run.call_args
        self.assertEqual(kwargs['env'], self.expected)
        self.assertEqual(kwargs['data'], b'SELECT 1;')
        self.assertNotIn(self.uri, str(args))
        self.assertNotIn(self.expected['PGPASSWORD'], str(args))
        self.assertEqual(args[0][1:], ['-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1'])
        encoded = 'postgres://fixture:p%2527@db.example.invalid/%252Fcompany?sslmode=verify-full'
        env = b.psql_environment(encoded)
        self.assertEqual((env['PGPASSWORD'], env['PGDATABASE'], env['PGPORT']), ('p%27', '%2Fcompany', '5432'))
        ipv6 = b.psql_environment('postgresql://fixture:synthetic@[::1]:18432/company?sslmode=verify-full')
        self.assertEqual((ipv6['PGHOST'], ipv6['PGPORT']), ('::1', '18432'))

    def test_runtime_parser_rejects_overrides_duplicates_controls_and_ambiguous_destinations_before_effects(self):
        base = 'postgresql://fixture:synthetic-only@db.example.invalid:18432/company?sslmode=verify-full'
        malicious_queries = ('host=other.invalid', 'hostaddr=127.0.0.2', 'port=5432', 'dbname=other',
            'user=postgres', 'password=other', 'service=other', 'options=-csearch_path%3Dother',
            'sslmode=verify-full', 'ssl%6dode=verify-full', 'sslrootcert=a&sslrootcert=b', 'unknown=value',
            'sslmode=disable', 'sslrootcert=', 'sslpassword=synthetic', 'application_name=',
            'connect_timeout=0', 'connect_timeout=-1', 'connect_timeout=1%2C2', 'connect_timeout=2147483648',
            'ssl_min_protocol_version=TLSv9', 'ssl_min_protocol_version=TLSv1.3&ssl_max_protocol_version=TLSv1.2',
            'application_name=bad%0Avalue', 'sslkey=bad%00value', 'application_name=%ff',
            'application_name=%ZZ', 'application_name=bad%1Fvalue', 'application_name=bad%7Fvalue',
            'application_name=bad%C2%85value', 'application_name', '=value')
        invalid = [base + '&' + query for query in malicious_queries]
        invalid += [base.replace('db.example.invalid', host) for host in
                    ('db.example.invalid,other.invalid', 'db.example.invalid%2Cother.invalid', '%2Fsocket')]
        invalid += [base.replace(':18432', port) for port in (':0', ':65536', ':bad', ':')]
        invalid += [base.replace('fixture:', '%00fixture:'), base.replace('synthetic-only', 'synthetic%00only'),
                    base.replace('/company?', '/company%00?'), base.replace('/company?', '/host%3Dother?'),
                    base.replace('/company?', '/postgresql%3A%2F%2Fother?'),
                    base.replace('fixture:synthetic-only@', ''), base.replace('sslmode=verify-full', 'sslmode=require'),
                    base + '#fragment', '\n' + base, ' ' + base, base.replace('company?', 'company\n?'),
                    base.replace('db.example.invalid:18432', '[::1]garbage:18432')]
        for uri in invalid:
            effects = mock.Mock()
            with self.subTest(uri_kind=invalid.index(uri)), self.assertRaises(b.BootstrapError):
                b.Bootstrap(effects).psql('company', 'SELECT 1;', runtime=uri)
            effects.run.assert_not_called()
        effects = mock.Mock()
        with self.assertRaises(b.BootstrapError):
            b.Bootstrap(effects).psql('another-database', 'SELECT 1;', runtime=base)
        effects.run.assert_not_called()
        with self.assertRaises(b.BootstrapError):
            b.Bootstrap(effects).psql('company', 'SELECT 1;', runtime='')
        effects.run.assert_not_called()

    def test_native_runtime_process_gets_no_inherited_service_options_loader_or_secret_output(self):
        inherited = {'PGHOST': 'other.invalid', 'PGPORT': '5432', 'PGUSER': 'root', 'PGPASSWORD': 'unrelated',
                     'PGDATABASE': 'other', 'PGSERVICE': 'other', 'PGSERVICEFILE': '/synthetic/service',
                     'PGOPTIONS': '-csearch_path=other', 'PGSSLMODE': 'disable', 'PGHOSTADDR': '127.0.0.2',
                     'PGPASSFILE': '/synthetic/passfile', 'LD_PRELOAD': '/synthetic/loader'}
        result = subprocess.CompletedProcess([], 0, stdout=b'ok', stderr=b'ignored synthetic stderr')
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, inherited), mock.patch.object(b.subprocess, 'run', return_value=result) as invoked, \
                mock.patch.object(b.sys, 'stdout', out), mock.patch.object(b.sys, 'stderr', err):
            b.Bootstrap().psql('fixture db', 'SELECT 1;', runtime=self.uri)
        args, kwargs = invoked.call_args
        expected = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'HOME': '/nonexistent', **self.expected}
        self.assertEqual(kwargs['env'], expected)
        self.assertNotIn('shell', kwargs)
        self.assertNotIn(self.uri, str(args))
        self.assertNotIn(self.expected['PGPASSWORD'], str(args))
        self.assertEqual(out.getvalue() + err.getvalue(), '')

    def test_runtime_process_and_parse_failures_emit_only_fixed_non_secret_diagnoses(self):
        failure = subprocess.CompletedProcess([], 1, stdout=self.uri.encode(), stderr=self.expected['PGPASSWORD'].encode())
        failures = [failure, subprocess.TimeoutExpired(['psql'], 1, output=self.uri, stderr=self.expected['PGPASSWORD'])]
        for result in failures:
            patcher = {'side_effect': result} if isinstance(result, Exception) else {'return_value': result}
            with mock.patch.object(b.subprocess, 'run', **patcher), self.assertRaises(b.BootstrapError) as caught:
                b.Bootstrap().psql('fixture db', 'SELECT 1;', runtime=self.uri)
            rendered = ''.join(traceback.format_exception(type(caught.exception), caught.exception, caught.exception.__traceback__))
            self.assertNotIn(self.uri, rendered)
            self.assertNotIn(self.expected['PGPASSWORD'], rendered)
        effects = mock.Mock()
        with self.assertRaises(b.BootstrapError) as caught:
            b.Bootstrap(effects).psql('fixture db', 'SELECT 1;', runtime=self.uri.replace(':18432', ':synthetic-private-port'))
        self.assertNotIn('synthetic-private-port', str(caught.exception))
        effects.run.assert_not_called()


class BootstrapLockBoundaryTests(unittest.TestCase):
    @contextmanager
    def lock_effects(self, *, existing=False, contents=None, unsafe=None, busy=False, replaced=False):
        # A syscall double is portable; this does not claim native flock proof.
        marker = b.LOCK_CONTENT if contents is None and existing else (contents or b'')
        info = {'st_uid': 0, 'st_mode': stat.S_IFREG | 0o600, 'st_nlink': 1,
                'st_dev': 1, 'st_ino': 2, 'st_size': len(marker)}
        info.update(unsafe or {})
        opened = SimpleNamespace(**info)
        observed = SimpleNamespace(**{**info, **({'st_ino': 3} if replaced else {})})
        flock = mock.Mock(side_effect=BlockingIOError() if busy else None)
        module = SimpleNamespace(LOCK_EX=2, LOCK_NB=4, flock=flock)
        with ExitStack() as stack:
            stack.enter_context(mock.patch.dict(b.sys.modules, {'fcntl': module}))
            stack.enter_context(mock.patch.object(b, 'secure_chain'))
            stack.enter_context(mock.patch.object(Path, 'lstat', return_value=observed))
            for name in ('O_NOFOLLOW', 'O_NONBLOCK'):
                stack.enter_context(mock.patch.object(b.os, name, getattr(os, name, 0), create=True))
            opening = stack.enter_context(mock.patch.object(b.os, 'open', side_effect=[FileExistsError(), 17] if existing else [17]))
            stack.enter_context(mock.patch.object(b.os, 'fstat', return_value=opened))
            reading = stack.enter_context(mock.patch.object(b.os, 'read', return_value=marker))
            writing = stack.enter_context(mock.patch.object(b.os, 'write', return_value=len(b.LOCK_CONTENT)))
            syncing = stack.enter_context(mock.patch.object(b.os, 'fsync'))
            closing = stack.enter_context(mock.patch.object(b.os, 'close'))
            yield SimpleNamespace(open=opening, read=reading, write=writing, fsync=syncing, close=closing, flock=flock)

    def test_lock_uses_secure_run_parent_and_writes_only_new_owned_marker(self):
        self.assertEqual(b.LOCK.as_posix(), '/run/copypaste-bootstrap-local169.lock')
        with self.lock_effects() as effects:
            with b.Bootstrap().locked():
                pass
            self.assertEqual(effects.open.call_args.args[0], b.LOCK)
            self.assertTrue(effects.open.call_args.args[1] & os.O_EXCL)
            effects.write.assert_called_once_with(17, b.LOCK_CONTENT)
            effects.read.assert_not_called()
            effects.fsync.assert_called_once_with(17)
            effects.close.assert_called_once_with(17)

    def test_only_exact_existing_owned_marker_is_reused_without_truncation(self):
        with self.lock_effects(existing=True) as effects:
            with b.Bootstrap().locked():
                pass
            self.assertEqual(effects.open.call_count, 2)
            self.assertFalse(effects.open.call_args.args[1] & (os.O_TRUNC | os.O_CREAT))
            effects.read.assert_called_once_with(17, len(b.LOCK_CONTENT) + 1)
            effects.write.assert_not_called()
            effects.close.assert_called_once_with(17)
        for contents in (b'', b'unknown-root-lock', b.LOCK_CONTENT + b'unknown-tail'):
            with self.subTest(contents_length=len(contents)), self.lock_effects(existing=True, contents=contents) as effects:
                with self.assertRaises(b.BootstrapError):
                    with b.Bootstrap().locked():
                        self.fail('An unknown lock was adopted.')
                effects.write.assert_not_called()
                effects.close.assert_called_once_with(17)

    def test_concurrent_owner_and_changed_inode_or_unsafe_lock_are_refused(self):
        with self.lock_effects(existing=True, busy=True) as effects:
            with self.assertRaises(b.BootstrapError):
                with b.Bootstrap().locked():
                    self.fail('A concurrent lock was adopted.')
            effects.read.assert_not_called()
            effects.write.assert_not_called()
            effects.close.assert_called_once_with(17)
        for unsafe in ({'st_uid': 1000}, {'st_mode': stat.S_IFREG | 0o644}, {'st_nlink': 2},
                       {'st_mode': stat.S_IFIFO | 0o600}, {'st_mode': stat.S_IFLNK | 0o600}):
            with self.subTest(unsafe=unsafe), self.lock_effects(existing=True, unsafe=unsafe) as effects:
                with self.assertRaises(b.BootstrapError):
                    with b.Bootstrap().locked():
                        self.fail('An unsafe lock was adopted.')
                effects.flock.assert_not_called()
                effects.write.assert_not_called()
                effects.close.assert_called_once_with(17)
        with self.lock_effects(existing=True, replaced=True) as effects:
            with self.assertRaises(b.BootstrapError):
                with b.Bootstrap().locked():
                    self.fail('A replaced lock was adopted.')
            effects.flock.assert_not_called()
            effects.close.assert_called_once_with(17)

    def test_writable_symlinked_or_nonroot_ancestors_still_fail_before_lock_open(self):
        lock = Path.cwd() / 'synthetic-run' / b.LOCK.name
        root = Path(lock.anchor)
        for ancestor, mode, uid in ((lock.parent, stat.S_IFDIR | 0o1777, 0),
                                    (root, stat.S_IFDIR | 0o777, 0),
                                    (lock.parent, stat.S_IFLNK | 0o755, 0),
                                    (lock.parent, stat.S_IFDIR | 0o755, 1000)):
            def info(path):
                return SimpleNamespace(st_mode=mode if path == ancestor else stat.S_IFDIR | 0o755,
                                       st_uid=uid if path == ancestor else 0)
            with self.subTest(ancestor=ancestor, mode=mode, uid=uid), \
                    mock.patch.dict(b.sys.modules, {'fcntl': SimpleNamespace()}), mock.patch.object(b, 'LOCK', lock), \
                    mock.patch.object(Path, 'exists', return_value=True), mock.patch.object(Path, 'lstat', info), \
                    mock.patch.object(b.os, 'open') as opening, mock.patch.object(b.os, 'chmod') as chmod:
                with self.assertRaises(b.BootstrapError):
                    with b.Bootstrap().locked():
                        self.fail('An unsafe ancestor was ignored.')
                opening.assert_not_called()
                chmod.assert_not_called()
        with mock.patch.object(Path, 'exists', return_value=True), \
                mock.patch.object(Path, 'lstat', return_value=SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_uid=0)):
            SECURE_CHAIN(lock)


class IntranetBootstrapTests(unittest.TestCase):
    def test_explicit_http_configuration_has_no_tls_and_dedicated_loopback_scram(self):
        files = b.configurations(PRIVATE, intranet_http=True)
        descriptor = json.loads(files['deployment.json'])
        self.assertEqual(descriptor, {'format': 1, 'units': list(b.APP_UNITS), 'hostname': b.PUBLIC_IP,
            'listen_address': b.PUBLIC_IP, 'transport': 'intranet-http', 'http_port': 18480, 'api_port': 18440})
        api = dict(line.split('=', 1) for line in files['api.env'].decode().splitlines())
        self.assertEqual((api['CP_ENV'], api['CP_PUBLIC_ORIGIN'], api['CP_HTTP_ADDR']),
                         ('intranet', 'http://192.168.196.204:18480', '127.0.0.1:18440'))
        self.assertEqual(api['CP_ALLOWED_ORIGINS'], api['CP_PUBLIC_ORIGIN'])
        migration = dict(line.split('=', 1) for line in files['migration.env'].decode().splitlines())
        self.assertEqual(migration['CP_ENV'], 'intranet')
        env = b.psql_environment(migration['CP_MIGRATION_DATABASE_URL'], allow_intranet=True)
        self.assertEqual((env['PGHOST'], env['PGPORT'], env['PGUSER'], env['PGDATABASE'], env['PGSSLMODE']),
                         ('127.0.0.1', '18432', 'copypaste_migrator', 'copypaste', 'disable'))
        self.assertFalse(any(key.startswith('PGSSL') and key != 'PGSSLMODE' for key in env))
        self.assertIn(b'ssl = off', b.postgres_config(intranet_http=True))
        self.assertNotIn(b'ssl_cert', b.postgres_config(intranet_http=True))
        self.assertNotIn(str(b.TLS).encode(), b.db_unit(intranet_http=True))
        self.assertIn('hostnossl copypaste copypaste_app 127.0.0.1/32 scram-sha-256', b.hba(intranet_http=True).decode())
        self.assertNotIn('hostssl ', b.hba(intranet_http=True).decode())

    def test_http_plan_ignores_unowned_tls_and_only_inventories_http_port(self):
        with isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
            b.TLS.mkdir()
            marker = b.TLS / 'unrelated'
            marker.write_text('unchanged')
            plan = b.Bootstrap(InventoryEffects(), intranet_http=True).plan()
            self.assertEqual(plan['transport'], 'intranet-http')
            self.assertNotIn(str(b.TLS), plan['targets'])
            self.assertEqual(marker.read_text(), 'unchanged')
            self.assertFalse(b.STATE.exists())
        with isolated_paths(), mock.patch.object(b.Bootstrap, 'prerequisites', return_value={}):
            effects = InventoryEffects(listening='LISTEN 0 128 192.168.196.204:18480 0.0.0.0:*\n')
            with self.assertRaises(b.BootstrapError):
                b.Bootstrap(effects, intranet_http=True).plan()

    def test_http_apply_and_replay_create_zero_tls_and_do_not_chmod_existing_paths(self):
        with fake_apply() as (bootstrap, effects):
            bootstrap.intranet_http = True
            b.TLS.mkdir()
            keep = b.TLS / 'unrelated'
            keep.write_bytes(b'keep existing TLS untouched')
            original_chmod = b.os.chmod
            existed = {path for path in (b.TLS, b.TLS.parent, b.DB.parent, b.CONFIG.parent.parent, b.UNIT.parent) if path.exists()}
            chmodded = []
            def chmod(path, mode, *args, **kwargs):
                self.assertNotIn(Path(path), existed)
                chmodded.append(Path(path))
                return original_chmod(path, mode, *args, **kwargs)
            with mock.patch.object(b.os, 'chmod', side_effect=chmod), \
                    mock.patch.object(bootstrap, 'certificates', side_effect=AssertionError('HTTP must not create TLS')), \
                    mock.patch.object(bootstrap, 'probe_service_tls', side_effect=AssertionError('HTTP must not probe TLS')):
                plan = bootstrap.plan()
                result = bootstrap.apply(plan['plan_sha256'], True)
                self.assertEqual(result['transport'], 'intranet-http')
                self.assertNotIn('public_ca_path', result)
                receipt = json.loads((b.STATE / 'receipt.json').read_bytes())
                self.assertEqual(receipt['transport'], 'intranet-http')
                self.assertNotIn(str(b.TLS), receipt['directories'])
                self.assertFalse(any(str(b.TLS) in path for path in receipt['files']))
                replay = bootstrap.plan()
                bootstrap.apply(replay['plan_sha256'], True)
            self.assertEqual(keep.read_bytes(), b'keep existing TLS untouched')
            self.assertEqual(set(b.TLS.iterdir()), {keep})
            self.assertFalse(any(args[0] == '/usr/bin/openssl' for args, _ in effects.calls))
            self.assertFalse(any(args[0] == '/usr/sbin/runuser' and '/usr/bin/test' in args for args, _ in effects.calls))
            with mock.patch.object(b, 'ALLOW_WRITABLE_FILESYSTEM_ROOT', True), self.assertRaises(b.BootstrapError):
                bootstrap.plan()
            bootstrap.intranet_http = False
            with self.assertRaises(b.BootstrapError):
                bootstrap.plan()

    def test_no_tls_database_transport_requires_explicit_flag_and_loopback(self):
        uri = b.connection('copypaste_app', PRIVATE['app'], intranet_http=True)
        with self.assertRaises(b.BootstrapError):
            b.psql_environment(uri)
        for bad in (uri.replace('127.0.0.1', '192.168.196.204'), uri + '&sslrootcert=%2Fsynthetic',
                    uri + '&host=127.0.0.2', uri.replace('sslmode=disable', 'sslmode=verify-full')):
            with self.assertRaises(b.BootstrapError):
                b.psql_environment(bad, allow_intranet=True)

    def test_root777_exception_is_explicit_exact_and_never_applies_to_descendants(self):
        target = Path.cwd() / 'synthetic-opt' / 'tool'
        root = Path(target.anchor)
        def info(path):
            return SimpleNamespace(st_uid=0, st_mode=stat.S_IFDIR | (0o777 if path == root else 0o755))
        with mock.patch.object(Path, 'exists', return_value=True), mock.patch.object(Path, 'lstat', info):
            with mock.patch.object(b, 'ALLOW_WRITABLE_FILESYSTEM_ROOT', False), self.assertRaises(b.BootstrapError):
                SECURE_CHAIN(target)
            with mock.patch.object(b, 'ALLOW_WRITABLE_FILESYSTEM_ROOT', True):
                SECURE_CHAIN(target)
        for bad, mode, uid in ((target.parent, stat.S_IFDIR | 0o777, 0), (root, stat.S_IFDIR | 0o1777, 0),
                               (root, stat.S_IFDIR | 0o777, 1000), (root, stat.S_IFLNK | 0o777, 0)):
            def bad_info(path):
                return SimpleNamespace(st_uid=uid if path == bad else 0,
                                       st_mode=mode if path == bad else stat.S_IFDIR | 0o755)
            with mock.patch.object(b, 'ALLOW_WRITABLE_FILESYSTEM_ROOT', True), \
                    mock.patch.object(Path, 'exists', return_value=True), mock.patch.object(Path, 'lstat', bad_info), \
                    self.assertRaises(b.BootstrapError):
                SECURE_CHAIN(target)


class NativePostgresPrefixTests(unittest.TestCase):
    def test_service_copy_prefix_is_explicit_and_policy_bound(self):
        original = b.PG
        try:
            with mock.patch.object(b.Bootstrap, 'plan', return_value={'status': 'synthetic'}), mock.patch('sys.stdout', io.StringIO()):
                self.assertEqual(b.main(['plan', '--intranet-http', '--postgres-prefix', '/opt/copypaste/tools/pgsql18.6-http2']), 0)
            self.assertEqual(b.PG, Path('/opt/copypaste/tools/pgsql18.6-http2'))
            self.assertEqual(b.Bootstrap(intranet_http=True).policy()['postgres_prefix'], str(b.PG))
            self.assertIn(b.PG.as_posix().encode(), b.db_unit(intranet_http=True))
            with mock.patch('sys.stderr', io.StringIO()), self.assertRaises(SystemExit):
                b.main(['plan', '--postgres-prefix', '/tmp/unreviewed'])
        finally:
            b.PG = original


if __name__ == '__main__':
    unittest.main()
