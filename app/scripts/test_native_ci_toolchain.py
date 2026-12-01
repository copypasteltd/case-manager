"""Read-only toolchain metadata contracts; no selected binary is ever executed."""
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

APP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(APP / 'deploy/release'))
import pg_native as pg


class NativeToolchainTests(unittest.TestCase):
    def manifest(self, root):
        def record(relative):
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            data = ('synthetic metadata only: ' + relative).encode()
            path.write_bytes(data)
            return {'path': str(path), 'sha256': hashlib.sha256(data).hexdigest()}
        return {'format': 1, 'binaries': {name: record('bin/' + name) for name in ('postgres', 'initdb', 'pg_ctl', 'psql')},
                'libpq': record('lib/libpq.so.5.18'),
                'extensions': {name: record(relative) for name, relative in (
                    ('pg_trgm-control', 'share/extension/pg_trgm.control'),
                    ('pg_trgm-sql', 'share/extension/pg_trgm--1.6.sql'), ('pg_trgm-library', 'lib/pg_trgm.so'))},
                'loader_environment': {'LD_LIBRARY_PATH': str(root / 'lib')},
                'service_identities': [{'name': 'copypaste-db', 'uid': 1901, 'groups': [1901]}]}

    def test_absolute_binary_libpq_extension_digests_and_report_limits(self):
        with tempfile.TemporaryDirectory() as temporary:
            manifest = self.manifest(Path(temporary))
            before = {path: Path(path).stat().st_mode for path in
                      [row['path'] for row in [*manifest['binaries'].values(), manifest['libpq'], *manifest['extensions'].values()]]}
            with patch('subprocess.run') as process, patch('subprocess.check_output') as probe:
                report = pg.inspect_toolchain(manifest)
            process.assert_not_called()
            probe.assert_not_called()
            self.assertEqual(len(report['files']), 8)
            self.assertEqual(report['binaries']['psql'], manifest['binaries']['psql']['path'])
            self.assertEqual(report['loader_environment'], manifest['loader_environment'])
            self.assertTrue(report['read_only'])
            for key in ('linkage_observed', 'root_execution_probed', 'service_execution_probed'):
                self.assertFalse(report[key])
            for row in report['files']:
                self.assertTrue(row['reader_readable'])
                self.assertIn('root_mode_reachable', row)
                self.assertEqual(set(row['service_mode_reachable']), {'copypaste-db'})
            self.assertEqual(before, {path: Path(path).stat().st_mode for path in before})

    def test_missing_corrupt_relative_or_unreviewed_loader_records_fail_closed(self):
        with tempfile.TemporaryDirectory() as temporary:
            manifest = self.manifest(Path(temporary))
            changed = copy.deepcopy(manifest)
            changed['libpq']['sha256'] = '0' * 64
            bad = [changed]
            changed = copy.deepcopy(manifest)
            changed['binaries']['psql']['path'] = 'relative/psql'
            bad.append(changed)
            changed = copy.deepcopy(manifest)
            changed['extensions']['pg_trgm-control']['path'] = str(Path(temporary) / 'missing.control')
            bad.append(changed)
            for loader in ({'LD_PRELOAD': '/unreviewed'}, {'LD_LIBRARY_PATH': str(Path(temporary) / 'old14')}, {'LD_LIBRARY_PATH': ''}):
                changed = copy.deepcopy(manifest)
                changed['loader_environment'] = loader
                bad.append(changed)
            for value in bad:
                with self.subTest(value=value), self.assertRaises(pg.PgNativeError):
                    pg.inspect_toolchain(value)

    def test_service_identity_is_explicit_and_cannot_claim_a_root_service_probe(self):
        with tempfile.TemporaryDirectory() as temporary:
            manifest = self.manifest(Path(temporary))
            for identities in ([{'name': 'db', 'uid': 0, 'groups': [0]}],
                               [{'name': 'db', 'uid': True, 'groups': [1901]}],
                               [{'name': 'db', 'uid': 1901, 'groups': [1901, 1901]}],
                               manifest['service_identities'] * 2):
                with self.subTest(identities=identities), self.assertRaises(pg.PgNativeError):
                    pg.inspect_toolchain({**manifest, 'service_identities': identities})

    def test_manifest_is_bounded_and_rejects_duplicate_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = self.manifest(root)
            path = root / 'toolchain.json'
            path.write_text(json.dumps(manifest))
            self.assertEqual(pg.read_toolchain(path)['manifest_sha256'], pg.inspect_toolchain(manifest)['manifest_sha256'])
            path.write_text('{"format":1,"format":1}')
            with self.assertRaises(pg.PgNativeError):
                pg.read_toolchain(path)
            path.write_bytes(b' ' * ((1 << 20) + 1))
            with self.assertRaises(pg.PgNativeError):
                pg.read_toolchain(path)

    def test_posix_reachability_only_reports_mode_bits_without_permission_changes(self):
        from types import SimpleNamespace
        import stat
        path = Path('/synthetic/pg/bin/psql') if os.name == 'posix' else Path('C:/synthetic/pg/bin/psql')
        def info(part):
            mode = stat.S_IFREG | 0o755 if part == path else stat.S_IFDIR | (0o700 if part.name == 'pg' else 0o755)
            return SimpleNamespace(st_uid=0, st_gid=0, st_mode=mode)
        with patch.object(pg.os, 'name', 'posix'), patch.object(Path, 'lstat', info):
            self.assertTrue(pg._reachable(path, {'uid': 0, 'groups': []}, True))
            self.assertFalse(pg._reachable(path, {'uid': 1901, 'groups': [1901]}, True))


if __name__ == '__main__':
    unittest.main()
