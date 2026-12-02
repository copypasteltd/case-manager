"""Portable pure fixtures: temporary trees and fake controller/process effects only."""
from contextlib import ExitStack, contextmanager, redirect_stdout
from copy import deepcopy
import io
from pathlib import Path
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import owned_deploy181 as deploy
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy/release'))
import bundle
import catalog


def put(root, name, raw):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def row(name, raw):
    return {'path': name, 'bytes': len(raw), 'sha256': deploy.sha(raw), 'mode': 365 if name.startswith('bin/') else 292}


class FakeCoordinator:
    def __init__(self, fixture):
        self.f = fixture
        self.p = SimpleNamespace(**{name: fixture.root / name for name in ('root', 'config_root', 'state', 'tools', 'units')},
                                 nginx=fixture.root / 'site.conf')
        for path in (self.p.root / 'releases', self.p.root / 'assets', self.p.config_root / 'configurations',
                     self.p.state, self.p.tools, self.p.units):
            path.mkdir(parents=True, exist_ok=True)
        self.calls, self.pending, self.fail, self.drift = [], False, None, None
        self.strict = False
        self.effects = SimpleNamespace(schema=lambda env: deepcopy(fixture.schema), run=self.run)

    def check_path(self, *args):
        pass

    def configuration(self, name):
        path = self.p.config_root / 'configurations' / name
        files = {file.name: file.read_bytes() for file in path.iterdir()}
        return {**self.f.config, 'configuration_id': name, 'configuration_sha256': deploy.configuration_hash(files)}, {'private': 'sentinel-secret'}

    def current(self):
        return {'release_id': self.f.args.expected_current, 'manifest_sha256': self.f.old_sha,
                **self.configuration(self.f.args.expected_configuration)[0], 'schema': self.f.schema}

    def status(self):
        return {'committed_release_id': self.f.args.expected_current, 'configuration_id': self.f.args.expected_configuration,
                'pending_operation': {'operation_id': 'a' * 32} if self.pending else None,
                'maintenance_closed': self.pending, 'pointers_match_committed': True}

    def staged(self, identity, expected):
        return self.p.root / 'releases' / identity, self.f.old if expected == self.f.old_sha else self.f.incoming

    def run(self, argv, *args, **kwargs):
        assert argv[:2] == ['/usr/bin/systemctl', 'show']
        keys = [flag.removeprefix('--property=') for flag in argv[4:]]
        values = ('loaded', 'active', 'running', 'enabled', str(self.p.units / argv[2]), '', 'no', '', '')
        return ''.join(key + '=' + value + '\n' for key, value in zip(keys, values))

    @contextmanager
    def locked(self):
        self.calls.append('lock')
        if self.drift:
            self.drift()
        yield

    def stage(self, archive, expected):
        self.calls.append('stage')
        (self.p.root / 'releases' / ('r-' + expected[:24])).mkdir()
        if self.fail == 'stage':
            raise RuntimeError('sentinel-secret partial-stage')

    def activate(self, *args):
        self.calls.append(('activate', args))
        if self.fail:
            self.pending = self.fail != 'rolled-back'
            raise RuntimeError('sentinel-secret original-coordinator-outcome')
        return {'state': 'committed', 'release_id': args[0], 'operation_id': 'a' * 32}


class OwnedDeployTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.schema = [{'name': str(n).zfill(4) + '_fixture.sql', 'sha256': 'b' * 64} for n in range(1, 138)]
        self.config = {'hostname': '192.168.196.204', 'listen_address': '192.168.196.204', 'transport': 'intranet-http',
                       'http_port': 18480, 'api_port': 18440, 'database_identity_sha256': 'd' * 64, 'units': list(deploy.UNITS)}
        data = {name: b'fixture' for name in ('bin/platform', 'bin/agent-native', 'bin/status-bridge', 'web/index.html',
                'runtime/app/agent-runtime/dist/worker.js', 'metadata/runtime.json')}
        data.update({'systemd/' + catalog.unit(name): name.encode() for name in deploy.UNITS})
        self.old = {'format': 1, 'target': 'linux-amd64', 'source': {'base_commit': 'a' * 40,
                    'inputs_sha256': 'c' * 64, 'working_tree_dirty': True}, 'schema': self.schema,
                    'files': [row(name, data[name]) for name in sorted(data)]}
        self.old_sha = deploy.sha(deploy.canonical(self.old))
        self.args = SimpleNamespace(expected_current='r-' + self.old_sha[:24], expected_configuration=deploy.CURRENT_CONFIGURATION,
                    new_configuration=deploy.NEW_CONFIGURATION, installed_tools_dir=str(deploy.TOOLS_DIR), archive=self.root / 'incoming.tar.gz')
        self.co = FakeCoordinator(self)
        old_root = self.co.p.root / 'releases' / self.args.expected_current
        for name, raw in data.items():
            put(old_root, name, raw)
        put(old_root, 'release.json', deploy.canonical(self.old))
        for name in deploy.UNITS:
            put(self.co.p.units, catalog.unit(name), name.encode())
        sources = [{'path': name, 'bytes': 1, 'sha256': 'e' * 64} for name in deploy.COMPATIBILITY_SOURCES]
        selected = {item['path']: item for item in self.old['files']}
        self.policy = {'format': 1, 'kind': 'exact177-unit-compatibility181', 'legacy_manifest_sha256': self.old_sha,
            'legacy_release_id': self.args.expected_current, 'selected_units': [selected['systemd/' + catalog.unit(n)] for n in deploy.UNITS],
            'prior_manifest_sha256': deploy.PRIOR_MANIFEST, 'helper_policy': deploy.HELPER_POLICY, 'compatibility_sources': sources,
            'assembler_source_sha256': 'e' * 64, 'production_application_outputs': 'exact180-unchanged', 'compiled_this_attempt': False}
        data[deploy.COMPATIBILITY] = deploy.canonical(self.policy)
        self.incoming = {**self.old, 'files': [row(name, data[name]) for name in sorted(data)]}
        self.package_data = data
        self.archive()
        self.original_config = {'api.env': ('# private\r\nCP_RELEASE_ID=' + self.args.expected_current +
             '\r\nCP_CONFIGURATION_ID=' + deploy.CURRENT_CONFIGURATION + '\nCP_MFA_KEY=sentinel-secret').encode(),
             'deployment.json': b'{}\n', 'migration.env': b'CP_ENV=intranet\n', 'notification.env': b'CP_ENV=intranet\n',
             'subscription.env': b'CP_ENV=intranet\r\n', 'report-export.env': b'CP_ENV=intranet\n',
             'telegram-ingress.json': b'{}\n'}
        for name, raw in self.original_config.items():
            put(self.co.p.config_root / 'configurations' / deploy.CURRENT_CONFIGURATION, name, raw)
        self.args.expected_configuration_sha256 = deploy.configuration_hash(self.original_config)
        self.co.p.nginx.write_bytes(catalog.nginx_http_site(self.config).encode('utf-8'))
        pins = {name: deploy.sha(name.encode()) for name in deploy.TOOL_PINS}
        for name in pins:
            put(self.co.p.tools, name, name.encode())
        psql = put(self.root, 'psql', b'fixed-launcher')
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.multiple(deploy, LEGACY_MANIFEST=self.old_sha,
            CURRENT_CONFIGURATION_SHA256=self.args.expected_configuration_sha256, TOOL_PINS=pins, PSQL=psql, PSQL_SHA256=deploy.sha(b'fixed-launcher')))

    def archive(self, mutate=None):
        raw = deploy.canonical(self.incoming)
        self.args.manifest_sha256 = deploy.sha(raw)
        values = {**self.package_data, 'release.json': raw}
        with tarfile.open(self.args.archive, 'w:gz', format=tarfile.USTAR_FORMAT) as target:
            for name, value in values.items():
                member = tarfile.TarInfo(name)
                member.size, member.mode = len(value), 365 if name.startswith('bin/') else 292
                if mutate:
                    mutate(member)
                target.addfile(member, io.BytesIO(value))
        self.args.archive_sha256 = deploy.file_sha(self.args.archive)

    def plan(self):
        return deploy.build_plan(self.args, self.co, bundle, catalog)

    def test_plan_zero_write_no_lock_and_stable_hash(self):
        original_open = deploy.os.open
        def read_only_open(path, flags, mode=0o777, **kwargs):
            if flags & (deploy.os.O_WRONLY | deploy.os.O_RDWR | deploy.os.O_CREAT | deploy.os.O_TRUNC | deploy.os.O_APPEND):
                raise AssertionError('plan-open-write')
            return original_open(path, flags, mode, **kwargs)
        with ExitStack() as stack:
            for name in ('mkdir', 'write_bytes', 'write_text', 'chmod', 'unlink', 'rename', 'replace'):
                stack.enter_context(patch.object(Path, name, side_effect=AssertionError('plan-write')))
            stack.enter_context(patch.object(deploy.os, 'open', side_effect=read_only_open))
            stack.enter_context(patch.object(deploy.os, 'chmod', side_effect=AssertionError('plan-chmod')))
            result = self.plan()
            self.assertEqual(result, self.plan())
        self.assertEqual(self.co.calls, [])
        self.assertIs(result['observation_enabled'], False)
        claimed = result.pop('plan_sha256')
        self.assertEqual(claimed, deploy.sha(deploy.canonical(result)))
        text = deploy.canonical(result).decode()
        for secret in ('sentinel-secret', 'CP_MFA_KEY', 'MainPID'):
            self.assertNotIn(secret, text)

    def test_unit_config_tool_site_archive_hash_near_misses(self):
        paths = [self.co.p.units / catalog.unit('api'), self.co.p.tools / 'controller.py', self.co.p.nginx,
                 self.co.p.config_root / 'configurations' / deploy.CURRENT_CONFIGURATION / 'api.env', self.args.archive]
        for path in paths:
            with self.subTest(path=path.name):
                raw = path.read_bytes()
                path.write_bytes(raw + b'X')
                with self.assertRaises(Exception):
                    self.plan()
                path.write_bytes(raw)

    def test_noncanonical_or_wrong_mode_archive_refused(self):
        self.archive(lambda member: setattr(member, 'mode', 0o600))
        with self.assertRaises(deploy.DeployError):
            self.plan()

    def test_safe_clone_preserves_other_bytes_and_source(self):
        identity = 'r-' + self.args.manifest_sha256[:24]
        cloned, facts = deploy.clone_preview(self.args, self.co, identity)
        deploy.clone_configuration(self.args, self.co, identity, facts)
        for name, raw in self.original_config.items():
            self.assertEqual((self.co.p.config_root / 'configurations' / deploy.CURRENT_CONFIGURATION / name).read_bytes(), raw)
            self.assertEqual((self.co.p.config_root / 'configurations' / deploy.NEW_CONFIGURATION / name).read_bytes(), cloned[name])
        self.assertEqual(cloned['migration.env'], self.original_config['migration.env'])
        self.assertIn(b'CP_MFA_KEY=sentinel-secret', cloned['api.env'])
        with self.assertRaises(FileExistsError):
            deploy.clone_configuration(self.args, self.co, identity, facts)

    def test_observation_absent_or_exact_false_only(self):
        for name in sorted(key for key in self.original_config if key.endswith('.env')):
            path = self.co.p.config_root / 'configurations' / deploy.CURRENT_CONFIGURATION / name
            original = path.read_bytes()
            for setting in (None, b'false', b'true', b'False', b'', b' false', b'false ',
                            b'false\nCP_OBSERVABILITY_ENABLED=false'):
                with self.subTest(environment=name, setting=setting):
                    raw = original if setting is None else original + b'\nCP_OBSERVABILITY_ENABLED=' + setting + b'\n'
                    path.write_bytes(raw)
                    files = {**self.original_config, name: raw}
                    self.args.expected_configuration_sha256 = deploy.configuration_hash(files)
                    with patch.object(deploy, 'CURRENT_CONFIGURATION_SHA256', self.args.expected_configuration_sha256):
                        if setting not in (None, b'false'):
                            with self.assertRaisesRegex(deploy.DeployError, '^observation-enabled-refused$'):
                                self.plan()
                        else:
                            result = self.plan()
                            self.assertIs(result['observation_enabled'], False)
                            cloned, _ = deploy.clone_preview(self.args, self.co, result['release_id'])
                            self.assertEqual(cloned[name], deploy.rewrite_api(raw, self.args.expected_current,
                                deploy.CURRENT_CONFIGURATION, result['release_id'], deploy.NEW_CONFIGURATION)
                                if name == 'api.env' else raw)
                    self.assertEqual(path.read_bytes(), raw)
            path.write_bytes(original)
        self.args.expected_configuration_sha256 = deploy.configuration_hash(self.original_config)
        self.assertEqual(self.co.calls, [])

    def test_duplicate_or_missing_identity_refused(self):
        raw = self.original_config['api.env']
        for value in (raw + b'\nCP_RELEASE_ID=duplicate', raw.replace(b'CP_CONFIGURATION_ID', b'CP_OTHER')):
            with self.assertRaises(deploy.DeployError):
                deploy.rewrite_api(value, self.args.expected_current, self.args.expected_configuration, 'r-' + 'f' * 24, 'new-config')

    def test_new_target_and_current_drift_refuse_before_effects(self):
        target = self.co.p.config_root / 'configurations' / deploy.NEW_CONFIGURATION
        target.mkdir()
        with self.assertRaises(deploy.DeployError):
            self.plan()
        target.rmdir()
        self.args.new_configuration = 'local-server-182'
        with self.assertRaisesRegex(deploy.DeployError, '^new-configuration-refused$'):
            self.plan()
        self.args.new_configuration = deploy.NEW_CONFIGURATION
        current = self.co.current()
        with patch.object(self.co, 'current', return_value={**current, 'manifest_sha256': 'f' * 64}):
            with self.assertRaisesRegex(deploy.DeployError, '^committed-record-differs$'):
                self.plan()
        self.args.expected_current = 'r-' + 'f' * 24
        with self.assertRaises(deploy.DeployError):
            self.plan()
        self.assertEqual(self.co.calls, [])

    def test_apply_only_matching_plan_and_no_migration(self):
        self.args.plan_sha256 = '0' * 64
        with self.assertRaises(deploy.DeployError):
            deploy.apply(self.args, self.co, bundle, catalog)
        self.assertEqual(self.co.calls, [])
        self.args.plan_sha256 = self.plan()['plan_sha256']
        result = deploy.apply(self.args, self.co, bundle, catalog)
        self.assertEqual(result['state'], 'committed')
        self.assertEqual(self.co.calls[-1], ('activate', ('r-' + self.args.manifest_sha256[:24], self.args.manifest_sha256,
                          deploy.NEW_CONFIGURATION, self.args.expected_current, False)))

    def test_locked_drift_stops_before_stage(self):
        self.args.plan_sha256 = self.plan()['plan_sha256']
        self.co.drift = lambda: self.co.p.nginx.write_bytes(b'drift')
        self.assertEqual(deploy.apply(self.args, self.co, bundle, catalog)['state'], 'incomplete')
        self.assertEqual(self.co.calls, ['lock'])

    def test_partial_unknown_retained_and_never_replayed(self):
        self.args.plan_sha256 = self.plan()['plan_sha256']
        self.co.fail = 'stage'
        result = deploy.apply(self.args, self.co, bundle, catalog)
        self.assertEqual(result['phase'], 'stage-started')
        self.assertFalse(result['automatic_retry'])
        self.assertTrue((self.co.p.root / 'releases' / ('r-' + self.args.manifest_sha256[:24])).exists())
        with self.assertRaises(deploy.DeployError):
            deploy.apply(self.args, self.co, bundle, catalog)
        self.assertEqual(self.co.calls, ['lock', 'stage'])
        self.assertNotIn('sentinel-secret', deploy.canonical(result).decode())

    def test_rollback_belongs_only_original_coordinator(self):
        self.args.plan_sha256 = self.plan()['plan_sha256']
        self.co.fail = 'rolled-back'
        result = deploy.apply(self.args, self.co, bundle, catalog)
        self.assertEqual(result['state'], 'incomplete')
        self.assertFalse(result['status']['pending'])
        self.assertEqual(len([call for call in self.co.calls if isinstance(call, tuple)]), 1)
        self.assertTrue((self.co.p.config_root / 'configurations' / deploy.NEW_CONFIGURATION).is_dir())

    def test_public_failure_never_echoes_private_exception(self):
        flags = ['plan']
        for name in ('archive', 'archive-sha256', 'manifest-sha256', 'expected-current', 'expected-configuration',
                     'expected-configuration-sha256', 'new-configuration', 'installed-tools-dir'):
            flags.extend(['--' + name, str(getattr(self.args, name.replace('-', '_')))])
        output = io.StringIO()
        with patch.object(deploy, 'load_installed', side_effect=RuntimeError('sentinel-secret')), redirect_stdout(output):
            self.assertEqual(deploy.main(flags), 1)
        self.assertNotIn('sentinel-secret', output.getvalue())


if __name__ == '__main__':
    unittest.main()
