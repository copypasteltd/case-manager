"""Source-only impact contracts; root runs these only after the whole wave seal."""
import ast
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import socket
import sqlite3
import stat
import subprocess
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import ci_impact185 as impact

A, B = 'a' * 64, 'b' * 64
BASE = {'app/web/unchanged.ts': A}
IDS = ('client-types', 'web-tests', 'mobile-tests', 'mobile-optimization-tests',
       'mobile-navigation-tests', 'mobile-native-js-tests', 'mobile-home-tests',
       'mobile-initialization-tests', 'web-build', 'weapp-build', 'douyin-build',
       'android-js-build', 'runtime-tests', 'backend-full', 'release-contracts',
       'bootstrap-contracts', 'tool-contracts', 'linux-release-boundaries', 'systemd-live-service')
CLIENTS = set(IDS[:12])
TOOLS = {'tool-contracts', 'release-contracts', 'bootstrap-contracts', 'linux-release-boundaries'}


def digest(binding):
    value = hashlib.sha256()
    for name, pin in sorted(binding.items()):
        value.update(name.encode('utf-8') + b'\0' + pin.encode('ascii') + b'\0')
    return value.hexdigest()


def record(binding=None, **updates):
    binding = dict(BASE if binding is None else binding)
    value = {'passed': True, 'code_wave_complete': True, 'tests_executed': False,
             'increment': 185, 'attempt': 'initial', 'source_file_sha256': binding,
             'source_sha256': digest(binding), 'archive': {'file': 'docs/evidence/unread.zip', 'sha256': A}}
    value.update(updates)
    return value


def raw(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(',', ':')).encode('utf-8')


def pin(value):
    return hashlib.sha256(value).hexdigest()


def plan(before, after=None, mode='affected'):
    old = before if isinstance(before, bytes) else raw(before)
    new = old if after is None else after if isinstance(after, bytes) else raw(after)
    return impact.plan_impact(old, new, before_sha256=pin(old), after_sha256=pin(new), mode=mode)


def selected(value):
    return {row['id'] for row in value['catalog'] if row['required']}


