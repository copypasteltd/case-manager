"""Bounded source-snapshot obligations only: never a runner, reuse receipt or pass."""
from __future__ import annotations

import sys
if __name__ == '__main__':
    sys.dont_write_bytecode = True

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import unicodedata

MAX_RECORD_BYTES = 16 * 1024 * 1024
MAX_SOURCE_FILES = 100_000
CATALOG_VERSION = 185
WINDOWS = sys.platform == 'win32'
SHA256 = re.compile(r'[0-9a-f]{64}')
ATTEMPT = re.compile(r'[a-z0-9][a-z0-9-]{0,63}')
ERROR_TEXT = 'Impact metadata refused; no checks executed.'
LINUX_REQUIRED_TESTS = tuple('test_deployment_boundary.BrokerReleaseTests.' + name for name in (
    'test_preflight_and_live_service_use_the_same_literal_binary_and_configuration',
    'test_initial_switched_candidate_is_allowed_only_from_the_anchored_pending_record',
    'test_changed_configuration_or_broker_pin_cannot_be_launched',
    'test_unrecorded_and_relative_pointer_targets_are_never_resolved'))
POSIX_REQUIRED_TEST = 'test_native_release.TransitionTests.test_stage_public_ancestors_remain_traversable_under_private_umask'
# Static, reviewed hints only. No application/test modules are imported or discovered.
CATALOG = (
    ('client-types', 'npm run typecheck', 'app'),
    ('web-tests', 'npm run test --workspace @copypaste/web', 'app'),
    ('mobile-tests', 'npm run test --workspace @copypaste/mobile', 'app'),
    ('mobile-optimization-tests', 'npm run test:optimization172 --workspace @copypaste/mobile', 'app'),
    ('mobile-navigation-tests', 'npm run test:navigation174 --workspace @copypaste/mobile', 'app'),
    ('mobile-native-js-tests', 'npm run test:native-js --workspace @copypaste/mobile', 'app'),
    ('mobile-home-tests', 'npm run test:home --workspace @copypaste/mobile', 'app'),
    ('mobile-initialization-tests', 'npm run test:project-initialization --workspace @copypaste/mobile', 'app'),
    ('web-build', 'npm run build:web', 'app'),
    ('weapp-build', 'npm run build:weapp', 'app'),
    ('douyin-build', 'npm run build:tt', 'app'),
    ('android-js-build', 'npm run build:rn', 'app'),
    ('runtime-tests', 'npm run test --workspace @copypaste/agent-runtime', 'app'),
    ('backend-full', 'go test ./... -count=1 -json -p=1', 'app/backend'),
    ('release-contracts', 'python -B -m unittest discover -s app/deploy/release -p test_*.py -v', '.'),
    ('bootstrap-contracts', 'python -B -m unittest discover -s app/deploy/bootstrap -p test_*.py -v', '.'),
    ('tool-contracts', 'python -B app/scripts/native_ci_release.py --python-suite scripts', '.'),
    ('linux-release-boundaries', 'python -B app/scripts/native_ci_release.py --python-suite release', '.'),
    ('systemd-live-service', None, '.'),
)
ALL = frozenset(row[0] for row in CATALOG)
CLIENTS = frozenset(row[0] for row in CATALOG[:12])
MOBILE = frozenset(row[0] for row in CATALOG[2:8])
TOOLS = frozenset(('tool-contracts', 'release-contracts', 'bootstrap-contracts', 'linux-release-boundaries'))
REVIEWED_SCRIPTS = frozenset('app/scripts/' + name + '.py' for name in (
    'ci_impact185', 'test_ci_impact185', 'development_wave', 'test_development_wave',
    'run_optimization_batch', 'test_optimization_batch185', 'current_state', 'test_current_state',
    'native_ci_release', 'test_native_ci_discovery', 'test_native_ci_pg', 'test_native_ci_toolchain'))


class ImpactError(ValueError):
    """A bounded, payload-free refusal, not a check outcome."""


def _require(condition):
    if not condition:
        raise ImpactError(ERROR_TEXT)


def canonical(value) -> bytes:
    """Strict finite JSON, sorted keys, literal UTF-8 and no insignificant spaces."""
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':'),
                          allow_nan=False).encode('utf-8', errors='strict')
    except (TypeError, ValueError, UnicodeError, RecursionError, OverflowError):
        raise ImpactError(ERROR_TEXT) from None


