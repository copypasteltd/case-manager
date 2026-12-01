"""Sealed component fixtures; all subprocesses/compilers are replaced, never run."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_production_release as builder
import component_receipts as components
import build_native_runtime_release as runtime_packaging
from bundle import ReleaseError, canonical, digest, file_sha, inventory


def sources():
    names = [*components.COMMON, 'app/backend/go.mod', 'app/backend/go.sum', 'app/backend/cmd/platform/main.go',
             'app/backend/cmd/agent-native/main.go', 'app/backend/cmd/status-bridge/main.go',
             'app/web/src/App.tsx', 'app/web/package.json', 'app/scripts/static_assets.py',
             'app/agent-runtime/src/worker.ts', 'app/scripts/build_native_runtime_release.py',
             'app/skills/fixture/manifest.json', 'docs/skills/fixture.md',
             'app/packages/contracts/src/api.ts', *components.NODE_INPUTS, 'app/mobile/src/home.tsx']
    return [{'path': name, 'bytes': len(name), 'sha256': digest(name.encode())} for name in sorted(names)]


def versions():
    keys = ('go', 'npm', 'node', 'typescript', 'vite', 'python', 'zlib', 'go_binary_sha256', 'go_compile_sha256',
            'go_link_sha256', 'node_binary_sha256', 'npm_cli_sha256', 'typescript_sha256', 'vite_sha256')
    return {key: digest(key.encode()) if key.endswith('_sha256') else 'fixture-1' for key in keys}


def put(root, name, data=b'fixture'):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def bind(source, tools, profile='linux-amd64', skill_inputs=None, runtime_inputs=None):
    return components.current_bindings(source, tools, profile, skill_inputs,
                                       {'packages': [], 'files': []} if runtime_inputs is None else runtime_inputs)


def prior_build(root, source, bindings):
    package = root / 'package'
    for name in ('bin/platform', 'bin/agent-native', 'bin/status-bridge', 'web/index.html',
                 'web/assets/index-Ab12cd34.js', 'metadata/static-assets.json',
                 'runtime/app/agent-runtime/dist/worker.js', 'metadata/runtime.json'):
        put(package, name)
    put(package, 'metadata/source-inputs.json', canonical(source))
    sealed = components.seal_components(package, bindings)
    put(package, 'metadata/component-inputs.json', canonical(sealed))
    manifest = {'format': 1, 'target': 'linux-amd64',
                'source': {'base_commit': 'a' * 40, 'inputs_sha256': digest(canonical(source)), 'working_tree_dirty': True},
                'schema': [{'name': '0001_fixture.sql', 'sha256': 'b' * 64}], 'files': inventory(package)}
    put(package, 'release.json', canonical(manifest))
    receipt = components.sealed_receipt(package, source, bindings, digest(canonical(manifest)))
    path = put(root, components.RECEIPT, canonical(receipt))
    return receipt, file_sha(path)


class ComponentKeyTests(unittest.TestCase):
    def setUp(self):
        self.source, self.tools = sources(), versions()
        self.bindings = bind(self.source, self.tools)

    def keys(self, source=None, tools=None):
        return {row['component']: row['key'] for row in bind(
            self.source if source is None else source, self.tools if tools is None else tools)}

    def test_prefixed_stable_key_and_complete_scoped_sources(self):
        self.assertEqual(self.bindings, bind(self.source, self.tools))
        for row in self.bindings:
            binding = {key: value for key, value in row.items() if key != 'key'}
            self.assertEqual(row['key'], 'cp-component-v1-' + digest(canonical(binding)))
            self.assertTrue(row['inputs'])
            self.assertTrue(row['locks'])
            self.assertEqual(row['profile'], 'linux-amd64')
        self.assertEqual(len(self.bindings), 5)

    def test_source_and_lock_drift_invalidate_only_current_component_closure(self):
        original = self.keys()
        for path, affected in (('app/backend/cmd/platform/main.go', set(components.COMPONENTS[:3])),
                               ('app/web/src/App.tsx', {'web'}),
                               ('app/agent-runtime/src/worker.ts', {'runtime'}),
                               ('app/package-lock.json', {'web', 'runtime'}),
                               ('app/packages/contracts/src/api.ts', {'web', 'runtime'}),
                               ('app/mobile/src/home.tsx', set())):
            changed = deepcopy(self.source)
            next(row for row in changed if row['path'] == path)['sha256'] = 'c' * 64
            current = self.keys(changed)
            self.assertEqual({name for name in current if current[name] != original[name]}, affected)
        added = sorted([*self.source, {'path': 'app/web/src/New.tsx', 'bytes': 0, 'sha256': digest(b'')}], key=lambda row: row['path'])
        self.assertNotEqual(self.keys(added)['web'], original['web'])

    def test_tool_flags_profile_builder_and_missing_inputs_invalidate(self):
        for key in ('go', 'go_compile_sha256', 'node', 'typescript', 'typescript_sha256', 'vite', 'python', 'zlib'):
            changed = {**self.tools, key: 'changed'}
            self.assertNotEqual(self.keys(tools=changed), self.keys())
        flags = deepcopy(components.FLAGS)
        flags['platform']['argv'].append('-race')
        with patch.object(components, 'FLAGS', flags):
            self.assertNotEqual(self.keys()['platform'], self.bindings[0]['key'])
        with self.assertRaises(ReleaseError):
            bind(self.source, self.tools, 'other-profile')
        for missing in ('app/backend/go.sum', 'app/package-lock.json', components.COMMON[0]):
            with self.assertRaises(ReleaseError):
                bind([row for row in self.source if row['path'] != missing], self.tools)
        changed = deepcopy(self.source)
        next(row for row in changed if row['path'] == components.COMMON[0])['sha256'] = 'c' * 64
        self.assertTrue(all(self.keys(changed)[name] != self.keys()[name] for name in components.COMPONENTS))

    def test_private_duplicate_and_unsafe_source_inventory_is_refused(self):
        for name in ('app/.local/private.json', 'app/web/.env.production', 'app/node_modules/a.js',
                     'app/web/dist/index.js', '../escape', 'app/a:secret'):
            with self.assertRaises(ReleaseError):
                components.checked_sources([{'path': name, 'bytes': 1, 'sha256': 'a' * 64}])
        with self.assertRaises(ReleaseError):
            components.checked_sources([self.source[0], self.source[0]])


class ComponentAssemblyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.source, self.tools = sources(), versions()
        self.bindings = bind(self.source, self.tools)
        self.prior = self.root / 'prior'
        self.receipt, self.pin = prior_build(self.prior, self.source, self.bindings)

    def test_exact_pinned_prior_outputs_copy_only_components_and_preserve_receipt(self):
        before = (self.prior / components.RECEIPT).read_bytes()
        receipt = components.load_reusable(self.prior, self.pin, self.bindings)
        target = self.root / 'assembly'
        target.mkdir()
        components.copy_reusable(self.prior, target, receipt)
        self.assertEqual(components.seal_components(target, self.bindings), receipt['components'])
        self.assertFalse((target / 'release.json').exists())
        self.assertFalse((target / 'metadata/source-inputs.json').exists())
        self.assertEqual((self.prior / components.RECEIPT).read_bytes(), before)

    def test_unrelated_mobile_change_keeps_current_keys_but_full_source_is_retained(self):
        changed = deepcopy(self.source)
        next(row for row in changed if row['path'].startswith('app/mobile/'))['sha256'] = 'd' * 64
        current = bind(changed, self.tools)
        self.assertEqual(current, self.bindings)
        loaded = components.load_reusable(self.prior, self.pin, current)
        self.assertEqual(loaded['source'], self.source)
        self.assertNotEqual(changed, loaded['source'])

    def test_tamper_missing_added_and_private_output_fail_closed(self):
        target = self.prior / 'package/web/assets/index-Ab12cd34.js'
        expected = target.read_bytes()
        target.write_bytes(b'tampered')
        with self.assertRaises(ReleaseError):
            components.load_reusable(self.prior, self.pin, self.bindings)
        target.unlink()
        with self.assertRaises(ReleaseError):
            components.load_reusable(self.prior, self.pin, self.bindings)
        target.write_bytes(expected)
        for name in ('web/assets/extra-Ab12cd34.js', 'web/.env'):
            extra = put(self.prior / 'package', name)
            with self.assertRaises(ReleaseError):
                components.load_reusable(self.prior, self.pin, self.bindings)
            extra.unlink()
        target.write_bytes(b'late tamper')
        destination = self.root / 'new'
        destination.mkdir()
        with self.assertRaises(ReleaseError):
            components.copy_reusable(self.prior, destination, self.receipt)
        self.assertEqual(list(destination.iterdir()), [])

    def test_current_source_tool_flag_or_receipt_drift_never_reuses(self):
        for name in ('app/web/src/App.tsx', 'app/package-lock.json', 'app/backend/go.sum'):
            changed = deepcopy(self.source)
            next(row for row in changed if row['path'] == name)['sha256'] = 'e' * 64
            with self.assertRaises(ReleaseError):
                components.load_reusable(self.prior, self.pin, bind(changed, self.tools))
        with self.assertRaises(ReleaseError):
            components.load_reusable(self.prior, self.pin, bind(self.source, {**self.tools, 'node': 'different'}))
        raw = (self.prior / components.RECEIPT).read_bytes()
        changed = deepcopy(self.receipt)
        changed['components'][0]['flags']['argv'].append('-race')
        path = put(self.prior, components.RECEIPT, canonical(changed))
        with self.assertRaises(ReleaseError):
            components.load_reusable(self.prior, self.pin, self.bindings)
        with self.assertRaises(ReleaseError):
            components.load_reusable(self.prior, file_sha(path), self.bindings)
        path.write_bytes(raw)
        with self.assertRaises(ReleaseError):
            components.load_reusable(self.prior, '0' * 64, self.bindings)


class RuntimeDependencyInputTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.app = self.root / 'app'
        put(self.app, 'package.json', canonical({'name': 'fixture-app'}))
        put(self.app, 'package-lock.json', b'{}')
        put(self.app, 'agent-runtime/package.json', canonical({'dependencies': {'@fixture/root': '1'}}))
        put(self.app, 'agent-runtime/dist/worker.js')
        put(self.app, 'skills/fixture/manifest.json', canonical({'state': 'draft'}))
        put(self.root, 'docs/skills/fixture.md')
        self.module = self.app / 'node_modules/@fixture/root'
        put(self.module, 'package.json', canonical({'name': '@fixture/root', 'version': '1',
            'dependencies': {'leaf': '1', 'optional': '1'}, 'optionalDependencies': {'optional': '1'}}))
        self.included = put(self.module, 'lib/index.js', b'actual dependency bytes')
        put(self.module, 'LICENSE', b'license')
        for name in ('test/private.js', 'fixtures/private.json', '.env', '.local/private.txt', 'native.node', 'image.png'):
            put(self.module, name, b'not packaged')
        put(self.module, 'node_modules/leaf/package.json', canonical({'name': 'leaf', 'version': '1'}))
        put(self.module, 'node_modules/leaf/index.cjs', b'exact nested resolution')
        put(self.app, 'node_modules/leaf/package.json', canonical({'name': 'leaf', 'version': '2'}))
        put(self.app, 'node_modules/leaf/index.cjs', b'unselected hoisted version')

    def test_inventory_matches_actual_packaged_dependency_bytes_and_filters(self):
        current = components.runtime_dependency_inputs(self.app, runtime_packaging)
        output = self.app / '.local/runtime-output'
        runtime_packaging.create_release(output, app=self.app)
        actual = [{'path': row['path'], 'bytes': row['bytes'], 'sha256': row['sha256']}
                  for row in inventory(output) if '/node_modules/' in row['path']]
        self.assertEqual(actual, current['files'])
        self.assertEqual([row['path'] for row in current['packages']],
                         ['app/node_modules/@fixture/root', 'app/node_modules/@fixture/root/node_modules/leaf'])
        self.assertEqual(len(current['files']), 5)
        self.assertEqual(current, components.runtime_dependency_inputs(self.app, runtime_packaging))

    def test_included_mutation_addition_deletion_invalidates_runtime_only_and_reuse(self):
        current = components.runtime_dependency_inputs(self.app, runtime_packaging)
        source, tools = sources(), versions()
        original = bind(source, tools, runtime_inputs=current)
        prior = self.root / 'prior'
        _, pin = prior_build(prior, source, original)
        self.included.write_bytes(b'changed installed dependency with same source and lock')
        changed = components.runtime_dependency_inputs(self.app, runtime_packaging)
        bindings = bind(source, tools, runtime_inputs=changed)
        self.assertEqual([row['key'] for row in original[:4]], [row['key'] for row in bindings[:4]])
        self.assertNotEqual(original[4]['key'], bindings[4]['key'])
        with self.assertRaises(ReleaseError):
            components.load_reusable(prior, pin, bindings)
        extra = put(self.module, 'lib/added.js')
        added = components.runtime_dependency_inputs(self.app, runtime_packaging)
        self.assertNotEqual(changed, added)
        extra.unlink()
        self.included.unlink()
        self.assertNotEqual(changed, components.runtime_dependency_inputs(self.app, runtime_packaging))

    def test_unselected_and_omitted_files_do_not_invalidate_but_resolution_drift_does(self):
        current = components.runtime_dependency_inputs(self.app, runtime_packaging)
        put(self.module, 'test/private.js', b'changed ignored fixture')
        put(self.module, 'native.node', b'changed excluded binary')
        put(self.app, 'node_modules/leaf/index.cjs', b'changed unselected hoisted dependency')
        self.assertEqual(current, components.runtime_dependency_inputs(self.app, runtime_packaging))
        (self.module / 'node_modules/leaf/index.cjs').unlink()
        (self.module / 'node_modules/leaf/package.json').unlink()
        self.assertNotEqual(current, components.runtime_dependency_inputs(self.app, runtime_packaging))
        (self.module / 'package.json').unlink()
        with self.assertRaises(ValueError):
            components.runtime_dependency_inputs(self.app, runtime_packaging)
        with self.assertRaises(ReleaseError):
            components.current_bindings(sources(), versions())


class BuildEntryPointTests(unittest.TestCase):
    def test_default_fresh_then_explicit_reuse_has_zero_compile_and_identical_artifact(self):
        with tempfile.TemporaryDirectory() as temporary:
            root, calls = Path(temporary), []
            app = root / 'app'
            for name in builder.RELEASE_TOOLS:
                put(app, 'deploy/release/' + name)
            put(app, 'backend/migrations/0001_fixture.sql')
            put(app, 'web/dist/private-stale.ts')
            put(app, 'web/tsconfig.tsbuildinfo')
            put(app, 'agent-runtime/dist/stale.js')
            source, tools = sources(), versions()

            def fake_command(argv, cwd, log, extra=None):
                calls.append(argv)
                log.write_bytes(b'synthetic command did not execute')
                if argv[1] == 'build':
                    raw = bytearray(20)
                    raw[:5], raw[18:20] = b'\x7fELF\x02', b'\x3e\x00'
                    put(Path(argv[argv.index('-o') + 1]).parent, Path(argv[argv.index('-o') + 1]).name, bytes(raw))
                elif argv[-1] == 'build:web':
                    self.assertFalse((app / 'web/dist').exists())
                    self.assertFalse((app / 'web/tsconfig.tsbuildinfo').exists())
                    put(app, 'web/dist/index.html', b'<html>fixture</html>')
                    put(app, 'web/dist/assets/index-Ab12cd34.js', b'fixture JS')
                    put(app, 'web/dist/brand/logo-dark.png', b'dark fixture')
                    put(app, 'web/dist/brand/logo-light.png', b'light fixture')
                else:
                    self.assertFalse((app / 'agent-runtime/dist').exists())
                    put(app, 'agent-runtime/dist/worker.js', b'fixture compiled JS')
                return {'exit_code': 0, 'fixture_only': True}

            class FakeRuntimePackager:
                @staticmethod
                def skill_release_inputs(*args):
                    return []

                @staticmethod
                def create_release(output, **kwargs):
                    put(output, 'app/agent-runtime/dist/worker.js', b'fixture runtime JS')
                    return {'created_at': 'not artifact identity', 'all_skills_remain_draft': True, 'release_sha256': 'a' * 64}

            with patch.object(builder, 'APP', app), patch.object(builder, 'ROOT', root), \
                 patch.object(builder, 'inputs', return_value=source), \
                 patch.object(builder, 'native_tool', side_effect=lambda name: name), \
                 patch.object(builder, 'tool_versions', return_value=tools), \
                 patch.object(builder, 'runtime_packager', return_value=FakeRuntimePackager), \
                 patch.object(builder, 'runtime_dependency_inputs', return_value={'packages': [], 'files': []}) as dependency_inputs, \
                 patch.object(builder, 'command', side_effect=fake_command), \
                 patch.object(builder.subprocess, 'check_output', side_effect=lambda argv, **kwargs: b'a' * 40 if argv[1] == 'rev-parse' else b'dirty'):
                # Source archive uses current paths, independently of the mocked inventory reader.
                for row in source:
                    put(root, row['path'], row['path'].encode())
                fresh = builder.build(app / '.local/fresh')
                self.assertEqual(len(calls), 5)
                self.assertTrue(all(row['status'] == 'fresh' and row['compiled_this_attempt'] for row in fresh['component_builds']))
                prior_receipt = (app / '.local/fresh/components.json').read_bytes()
                put(app, 'web/dist/now-tampered.js')
                reused = builder.build(app / '.local/reused', reuse_components=app / '.local/fresh',
                                       reuse_components_sha256=fresh['component_receipt_sha256'])
                self.assertEqual(len(calls), 5)
                self.assertEqual(reused['commands'], [])
                self.assertTrue(all(row['status'] == 'reused' and not row['compiled_this_attempt'] for row in reused['component_builds']))
                self.assertEqual(fresh['archive_sha256'], reused['archive_sha256'])
                self.assertEqual(fresh['manifest_sha256'], reused['manifest_sha256'])
                self.assertEqual((app / '.local/fresh/components.json').read_bytes(), prior_receipt)
                changed = {'packages': [], 'files': [{'path': 'app/node_modules/fixture/index.js', 'bytes': 1, 'sha256': 'c' * 64}]}
                dependency_inputs.side_effect = [{'packages': [], 'files': []}, changed]
                with self.assertRaisesRegex(ReleaseError, 'drifted before reuse'):
                    builder.build(app / '.local/dependency-drift', reuse_components=app / '.local/fresh',
                                  reuse_components_sha256=fresh['component_receipt_sha256'])
                self.assertEqual(len(calls), 5)
                dependency_inputs.side_effect = None
                with self.assertRaises(ReleaseError):
                    builder.build(app / '.local/refused', reuse_components=app / '.local/fresh', reuse_components_sha256='0' * 64)
                self.assertEqual(len(calls), 5)
                dependency_inputs.side_effect = [{'packages': [], 'files': []}, changed]
                with self.assertRaisesRegex(ReleaseError, 'changed during packaging'):
                    builder.build(app / '.local/fresh-dependency-drift')
                self.assertEqual(len(calls), 10)
                self.assertFalse((app / '.local/fresh-dependency-drift/build.json').exists())

    def test_environment_flags_and_private_overrides_cannot_hide_in_receipt_key(self):
        with patch.dict(builder.os.environ, {'GOFLAGS': '-race', 'NODE_OPTIONS': '--require private.js',
                                            'VITE_SECRET': 'fixture-private', 'CP_SECRET': 'fixture-private'}, clear=False):
            environment = builder.build_environment()
            self.assertEqual(environment['GOFLAGS'], '')
            self.assertNotIn('NODE_OPTIONS', environment)
            self.assertNotIn('VITE_SECRET', environment)
            self.assertNotIn('CP_SECRET', environment)
        with self.assertRaises(ReleaseError):
            builder.build(Path('unused'), reuse_components=Path('prior'))
        with self.assertRaises(ReleaseError):
            builder.build(Path('unused'), profile='unsupported')


if __name__ == '__main__':
    unittest.main()
