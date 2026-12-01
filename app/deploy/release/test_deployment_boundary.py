"""Release boundary regressions. Process doubles do not prove native confinement."""
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import traceback
import unittest
from unittest.mock import Mock, patch

from broker_service import managed_broker_command
from bundle import ReleaseError, canonical, file_sha
import catalog
from controller import NativeEffects, NativePointers, atomic_json, database_identity, psql_environment
from test_native_release import Fixture


class EndpointReleaseTests(Fixture):
    endpoint = {'hostname': '192.168.196.204', 'listen_address': '192.168.196.204',
                'https_port': 18443, 'api_port': 18440, 'http_port': None}

    def private_configuration(self, name='cfg-private'):
        root = self.configuration(name, units=('api', 'notification', 'subscription', 'report-export'))
        (root / 'deployment.json').write_bytes(canonical({'format': 1,
            'units': ['api', 'notification', 'subscription', 'report-export'], **self.endpoint}))
        path = root / 'api.env'
        path.write_text(path.read_text().replace('127.0.0.1:8080', '127.0.0.1:18440')
                        .replace('https://case.example.invalid', 'https://192.168.196.204:18443') +
                        'CP_STORAGE_DRIVER=disabled\nCP_DOWNLOAD_PROVIDERS=disabled\n'
                        'CP_AGENT_FILE_PROVIDERS=disabled\nCP_AGENT_DRAFT_DRIVER=disabled\n'
                        'CP_MULTIPART_CLEANUP_PROVIDERS=disabled\nCP_ORIGINAL_CLEANUP_PROVIDERS=disabled\n')
        return root

    def test_private_ip_site_and_configuration_preserve_https_without_occupying_existing_ports(self):
        self.private_configuration()
        config, _ = self.coordinator.configuration('cfg-private')
        self.assertEqual(config['api_port'], 18440)
        site = catalog.nginx_site(config)
        self.assertIn('listen 192.168.196.204:18443 ssl;', site)
        self.assertIn('proxy_pass http://127.0.0.1:18440;', site)
        self.assertIn('proxy_set_header Host $http_host;', site)
        self.assertIn('ssl_protocols TLSv1.2 TLSv1.3;', site)
        self.assertIn('ssl_certificate /etc/ssl/copypaste/fullchain.pem;', site)
        self.assertIn('return 503', site)
        self.assertNotIn('listen 80;', site)
        self.assertNotIn('listen 443', site)
        self.assertNotIn('return 308', site)
        self.assertEqual(config['units'], ['api', 'notification', 'subscription', 'report-export'])

    def test_legacy_default_origin_and_listener_are_unchanged(self):
        default = catalog.nginx_site('case.example.invalid')
        self.assertTrue(default.startswith('# Reviewed CopyPaste TLS site; global nginx.conf must include conf.d/*.conf.\n'
            'server {\n    listen 80;\n    server_name case.example.invalid;\n'
            '    return 308 https://case.example.invalid$request_uri;\n}\nserver {\n    listen 443 ssl;\n'))
        self.assertIn('proxy_pass http://127.0.0.1:8080;', default)
        self.assertIn('proxy_set_header Host $host;', default)
        self.assertEqual(default, catalog.nginx_site({'hostname': 'case.example.invalid'}))

    def test_explicit_listener_or_high_tls_port_does_not_add_an_http_listener(self):
        self.assertNotIn('return 308', catalog.nginx_site({'hostname': 'case.example.invalid', 'https_port': 18443}))
        self.assertNotIn('listen 80;', catalog.nginx_site({'hostname': 'case.example.invalid', 'listen_address': '192.168.196.204'}))
        site = catalog.nginx_site({**self.endpoint, 'http_port': 18442})
        self.assertIn('listen 192.168.196.204:18442;', site)
        self.assertIn('return 308 https://192.168.196.204:18443$request_uri;', site)

    def test_port_origin_and_listener_changes_are_configuration_bound(self):
        root = self.private_configuration()
        first, _ = self.coordinator.configuration('cfg-private')
        descriptor = json.loads((root / 'deployment.json').read_bytes())
        descriptor['listen_address'] = '192.168.196.205'
        (root / 'deployment.json').write_bytes(canonical(descriptor))
        second, _ = self.coordinator.configuration('cfg-private')
        self.assertNotEqual(first['configuration_sha256'], second['configuration_sha256'])
        self.assertNotEqual(catalog.nginx_site(first), catalog.nginx_site(second))
        api = root / 'api.env'
        good = api.read_text()
        for invalid in (good.replace(':18440', ':8080'), good.replace(':18443', ''),
                        good.replace('https://', 'http://'), good.replace('127.0.0.1:18440', '0.0.0.0:18440')):
            api.write_text(invalid)
            with self.assertRaises(ReleaseError):
                self.coordinator.configuration('cfg-private')
        api.write_text(good)

    def test_injected_address_and_ambiguous_or_privileged_ports_are_rejected(self):
        for change in ({'hostname': '192.168.001.204'}, {'hostname': '192.168.196.204;include /tmp/x'},
                       {'hostname': 'https://case.example.invalid'}, {'hostname': '0.0.0.0'},
                       {'hostname': '::1'}, {'listen_address': '0.0.0.0'}, {'listen_address': '*'},
                       {'listen_address': '192.168.196.204:18443'}, {'https_port': True}, {'https_port': '18443'},
                       {'https_port': 22}, {'https_port': 65536}, {'api_port': 18443}, {'http_port': 18443}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                catalog.deployment_endpoint({**self.endpoint, **change})

    def test_configuration_schema_still_rejects_unknown_keys(self):
        root = self.private_configuration()
        path = root / 'deployment.json'
        value = json.loads(path.read_bytes())
        value['disable_https'] = True
        path.write_bytes(canonical(value))
        with self.assertRaises(ReleaseError):
            self.coordinator.configuration('cfg-private')

    def test_health_reads_the_selected_loopback_port_and_checks_each_unit(self):
        calls, opened = [], []
        class Response:
            status = 200
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return None
            def read(self, size):
                return b'{"status":"ready"}'
        class Opener:
            def open(self, url, timeout):
                opened.append(url)
                return Response()
        effect = NativeEffects()
        effect.run = lambda command: calls.append(command)
        with patch('controller.build_opener', return_value=Opener()):
            effect.healthy(['api', 'notification'], self.endpoint)
        self.assertEqual(opened, ['http://127.0.0.1:18440/health/ready'])
        self.assertEqual([call[-1] for call in calls], [catalog.unit('api'), catalog.unit('notification')])


class TemplateReleaseTests(Fixture):
    def test_template_uses_its_own_fixed_identity_and_provider_purposes(self):
        root = self.configuration('cfg-template', units=('api', 'project-template'))
        env = root / 'project-template.env'
        allowed = (env.read_text() + 'CP_STORAGE_DRIVER=oss\nCP_PROJECT_TEMPLATE_DRAFT_DRIVER=oss\n'
                   'CP_OSS_ENDPOINT=https://fixture.oss.invalid\nCP_OSS_REGION=fixture\nCP_OSS_BUCKET=fixture\n'
                   'CP_OSS_UPLOAD_SIGNER_ACCESS_KEY_ID=synthetic\nCP_OSS_UPLOAD_INSPECTOR_ACCESS_KEY_SECRET=synthetic\n'
                   'CP_OSS_PROJECT_TEMPLATE_DRAFT_WRITER_ACCESS_KEY_SECRET=synthetic\n')
        env.write_text(allowed)
        checked, _ = self.coordinator.configuration('cfg-template')
        self.assertIn('project-template', checked['units'])
        unit = catalog.render('project-template')
        self.assertIn('User=copypaste-template', unit)
        self.assertIn('worker-project-template', unit)
        self.assertIn('/active/project-template.env', unit)
        for key in ('CP_AGENT_DRAFT_DRIVER', 'CP_AGENT_OPENAI_API_KEY', 'CP_OSS_AGENT_DRAFT_WRITER_ACCESS_KEY_SECRET',
                    'CP_OSS_ORIGINAL_CLEANER_ACCESS_KEY_SECRET', 'CP_CURSOR_KEY'):
            env.write_text(allowed + key + '=synthetic\n')
            with self.subTest(key=key), self.assertRaises(ReleaseError):
                self.coordinator.configuration('cfg-template')
        env.write_text(allowed.replace('CP_PROJECT_TEMPLATE_DRAFT_DRIVER=oss', 'CP_PROJECT_TEMPLATE_DRAFT_DRIVER=r2'))
        with self.assertRaises(ReleaseError):
            self.coordinator.configuration('cfg-template')


class NativePreflightTests(Fixture):
    def test_pg14_is_rejected_before_schema_detection_or_migration(self):
        effect, calls = NativeEffects(), []
        def run(command, env):
            calls.append(command)
            return '140020\n'
        effect.run = run
        with self.assertRaisesRegex(ReleaseError, 'PostgreSQL18'):
            effect.schema({'CP_MIGRATION_DATABASE_URL': 'postgresql://migrator@db.invalid/company?sslmode=verify-full'})
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][-1], 'SHOW server_version_num')

    def test_ip_san_and_expiry_checks_are_explicit_without_insecure_tls_flags(self):
        root = self.private_site()
        calls = []
        effect = NativeEffects()
        def run(command):
            calls.append(command)
            if '-startdate' in command:
                return 'notBefore=Jan  1 00:00:00 2000 GMT\nnotAfter=Jan  1 00:00:00 2100 GMT\n'
            return 'IP 192.168.196.204 does match certificate\n' if '-checkip' in command else ''
        effect.run = run
        with patch('controller.secure'), patch.object(Path, 'is_file', return_value=True):
            effect.preflight(root, {'units': [], **EndpointReleaseTests.endpoint}, self.paths)
        self.assertIn(['/usr/bin/openssl', 'x509', '-in', '/etc/ssl/copypaste/fullchain.pem', '-noout', '-startdate', '-enddate'], calls)
        self.assertIn(['/usr/bin/openssl', 'x509', '-in', '/etc/ssl/copypaste/fullchain.pem', '-noout', '-checkip', '192.168.196.204'], calls)
        self.assertIn(['/usr/bin/openssl', 'x509', '-in', '/etc/ssl/copypaste/fullchain.pem', '-noout', '-checkend', '0'], calls)
        self.assertEqual(calls[-1], ['/usr/sbin/nginx', '-t'])
        self.assertFalse(any('-k' in command or '-no_check_time' in command for command in calls))

    def test_nonmatching_ip_verdict_is_rejected_even_when_openssl_exits_successfully(self):
        root = self.private_site()
        effect = NativeEffects()
        def run(command):
            if '-startdate' in command:
                return 'notBefore=Jan  1 00:00:00 2000 GMT\nnotAfter=Jan  1 00:00:00 2100 GMT\n'
            return 'IP 192.168.196.204 does NOT match certificate\n' if '-checkip' in command else ''
        effect.run = run
        with patch('controller.secure'), patch.object(Path, 'is_file', return_value=True):
            with self.assertRaisesRegex(ReleaseError, 'does not match'):
                effect.preflight(root, {'units': [], **EndpointReleaseTests.endpoint}, self.paths)

    def test_future_certificate_is_rejected_before_nginx_or_service_operations(self):
        root = self.private_site()
        effect, calls = NativeEffects(), []
        def run(command):
            calls.append(command)
            return 'notBefore=Jan  1 00:00:00 2100 GMT\nnotAfter=Jan  1 00:00:00 2101 GMT\n'
        effect.run = run
        with patch('controller.secure'), patch.object(Path, 'is_file', return_value=True):
            with self.assertRaisesRegex(ReleaseError, 'not currently valid'):
                effect.preflight(root, {'units': [], **EndpointReleaseTests.endpoint}, self.paths)
        self.assertEqual(len(calls), 1)
        self.assertNotIn('/usr/sbin/nginx', calls[0])

    def private_site(self):
        self.paths.nginx.write_text(catalog.nginx_site(EndpointReleaseTests.endpoint))
        root = self.base / 'fixture-release'
        root.mkdir()
        return root