class Impact185Tests(unittest.TestCase):
    def changed(self, path):
        return plan(record(), record({**BASE, path: B}))

    def refused(self, value):
        with self.assertRaises(impact.ImpactError):
            plan(value)

    def test_canonical_and_wave_digest_are_independent_exact_encodings(self):
        value = {'中': [True, None], 'a': 1}
        self.assertEqual(impact.canonical(value), '{"a":1,"中":[true,null]}'.encode('utf-8'))
        binding = {'app/web/中.ts': B, 'app/backend/a.go': A}
        self.assertEqual(impact.source_digest(binding), digest(binding))
        self.assertEqual(impact.source_digest(dict(reversed(list(binding.items())))), digest(binding))

    def test_canonical_refuses_nonfinite_and_surrogate_values(self):
        for value in (float('nan'), float('inf'), {'x': '\ud800'}, object()):
            with self.subTest(kind=type(value).__name__), self.assertRaises(impact.ImpactError):
                impact.canonical(value)

    def test_both_mandatory_pins_precede_either_json_parse(self):
        value = raw(record())
        for before_pin, after_pin in ((None, pin(value)), (A.upper(), pin(value)),
                                      (pin(value), B), (pin(value), 'a' * 63)):
            with self.subTest(before=before_pin), mock.patch.object(impact.json, 'loads') as loads:
                with self.assertRaises(impact.ImpactError):
                    old = value if before_pin == pin(value) else b'not-json'
                    impact.plan_impact(old, value, before_sha256=before_pin, after_sha256=after_pin)
                loads.assert_not_called()
        with self.assertRaises(TypeError):
            impact.plan_impact(value, value)
        with self.assertRaises(impact.ImpactError):
            impact.plan_impact(value + b' ', value, before_sha256=pin(value), after_sha256=pin(value))

    def test_strict_json_rejects_duplicates_bom_malformed_and_nonfinite(self):
        valid = raw(record())
        variants = [b'{', b'[]', b'null', b'\xef\xbb\xbf' + valid, b'\xff', valid + b'{}',
                    b'{"passed":true,"passed":false}', b'{"extra":{"x":1,"x":2}}',
                    valid[:-1] + b',"extra":NaN}', valid[:-1] + b',"extra":Infinity}',
                    valid[:-1] + b',"extra":1e400}', valid[:-1] + b',"extra":"\\ud800"}']
        for value in variants:
            with self.subTest(raw_length=len(value)):
                self.refused(value)
        with self.assertRaises(impact.ImpactError):
            impact.plan_impact(bytearray(valid), valid, before_sha256=pin(valid), after_sha256=pin(valid))

    def test_record_and_mapping_bounds_are_enforced(self):
        self.assertEqual(impact.MAX_RECORD_BYTES, 16 * 1024 * 1024)
        self.assertEqual(impact.MAX_SOURCE_FILES, 100_000)
        self.refused(b' ' * (impact.MAX_RECORD_BYTES + 1))
        self.refused(record({}))
        with mock.patch.object(impact, 'MAX_SOURCE_FILES', 1):
            self.refused(record({**BASE, 'app/web/b.ts': B}))
        extra = 0
        for _ in range(130):
            extra = [extra]
        self.refused(record(extra=extra))
        self.refused(b'[' * 1000 + b'0' + b']' * 1000)

    def test_positive_freeze_shape_is_not_truthiness(self):
        for field, values in {'passed': (False, 1, 'true'), 'code_wave_complete': (False, 1),
                              'tests_executed': (True, 0, None), 'increment': (167, True, 185.0, '185'),
                              'attempt': ('', 'Upper', '-bad', 'x' * 65, 'a/b')}.items():
            for value in values:
                with self.subTest(field=field, value=value):
                    self.refused(record(**{field: value}))
        for field in ('passed', 'code_wave_complete', 'tests_executed', 'increment', 'attempt'):
            value = record(); del value[field]
            self.refused(value)

    def test_noncanonical_paths_are_refused_not_normalized(self):
        paths = ('', '/abs', '//server/x', 'C:/x', 'a\\b', '.', '..', 'a/./b', 'a/../b',
                 'a//b', 'a/', 'a\0b', 'a\nb', 'a\x7fb', 'a\x85b', 'a:b', 'a/\ud800')
        for path in paths:
            with self.subTest(path_repr=repr(path)):
                self.refused(record(source_file_sha256={path: A}, source_sha256=A))

    def test_file_and_aggregate_hashes_are_lowercase_and_matching(self):
        for value in (None, 3, A.upper(), 'g' * 64, 'a' * 63, 'a' * 65):
            self.refused(record(source_file_sha256={'app/web/a.ts': value}, source_sha256=A))
        self.refused(record(source_sha256=B))
        self.refused(record(source_sha256=A.upper()))

    def test_archive_metadata_is_validated_without_archive_reads(self):
        for archive in (None, [], {}, {'file': '../private.zip', 'sha256': A},
                        {'file': 'archive.zip', 'sha256': B.upper()}):
            self.refused(record(archive=archive))
        result = plan(record(archive={'file': 'no-such-archive.zip', 'sha256': B}))
        self.assertFalse(result['archives_verified'])
        self.assertTrue(result['caller_pin_not_upstream_authentication'])

    def test_casefold_collisions_within_and_across_snapshots_refuse(self):
        self.refused(record({'app/web/A.ts': A, 'app/web/a.ts': B}))
        self.refused(record({'app/web/ß.ts': A, 'app/web/ss.ts': B}))
        with self.assertRaises(impact.ImpactError):
            plan(record({'app/web/A.ts': A}), record({'app/web/a.ts': B}))

    def test_unicode_sources_use_strict_utf8_without_ascii_escaping(self):
        result = self.changed('app/web/财务.ts')
        self.assertEqual(result['changes'][0]['path'], 'app/web/财务.ts')
        self.assertIn('财务'.encode('utf-8'), impact.canonical(result))

    def test_sorted_change_union_retains_added_modified_deleted_digests(self):
        result = plan(record({'app/web/z.ts': A, 'app/web/m.ts': A}),
                      record({'app/web/m.ts': B, 'app/web/a.ts': B}))
        self.assertEqual([(row['path'], row['kind']) for row in result['changes']],
                         [('app/web/a.ts', 'added'), ('app/web/m.ts', 'modified'), ('app/web/z.ts', 'deleted')])
        self.assertIsNone(result['changes'][0]['before_sha256'])
        self.assertIsNone(result['changes'][-1]['after_sha256'])
        self.assertEqual(result['changes'][1]['before_sha256'], A)
        self.assertEqual(result['coverage']['source_paths_union'], 3)
        self.assertEqual(selected(result), set(IDS))

    def test_web_source_selects_real_web_checks(self):
        self.assertEqual(selected(self.changed('app/web/src/feature.tsx')),
                         {'client-types', 'web-tests', 'web-build'})

    def test_mobile_source_selects_all_shared_mobile_checks(self):
        self.assertEqual(selected(self.changed('app/mobile/src/feature.tsx')),
                         CLIENTS - {'web-tests', 'web-build'})

    def test_shared_packages_cover_four_clients_and_runtime(self):
        self.assertEqual(selected(self.changed('app/packages/api/src/schema.ts')),
                         CLIENTS | {'runtime-tests', 'backend-full'})

    def test_runtime_sources_cover_backend_and_client_types(self):
        self.assertEqual(selected(self.changed('app/agent-runtime/src/runtime.ts')),
                         {'runtime-tests', 'backend-full', 'client-types'})

    def test_both_skill_roots_cover_runtime_and_native_release(self):
        for root in ('app/skills/', 'docs/skills/'):
            self.assertEqual(selected(self.changed(root + 'skill.md')),
                             {'runtime-tests', 'backend-full', 'tool-contracts', 'linux-release-boundaries'})

    def test_deploy_sources_cover_live_service_obligation(self):
        self.assertEqual(selected(self.changed('app/deploy/bootstrap/unit.service')),
                         TOOLS | {'backend-full', 'systemd-live-service'})

    def test_any_backend_source_requires_full_go_not_fine_pruning(self):
        for path in ('app/backend/internal/a.go', 'app/backend/go.mod', 'app/backend/fixture.sql'):
            self.assertEqual(selected(self.changed(path)),
                             CLIENTS | {'runtime-tests', 'backend-full', 'release-contracts'})

    def test_workspace_and_numbered_selector_files_select_everything(self):
        for path in ('app/package.json', 'app/package-lock.json', 'docs/development/185-batch-code-plan.json'):
            self.assertEqual(selected(self.changed(path)), set(IDS))

    def test_only_reviewed_ci_scripts_receive_narrow_tool_mapping(self):
        for path in impact.REVIEWED_SCRIPTS:
            self.assertEqual(selected(self.changed(path)), TOOLS)
        self.assertEqual(selected(self.changed('app/scripts/new_future_tool.py')), set(IDS))

    def test_unknown_canonical_paths_fail_closed_to_all_obligations(self):
        for path in ('README.md', 'docs/unknown.md', 'app/web-extra/x', 'app/package-lock.json.bak'):
            self.assertEqual(selected(self.changed(path)), set(IDS))

    def test_every_root_and_file_addition_and_deletion_is_retained(self):
        paths = ('app/web/a.ts', 'app/mobile/a.ts', 'app/packages/a.ts', 'app/agent-runtime/a.ts',
                 'app/skills/a.md', 'docs/skills/a.md', 'app/deploy/a.py', 'app/backend/a.go',
                 'app/scripts/ci_impact185.py', 'app/scripts/unknown.py', 'app/package.json',
                 'app/package-lock.json', 'docs/development/185-batch-code-plan.json', 'other')
        for path in paths:
            with self.subTest(path=path):
                added = self.changed(path)
                self.assertEqual(added['changes'][0]['kind'], 'added')
                removed = plan(record({**BASE, path: B}), record())
                self.assertEqual(selected(removed), set(IDS))
                self.assertEqual(removed['changes'][0]['reason_code'], 'deleted-input-conservative-full')

    def test_identical_affected_selects_none_and_never_grants_reuse(self):
        result = plan(record())
        self.assertEqual(result['changes'], [])
        self.assertEqual(selected(result), set())
        self.assertTrue(all(row['selection_state'] == 'not_selected' for row in result['catalog']))
        self.assertFalse(result['automatic_reuse'])

    def test_identical_full_mode_selects_all_without_scheduler_or_proof(self):
        result = plan(record(), mode='full')
        self.assertEqual(selected(result), set(IDS))
        self.assertEqual(result['changes'], [])
        self.assertEqual(result['purpose'], 'full-periodic-obligations')
        self.assertNotIn('schedule', result)
        with self.assertRaises(impact.ImpactError):
            plan(record(), mode='reuse')

    def test_every_row_uses_all_declared_inputs_even_if_unselected(self):
        result = self.changed('app/web/a.ts')
        old, new = result['input_snapshots']['before'], result['input_snapshots']['after']
        for row in result['catalog']:
            self.assertEqual(row['scope'], 'entire-declared-seal')
            self.assertEqual(row['before_input_sha256'], old['source_sha256'])
            self.assertEqual(row['after_input_sha256'], new['source_sha256'])
            self.assertNotEqual(row['before_input_sha256'], row['after_input_sha256'])
            self.assertEqual(row['changed_inputs'], sorted(row['changed_inputs']))
        self.assertEqual(set(new), {'record_sha256', 'source_sha256', 'increment', 'attempt', 'file_count'})

    def test_six_client_only_repairs_do_not_select_backend_runtime(self):
        binding = {**BASE, **{'app/web/repair' + str(n) + '.tsx': B for n in range(3)},
                   **{'app/mobile/repair' + str(n) + '.tsx': B for n in range(3)}}
        self.assertEqual(selected(plan(record(), record(binding))), CLIENTS)

    def test_plan_digest_and_catalog_are_deterministic_and_versioned(self):
        one, two = self.changed('app/web/a.ts'), self.changed('app/web/a.ts')
        self.assertEqual(impact.canonical(one), impact.canonical(two))
        self.assertEqual(one['catalog_version'], 185)
        self.assertEqual(tuple(row['id'] for row in one['catalog']), IDS)
        expected = dict(one); actual = expected.pop('plan_sha256')
        self.assertEqual(actual, pin(impact.canonical(expected)))
        self.assertNotEqual(actual, plan(record(), mode='full')['plan_sha256'])

    def test_android_systemd_deferred_and_linux_never_implicitly_skipped(self):
        with mock.patch.object(impact.sys, 'platform', 'win32'):
            result = plan(record(), mode='full')
        rows = {row['id']: row for row in result['catalog']}
        for name in ('android-js-build', 'systemd-live-service'):
            self.assertTrue(rows[name]['required'])
            self.assertEqual(rows[name]['selection_state'], 'deferred')
        self.assertEqual(rows['android-js-build']['deferred_reason'], 'deferred-policy')
        self.assertIsNone(rows['systemd-live-service']['selector'])
        linux = rows['linux-release-boundaries']
        self.assertEqual(linux['selection_state'], 'run_required')
        self.assertTrue(linux['environment_requirements']['native_linux'])
        self.assertFalse(linux['environment_requirements']['implicit_windows_skip'])
        self.assertEqual(len(linux['required_test_ids']), 5)
        self.assertTrue(rows['backend-full']['environment_requirements']['owned_postgresql'])

    def test_unassessed_obligations_cannot_be_promoted_by_injected_prior_pass(self):
        result = plan(record(formal_acceptance=True, automatic_reuse=True, native_proof=True,
                             last_failure={'passed': True}, steps=[{'passed': True}]))
        for key in ('tests_executed', 'builds_executed', 'production_touched', 'formal_acceptance',
                    'automatic_reuse', 'transitive_graph_complete', 'native_proof', 'frozen_tests_discovered',
                    'external_sdk_validated', 'dependencies_validated', 'tool_versions_validated'):
            self.assertIs(result[key], False)
        self.assertTrue(result['source_snapshot_only'])
        for row in result['catalog']:
            self.assertEqual((row['execution_state'], row['evidence_state']), ('not_run', 'not_assessed'))
            self.assertFalse(row['automatic_reuse'])
            self.assertNotIn('passed', row)
        self.refused(record(tests_executed=True))

    def test_pure_api_performs_no_io_import_process_sql_network_or_mutation(self):
        old, new = raw(record()), raw(record({**BASE, 'app/web/a.ts': B}))
        before = old[:], new[:]
        forbidden = ('builtins.open', 'pathlib.Path.open', 'pathlib.Path.read_bytes', 'pathlib.Path.read_text',
                     'pathlib.Path.write_bytes', 'pathlib.Path.write_text', 'os.open', 'os.system',
                     'subprocess.run', 'subprocess.Popen', 'socket.socket', 'sqlite3.connect',
                     'tempfile.mkstemp', 'tempfile.mkdtemp', 'importlib.import_module')
        with ExitStack() as stack:
            for name in forbidden:
                stack.enter_context(mock.patch(name, side_effect=AssertionError('forbidden planner effect')))
            result = plan(old, new)
        self.assertEqual((old, new), before)
        self.assertEqual(selected(result), {'client-types', 'web-tests', 'web-build'})

    def test_read_plan_reads_only_pinned_regular_metadata_without_mutation(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); first, second = root / 'before.json', root / 'after.json'
            old, new = raw(record()), raw(record({**BASE, 'app/web/not-on-disk.ts': B}))
            first.write_bytes(old); second.write_bytes(new)
            identities = [(p.name, p.read_bytes(), p.stat().st_mtime_ns) for p in (first, second)]
            value = impact.read_plan(first, pin(old), second, pin(new))
            self.assertEqual(value, plan(old, new))
            self.assertEqual(identities, [(p.name, p.read_bytes(), p.stat().st_mtime_ns) for p in (first, second)])
            self.assertEqual(sorted(p.name for p in root.iterdir()), ['after.json', 'before.json'])

    def test_read_plan_refuses_links_ancestors_size_pin_and_metadata_changes(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); path = root / 'record.json'; value = raw(record()); path.write_bytes(value)
            with self.assertRaises(impact.ImpactError):
                impact.read_plan(root, pin(value), path, pin(value))
            original = Path.lstat
            for target in (path, root):
                def inspect(item, *args, **kwargs):
                    return SimpleNamespace(st_mode=stat.S_IFLNK) if item == target else original(item, *args, **kwargs)
                with mock.patch.object(Path, 'lstat', inspect), self.assertRaises(impact.ImpactError):
                    impact.read_plan(path, pin(value), path, pin(value))
            with mock.patch.object(impact.os, 'open', side_effect=AssertionError('pin before io')):
                with self.assertRaises(impact.ImpactError):
                    impact.read_plan(path, 'bad', path, pin(value))
            with mock.patch.object(impact, 'MAX_RECORD_BYTES', len(value) - 1), self.assertRaises(impact.ImpactError):
                impact.read_plan(path, pin(value), path, pin(value))
            chain = impact._chain(path.absolute()); changed = list(chain); changed[-1] = (*chain[-1][:-1], 123)
            with mock.patch.object(impact, '_chain', side_effect=[chain, changed]), self.assertRaises(impact.ImpactError):
                impact.read_plan(path, pin(value), path, pin(value))
            with self.assertRaises(impact.ImpactError):
                impact.read_plan(path, B, path, pin(value))

    def test_windows_path_handle_ctime_difference_keeps_common_identity_and_birthtime(self):
        fields = dict(st_dev=1, st_ino=2, st_mode=stat.S_IFREG | 0o600, st_size=30,
                      st_mtime_ns=50, st_ctime_ns=10, st_birthtime_ns=10, st_file_attributes=32)
        initial = SimpleNamespace(**fields)
        opened = SimpleNamespace(**{**fields, 'st_ctime_ns': 70})
        with mock.patch.object(impact, 'WINDOWS', True):
            self.assertTrue(impact._same_path_handle(opened, impact._identity(initial)))
            for key in ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_birthtime_ns', 'st_file_attributes'):
                changed = SimpleNamespace(**{**fields, 'st_ctime_ns': 70, key: fields[key] + 1})
                self.assertFalse(impact._same_path_handle(changed, impact._identity(initial)))
            with self.assertRaises(impact.ImpactError):
                impact._same_path_handle(SimpleNamespace(**{**fields, 'st_birthtime_ns': None}), impact._identity(initial))
        with mock.patch.object(impact, 'WINDOWS', False):
            self.assertFalse(impact._same_path_handle(opened, impact._identity(initial)))

    def test_same_api_handle_ctime_change_during_read_still_refuses(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'record.json'; value = raw(record()); path.write_bytes(value)
            with path.open('rb') as h:
                original = os.fstat(h.fileno())
            fields = {name: getattr(original, name, None) for name in
                      ('st_dev', 'st_ino', 'st_mode', 'st_size', 'st_mtime_ns', 'st_ctime_ns', 'st_birthtime_ns', 'st_file_attributes')}
            if fields['st_file_attributes'] is None:
                fields['st_file_attributes'] = 0
            changed = SimpleNamespace(**{**fields, 'st_ctime_ns': original.st_ctime_ns + 1})
            with mock.patch.object(impact.os, 'fstat', side_effect=[original, changed]), self.assertRaises(impact.ImpactError):
                impact.read_plan(path, pin(value), path, pin(value))

    def test_main_captures_canonical_stdout_and_generic_payload_free_refusals(self):
        result = plan(record()); args = ['--before', 'private-before', '--before-sha256', A,
                                        '--after', 'private-after', '--after-sha256', B]
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(impact, 'read_plan', return_value=result) as reader, redirect_stdout(stdout), redirect_stderr(stderr):
            self.assertEqual(impact.main(args), 0)
        self.assertEqual(stdout.getvalue().encode('utf-8'), impact.canonical(result))
        self.assertEqual(stderr.getvalue(), '')
        reader.assert_called_once_with(Path('private-before'), A, Path('private-after'), B, mode='affected')
        for extra in ([], ['--mode', 'private-mode'], ['--output', 'private-out'], ['--help']):
            stdout, stderr = io.StringIO(), io.StringIO()
            with (mock.patch.object(impact, 'read_plan', side_effect=OSError('private payload path')),
                  redirect_stdout(stdout), redirect_stderr(stderr)):
                self.assertEqual(impact.main(args + extra), 2)
            self.assertEqual(stdout.getvalue(), '')
            self.assertEqual(stderr.getvalue(), impact.ERROR_TEXT + '\n')
        with redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()):
            self.assertEqual(impact.main([]), 2)

    def test_static_linux_ids_match_native_constants_without_importing_executor(self):
        tree = ast.parse(Path(__file__).with_name('native_ci_release.py').read_text(encoding='utf-8'))
        assignments = {node.targets[0].id: node.value for node in tree.body
                       if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
        generator = assignments['LINUX_REQUIRED_TESTS'].args[0]
        observed = tuple(generator.elt.left.value + item.value for item in generator.generators[0].iter.elts)
        expected = ('test_deployment_boundary.BrokerReleaseTests.test_preflight_and_live_service_use_the_same_literal_binary_and_configuration',
                    'test_deployment_boundary.BrokerReleaseTests.test_initial_switched_candidate_is_allowed_only_from_the_anchored_pending_record',
                    'test_deployment_boundary.BrokerReleaseTests.test_changed_configuration_or_broker_pin_cannot_be_launched',
                    'test_deployment_boundary.BrokerReleaseTests.test_unrecorded_and_relative_pointer_targets_are_never_resolved')
        self.assertEqual(observed, expected)
        self.assertEqual(impact.LINUX_REQUIRED_TESTS, expected)
        self.assertEqual(impact.POSIX_REQUIRED_TEST, assignments['POSIX_REQUIRED_TEST'].value)
        linux = next(row for row in plan(record(), mode='full')['catalog'] if row['id'] == 'linux-release-boundaries')
        self.assertEqual(linux['required_test_ids'], [*expected, assignments['POSIX_REQUIRED_TEST'].value])


if __name__ == '__main__':
    unittest.main()
