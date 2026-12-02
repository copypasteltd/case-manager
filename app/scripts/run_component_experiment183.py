"""Explicit native183 compiler-count experiment on sealed source; never a deployment.

The existing App.tsx gets a declared comment only inside this owned copy, then is
restored before exit. The canonical baseline is the deliverable, never the fixture.
"""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys

# -I intentionally drops the script directory; bind the reviewed local tools.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_production_release as builder
from component_validation183 import validate_component_experiment
from bundle import canonical, digest, file_sha, read_json, require

ROOT = Path(__file__).resolve().parents[2]
FIXTURE_PATH = 'app/web/src/App.tsx'
FIXTURE_SUFFIX = b'\n// SYNTHETIC 183 matching-component invalidation fixture only.\n'

def verify_sources(root, freeze):
    rows = freeze.get('source_file_sha256')
    require(isinstance(rows, dict) and 0 < len(rows) <= 20000, 'Exact sealed source inventory required.')
    for name, expected in rows.items():
        require(isinstance(name, str) and not Path(name).is_absolute() and chr(92) not in name and ':' not in name and all(part not in ('', '.', '..') for part in name.split('/')), 'Unsafe sealed source path.')
        path = builder.no_links(root / name)
        require(path.is_file() and path.stat().st_size <= 128 << 20 and file_sha(path) == expected, 'Sealed source bytes differ.')
    h = hashlib.sha256()
    for name, expected in sorted(rows.items()):
        h.update(name.encode() + b'\0' + expected.encode('ascii') + b'\0')
    require(h.hexdigest() == freeze.get('source_sha256'), 'Sealed source digest differs.')
    return True


def build_counts(value):
    return {row['component']: row['status'] for row in value['component_builds']}


def write_once(path, value):
    with path.open('xb') as out:
        out.write(canonical(value))


def run(output, freeze_path, freeze_sha256):
    output, freeze_path = Path(output).absolute(), Path(freeze_path).absolute()
    require(os.name == 'posix' and os.getuid() != 0, 'Use a non-root native POSIX experiment copy.')
    require(not output.exists() and (ROOT / 'app/.local').resolve() in output.resolve().parents, 'Use a new owned experiment directory under app/.local.')
    builder.no_links(output)
    require(file_sha(freeze_path) == freeze_sha256, 'Exact experiment source freeze pin required.')
    freeze = read_json(freeze_path.read_bytes())
    require(freeze.get('increment') == 183 and freeze.get('passed') is True and freeze.get('tests_executed') is False, 'Complete183source seal required.')
    verify_sources(ROOT, freeze)
    output.mkdir(parents=True, mode=0o700)
    fixed = builder.no_links(ROOT / FIXTURE_PATH)
    original = fixed.read_bytes()
    before_sources = builder.inputs()
    baseline = builder.build(output / 'baseline-fresh')
    require(all(value == 'fresh' for value in build_counts(baseline).values()) and len(baseline['commands']) == 5, 'Canonical baseline must compile all five components.')
    baseline_pin = baseline['component_receipt_sha256']
    unchanged_plan = builder.plan_reuse(output / 'baseline-fresh', baseline_pin)
    write_once(output / 'plan-unchanged.json', unchanged_plan)
    unchanged = builder.build(output / 'unchanged-matching', reuse_components_sha256=baseline_pin,
                              reuse_matching_components=output / 'baseline-fresh')
    require(unchanged['commands'] == [], 'Unchanged matching assembly must not compile.')
    candidate = original + FIXTURE_SUFFIX
    restored = False
    try:
        with fixed.open('wb') as stream:
            stream.write(candidate)
        source = builder.inputs()
        prior_by = {row['path']: row for row in before_sources}
        current_by = {row['path']: row for row in source}
        require(set(prior_by) == set(current_by) and [name for name in prior_by if prior_by[name] != current_by[name]] == [FIXTURE_PATH], 'Experiment must change exactly the declared existing Web source.')
        candidate_plan = builder.plan_reuse(output / 'baseline-fresh', baseline_pin)
        write_once(output / 'plan-candidate.json', candidate_plan)
        mixed = builder.build(output / 'candidate-matching', reuse_components_sha256=baseline_pin,
                              reuse_matching_components=output / 'baseline-fresh')
        fresh = builder.build(output / 'candidate-fresh')
        def components(directory):
            return read_json((directory / 'components.json').read_bytes())
        summary = validate_component_experiment(
            baseline=baseline, unchanged=unchanged, candidate_mixed=mixed, candidate_fresh=fresh,
            plan_unchanged=unchanged_plan, plan_candidate=candidate_plan,
            baseline_components=components(output / 'baseline-fresh'),
            unchanged_components=components(output / 'unchanged-matching'),
            mixed_components=components(output / 'candidate-matching'),
            fresh_components=components(output / 'candidate-fresh'))
        require(fixed.read_bytes() == candidate, 'Experiment fixture source changed concurrently; refuse automatic restoration.')
    finally:
        if fixed.read_bytes() == candidate:
            with fixed.open('wb') as stream:
                stream.write(original)
            restored = True
    require(restored and fixed.read_bytes() == original, 'Experiment fixture was not restored.')
    verify_sources(ROOT, freeze)
    require(builder.inputs() == before_sources, 'Canonical application inputs changed during experiment.')
    value = {'increment': 183, 'passed': True, 'source_sha256': freeze['source_sha256'],
             'freeze_sha256': freeze_sha256, 'source_unchanged_after_restoration': True,
             'candidate_is_fixture_only': True, 'candidate': {'path': FIXTURE_PATH,
                 'before_sha256': digest(original), 'candidate_sha256': digest(candidate),
                 'suffix_sha256': digest(FIXTURE_SUFFIX), 'restored': True},
             'native_linux': True, 'uid': os.getuid(), 'production_touched': False,
             'existing_permissions_changed': False, 'summary': summary,
             'builds': {'baseline': baseline, 'unchanged': unchanged, 'candidate_mixed': mixed, 'candidate_fresh': fresh},
             'plans': {'unchanged': unchanged_plan, 'candidate': candidate_plan},
             'source_repository_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip(),
             'source_repository_isolated_reconstruction': True, 'formal_acceptance': False}
    write_once(output / 'experiment.json', value)
    return value


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--freeze', required=True, type=Path)
    parser.add_argument('--freeze-sha256', required=True)
    args = parser.parse_args(argv)
    result = run(args.output, args.freeze, args.freeze_sha256)
    print(json.dumps({key: result[key] for key in ('increment', 'passed', 'source_sha256', 'candidate_is_fixture_only', 'summary')}))

if __name__ == '__main__':
    main()