def _path(value):
    _require(type(value) is str and bool(value))
    try:
        value.encode('utf-8', errors='strict')
    except UnicodeError:
        raise ImpactError(ERROR_TEXT) from None
    _require('\\' not in value and ':' not in value
             and all(unicodedata.category(char) != 'Cc' for char in value)
             and all(part not in ('', '.', '..') for part in value.split('/')))
    return value


def _sha(value):
    _require(type(value) is str and SHA256.fullmatch(value) is not None)
    return value


def _binding(binding):
    _require(type(binding) is dict and len(binding) <= MAX_SOURCE_FILES)
    folded = set()
    for name, digest in binding.items():
        key = _path(name).casefold()
        _require(key not in folded)
        folded.add(key)
        _sha(digest)
    return binding


def source_digest(binding) -> str:
    """The exact Wave.digest encoding, with cross-platform path validation."""
    value = hashlib.sha256()
    for name, digest in sorted(_binding(binding).items()):
        value.update(name.encode('utf-8') + b'\0' + digest.encode('ascii') + b'\0')
    return value.hexdigest()


def _checked_raw(raw, pin):
    _sha(pin)
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_RECORD_BYTES)
    _require(hashlib.sha256(raw).hexdigest() == pin)


def _pairs(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result)
        result[key] = value
    return result


def _constant(_value):
    raise ImpactError(ERROR_TEXT)


def _snapshot(raw):
    try:
        value = json.loads(raw.decode('utf-8', errors='strict'), object_pairs_hook=_pairs,
                           parse_constant=_constant)
        # Bound nesting and reject surrogate escapes / nonfinite numeric overflow anywhere,
        # including unconsumed metadata. Unknown fields never become result authority.
        pending = [(value, 0)]
        while pending:
            item, depth = pending.pop()
            _require(depth <= 128)
            if isinstance(item, str):
                item.encode('utf-8', errors='strict')
            elif isinstance(item, dict):
                pending.extend((child, depth + 1) for pair in item.items() for child in pair)
            elif isinstance(item, list):
                pending.extend((child, depth + 1) for child in item)
            elif isinstance(item, float):
                _require(math.isfinite(item))
        _require(type(value) is dict and value.get('passed') is True
                 and value.get('code_wave_complete') is True and value.get('tests_executed') is False)
        _require(type(value.get('increment')) is int and value['increment'] >= 168)
        _require(type(value.get('attempt')) is str and ATTEMPT.fullmatch(value['attempt']) is not None)
        binding = _binding(value.get('source_file_sha256'))
        _require(bool(binding) and _sha(value.get('source_sha256')) == source_digest(binding))
        archive = value.get('archive')
        _require(type(archive) is dict)
        _path(archive.get('file'))
        _sha(archive.get('sha256'))
        return value
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ImpactError(ERROR_TEXT) from None


def _consumers(path, kind):
    if kind == 'deleted':
        return ALL, 'deleted-input-conservative-full'
    if path in ('app/package.json', 'app/package-lock.json'):
        return ALL, 'workspace-dependency-contract-full'
    if re.fullmatch(r'docs/development/[0-9]+-batch-code-plan\.json', path):
        return ALL, 'selector-contract-full'
    if path.startswith('app/web/'):
        return frozenset(('client-types', 'web-tests', 'web-build')), 'web-source'
    if path.startswith('app/mobile/'):
        return MOBILE | {'client-types', 'weapp-build', 'douyin-build', 'android-js-build'}, 'shared-mobile-four-client'
    if path.startswith('app/packages/'):
        return CLIENTS | {'runtime-tests', 'backend-full'}, 'shared-contract-all-four-and-runtime'
    if path.startswith('app/agent-runtime/'):
        return frozenset(('runtime-tests', 'backend-full', 'client-types')), 'runtime-contract'
    if path.startswith(('app/skills/', 'docs/skills/')):
        return frozenset(('runtime-tests', 'backend-full', 'tool-contracts', 'linux-release-boundaries')), 'skill-runtime-release'
    if path.startswith('app/deploy/'):
        return TOOLS | {'systemd-live-service', 'backend-full'}, 'deployment-release-boundaries'
    if path.startswith('app/backend/'):
        return CLIENTS | {'runtime-tests', 'backend-full', 'release-contracts'}, 'backend-no-fine-go-pruning'
    if path in REVIEWED_SCRIPTS:
        return TOOLS, 'reviewed-ci-tool-contract'
    return ALL, 'unknown-path-conservative-full'


