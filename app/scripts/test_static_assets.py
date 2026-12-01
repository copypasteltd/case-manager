"""Synthetic static-output contracts only; never a live Nginx or performance test."""
from copy import deepcopy
import gzip
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import static_assets as assets
from bundle import ReleaseError, canonical, digest, file_sha, inventory, write_archive
import catalog
from controller import Coordinator, Paths


class StaticAssetsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source = self.root / 'dist'
        self.source.mkdir()
        self.put('index.html', b'<html>synthetic only</html>')
        self.put('assets/index-Ab12cd34.js', b'export const fixture = 1;\n' * 100)
        self.put('assets/index-Ef56gh78.css', b'body { color: #123; }\n' * 100)

    def put(self, name, raw):
        path = self.source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)
        return path

    def test_deterministic_mtime_zero_no_filename_and_exact_manifest_hashes(self):
        first = assets.copy_web(self.source, self.root / 'one')
        os.utime(self.source / 'assets/index-Ab12cd34.js', (123456, 123456))
        second = assets.copy_web(self.source, self.root / 'two')
        self.assertEqual(first, second)
        for row in first['files']:
            original = (self.root / 'one' / row['path']).read_bytes()
            compressed = (self.root / 'one' / row['gzip_path']).read_bytes()
            self.assertEqual(compressed, (self.root / 'two' / row['gzip_path']).read_bytes())
            self.assertEqual(gzip.decompress(compressed), original)
            self.assertEqual(compressed[4:8], b'\0\0\0\0')
            self.assertEqual(compressed[3] & 8, 0)  # FNAME is absent, not an empty host name.
            self.assertEqual(row['sha256'], digest(original))
            self.assertEqual(row['gzip_sha256'], digest(compressed))
            self.assertEqual(row['bytes'], len(original))
            self.assertEqual(row['gzip_bytes'], len(compressed))
        self.assertFalse((self.root / 'one/index.html.gz').exists())
        self.assertEqual(assets.verify_static_manifest(self.root / 'one', first), first)
        self.assertIn('not-wire-or-UI-performance', first['budget']['measurement'])

    def test_only_allowlisted_hash_text_is_precompressed_not_binary_or_root(self):
        for extension in ('txt', 'svg', 'json', 'xml', 'webmanifest'):
            self.put('assets/text-Ab12cd34.' + extension, b'synthetic public asset')
        self.put('assets/photo-Ab12cd34.png', b'\x89PNG\r\nfixture')
        self.put('assets/font-Ab12cd34.woff2', b'wOF2fixture')
        self.put('robots.txt', b'User-agent: *')
        self.put('theme-init.js', b'document.documentElement.dataset.theme = \"light\";')
        self.put('brand/logo-dark.png', b'\x89PNGdark-fixture')
        self.put('brand/logo-light.png', b'\x89PNGlight-fixture')
        result = assets.copy_web(self.source, self.root / 'out')
        self.assertEqual(len(result['files']), 7)
        for name in ('brand/logo-dark.png', 'brand/logo-light.png'):
            self.assertEqual((self.root / 'out' / name).read_bytes(), (self.source / name).read_bytes())
            self.assertFalse((self.root / 'out' / (name + '.gz')).exists())
        for name in ('assets/photo-Ab12cd34.png.gz', 'assets/font-Ab12cd34.woff2.gz', 'robots.txt.gz', 'theme-init.js.gz'):
            self.assertFalse((self.root / 'out' / name).exists())

    def test_second_pass_verifies_existing_gzip_without_double_recursion(self):
        result = assets.copy_web(self.source, self.root / 'one')
        before = inventory(self.root / 'one')
        self.assertEqual(assets.static_manifest(self.root / 'one', create=True), result)
        self.assertEqual(inventory(self.root / 'one'), before)
        self.assertEqual(assets.copy_web(self.root / 'one', self.root / 'two'), result)
        self.assertFalse(list((self.root / 'two').rglob('*.gz.gz')))

    def test_private_sources_unknown_assets_and_nested_paths_are_refused_before_copy(self):
        for name in ('.env', '.env.production', 'server.key', 'private.pem', 'source.ts',
                     'assets/index-Ab12cd34.js.map', 'assets/config-Ab12cd34.env',
                     'assets/source-Ab12cd34.ts', 'assets/main.js', 'assets/nested/file-Ab12cd34.js',
                     'private/file-Ab12cd34.txt', 'brand/secret.png', 'brand/logo-dark.png.gz',
                     'assets/main-Ab12cd34.js.gz.gz', 'index.html.gz'):
            with self.subTest(name=name):
                path = self.put(name, b'synthetic private input')
                with self.assertRaises(ReleaseError):
                    assets.copy_web(self.source, self.root / 'refused')
                self.assertFalse((self.root / 'refused').exists())
                path.unlink()
                if path.parent not in (self.source, self.source / 'assets'):
                    path.parent.rmdir()

    def test_already_gzipped_original_inline_source_map_and_private_key_are_refused(self):
        for raw in (assets.deterministic_gzip(b'not a JS source'), b'//# sourceMappingURL=data:application/json;base64,e30=',
                    b'-----BEGIN PRIVATE KEY-----\nsynthetic only'):
            with self.subTest(raw=raw[:20]):
                self.put('assets/index-Ab12cd34.js', raw)
                with self.assertRaises(ReleaseError):
                    assets.copy_web(self.source, self.root / 'refused')
                self.assertFalse((self.root / 'refused').exists())

    def test_tampered_orphan_binary_sidecars_and_manifest_drift_are_refused(self):
        result = assets.copy_web(self.source, self.root / 'one')
        target = self.root / 'one/assets/index-Ab12cd34.js.gz'
        expected = target.read_bytes()
        for raw in (b'not gzip', assets.deterministic_gzip(b'wrong original')):
            target.write_bytes(raw)
            with self.assertRaises(ReleaseError):
                assets.verify_static_manifest(self.root / 'one', result)
        target.write_bytes(expected)
        changed = deepcopy(result)
        changed['files'][0]['bytes'] += 1
        with self.assertRaises(ReleaseError):
            assets.verify_static_manifest(self.root / 'one', changed)
        for name in ('assets/orphan-Ab12cd34.txt.gz', 'assets/image-Ab12cd34.png.gz'):
            path = self.root / 'one' / name
            path.write_bytes(expected)
            with self.assertRaises(ReleaseError):
                assets.static_manifest(self.root / 'one', create=True)
            path.unlink()

    def test_symlink_file_and_directory_are_never_followed(self):
        outside = self.root / 'private'
        outside.write_bytes(b'synthetic not public')
        target = self.source / 'assets/link-Ab12cd34.js'
        try:
            target.symlink_to(outside)
        except OSError:
            self.skipTest('Native host does not grant symlink creation; Linux CI must execute this fixture.')
        with self.assertRaises(ReleaseError):
            assets.copy_web(self.source, self.root / 'out')
        target.unlink()
        target.symlink_to(self.root, target_is_directory=True)
        with self.assertRaises(ReleaseError):
            assets.copy_web(self.source, self.root / 'out')

    def test_fixed_profile_budget_and_file_bounds_fail_closed(self):
        with self.assertRaises(ReleaseError):
            assets.copy_web(self.source, self.root / 'wrong-profile', 'unknown')
        with patch.dict(assets.BUDGETS, {'fixture': {key: 1 for key in assets.BUDGETS['linux-amd64']}}):
            with self.assertRaises(ReleaseError):
                assets.copy_web(self.source, self.root / 'budget', 'fixture')
        self.assertFalse(list((self.root / 'budget').rglob('*.gz')))
        with patch.object(assets, 'MAX_FILE_BYTES', 1), self.assertRaises(ReleaseError):
            assets.public_files(self.source)
        with patch.object(assets, 'MAX_FILES', 1), self.assertRaises(ReleaseError):
            assets.public_files(self.source)
        with patch.object(assets, 'MAX_TOTAL_BYTES', 1), self.assertRaises(ReleaseError):
            assets.public_files(self.source)