class BrokerReleaseTests(Fixture):
    def broker_candidate(self, name='cfg-broker', marker='broker'):
        _, archive, receipt = self.package(marker, runtime_sha='c' * 64)
        self.coordinator.stage(archive, receipt['manifest_sha256'])
        root = self.paths.root / 'releases' / receipt['release_id']
        config = self.configuration(name, units=('api', 'agent-native'))
        (config / 'agent-native.json').write_bytes(canonical({
            'release': str(root / 'runtime'), 'release_sha256': 'c' * 64,
            'broker': {'path': str(root / 'bin/agent-native'), 'sha256': file_sha(root / 'bin/agent-native')},
            'entry': str(root / 'runtime/app/agent-runtime/dist/worker.js')}))
        calls = []
        self.effects.run = lambda command: calls.append(command)
        record, _ = self.coordinator.candidate(receipt['release_id'], receipt['manifest_sha256'], name)
        self.assertEqual(calls[0], self.coordinator.broker_command(root, name, 'check'))
        return root, config, record

    def point(self, record):
        if sys.platform != 'linux':
            self.skipTest('Real symlink boundary runs on native Linux; no file-pointer substitute proves this fix.')
        self.coordinator.pointers = NativePointers()
        self.coordinator.switch(record)

    def test_fixed_unit_uses_checked_root_helper_not_a_symlink_ancestor_for_go_trust(self):
        unit = catalog.render('agent-native')
        self.assertIn('ExecStartPre=/usr/bin/python3 -I -B /usr/local/lib/copypaste-release/broker_service.py check', unit)
        self.assertIn('ExecStart=/usr/bin/python3 -I -B /usr/local/lib/copypaste-release/broker_service.py serve', unit)
        self.assertNotIn('--config /etc/copypaste/active/', unit)
        self.assertIn('StateDirectoryMode=0750', unit)
        self.assertIn('broker_service.py', catalog.RELEASE_TOOLS)
        # The actual kernel baseline belongs to the Go broker and is not removed.
        native = Path(__file__).resolve().parents[2] / 'backend/internal/nativeruntime/linux_server.go'
        self.assertIn('version < 255', native.read_text(encoding='utf-8'))

    def test_preflight_and_live_service_use_the_same_literal_binary_and_configuration(self):
        root, config, record = self.broker_candidate()
        self.point(record)
        atomic_json(self.paths.state / 'current.json', record)
        command = managed_broker_command(self.coordinator, 'serve')
        self.assertEqual(command, [str(root / 'bin/agent-native'), 'serve', '--config', str(config / 'agent-native.json')])
        self.assertEqual(command[:1] + ['check'] + command[2:], self.coordinator.broker_command(root, config.name, 'check'))
        self.assertNotIn('/current/', command[0])
        self.assertNotIn('/active/', command[-1])
        self.assertTrue((self.paths.config_root / 'active').is_symlink())

    def test_initial_switched_candidate_is_allowed_only_from_the_anchored_pending_record(self):
        root, config, record = self.broker_candidate()
        pending = {'operation_id': 'a' * 32, 'old': None, 'target': record}
        self.coordinator.event(pending, 'prepared')
        self.point(record)
        self.coordinator.event(pending, 'switched')
        self.assertEqual(managed_broker_command(self.coordinator, 'check'), self.coordinator.broker_command(root, config.name, 'check'))
        path = self.paths.state / 'pending.json'
        value = json.loads(path.read_bytes())
        value['event_sha256'] = '0' * 64
        path.write_bytes(canonical(value))
        with self.assertRaises(ReleaseError):
            managed_broker_command(self.coordinator, 'serve')

    def test_changed_configuration_or_broker_pin_cannot_be_launched(self):
        root, config, record = self.broker_candidate()
        self.point(record)
        atomic_json(self.paths.state / 'current.json', record)
        path = config / 'agent-native.json'
        value = json.loads(path.read_bytes())
        value['release_sha256'] = 'd' * 64
        path.write_bytes(canonical(value))
        with self.assertRaises(ReleaseError):
            managed_broker_command(self.coordinator, 'serve')
        with self.assertRaises(ReleaseError):
            self.coordinator.broker_command(root, config.name, 'check')

    def test_unrecorded_and_relative_pointer_targets_are_never_resolved(self):
        _, _, record = self.broker_candidate()
        self.point(record)
        atomic_json(self.paths.state / 'current.json', record)
        pointer = self.paths.config_root / 'active'
        pointer.unlink()
        pointer.symlink_to(Path('configurations') / record['configuration_id'], target_is_directory=True)
        with self.assertRaises(ReleaseError):
            managed_broker_command(self.coordinator, 'serve')
        pointer.unlink()
        outside = self.base / 'outside'
        outside.mkdir()
        pointer.symlink_to(outside, target_is_directory=True)
        with self.assertRaises(ReleaseError):
            managed_broker_command(self.coordinator, 'serve')


