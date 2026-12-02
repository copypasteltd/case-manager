"""Source/packaging regressions only; never sign or claim a real company Skill."""
import hashlib
import io
import json
import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import build_native_runtime_release as packaging
import build_production_release as production
from bundle import ReleaseError


class SkillReleasePackagingTests(unittest.TestCase):
    def test_no_overlay_preserves_original_draft_packaging_contract(self):
        self.assertEqual(packaging.skill_release_inputs(Path('/not-used'), (), None, None), [])
        with self.assertRaises(ValueError):
            packaging.skill_release_inputs(Path('/not-used'), (), Path('/unrequested'), 'a' * 64)

    def test_overlay_requires_independent_external_trust_and_receipt_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / 'repository/app'
            app.mkdir(parents=True)
            candidate = root / 'published'
            candidate.mkdir()
            trust = root / 'synthetic-policy.json'
            trust.write_text('{}', encoding='utf-8')
            with self.assertRaises(ValueError):
                packaging.skill_release_inputs(app, [(candidate, 'a' * 64)], None, None)
            internal = app.parent / 'policy.json'
            internal.write_text('{}', encoding='utf-8')
            with self.assertRaises(ValueError):
                packaging.skill_release_inputs(app, [(candidate, 'a' * 64)], internal, 'b' * 64)
            with patch.object(packaging, 'inspect_skill_release', return_value={'skill_id': 'project-briefing'}):
                with self.assertRaises(ValueError):
                    packaging.skill_release_inputs(app, [(candidate, 'a' * 64), (candidate, 'a' * 64)], trust, 'b' * 64)

    def test_invokes_current_trusted_compiled_verifier_without_provider_environment(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / 'repository/app'
            verifier = app / 'agent-runtime/dist/skill-release.js'
            verifier.parent.mkdir(parents=True)
            verifier.write_text('// synthetic trusted-verifier path fixture; never executed', encoding='utf-8')
            summary = {'skill_id': 'project-briefing', 'skill_sha256': 'c' * 64, 'stage': 'published',
                       'receipt_sha256': 'a' * 64, 'trust_policy_sha256': 'b' * 64,
                       'actual_model_invoked_by_producer': False}
            captured = []

            def run(command, **kwargs):
                captured.append((command, kwargs))
                return SimpleNamespace(returncode=0, stdout=json.dumps(summary).encode())

            with patch.object(packaging.shutil, 'which', return_value=str(root / 'trusted-node')), \
                    patch.object(packaging.subprocess, 'run', side_effect=run), \
                    patch.dict(packaging.os.environ, {'OPENAI_API_KEY': 'synthetic-must-not-be-inherited', 'CP_DATABASE_URL': 'synthetic-not-a-connection'}):
                self.assertEqual(packaging.inspect_skill_release(app, root / 'candidate', 'a' * 64, root / 'policy', 'b' * 64), summary)
            command, arguments = captured[0]
            self.assertEqual(command[1], str(verifier))
            self.assertNotIn('OPENAI_API_KEY', arguments['env'])
            self.assertNotIn('CP_DATABASE_URL', arguments['env'])
            self.assertIn('--candidate-sha256', command)
            self.assertIn('--trust-sha256', command)

    def test_nonpublished_or_unverified_reports_cannot_be_packaged(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / 'app'
            script = app / 'agent-runtime/dist/skill-release.js'
            script.parent.mkdir(parents=True)
            script.write_text('// synthetic', encoding='utf-8')
            for report in [{'stage': 'tested'}, {'stage': 'pilot'}, {'stage': 'published', 'actual_model_invoked_by_producer': True}]:
                with patch.object(packaging.shutil, 'which', return_value='trusted-node'), \
                        patch.object(packaging.subprocess, 'run', return_value=SimpleNamespace(returncode=0, stdout=json.dumps(report).encode())):
                    with self.assertRaises(ValueError):
                        packaging.inspect_skill_release(app, root / 'candidate', 'a' * 64, root / 'policy', 'b' * 64)

    def test_overlay_changes_only_approved_manifest_and_retains_public_chain(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            app = root / 'repository/app'
            output = root / 'output'
            candidate = root / 'candidate'
            name = 'app/skills/project-briefing/manifest.json'
            reference = 'docs/skills/execution-boundaries.md'
            source = {'skill_id': 'project-briefing', 'state': 'draft', 'version': '1.2.0'}
            published = {**source, 'state': 'published'}
            values = {name: json.dumps(published).encode(), reference: b'synthetic shared reference',
                      'source-manifest.json': json.dumps(source).encode()}
            for base, rows in [(candidate, values), (output, {name: json.dumps(source).encode(), reference: values[reference]}),
                               (app.parent, {name: json.dumps(source).encode()})]:
                for relative, data in rows.items():
                    target = base / relative
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(data)
            (candidate / 'release.json').write_text('{"synthetic_only":true}', encoding='utf-8')
            rows = [{'path': relative, 'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()} for relative, data in values.items()]
            summary = {'skill_id': 'project-briefing', 'files': rows}
            with patch.object(packaging, 'inspect_skill_release', return_value=summary):
                packaging.copy_skill_release(app, output, candidate, 'a' * 64, summary, root / 'trust', 'b' * 64)
            self.assertEqual(json.loads((output / name).read_text()), published)
            self.assertEqual(json.loads((app.parent / name).read_text()), source)
            self.assertEqual((output / reference).read_bytes(), values[reference])
            self.assertTrue((output / 'skill-releases/project-briefing/release.json').is_file())
            self.assertTrue((output / 'skill-releases/project-briefing/source-manifest.json').is_file())


class ProductionSkillOverlayCLITests(unittest.TestCase):
    report = {'passed': True, 'release_id': 'synthetic-no-build', 'manifest_sha256': 'a' * 64,
              'files': 0, 'migrations': 0, 'production_ready': False}

    def test_no_overlay_cli_preserves_draft_defaults_without_building(self):
        with patch.object(sys, 'argv', ['build_production_release.py', '--output', 'synthetic-output']), \
                patch.object(production, 'build', return_value=self.report) as build, \
                patch.object(sys, 'stdout', io.StringIO()):
            production.main()
        build.assert_called_once_with(Path('synthetic-output'), [], None, None, None, None, production.PROFILE)

    def test_overlay_cli_forwards_explicit_candidate_and_independent_policy(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'source-draft-manifest.json'
            original = b'{"state":"draft","synthetic_only":true}'
            source.write_bytes(original)
            candidate, trust, output = root / 'approved-candidate', root / 'company-policy', root / 'output'
            arguments = ['build_production_release.py', '--output', str(output),
                         '--skill-release', str(candidate), '--skill-release-sha256', 'a' * 64,
                         '--skill-trust-policy', str(trust), '--skill-trust-sha256', 'b' * 64]
            with patch.object(sys, 'argv', arguments), \
                    patch.object(production, 'build', return_value=self.report) as build, \
                    patch.object(sys, 'stdout', io.StringIO()):
                production.main()
            build.assert_called_once_with(output, [(candidate, 'a' * 64)], trust, 'b' * 64, None, None, production.PROFILE)
            self.assertEqual(source.read_bytes(), original)

    def test_overlay_cli_rejects_unpaired_candidate_digest_before_build(self):
        for arguments in [['--skill-release', 'candidate'], ['--skill-release-sha256', 'a' * 64]]:
            with patch.object(sys, 'argv', ['build_production_release.py', '--output', 'synthetic', *arguments]), \
                    patch.object(production, 'build') as build, \
                    patch.object(sys, 'stderr', io.StringIO()):
                with self.assertRaises(ReleaseError):
                    production.main()
                build.assert_not_called()


if __name__ == '__main__':
    unittest.main()