class NginxStaticContractTests(unittest.TestCase):
    def test_only_application_assets_locations_gain_static_gzip_and_vary(self):
        http = {'hostname': '192.168.196.204', 'listen_address': '192.168.196.204',
                'transport': 'intranet-http', 'http_port': 18480, 'api_port': 18440}
        for site in (catalog.nginx_http_site(http), catalog.nginx_site('case.example.invalid')):
            block = site.split('location /assets/ {', 1)[1].split('}', 1)[0]
            self.assertIn('gzip_static on;', block)
            self.assertIn('gzip_vary on;', block)
            self.assertIn('alias /opt/copypaste/assets/;', block)
            self.assertIn('expires 1y;', block)
            self.assertNotIn('add_header', block)  # Preserve inherited security headers.
            self.assertEqual(site.count('gzip_static on;'), 1)
            self.assertIn('add_header Cache-Control no-store;', site)
        self.assertNotIn('ssl', catalog.nginx_http_site(http))
        self.assertNotIn('return 308', catalog.nginx_http_site(http))

    def test_existing_immutable_assets_stage_keeps_exact_gzip_across_release_switches(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            paths = Paths(*[root / name for name in ('installation', 'configuration', 'state', 'units')], root / 'nginx.conf')
            for directory in (paths.root, paths.config_root, paths.state, paths.units):
                directory.mkdir()
            coordinator = Coordinator(paths, object(), strict=False)
            gzip_name = 'web/assets/index-Ab12cd34.js.gz'
            expected = assets.deterministic_gzip(b'fixture')
            archives = []
            for number in (1, 2, 3):
                package = root / ('package-' + str(number))
                for name in ('bin/platform', 'bin/agent-native', 'bin/status-bridge', 'web/index.html',
                             'runtime/app/agent-runtime/dist/worker.js', 'metadata/runtime.json',
                             'web/assets/index-Ab12cd34.js', gzip_name):
                    path = package / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(expected if name == gzip_name else b'fixture')
                manifest = {'format': 1, 'target': 'linux-amd64',
                            'source': {'base_commit': 'a' * 40, 'inputs_sha256': str(number) * 64, 'working_tree_dirty': True},
                            'schema': [{'name': '0001_fixture.sql', 'sha256': 'b' * 64}], 'files': inventory(package)}
                (package / 'release.json').write_bytes(canonical(manifest))
                archive = root / (str(number) + '.tar.gz')
                receipt = write_archive(package, archive)
                archives.append((archive, receipt))
            for archive, receipt in archives[:2]:
                coordinator.stage(archive, receipt['manifest_sha256'])
                self.assertEqual((paths.root / 'assets/index-Ab12cd34.js.gz').read_bytes(), expected)
            (paths.root / 'assets/index-Ab12cd34.js.gz').chmod(0o644)
            (paths.root / 'assets/index-Ab12cd34.js.gz').write_bytes(b'tampered')
            third_archive, third_receipt = archives[2]
            self.assertFalse((paths.root / 'releases' / third_receipt['release_id']).exists())
            with self.assertRaisesRegex(ReleaseError, 'Existing static asset collision'):
                coordinator.stage(third_archive, third_receipt['manifest_sha256'])
            self.assertEqual((paths.root / 'assets/index-Ab12cd34.js.gz').read_bytes(), b'tampered')


if __name__ == '__main__':
    unittest.main()
