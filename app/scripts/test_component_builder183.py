"""Matching builder fixtures use real assembly and only synthetic compiler outputs."""
from contextlib import ExitStack
from copy import deepcopy
import ast
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import build_production_release as builder
import component_receipts as components
from bundle import ReleaseError, digest, inventory
from test_component_receipts import put, sources, versions


class BuilderFixture:
    def __enter__(self):
        self.stack = ExitStack()
        self.root = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.app, self.calls = self.root / 'app', []
        self.source, self.tools = sources(), versions()
        self.dependencies = {'packages': [], 'files': []}
        for row in self.source:
            put(self.root, row['path'], row['path'].encode())
        for name in builder.RELEASE_TOOLS:
            put(self.app, 'deploy/release/' + name)
        put(self.app, 'scripts/npm-plan-empty183', b'')
        put(self.app, 'backend/migrations/0001_fixture.sql')
        put(self.app, 'web/dist/stale.ts')
        put(self.app, 'web/tsconfig.tsbuildinfo')
        put(self.app, 'agent-runtime/dist/stale.js')
        fixture = self

        class RuntimePackager:
            @staticmethod
            def skill_release_inputs(*args):
                return []

            @staticmethod
            def create_release(output, **kwargs):
                raw = (fixture.app / 'agent-runtime/dist/worker.js').read_bytes()
                put(output, 'app/agent-runtime/dist/worker.js', raw)
                return {'created_at': 'ignored clock', 'all_skills_remain_draft': True,
                        'release_sha256': digest(raw)}

        self.packager = RuntimePackager
        replacements = {'APP': self.app, 'ROOT': self.root, 'inputs': lambda: deepcopy(self.source),
                        'native_tool': lambda name: name, 'tool_versions': lambda *args: deepcopy(self.tools),
                        'runtime_packager': lambda: self.packager,
                        'runtime_dependency_inputs': lambda *args: deepcopy(self.dependencies),
                        'command': self.command}
        for name, value in replacements.items():
            self.stack.enter_context(patch.object(builder, name, value))
        self.stack.enter_context(patch.object(builder.subprocess, 'check_output',
            side_effect=lambda argv, **kwargs: b'a' * 40 if argv[1] == 'rev-parse' else b'dirty'))
        return self

    def __exit__(self, *args):
        return self.stack.__exit__(*args)

    def key(self, name):
        return next(row['key'].encode() for row in components.current_bindings(self.source, self.tools,
            skill_inputs={'approved': [], 'trust_policy_sha256': None}, runtime_inputs=self.dependencies)
            if row['component'] == name)

    def command(self, argv, cwd, log, extra=None):
        self.calls.append(argv)
        log.write_bytes(b'synthetic compiler; no process executed')
        if argv[1] == 'build':
            target = Path(argv[argv.index('-o') + 1])
            raw = bytearray(20)
            raw[:5], raw[18:20] = b'\x7fELF\x02', b'\x3e\x00'
            put(target.parent, target.name, bytes(raw) + self.key(target.name))
        elif argv[-1] == 'build:web':
            assert not (self.app / 'web/dist').exists()
            assert not (self.app / 'web/tsconfig.tsbuildinfo').exists()
            put(self.app, 'web/dist/index.html', b'<html>fixture</html>')
            put(self.app, 'web/dist/assets/index-Ab12cd34.js', self.key('web'))
            put(self.app, 'web/dist/brand/logo-dark.png', b'dark')
            put(self.app, 'web/dist/brand/logo-light.png', b'light')
        else:
            assert argv[-1] == 'build:runtime' and not (self.app / 'agent-runtime/dist').exists()
            put(self.app, 'agent-runtime/dist/worker.js', self.key('runtime'))
        return {'command': [Path(argv[0]).name, *argv[1:]], 'exit_code': 0, 'fixture_only': True}

    def build(self, name, **kwargs):
        return builder.build(self.app / '.local' / name, **kwargs)

    def prior(self):
        report = self.build('prior')
        self.calls.clear()
        self.reuse = {'reuse_matching_components': self.app / '.local/prior',
                      'reuse_components_sha256': report['component_receipt_sha256']}
        return report

    def change(self, path):
        raw = b'candidate changed: ' + path.encode()
        put(self.root, path, raw)
        next(row for row in self.source if row['path'] == path).update(bytes=len(raw), sha256=digest(raw))


