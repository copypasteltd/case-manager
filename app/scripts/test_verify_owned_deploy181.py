"""Pure helpers and synthetic byte files only; never a live host/DB/service proof."""
from contextlib import redirect_stdout
from copy import deepcopy
import io
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import verify_owned_deploy181 as verifier


class ReadonlyVerificationTests(unittest.TestCase):
    def status(self):
        return {'committed_release_id': verifier.OLD_RELEASE, 'configuration_id': verifier.OLD_CONFIG,
                'pointers_match_committed': True, 'maintenance_closed': False, 'pending_operation': None,
                'pending_target_release_id': None, 'pending_target_manifest_sha256': None,
                'pending_target_configuration_id': None, 'pending_target_configuration_sha256': None, 'forward_repair_count': 0}

    def service(self, name='copypaste-release-api.service'):
        return {'Id': name, 'MainPID': '1234', 'LoadState': 'loaded', 'ActiveState': 'active',
                'SubState': 'running', 'UnitFileState': 'enabled', 'NeedDaemonReload': 'no',
                'FragmentPath': '/etc/systemd/system/' + name, 'DropInPaths': '',
                'After': 'network-online.target sysinit.target', 'Requires': 'system.slice'}

    def test_exact_committed_identity_and_no_pending_gate(self):
        value = self.status()
        self.assertTrue(verifier.verify_status(value, verifier.OLD_RELEASE, verifier.OLD_CONFIG)['pointers_match_committed'])
        for key, wrong in (('committed_release_id', 'other'), ('configuration_id', 'other'), ('pointers_match_committed', False),
                           ('maintenance_closed', True), ('pending_operation', {'phase': 'unknown'}),
                           ('pending_target_release_id', 'other'), ('forward_repair_count', 1)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verifier.verify_status({**value, key: wrong}, verifier.OLD_RELEASE, verifier.OLD_CONFIG)

    def test_loaded_legacy_dependencies_do_not_invent_database_requirement(self):
        before = self.service()
        actual = {**before, 'MainPID': '5678', 'After': 'sysinit.target network-online.target'}
        self.assertTrue(verifier.verify_service(actual, before, before['Id'], before['FragmentPath'])['legacy_dependencies_preserved'])
        for key, wrong in (('NeedDaemonReload', 'yes'), ('DropInPaths', '/tmp/override.conf'),
                           ('FragmentPath', '/tmp/service'), ('After', before['After'] + ' copypaste-db.service')):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verifier.verify_service({**actual, key: wrong}, before, before['Id'], before['FragmentPath'])
        database = self.service('copypaste-db.service')
        with self.assertRaises(ValueError):
            verifier.verify_service({**database, 'MainPID': '5678'}, database, database['Id'], database['FragmentPath'], True)

    def test_all_75_baseline_services_are_a_subset_with_no_count_equivalence(self):
        baseline = ['fixture-' + str(index) + '.service' for index in range(75)]
        self.assertTrue(verifier.service_subset(baseline, [*baseline, 'new.service'])['baseline_subset_preserved'])
        with self.assertRaises(ValueError):
            verifier.service_subset(baseline, [*baseline[1:], 'replacement.service'])
        larger = [*baseline, 'other-existing.service']
        self.assertEqual(verifier.service_subset(larger, [*larger, 'new.service'])['baseline_count'], 76)
        for before, after in (([], baseline), (['not-a-service'], baseline), ([*baseline, baseline[0]], baseline),
                              (baseline, [*baseline, baseline[0]]),
                              (baseline, ['fixture-' + str(index) + '.service' for index in range(513)])):
            with self.assertRaises(ValueError):
                verifier.service_subset(before, after)

    def test_private_configuration_identity_only_exact_bytes_and_no_disclosure(self):
        old_release, new_release = verifier.OLD_RELEASE, 'r-' + '1' * 24
        api = ('# synthetic fixture\nCP_RELEASE_ID=' + old_release + '\nCP_CONFIGURATION_ID=' + verifier.OLD_CONFIG + '\nCP_KEY=never-print-fixture\n').encode()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path / 'old.env').write_bytes(api)
            changed = verifier.rewrite_identity(api, old_release, verifier.OLD_CONFIG, new_release, 'local-server-181')
            (path / 'new.env').write_bytes(changed)
            old = {'api.env': verifier.read_bytes(path / 'old.env'), 'migration.env': b'CP_PRIVATE=synthetic-only\n'}
            new = {**old, 'api.env': verifier.read_bytes(path / 'new.env')}
            result = verifier.configuration_identity(old, new, old_release, verifier.OLD_CONFIG, new_release, 'local-server-181')
            self.assertNotIn('never-print', json.dumps(result))
            self.assertEqual(result['before_sha256'], verifier.configuration_hash(old))
            with self.assertRaisesRegex(ValueError, '^Configuration clone differs\.$'):
                verifier.configuration_identity(old, {**new, 'migration.env': b'changed secret'}, old_release, verifier.OLD_CONFIG, new_release, 'local-server-181')
            with self.assertRaises(ValueError):
                verifier.rewrite_identity(api + b'CP_RELEASE_ID=duplicate\n', old_release, verifier.OLD_CONFIG, new_release, 'local-server-181')

    def test_xattr_hash_sorts_names_hashes_values_and_never_returns_them(self):
        values = {'user.z': b'synthetic-secret-z', 'user.a': b'synthetic-secret-a'}
        with patch.object(verifier.os, 'listxattr', return_value=list(values), create=True), \
             patch.object(verifier.os, 'getxattr', side_effect=lambda path, name, **kw: values[name], create=True):
            value = verifier.xattr_hash('synthetic-only')
        self.assertEqual(value, verifier.digest(verifier.canonical([[name, verifier.digest(values[name])] for name in sorted(values)])))
        self.assertNotIn('secret', value)

    def test_database_projection_excludes_unknown_private_fields(self):
        schema = [{'name': '0001_fixture', 'sha256': 'a' * 64}]
        value = {'version': 180006, 'role': 'copypaste_app', 'database': 'copypaste', 'port': 18432,
                 'address': '127.0.0.1', 'ssl': False, 'elevated': False, 'schema': schema,
                 'fsync': 'on', 'full_page_writes': 'on', 'synchronous_commit': 'on',
                 'transaction_read_only': 'on', 'max_connections': '80', 'shared_buffers': '128MB', 'private': 'never-print'}
        self.assertNotIn('never-print', json.dumps(verifier.validate_database(value, 'copypaste_app', schema)))
        with self.assertRaisesRegex(ValueError, '^Database proof differs\.$'):
            verifier.validate_database({**value, 'elevated': True}, 'copypaste_app', schema)

    def test_database_inet_text_accepts_only_exact_loopback_host_masks(self):
        for raw, expected in (("127.0.0.1", "127.0.0.1"), ("127.0.0.1/32", "127.0.0.1"), ("::1", "::1"), ("::1/128", "::1")):
            self.assertEqual(verifier.loopback_host(raw), expected)
        for raw in (None, "127.0.0.1/8", "127.0.0.2/32", "192.168.196.204/32", "::1/64", "localhost", "bad"):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                verifier.loopback_host(raw)

    def test_request_projection_requires_current_identity_and_rejects_raw_request(self):
        row = {'msg': 'request', 'method': 'GET', 'route': 'GET /health/ready', 'status': 200,
               'release': verifier.OLD_RELEASE, 'configuration': verifier.OLD_CONFIG,
               'database_observation_enabled': False, 'request_id': 'private-id-not-exported'}
        result = verifier.request_samples(json.dumps(row), verifier.OLD_RELEASE, verifier.OLD_CONFIG)
        self.assertNotIn('private-id', json.dumps(result))
        for change in ({'path': '/private'}, {'query': 'private'}, {'configuration': 'wrong'}):
            with self.assertRaises(ValueError):
                verifier.request_samples(json.dumps({**row, **change}), verifier.OLD_RELEASE, verifier.OLD_CONFIG)

    def test_legacy_one_year_static_cache_is_verified_without_invented_directive(self):
        raw = b'fixed synthetic hash-addressed JS'; zipped = gzip.compress(raw, mtime=0)
        row = {'path':'assets/synthetic-12345678.js','sha256':verifier.digest(raw),'gzip_sha256':verifier.digest(zipped)}
        plain = {'Cache-Control':'max-age=31536000'}
        compressed = {'Cache-Control':'max-age=31536000','Content-Encoding':'gzip','Vary':'Accept-Encoding'}
        result = verifier.verify_static_response(row,200,raw,plain,200,zipped,compressed)
        self.assertTrue(result['legacy_one_year_cache_preserved'])
        self.assertFalse(result['immutable_directive_present'])
        self.assertTrue(verifier.verify_static_response(row,200,raw,{**plain,'Cache-Control':'max-age=31536000, immutable'},200,zipped,{**compressed,'Cache-Control':'max-age=31536000, immutable'})['immutable_directive_present'])
        for headers in ({}, {'Cache-Control':'max-age=1'}, {'Cache-Control':'max-age=31536000, private'}, {'Cache-Control':'max-age=31536000, no-store'}):
            with self.assertRaises(ValueError):
                verifier.verify_static_response(row,200,raw,headers,200,zipped,compressed)
        with self.assertRaises(ValueError):
            verifier.verify_static_response(row,200,raw+b'tampered',plain,200,zipped,compressed)
        with self.assertRaises(ValueError):
            verifier.verify_static_response(row,200,raw,plain,200,zipped,{**compressed,'Vary':''})

    def test_rejected_command_has_no_effect_and_cli_errors_are_fixed(self):
        with patch.object(verifier.subprocess, 'Popen') as process:
            for argv in (['/usr/bin/systemctl', 'restart', 'copypaste-db.service'], [verifier.PSQL, '-c', 'DELETE FROM private']):
                with self.assertRaises(ValueError):
                    verifier.run(argv)
            process.assert_not_called()
        output = io.StringIO()
        with redirect_stdout(output), patch.object(verifier, 'load_installed') as load, patch.object(verifier, 'run') as run:
            self.assertEqual(verifier.main(['--private-never-print']), 1)
            load.assert_not_called()
            run.assert_not_called()
        self.assertEqual(json.loads(output.getvalue()), {'increment': 181, 'deployed': False, 'verified': False,
                                                       'writes': False, 'error': 'readonly-verification-refused'})


    def test_exact181_current177_basis_and_seven_sources(self):
        self.assertEqual(verifier.OLD_RELEASE, 'r-cd0058a1f2acbd84cfb6e0ca')
        self.assertEqual(verifier.OLD_CONFIG, 'local-server-177')
        self.assertEqual(verifier.OLD_CONFIG_SHA, 'bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675')
        self.assertEqual(verifier.LEGACY_MANIFEST, 'cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa')
        self.assertEqual(verifier.PRIOR_MANIFEST, '4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5')
        self.assertEqual(len(verifier.TOOL_PINS), 6)
        self.assertEqual(verifier.COMPATIBILITY_SOURCES, sorted([
            'app/scripts/compatible_release181.py', 'app/scripts/test_compatible_release181.py',
            'app/scripts/owned_deploy181.py', 'app/scripts/test_owned_deploy181.py',
            'app/scripts/verify_owned_deploy181.py', 'app/scripts/test_verify_owned_deploy181.py',
            'docs/development/181-batch-code-plan.json']))

    def environment_files(self):
        return {name: b'# synthetic private environment\nCP_SECRET=never-print-fixture\n'
                for name in verifier.ENV_FILES}

    def test_observation_absent_or_exact_false_is_config_bound_not_enabled(self):
        for raw in (b'', b'CP_OBSERVABILITY_ENABLED=false\n'):
            files = {name: value + raw for name, value in self.environment_files().items()}
            before = deepcopy(files)
            result = verifier.observation_disabled(files)
            self.assertEqual(result, {'consumer_observation_enabled': False, 'configuration_bound': True,
                                      'checked_environment_files': sorted(verifier.ENV_FILES)})
            self.assertEqual(files, before)
            self.assertNotIn('never-print', json.dumps(result))
        files['additional.env'] = b'CP_OBSERVABILITY_ENABLED=false\n'
        self.assertIn('additional.env', verifier.observation_disabled(files)['checked_environment_files'])

    def test_observation_true_invalid_duplicate_values_fail_fixed_without_disclosure(self):
        invalid = [b'CP_OBSERVABILITY_ENABLED=' + value + b'\n' for value in
                   (b'true', b'False', b'0', b'', b' false', b'false ', b'"false"', b'false#comment', b'never-print-fixture')]
        invalid += [b'CP_OBSERVABILITY_ENABLED=false\nCP_OBSERVABILITY_ENABLED=false\n',
                    b'CP_OBSERVABILITY_ENABLED=false\nCP_OBSERVABILITY_ENABLED=true\n',
                    b'CP_OBSERVABILITY_ENABLED=false\r\n', b'CP_OBSERVABILITY_ENABLED=false\0\n']
        for name in (*verifier.ENV_FILES, 'additional.env'):
            for raw in invalid:
                files = {**self.environment_files(), name: raw}
                output = io.StringIO()
                with redirect_stdout(output), self.assertRaisesRegex(ValueError, '^Observation configuration differs\.$'):
                    verifier.observation_disabled(files)
                self.assertEqual(output.getvalue(), '')

    def test_observation_environment_bounds_and_safe_syntax_fail_closed(self):
        files = self.environment_files()
        for raw in (b'#' + b'x' * (1 << 20), b'CP_KEY=\xff\n', 'CP_OBSERVABILITY_ENABLED=false',
                    b'export CP_OBSERVABILITY_ENABLED=false\n', b' CP_OBSERVABILITY_ENABLED=false\n',
                    b'CP_KEY=one\nCP_KEY=two\n', b'CP_KEY=unsafe\\value\n', b'CP_KEY=unsafe' + bytes([96]) + b'value\n'):
            with self.assertRaisesRegex(ValueError, '^Observation configuration differs\.$'):
                verifier.observation_disabled({**files, 'notification.env': raw})
        for name in verifier.ENV_FILES:
            with self.assertRaisesRegex(ValueError, '^Observation configuration differs\.$'):
                verifier.observation_disabled({key: value for key, value in files.items() if key != name})
        with self.assertRaisesRegex(ValueError, '^Observation configuration differs\.$'):
            verifier.observation_disabled({**files, **{str(index) + '.env': b'' for index in range(26)}})

    def test_private_byte_reader_rejects_oversize_nonregular_or_linked_input(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'private.env'
            path.write_bytes(b'CP_SECRET=never-print-fixture\n')
            self.assertEqual(verifier.read_bytes(path), path.read_bytes())
            with self.assertRaises(ValueError):
                verifier.read_bytes(path, limit=1)
            with self.assertRaises(ValueError):
                verifier.read_bytes(Path(directory))
            info = path.stat()
            linked = type('SyntheticStat', (), {'st_mode': info.st_mode, 'st_size': info.st_size, 'st_nlink': 2})()
            with patch.object(verifier.Path, 'lstat', return_value=linked), patch.object(verifier.Path, 'open') as opened:
                with self.assertRaises(ValueError):
                    verifier.read_bytes(path)
                opened.assert_not_called()


if __name__ == '__main__':
    unittest.main()