def plan_impact(before_raw: bytes, after_raw: bytes, *, before_sha256: str,
                after_sha256: str, mode='affected') -> dict:
    """Pure pinned JSON -> obligations; does not inspect sources, archives or tests."""
    _require(mode in ('affected', 'full'))
    # Both mandatory exact-byte pins are checked before parsing either document.
    _checked_raw(before_raw, before_sha256)
    _checked_raw(after_raw, after_sha256)
    before, after = _snapshot(before_raw), _snapshot(after_raw)
    old, new = before['source_file_sha256'], after['source_file_sha256']
    union = sorted(old.keys() | new.keys())
    _require(len({name.casefold() for name in union}) == len(union))
    changes = []
    inputs = {name: [] for name in ALL}
    reasons = {name: set() for name in ALL}
    for path in union:
        if old.get(path) == new.get(path):
            continue
        kind = 'added' if path not in old else 'deleted' if path not in new else 'modified'
        consumers, reason = _consumers(path, kind)
        changes.append({'path': path, 'kind': kind, 'before_sha256': old.get(path),
                        'after_sha256': new.get(path), 'consumers': sorted(consumers), 'reason_code': reason})
        for name in consumers:
            inputs[name].append(path)
            reasons[name].add(reason)
    rows = []
    for name, selector, cwd in CATALOG:
        required = mode == 'full' or bool(inputs[name])
        deferred = 'deferred-policy' if name == 'android-js-build' else (
            'deferred-no-current-declared-runner' if name == 'systemd-live-service' else None)
        row = {'id': name, 'label': 'check obligation, not a pass', 'required': required,
               'selection_state': ('deferred' if deferred else 'run_required') if required else 'not_selected',
               'execution_state': 'not_run', 'evidence_state': 'not_assessed', 'automatic_reuse': False,
               'selector': selector, 'selector_kind': 'command-hint-only', 'working_directory_hint': cwd,
               'deferred_reason': deferred, 'changed_inputs': inputs[name],
               'reason_codes': sorted(reasons[name] | ({'periodic-full-mode'} if mode == 'full' else set())),
               'input_scope': 'entire-declared-seal', 'scope': 'entire-declared-seal',
               'before_input_sha256': before['source_sha256'], 'after_input_sha256': after['source_sha256'],
               'before_source_sha256': before['source_sha256'], 'after_source_sha256': after['source_sha256'],
               'environment_requirements': {'execution_environment': 'not_assumed'},
               'native_proof': False, 'frozen_tests_discovered': False}
        if name == 'backend-full':
            row['environment_requirements']['owned_postgresql'] = True
        if name in ('tool-contracts', 'linux-release-boundaries'):
            row['selector_requirements'] = ['real executor supplies --python-evidence explicitly',
                                            'scripts suite discovers unittest contracts, not scenario CLIs']
        if name == 'linux-release-boundaries':
            row['required_test_ids'] = [*LINUX_REQUIRED_TESTS, POSIX_REQUIRED_TEST]
            row['environment_requirements'].update(native_linux=True, posix_filesystem=True,
                                                    implicit_windows_skip=False)
            row['proof_requirement'] = 'all five exact IDs must be discovered and pass on native Linux; no skip substitution'
        if name == 'systemd-live-service':
            row['environment_requirements'].update(native_linux=True, systemd=True)
        if name == 'android-js-build':
            row['android_apk_built'] = False
        rows.append(row)
    def summary(record, pin):
        return {'record_sha256': pin, 'source_sha256': record['source_sha256'],
                'increment': record['increment'], 'attempt': record['attempt'],
                'file_count': len(record['source_file_sha256'])}
    plan = {'catalog_version': CATALOG_VERSION, 'mode': mode,
            'purpose': 'daily-impact' if mode == 'affected' else 'full-periodic-obligations',
            'input_snapshots': {'before': summary(before, before_sha256), 'after': summary(after, after_sha256)},
            'changes': changes, 'catalog': rows,
            'coverage': {'source_paths_union': len(union), 'changed_paths': len(changes),
                         'unchanged_paths': len(union) - len(changes), 'catalog_entries': len(rows),
                         'required_checks': sum(row['required'] for row in rows),
                         'input_scope': 'entire-declared-seal; selection only is path-filtered'},
            'tests_executed': False, 'builds_executed': False, 'production_touched': False,
            'formal_acceptance': False, 'automatic_reuse': False, 'source_snapshot_only': True,
            'transitive_graph_complete': False, 'archives_verified': False,
            'caller_pin_not_upstream_authentication': True, 'native_proof': False,
            'frozen_tests_discovered': False, 'external_sdk_validated': False,
            'dependencies_validated': False, 'tool_versions_validated': False,
            'residual_unknowns': ['unregistered business scenarios', 'static catalog, not imported or discovered test IDs',
                                  'external SDKs, dependencies and tool versions not validated',
                                  'archive contents not read or verified; caller pins are not upstream authentication',
                                  'caller-only source metadata is not fresh test proof or prior failure reuse',
                                  'entire declared seal hashes are conservative supersets, not fine dependency closures']}
    plan['plan_sha256'] = hashlib.sha256(canonical(plan)).hexdigest()
    return plan