class MatchingBuildTests(unittest.TestCase):
    def assert_unsealed(self, fixture, name):
        output = fixture.app / '.local' / name
        self.assertTrue(output.is_dir())
        for filename in ('build.json', 'components.json', 'manifest.sha256', 'copypaste-linux-amd64.tar.gz'):
            self.assertFalse((output / filename).exists(), filename)

    def test_default_and_legacy_reuse_keep_identical_artifact_and_commands(self):
        with BuilderFixture() as f:
            fresh = f.prior()
            self.assertEqual(len(fresh['commands']), 5)
            self.assertNotIn('matching_plan', fresh)
            strict = f.build('strict', reuse_components=f.app / '.local/prior',
                             reuse_components_sha256=fresh['component_receipt_sha256'])
            self.assertEqual(strict['commands'], [])
            self.assertEqual(strict['archive_sha256'], fresh['archive_sha256'])
            self.assertNotIn('matching_plan', strict)
            matching = f.build('matching', **f.reuse)
            self.assertEqual(f.calls, [])
            self.assertEqual(matching['matching_plan']['compiler_count'], 0)
            self.assertEqual(matching['archive_sha256'], fresh['archive_sha256'])
            self.assertTrue(all(row['status'] == 'reused' and not row['compiled_this_attempt']
                                for row in matching['component_builds']))
            f.change('app/web/src/App.tsx')
            with self.assertRaises(ReleaseError):
                f.build('strict-drift', reuse_components=f.app / '.local/prior',
                        reuse_components_sha256=fresh['component_receipt_sha256'])
            self.assertEqual(f.calls, [])

    def exercise(self, changed, expected):
        with BuilderFixture() as f:
            prior = f.prior()
            prior_bytes = (f.app / '.local/prior/components.json').read_bytes()
            f.change(changed)
            mixed = f.build('mixed', **f.reuse)
            self.assertEqual(len(f.calls), len(expected))
            self.assertEqual(len(mixed['commands']), len(expected))
            self.assertEqual(mixed['matching_plan']['compiler_count'], len(expected))
            self.assertEqual([row['component'] for row in mixed['component_builds'] if row['compiled_this_attempt']], expected)
            self.assertEqual([row['component'] for row in mixed['matching_plan']['components'] if row['disposition'] == 'fresh'], expected)
            self.assertEqual(mixed['reuse']['receipt_sha256'], prior['component_receipt_sha256'])
            f.calls.clear()
            fresh = f.build('candidate-fresh')
            self.assertEqual(len(f.calls), 5)
            self.assertEqual(mixed['archive_sha256'], fresh['archive_sha256'])
            self.assertEqual(mixed['manifest_sha256'], fresh['manifest_sha256'])
            self.assertEqual(prior_bytes, (f.app / '.local/prior/components.json').read_bytes())

    def test_web_only_compiles_one_and_matches_same_candidate_fresh(self):
        self.exercise('app/web/src/App.tsx', ['web'])

    def test_runtime_only_compiles_one(self):
        self.exercise('app/agent-runtime/src/worker.ts', ['runtime'])

    def test_backend_change_compiles_all_three_go_leaves(self):
        self.exercise('app/backend/cmd/platform/main.go', list(components.COMPONENTS[:3]))

    def test_common_builder_change_compiles_all_five_without_key_scope_changes(self):
        self.exercise(components.COMMON[0], list(components.COMPONENTS))

    def test_stale_prior_or_refreshed_inputs_abort_before_copy_or_compile(self):
        for drift in ('prior', 'source', 'tools', 'dependencies', 'plan'):
            with self.subTest(drift=drift), BuilderFixture() as f:
                f.prior()
                if drift == 'prior':
                    put(f.app / '.local/prior/package', 'web/assets/index-Ab12cd34.js', b'tampered')
                with ExitStack() as stack:
                    copied = stack.enter_context(patch.object(builder, 'copy_matching', wraps=builder.copy_matching))
                    if drift == 'source':
                        changed = deepcopy(f.source)
                        changed[0]['sha256'] = 'c' * 64
                        stack.enter_context(patch.object(builder, 'inputs', side_effect=[deepcopy(f.source), changed]))
                    elif drift == 'tools':
                        stack.enter_context(patch.object(builder, 'tool_versions', side_effect=[deepcopy(f.tools), {**f.tools, 'node': 'changed'}]))
                    elif drift == 'dependencies':
                        stack.enter_context(patch.object(builder, 'runtime_dependency_inputs', side_effect=[deepcopy(f.dependencies), {'packages': [], 'files': [{'path': 'app/node_modules/x/index.js', 'bytes': 1, 'sha256': 'c' * 64}]}]))
                    elif drift == 'plan':
                        original = builder.plan_components
                        count = []
                        def changed_plan(*args, **kwargs):
                            value = original(*args, **kwargs)
                            count.append(1)
                            return value if len(count) == 1 else {**value, 'plan_sha256': 'c' * 64}
                        stack.enter_context(patch.object(builder, 'plan_components', side_effect=changed_plan))
                    with self.assertRaises(ReleaseError):
                        f.build('refused', **f.reuse)
                    copied.assert_not_called()
                self.assertEqual(f.calls, [])
                self.assert_unsealed(f, 'refused')

    def test_copy_or_compile_failure_preserves_partial_staging_without_success_receipt(self):
        for phase in ('copy', 'compile'):
            with self.subTest(phase=phase), BuilderFixture() as f:
                f.prior()
                f.change('app/web/src/App.tsx')
                def fail_copy(prior, target, *args):
                    put(target, 'bin/platform', b'partial copy')
                    raise OSError('synthetic copy failure')
                target = 'copy_matching' if phase == 'copy' else 'command'
                effect = fail_copy if phase == 'copy' else ReleaseError('synthetic compiler failure')
                with patch.object(builder, target, side_effect=effect), self.assertRaises((OSError, ReleaseError)):
                    f.build('failed', **f.reuse)
                self.assert_unsealed(f, 'failed')
                self.assertTrue((f.app / '.local/failed/package/bin/platform').exists())