class ForwardRepairTests(Fixture):
    def failed_first_install(self):
        failed = self.staged('failed')
        self.effects.fail_start = True
        with self.assertRaisesRegex(ReleaseError, 'incomplete'):
            self.coordinator.activate(*failed, 'none', migrate=True)
        self.effects.fail_start = False
        pending = self.coordinator.pending()
        self.effects.calls.clear()
        return failed, pending

    def new_target(self, pending, marker='repair', migrations=1, units=('api',)):
        _, archive, receipt = self.package(marker, migrations)
        self.coordinator.stage(archive, receipt['manifest_sha256'], pending['operation_id'])
        configuration = 'cfg-' + marker
        self.configuration(configuration, units=units)
        return receipt['release_id'], receipt['manifest_sha256'], configuration

    def expected(self, pending):
        return {key: pending['target'][key] for key in
                ('release_id', 'manifest_sha256', 'configuration_id', 'configuration_sha256')}

    def events(self):
        return {path.name: path.read_bytes() for path in sorted((self.paths.state / 'events').glob('*.json'))}

    def test_exact_pending_stage_is_static_and_never_replaces_failure_records_or_gate(self):
        _, pending = self.failed_first_install()
        with self.assertRaises(ReleaseError):
            self.coordinator.recover(pending['operation_id'], 'previous')
        _, archive, receipt = self.package('repair')
        before, events = (self.paths.state / 'pending.json').read_bytes(), self.events()
        for identity in (None, '0' * 32):
            with self.assertRaises(ReleaseError):
                self.coordinator.stage(archive, receipt['manifest_sha256'], identity)
        self.coordinator.stage(archive, receipt['manifest_sha256'], pending['operation_id'])
        self.assertEqual((self.paths.state / 'pending.json').read_bytes(), before)
        self.assertEqual(self.events(), events)
        self.assertTrue((self.paths.state / 'maintenance').is_file())
        self.assertFalse(self.effects.calls)

    def test_first_install_replacement_keeps_original_operation_and_all_service_stop_boundaries(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        before = self.events()
        result = self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        self.assertEqual(result['operation_id'], pending['operation_id'])
        self.assertEqual(result['state'], 'committed')
        self.assertEqual(self.coordinator.current()['release_id'], new[0])
        self.assertFalse((self.paths.state / 'maintenance').exists())
        self.assertFalse((self.paths.state / 'pending.json').exists())
        self.assertTrue(all(self.events()[name] == raw for name, raw in before.items()))
        selected = [json.loads(raw) for raw in self.events().values() if json.loads(raw)['phase'] == 'forward_repair_selected']
        self.assertEqual(selected[0]['old'], None)
        self.assertEqual(selected[0]['superseded_targets'], [pending['target']])
        stops = [value[1] for value in self.effects.calls if value[0] == 'stop']
        self.assertIn(['api', 'notification'], stops)
        self.assertIn(('start', ['api']), self.effects.calls)

    def test_stale_hashes_or_operation_refuse_without_service_or_journal_mutation(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        before, events = (self.paths.state / 'pending.json').read_bytes(), self.events()
        expected = self.expected(pending)
        self.effects.calls.clear()
        for key in expected:
            invalid = {**expected, key: 'stale'}
            with self.subTest(key=key), self.assertRaises(ReleaseError):
                self.coordinator.repair_forward(pending['operation_id'], invalid, *new)
        with self.assertRaises(ReleaseError):
            self.coordinator.repair_forward('0' * 32, expected, *new)
        self.assertEqual((self.paths.state / 'pending.json').read_bytes(), before)
        self.assertEqual(self.events(), events)
        self.assertFalse(self.effects.calls)
        self.assertTrue((self.paths.state / 'maintenance').is_file())

    def test_append_only_migration_needs_explicit_repair_consent_and_never_rewrites_applied_prefix(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending, migrations=2)
        with self.assertRaises(ReleaseError):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        self.assertEqual(self.coordinator.pending()['target'], pending['target'])
        self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new, migrate=True)
        self.assertEqual(len(self.effects.actual), 2)
        self.assertEqual(self.coordinator.current()['release_id'], new[0])

    def test_another_database_is_not_a_forward_application_repair(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        root = self.paths.config_root / 'configurations' / new[2]
        for path in root.glob('*.env'):
            path.write_text(path.read_text().replace('/company?', '/unrelated?'))
        self.effects.calls.clear()
        with self.assertRaisesRegex(ReleaseError, 'database'):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        self.assertNotIn('stop', [value[0] for value in self.effects.calls])
        self.assertTrue((self.paths.state / 'maintenance').is_file())

    def test_durable_repair_selection_tail_recovers_after_pending_publish_interruption(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        before = self.events()
        def interrupt(path, value):
            if path.name == 'pending.json' and value.get('phase') == 'forward_repair_selected':
                raise KeyboardInterrupt()
            return atomic_json(path, value)
        with patch('controller.atomic_json', side_effect=interrupt), self.assertRaises(KeyboardInterrupt):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        status = self.coordinator.status()
        self.assertEqual(status['pending_target_release_id'], new[0])
        self.assertEqual(status['forward_repair_count'], 1)
        self.assertTrue(status['maintenance_closed'])
        self.coordinator.recover(pending['operation_id'], 'forward')
        self.assertEqual(self.coordinator.current()['release_id'], new[0])
        self.assertTrue(all(self.events()[name] == raw for name, raw in before.items()))

    def test_second_failed_repair_stops_all_superseded_workers_before_final_target(self):
        _, first = self.failed_first_install()
        second = self.new_target(first, marker='repair-one', units=('api', 'subscription'))
        self.effects.fail_start = True
        with self.assertRaises(ReleaseError):
            self.coordinator.repair_forward(first['operation_id'], self.expected(first), *second)
        self.effects.fail_start = False
        pending = self.coordinator.pending()
        third = self.new_target(pending, marker='repair-two')
        self.effects.calls.clear()
        self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *third)
        self.assertIn(('stop', ['api', 'notification', 'subscription']), self.effects.calls)
        selected = [json.loads(raw) for raw in self.events().values() if json.loads(raw)['phase'] == 'forward_repair_selected']
        self.assertEqual(len(selected[-1]['superseded_targets']), 2)

    def test_schema_downgrade_or_changed_applied_prefix_cannot_be_repaired(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        self.effects.actual = [{'name': '0001_fixture.sql', 'sha256': 'e' * 64}]
        self.effects.calls.clear()
        with self.assertRaisesRegex(ReleaseError, 'schema'):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new, migrate=True)
        self.assertNotIn('stop', [value[0] for value in self.effects.calls])
        self.assertEqual(self.coordinator.pending()['target'], pending['target'])

    def test_unrelated_pointer_cannot_select_a_forward_repair(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        outside = self.base / 'outside'
        outside.mkdir()
        self.pointers.replace(self.paths.root / 'current', outside)
        self.effects.calls.clear()
        with self.assertRaisesRegex(ReleaseError, 'pointer'):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        self.assertFalse(self.effects.calls)
        self.assertTrue((self.paths.state / 'maintenance').is_file())

    def test_unknown_phase_does_not_authorize_service_repair(self):
        _, pending = self.failed_first_install()
        new = self.new_target(pending)
        self.coordinator.event(pending, 'unknown_operator_process')
        self.effects.calls.clear()
        with self.assertRaisesRegex(ReleaseError, 'unknown'):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        self.assertFalse(self.effects.calls)
        self.assertTrue((self.paths.state / 'maintenance').is_file())

    def test_edited_failed_configuration_cannot_be_hidden_by_a_new_target(self):
        failed, pending = self.failed_first_install()
        new = self.new_target(pending)
        path = self.paths.config_root / 'configurations' / failed[2] / 'api.env'
        path.write_text(path.read_text() + 'CP_CHANGED=true\n')
        with self.assertRaisesRegex(ReleaseError, 'edited'):
            self.coordinator.repair_forward(pending['operation_id'], self.expected(pending), *new)
        self.assertTrue((self.paths.state / 'maintenance').is_file())


class PsqlEnvironmentBoundaryTests(unittest.TestCase):
    uri = ('postgresql://fixture%20user:p%27ass%25%2B@127.0.0.1:18432/fixture%20db?sslmode=verify-full'
           '&sslrootcert=%2Fsynthetic%20tls%2Fca.pem&sslcert=%2Fsynthetic%2Fclient.pem&sslkey=%2Fsynthetic%2Fclient.key'
           '&ssl_min_protocol_version=TLSv1.2&ssl_max_protocol_version=TLSv1.3&application_name=release%20probe%2B&connect_timeout=7')
    expected = {'PGHOST': '127.0.0.1', 'PGPORT': '18432', 'PGUSER': 'fixture user', 'PGPASSWORD': "p'ass%+",
                'PGDATABASE': 'fixture db', 'PGSSLMODE': 'verify-full', 'PGSSLROOTCERT': '/synthetic tls/ca.pem',
                'PGSSLCERT': '/synthetic/client.pem', 'PGSSLKEY': '/synthetic/client.key',
                'PGSSLMINPROTOCOLVERSION': 'TLSv1.2', 'PGSSLMAXPROTOCOLVERSION': 'TLSv1.3',
                'PGAPPNAME': 'release probe+', 'PGCONNECT_TIMEOUT': '7'}

    def test_schema_uses_literal_destination_and_all_existing_tls_option_mappings(self):
        effect = NativeEffects()
        effect.run = Mock(side_effect=['180006\n', 't\n', '[]'])
        self.assertEqual(effect.schema({'CP_MIGRATION_DATABASE_URL': self.uri, 'PGSSLROOTCERT': '/ignored/by/uri',
                                       'PGSERVICE': 'injected', 'PGOPTIONS': '-csearch_path=other',
                                       'PGSSLMODE': 'disable', 'PGSSLUNKNOWN': 'injected'}), [])
        for call in effect.run.call_args_list:
            command, env = call.args
            self.assertEqual(env, self.expected)
            self.assertNotIn(self.uri, str(command))
            self.assertNotIn(self.expected['PGPASSWORD'], str(command))
        self.assertEqual(database_identity(self.uri), database_identity(self.uri.replace('fixture%20user:p%27ass%25%2B', 'other:synthetic')))
        encoded = psql_environment('postgres://fixture:p%2527@db.invalid/%252Fcompany?sslmode=verify-full',
                                  {'PGSSLROOTCERT': '/synthetic/ca.pem'})
        self.assertEqual((encoded['PGPASSWORD'], encoded['PGDATABASE'], encoded['PGPORT'], encoded['PGSSLROOTCERT']),
                         ('p%27', '%2Fcompany', '5432', '/synthetic/ca.pem'))

    def test_invalid_queries_and_destinations_fail_before_any_schema_process(self):
        base = 'postgresql://fixture:synthetic-only@db.invalid:18432/company?sslmode=verify-full'
        queries = ('host=other', 'hostaddr=127.0.0.2', 'port=5432', 'user=root', 'password=other', 'dbname=other',
                   'service=other', 'options=-csearch_path%3Dother', 'sslmode=verify-full', 'ssl%6dode=verify-full',
                   'sslrootcert=a&sslrootcert=b', 'unknown=value', 'sslmode=disable', 'sslkey=',
                   'ssl_min_protocol_version=TLSv9', 'ssl_min_protocol_version=TLSv1.3&ssl_max_protocol_version=TLSv1.2',
                   'connect_timeout=0', 'connect_timeout=2147483648', 'application_name=%00', 'application_name=%0A',
                   'application_name=%7F', 'application_name=%ff', 'application_name=%ZZ', 'application_name')
        invalid = [base + '&' + query for query in queries]
        invalid += [base.replace('db.invalid', value) for value in ('db.invalid,other.invalid', 'db.invalid%2Cother.invalid', '%2Fsocket')]
        invalid += [base.replace(':18432', ':' + value) for value in ('bad', '0', '65536', '')]
        invalid += [base.replace('synthetic-only', 'synthetic%00only'), base.replace('/company?', '/host%3Dother?'),
                    base + '#fragment', '\n' + base, base.replace('fixture:synthetic-only@', '')]
        for index, uri in enumerate(invalid):
            effect = NativeEffects()
            effect.run = Mock()
            with self.subTest(index=index), self.assertRaises(ReleaseError):
                effect.schema({'CP_MIGRATION_DATABASE_URL': uri})
            effect.run.assert_not_called()

    def test_native_psql_environment_and_failures_do_not_disclose_or_inherit_secrets(self):
        replies = [subprocess.CompletedProcess([], 0, stdout=b'180006\n', stderr=b''),
                   subprocess.CompletedProcess([], 0, stdout=b'f\n', stderr=b'')]
        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {'PGSERVICE': 'other', 'PGOPTIONS': 'other', 'PGHOST': 'other', 'LD_PRELOAD': 'other'}), \
                patch('controller.subprocess.run', side_effect=replies) as invoked, patch('controller.sys.stdout', out), patch('controller.sys.stderr', err):
            self.assertEqual(NativeEffects().schema({'CP_MIGRATION_DATABASE_URL': self.uri}), [])
        for call in invoked.call_args_list:
            self.assertEqual(call.kwargs['env'], {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/nonexistent', **self.expected})
            self.assertNotIn('shell', call.kwargs)
            self.assertNotIn(self.uri, str(call.args))
            self.assertNotIn(self.expected['PGPASSWORD'], str(call.args))
        self.assertEqual(out.getvalue() + err.getvalue(), '')
        for failure in (subprocess.CompletedProcess([], 1, stdout=self.uri.encode(), stderr=self.expected['PGPASSWORD'].encode()),
                        subprocess.TimeoutExpired(['psql'], 1, output=self.uri, stderr=self.expected['PGPASSWORD'])):
            args = {'side_effect': failure} if isinstance(failure, Exception) else {'return_value': failure}
            with patch('controller.subprocess.run', **args), self.assertRaises(ReleaseError) as caught:
                NativeEffects().schema({'CP_MIGRATION_DATABASE_URL': self.uri})
            self.assertNotIn(self.uri, str(caught.exception))
            self.assertNotIn(self.expected['PGPASSWORD'], str(caught.exception))

    def test_no_tls_schema_probes_require_explicit_intranet_and_loopback(self):
        uri = 'postgresql://fixture:synthetic@127.0.0.1:18432/company?sslmode=disable'
        effect = NativeEffects(intranet_http=True)
        effect.run = Mock(side_effect=['180006\n', 'f\n'])
        self.assertEqual(effect.schema({'CP_MIGRATION_DATABASE_URL': uri, 'CP_ENV': 'intranet'}), [])
        self.assertEqual(effect.run.call_args.args[1]['PGSSLMODE'], 'disable')
        for values in ({'CP_MIGRATION_DATABASE_URL': uri},
                       {'CP_MIGRATION_DATABASE_URL': uri.replace('127.0.0.1', '192.168.196.204'), 'CP_ENV': 'intranet'},
                       {'CP_MIGRATION_DATABASE_URL': uri + '&sslrootcert=%2Fsynthetic', 'CP_ENV': 'intranet'}):
            effect.run.reset_mock()
            with self.assertRaises(ReleaseError):
                effect.schema(values)
            effect.run.assert_not_called()
        with self.assertRaises(ReleaseError):
            NativeEffects().schema({'CP_MIGRATION_DATABASE_URL': uri})

    def test_root777_policy_is_exact_and_does_not_adopt_writable_descendants(self):
        import controller
        import stat
        from types import SimpleNamespace
        target = Path.cwd() / 'synthetic-opt' / 'tool'
        root = Path(target.anchor)
        for accepted, bad, mode, uid, allowed in (
                (False, root, stat.S_IFDIR | 0o777, 0, False),
                (True, root, stat.S_IFDIR | 0o777, 0, True),
                (True, target.parent, stat.S_IFDIR | 0o777, 0, False),
                (True, root, stat.S_IFDIR | 0o1777, 0, False),
                (True, root, stat.S_IFDIR | 0o777, 1000, False),
                (True, root, stat.S_IFLNK | 0o777, 0, False)):
            def info(path):
                return SimpleNamespace(st_uid=uid if path == bad else 0, st_mode=mode if path == bad else stat.S_IFDIR | 0o755)
            with self.subTest(accepted=accepted, mode=mode, uid=uid, bad=bad), \
                    patch.object(controller, 'ALLOW_WRITABLE_FILESYSTEM_ROOT', accepted), patch.object(Path, 'lstat', info):
                if allowed:
                    controller.secure(target)
                else:
                    with self.assertRaises(ReleaseError):
                        controller.secure(target)


class IntranetReleaseBoundaryTests(Fixture):
    def test_http_configuration_requires_explicit_consent_and_uses_no_tls_preflight(self):
        root = self.configuration('cfg-intranet', units=('api',))
        descriptor = {'format': 1, 'units': ['api'], 'hostname': '192.168.196.204',
                      'listen_address': '192.168.196.204', 'transport': 'intranet-http', 'http_port': 18480, 'api_port': 18440}
        (root / 'deployment.json').write_bytes(canonical(descriptor))
        for path in root.glob('*.env'):
            path.write_text(path.read_text().replace('CP_ENV=production', 'CP_ENV=intranet')
                .replace('db.example.invalid', '127.0.0.1:18432').replace('sslmode=verify-full', 'sslmode=disable')
                .replace('https://case.example.invalid', 'http://192.168.196.204:18480').replace('127.0.0.1:8080', '127.0.0.1:18440'))
        migration = root / 'migration.env'
        migration.write_text(migration.read_text() + 'CP_ENV=intranet\n')
        with self.assertRaises(ReleaseError):
            self.coordinator.configuration('cfg-intranet')
        self.coordinator.intranet_http = True
        config, environment = self.coordinator.configuration('cfg-intranet')
        self.assertEqual((config['transport'], environment['CP_ENV']), ('intranet-http', 'intranet'))
        site = catalog.nginx_http_site(config)
        self.paths.nginx.write_text(site)
        effect = NativeEffects(intranet_http=True)
        effect.run = Mock()
        empty = self.base / 'http-preflight'
        empty.mkdir()
        with patch('controller.secure') as checked:
            effect.preflight(empty, {**config, 'units': []}, self.paths)
        effect.run.assert_called_once_with(['/usr/sbin/nginx', '-t'])
        checked.assert_called_once_with(self.paths.nginx)
        self.assertNotIn('ssl_certificate', site)
        self.assertNotIn('https://', site)
        api = root / 'api.env'
        api.write_text(api.read_text() + 'PGSSLROOTCERT=/synthetic/ca.pem\n')
        with self.assertRaises(ReleaseError):
            self.coordinator.configuration('cfg-intranet')


if __name__ == '__main__':
    unittest.main()
