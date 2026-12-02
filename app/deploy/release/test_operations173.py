"""Portable 173 observation doubles; no actual systemd/DB/network acceptance."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import time
import unittest
from unittest.mock import patch

import catalog
from bundle import ReleaseError
from controller import Coordinator, NativeEffects, UNIT_PROPERTIES
from test_native_release import Fixture


def tree(root):
    return {p.relative_to(root).as_posix(): (p.lstat().st_mode,
            ('link', str(p.readlink())) if p.is_symlink() else ('file', p.read_bytes()) if p.is_file() else ('directory',))
            for p in root.rglob('*')}


class ObservationEffects:
    """Fixed read-only process contract, never a Linux emulator."""
    def __init__(self, paths):
        self.paths, self.calls, self.rows = paths, [], {}
        for path in paths.units.iterdir():
            text = path.read_text()
            self.rows[path.name] = dict(LoadState='loaded', ActiveState='active', SubState='running', Result='success',
                FragmentPath=str(path), DropInPaths='', NeedDaemonReload='no', **{key: ' '.join(line.split('=', 1)[1] for line in text.splitlines()
                if line.startswith(key + '=')) for key in ('After', 'Requires')})
        self.db_ready, self.http_ready = True, True

    def observe_units(self, names, deadline):
        self.calls.append(('units', tuple(names), deadline))
        return deepcopy({name: self.rows[name] for name in names})

    def database_ready(self, environment, deadline):
        self.calls.append(('database', deadline))
        return self.db_ready

    def api_ready(self, configuration, deadline):
        self.calls.append(('api', deadline))
        return self.http_ready


class DiagnosisTests(Fixture):
    def setUp(self):
        super().setUp()
        self.identity, self.sha, self.config = self.installed()
        root = self.paths.root / 'releases' / self.identity
        for name in ('api', 'notification'):
            (self.paths.units / catalog.unit(name)).write_bytes((root / 'systemd' / catalog.unit(name)).read_bytes())
        (self.paths.units / 'copypaste-db.service').write_text('[Service]\nExecStart=/reviewed-outside-package/postgres\n')
        self.observations = ObservationEffects(self.paths)
        self.coordinator.effects = self.observations

    def diagnose(self, **changes):
        with patch.object(self.coordinator, 'locked', side_effect=AssertionError('must not lock')):
            return self.coordinator.diagnose(changes.get('expected_current', self.identity),
                changes.get('configuration', self.config), changes.get('timeout_seconds', 15))

    def test_stable_readonly_late_database_and_stopped_ordinary_service(self):
        self.observations.db_ready = False
        self.observations.rows[catalog.unit('notification')].update(ActiveState='inactive', SubState='dead', Result='dependency')
        before = tree(self.base)
        value = self.diagnose()
        self.assertEqual(value['state'], 'degraded')
        self.assertFalse(value['writes'])
        self.assertEqual(value['database_unit_basis'], 'unknown')
        self.assertEqual(value['units']['copypaste-db.service']['identity'], 'unknown')
        self.assertEqual(value['before'], value['after'])
        self.assertEqual(value['units'][catalog.unit('api')]['identity'], 'selected-manifest')
        self.assertEqual(value['database_ready'], 'not-ready')
        self.assertEqual(value['api_ready'], 'ready')
        self.assertEqual(tree(self.base), before)
        self.assertFalse((self.paths.state / 'operation.lock').exists())
        self.assertEqual([call[0] for call in self.observations.calls], ['units', 'database', 'api', 'units'])
        self.assertEqual(len({call[-1] for call in self.observations.calls}), 1)
        self.assertNotIn('CP_DATABASE_URL', json.dumps(value))

    def test_pending_or_gate_requires_original_recover_without_journal_or_effects(self):
        for filename in ('pending.json', 'maintenance'):
            path = self.paths.state / filename
            path.write_text('synthetic-secret-not-an-event')
            before = tree(self.base)
            value = self.diagnose()
            self.assertEqual(value['state'], 'recover-required')
            self.assertEqual(value['manual_steps'], ['use-original-recover-protocol'])
            self.assertEqual(value['before'], value['after'])
            self.assertNotIn('synthetic-secret', json.dumps(value))
            self.assertEqual(tree(self.base), before)
            self.assertFalse(self.observations.calls)
            path.unlink()

    def test_wrong_current_config_budget_and_manifest_are_refused_before_effects(self):
        for changes in ({'expected_current': 'r-' + 'f' * 24}, {'configuration': 'cfg-other'},
                        *({'timeout_seconds': n} for n in (0, 61, True, 1.5, '15'))):
            with self.subTest(changes=changes):
                self.assertEqual(self.diagnose(**changes)['state'], 'refused')
        self.assertFalse(self.observations.calls)

    def test_unknown_dropin_masked_fragment_and_missing_loaded_dependency_refused(self):
        name = catalog.unit('api')
        original = deepcopy(self.observations.rows[name])
        for change in ({'DropInPaths': '/private/secret.conf'}, {'LoadState': 'masked'},
                       {'FragmentPath': '/private/secret.service'}, {'After': ''}, {'Requires': ''}):
            with self.subTest(change=change):
                self.observations.rows[name] = {**original, **change}
                before = tree(self.base)
                value = self.diagnose()
                self.assertEqual(value['state'], 'refused')
                self.assertNotIn('/private/secret', json.dumps(value))
                self.assertEqual(tree(self.base), before)
        self.observations.rows[name] = original
        (self.paths.units / name).write_text('unknown unit')
        self.assertEqual(self.diagnose()['state'], 'refused')

    def test_matching_disk_and_dependencies_need_explicit_manager_reload_no(self):
        name = catalog.unit('api')
        original = deepcopy(self.observations.rows[name])
        stable = self.diagnose()
        self.assertEqual(stable['units'][name]['identity'], 'selected-manifest')
        self.assertEqual(stable['units'][name]['NeedDaemonReload'], 'no')
        for needs_reload in ('yes', '', 'NO', 'unexpected-private-value'):
            with self.subTest(needs_reload=needs_reload):
                self.observations.rows[name] = {**original, 'NeedDaemonReload': needs_reload}
                before = tree(self.base)
                value = self.diagnose()
                self.assertEqual(value['state'], 'unknown')
                self.assertEqual(value['units'][name]['identity'], 'unknown')
                self.assertEqual(value['units'][name]['NeedDaemonReload'], 'yes' if needs_reload == 'yes' else 'unknown')
                self.assertEqual(value['units'][name]['fragment_sha256'], stable['units'][name]['fragment_sha256'])
                self.assertEqual(value['units'][name]['After'], stable['units'][name]['After'])
                self.assertEqual(value['units'][name]['Requires'], stable['units'][name]['Requires'])
                self.assertEqual(value['database_unit_basis'], 'unknown')
                self.assertIn('review-manager-unit-load', value['manual_steps'])
                self.assertNotIn('unexpected-private-value', json.dumps(value))
                self.assertEqual(value['before'], value['after'])
                self.assertEqual(tree(self.base), before)

    def test_manager_reload_property_change_between_observations_is_raced(self):
        observe = self.observations.observe_units
        def changed(names, deadline):
            rows = observe(names, deadline)
            if len(self.observations.calls) > 1:
                rows[catalog.unit('api')]['NeedDaemonReload'] = 'yes'
            return rows
        self.observations.observe_units = changed
        before = tree(self.base)
        value = self.diagnose()
        self.assertEqual(value['state'], 'raced')
        self.assertEqual(value['database_unit_basis'], 'unknown')
        self.assertEqual(tree(self.base), before)

    def test_before_after_unit_and_configuration_races_are_not_repair_authority(self):
        observe = self.observations.observe_units
        def raced(names, deadline):
            value = observe(names, deadline)
            if len(self.observations.calls) > 1:
                value[catalog.unit('api')]['Result'] = 'exit-code'
            return value
        self.observations.observe_units = raced
        self.assertEqual(self.diagnose()['state'], 'raced')
        self.observations.observe_units = observe
        def changed(configuration, deadline):
            path = self.paths.config_root / 'configurations' / self.config / 'api.env'
            path.write_text(path.read_text() + 'CP_CHANGED=true\n')
            return True
        self.observations.api_ready = changed
        self.assertEqual(self.diagnose()['state'], 'raced')

    def test_missing_providers_and_raw_exception_remain_unknown_without_external_fallback(self):
        self.coordinator.effects = object()
        before = tree(self.base)
        value = self.diagnose()
        self.assertEqual(value['state'], 'unknown')
        self.assertEqual(value['database_ready'], 'unknown')
        self.assertEqual(value['before'], value['after'])
        self.assertEqual(tree(self.base), before)
        self.coordinator.effects = self.observations
        def fail(*args):
            raise RuntimeError('postgresql://private:synthetic-secret@host/db')
        self.observations.database_ready = fail
        value = self.diagnose()
        self.assertEqual(value['database_ready'], 'unknown')
        self.assertNotIn('synthetic-secret', json.dumps(value))

    def test_total_deadline_exhaustion_stops_before_next_probe(self):
        clock = [100.0]
        def observe(names, deadline):
            self.assertEqual(deadline, 101.0)
            clock[0] = deadline
            return deepcopy(self.observations.rows)
        self.observations.observe_units = observe
        before = tree(self.base)
        with patch('controller.time.monotonic', side_effect=lambda: clock[0]):
            value = self.diagnose(timeout_seconds=1)
        self.assertEqual(value['state'], 'timeout')
        self.assertFalse(self.observations.calls)
        self.assertEqual(tree(self.base), before)


class DiagnosticPrimitiveTests(unittest.TestCase):
    def test_fixed_show_properties_and_select_one_keep_secrets_out_of_argv(self):
        effects = NativeEffects(intranet_http=True)
        deadline, calls = time.monotonic() + 15, []
        row = dict(LoadState='loaded', ActiveState='active', SubState='running', Result='success',
                   FragmentPath='/etc/systemd/system/copypaste-db.service', DropInPaths='', After='', Requires='', NeedDaemonReload='no')
        def run(command, deadline, env=None):
            calls.append((command, deadline, env))
            return '\n'.join(key + '=' + row[key] for key in UNIT_PROPERTIES) if command[1] == 'show' else '1\n'
        effects.diagnostic_run = run
        self.assertEqual(effects.observe_units(['copypaste-db.service'], deadline)['copypaste-db.service'], row)
        self.assertEqual(calls[0][0], ['/usr/bin/systemctl', 'show', 'copypaste-db.service', '--no-pager',
                         *('--property=' + key for key in ('LoadState', 'ActiveState', 'SubState', 'Result',
                           'FragmentPath', 'DropInPaths', 'After', 'Requires', 'NeedDaemonReload'))])
        env = {'CP_DATABASE_URL': 'postgresql://runtime:synthetic-secret@127.0.0.1:18432/company?sslmode=disable',
               'CP_UNRELATED': 'private'}
        self.assertTrue(effects.database_ready(env, deadline))
        command, budget, parsed = calls[-1]
        self.assertEqual(command, ['/usr/bin/psql', '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1', '-c', 'SELECT 1'])
        self.assertNotIn('synthetic-secret', ' '.join(command))
        self.assertNotIn('CP_UNRELATED', parsed)
        self.assertEqual(parsed['PGHOST'], '127.0.0.1')
        self.assertEqual(parsed['PGAPPNAME'], 'copypaste-diagnose')
        self.assertLessEqual(int(parsed['PGCONNECT_TIMEOUT']), 15)

    def test_api_is_loopback_fixed_path_no_redirect_and_bounded_body(self):
        class Stream:
            def __init__(self, raw):
                self.raw, self.sent, self.address, self.budgets = raw, b'', None, []
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def settimeout(self, value): self.budgets.append(value)
            def connect(self, address): self.address = address
            def sendall(self, data): self.sent += data
            def recv(self, maximum):
                chunk, self.raw = self.raw[:maximum], self.raw[maximum:]
                return chunk
        for raw, expected in ((b'HTTP/1.0 200 OK\r\n\r\n{"status":"ready"}', True),
                              (b'HTTP/1.0 302 Found\r\nLocation: http://external.invalid\r\n\r\n', False)):
            stream = Stream(raw)
            with patch('controller.socket.socket', return_value=stream):
                self.assertEqual(NativeEffects().api_ready({'hostname': 'case.example.invalid'}, time.monotonic() + 1), expected)
            self.assertEqual(stream.address, ('127.0.0.1', 8080))
            self.assertTrue(stream.sent.startswith(b'GET /health/ready HTTP/1.0\r\n'))
            self.assertTrue(all(0 < budget <= 1 for budget in stream.budgets))
        with patch('controller.socket.socket', return_value=Stream(b'HTTP/1.0 200 OK\r\n\r\n' + b'x' * 4097)):
            with self.assertRaises(ReleaseError):
                NativeEffects().api_ready({'hostname': 'case.example.invalid'}, time.monotonic() + 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)