class ReadonlyPlanAndCLITests(unittest.TestCase):
    def test_cli_disables_local_import_bytecode_for_every_argparse_spelling(self):
        tree = ast.parse(Path(builder.__file__).read_text(encoding='utf-8'))
        guard = next(node for node in tree.body if isinstance(node, ast.If) and getattr(node, 'lineno', 1000) < 30)
        first_local = next(node.lineno for node in tree.body if isinstance(node, ast.ImportFrom) and node.module == 'bundle')
        self.assertLess(guard.lineno, first_local)
        for argv in (['--plan-components', 'prior'], ['--plan-components=prior'], ['--plan-c=prior'], ['--help'], ['--output', 'fresh']):
            marker = type('State', (), {'dont_write_bytecode': False, 'argv': ['builder', *argv]})()
            exec(compile(ast.Module(body=[guard], type_ignores=[]), '<readonly-import-guard>', 'exec'), {'__name__': '__main__', 'sys': marker})
            self.assertIs(marker.dont_write_bytecode, True)


    def test_readonly_plan_never_writes_copies_cleans_compiles_or_packages(self):
        with BuilderFixture() as f:
            f.prior()
            before = inventory(f.app / '.local/prior/package')
            with ExitStack() as stack:
                for name in ('mkdir', 'write_bytes', 'write_text', 'chmod', 'unlink'):
                    stack.enter_context(patch.object(Path, name, side_effect=AssertionError('planning wrote a path')))
                for name in ('command', 'clean_compiled', 'copy_matching', 'copy_public_tree', 'write_archive'):
                    stack.enter_context(patch.object(builder, name, side_effect=AssertionError('planning staged an artifact')))
                stack.enter_context(patch.object(builder.zipfile, 'ZipFile', side_effect=AssertionError('planning archived sources')))
                stack.enter_context(patch.object(f.packager, 'create_release', side_effect=AssertionError('planning created runtime')))
                with patch.object(builder, 'tool_versions', return_value=f.tools) as tools:
                    plan = builder.plan_reuse(f.reuse['reuse_matching_components'], f.reuse['reuse_components_sha256'])
                    self.assertTrue(all(call.args[-1] == f.app / 'scripts/npm-plan-empty183' for call in tools.call_args_list))
            self.assertEqual(plan['compiler_count'], 0)
            self.assertEqual(before, inventory(f.app / '.local/prior/package'))
            self.assertEqual(f.calls, [])
            self.assertEqual(list((f.app / '.local').iterdir()), [f.app / '.local/prior'])

    def test_readonly_npm_configuration_is_empty_distinct_from_global_and_never_created(self):
        with BuilderFixture() as f:
            controlled = builder.plan_userconfig()
            self.assertEqual(controlled.read_bytes(), b'')
            environment = builder.build_environment(controlled)
            self.assertNotEqual(environment['npm_config_userconfig'], environment['npm_config_globalconfig'])
            controlled.write_bytes(b'not-empty')
            with self.assertRaises(ReleaseError):
                builder.plan_userconfig()
            controlled.unlink()
            with self.assertRaises(ReleaseError):
                builder.plan_userconfig()
            self.assertFalse(controlled.exists())

    def test_readonly_plan_rejects_overrides_and_input_tool_or_dependency_drift(self):
        with BuilderFixture() as f:
            f.prior()
            put(f.app, '.env.production', b'not authorized')
            with self.assertRaises(ReleaseError):
                builder.plan_reuse(f.reuse['reuse_matching_components'], f.reuse['reuse_components_sha256'])
            (f.app / '.env.production').unlink()
            changed = deepcopy(f.source)
            changed[0]['sha256'] = 'c' * 64
            for name, values in (('inputs', [f.source, changed]),
                                 ('tool_versions', [f.tools, {**f.tools, 'node': 'changed'}]),
                                 ('runtime_dependency_inputs', [f.dependencies, {'packages': [], 'files': [{}]}])):
                with self.subTest(name=name), patch.object(builder, name, side_effect=values), self.assertRaises(ReleaseError):
                    builder.plan_reuse(f.reuse['reuse_matching_components'], f.reuse['reuse_components_sha256'])

    def test_main_forwards_default_strict_matching_and_prints_full_plan(self):
        report = {'passed': True, 'release_id': 'synthetic', 'manifest_sha256': 'a' * 64,
                  'files': 1, 'migrations': 1, 'production_ready': False}
        pin = 'a' * 64
        for mode in (None, '--reuse-components', '--reuse-matching-components'):
            argv = ['builder', '--output', 'new'] + ([] if mode is None else [mode, 'prior', '--reuse-components-sha256', pin])
            with patch.object(sys, 'argv', argv), patch.object(builder, 'build', return_value=report) as build, patch.object(sys, 'stdout', io.StringIO()):
                self.assertEqual(builder.main(), report)
            expected = (Path('new'), [], None, None, Path('prior') if mode == '--reuse-components' else None,
                        None if mode is None else pin, builder.PROFILE)
            build.assert_called_once_with(*expected, **({'reuse_matching_components': Path('prior')} if mode == '--reuse-matching-components' else {}))
        plan = {'kind': 'matching-component-plan183', 'compiler_count': 0, 'components': []}
        with patch.object(builder, 'plan_reuse', return_value=plan) as planner, patch.object(builder, 'build') as build, patch.object(sys, 'stdout', io.StringIO()) as output:
            self.assertEqual(builder.main(['--plan-components', 'prior', '--reuse-components-sha256', pin]), plan)
            self.assertEqual(json.loads(output.getvalue()), plan)
            planner.assert_called_once_with(Path('prior'), pin, builder.PROFILE)
            build.assert_not_called()

    def test_direct_reuse_rejects_unpaired_or_conflicting_modes_and_overlays_before_output(self):
        with BuilderFixture() as f:
            for kwargs in ({'reuse_matching_components': Path('prior')},
                           {'reuse_components_sha256': 'a' * 64},
                           {'reuse_components': Path('prior'), 'reuse_matching_components': Path('prior'), 'reuse_components_sha256': 'a' * 64},
                           {'reuse_matching_components': Path('prior'), 'reuse_components_sha256': 'a' * 64, 'trust_policy': Path('policy')}):
                with self.subTest(kwargs=kwargs), self.assertRaises(ReleaseError):
                    f.build('forbidden', **kwargs)
                self.assertFalse((f.app / '.local/forbidden').exists())
                self.assertEqual(f.calls, [])

    def test_cli_pairing_modes_output_and_overlays_fail_before_build(self):
        pin = ['--reuse-components-sha256', 'a' * 64]
        cases = [[], ['--output', 'new', *pin], ['--reuse-matching-components', 'prior'],
                 ['--plan-components', 'prior', *pin, '--output', 'new'],
                 ['--output', 'new', '--reuse-components', 'prior', '--reuse-matching-components', 'prior', *pin],
                 ['--plan-components', 'prior', *pin, '--skill-release', 'skill', '--skill-release-sha256', 'b' * 64]]
        with patch.object(builder, 'build') as build, patch.object(builder, 'plan_reuse') as plan, patch.object(sys, 'stderr', io.StringIO()):
            for argv in cases:
                with self.subTest(argv=argv), self.assertRaises((ReleaseError, SystemExit)):
                    builder.main(argv)
            build.assert_not_called()
            plan.assert_not_called()


if __name__ == '__main__':
    unittest.main()