def _identity(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns,
            info.st_ctime_ns, getattr(info, 'st_file_attributes', 0), getattr(info, 'st_birthtime_ns', None))


def _same_path_handle(opened, initial):
    observed = _identity(opened)
    if not WINDOWS:
        return observed == initial
    # Windows path ctime is creation time, handle ctime is change time.
    # Bind APIs by common facts plus required creation identity; do not drop
    # either API's full before/after comparison below.
    _require(observed[7] is not None and initial[7] is not None)
    return observed[:5] + (observed[6], observed[7]) == initial[:5] + (initial[6], initial[7])


def _chain(path):
    result = []
    chain = [*reversed(path.parents), path]
    for entry in chain:
        info = entry.lstat()
        _require(not stat.S_ISLNK(info.st_mode)
                 and not getattr(info, 'st_file_attributes', 0) & getattr(stat, 'FILE_ATTRIBUTE_REPARSE_POINT', 0x400))
        _require(stat.S_ISREG(info.st_mode) if entry == path else stat.S_ISDIR(info.st_mode))
        result.append(_identity(info))
    return result


def _read_record(path):
    _require(isinstance(path, Path) and '..' not in path.parts)
    path = path.absolute()  # Do not resolve through, or silently strip, symlinks.
    initial = _chain(path)
    _require(0 < initial[-1][3] <= MAX_RECORD_BYTES)
    flags = os.O_RDONLY | getattr(os, 'O_BINARY', 0) | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_NONBLOCK', 0)
    with os.fdopen(os.open(path, flags), 'rb') as handle:
        opened = os.fstat(handle.fileno())
        _require(stat.S_ISREG(opened.st_mode) and _same_path_handle(opened, initial[-1]))
        opened_identity = _identity(opened)
        raw = handle.read(MAX_RECORD_BYTES + 1)
        _require(_identity(os.fstat(handle.fileno())) == opened_identity)
    _require(_chain(path) == initial and len(raw) == initial[-1][3])
    return raw


def read_plan(before: Path, before_sha256: str, after: Path, after_sha256: str, *, mode='affected') -> dict:
    """Read only two bounded regular pinned records; never read actual app sources."""
    try:
        _sha(before_sha256)
        _sha(after_sha256)
        return plan_impact(_read_record(before), _read_record(after),
                           before_sha256=before_sha256, after_sha256=after_sha256, mode=mode)
    except (OSError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        raise ImpactError(ERROR_TEXT) from None


class _Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise ImpactError(ERROR_TEXT)


def main(argv=None) -> int:
    try:
        parser = _Parser(add_help=False, allow_abbrev=False)
        for name in ('before', 'before-sha256', 'after', 'after-sha256'):
            parser.add_argument('--' + name, required=True)
        parser.add_argument('--mode', choices=('affected', 'full'), default='affected')
        args = parser.parse_args(argv)
        value = read_plan(Path(args.before), args.before_sha256, Path(args.after), args.after_sha256, mode=args.mode)
        payload = canonical(value)
        if hasattr(sys.stdout, 'buffer'):
            sys.stdout.buffer.write(payload)
        else:
            sys.stdout.write(payload.decode('utf-8'))
        return 0
    except (ImpactError, OSError, ValueError, TypeError, UnicodeError, RecursionError, OverflowError):
        sys.stderr.write(ERROR_TEXT + '\n')
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
