"""Manual native Linux CI: disposable local PG, full checks, sealed server bundle.

Only the artifacts subdirectory is uploaded. No deployment credentials, SSH,
production activation, virtualization or Android signing are used by this job.
Python discovery evidence separates portable contracts from native POSIX proof.
"""
import argparse
import ast
import base64
from datetime import datetime, timezone
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import socket
import subprocess
import sys
import time
import unittest
from urllib.parse import quote

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
PRIVATE = APP / '.local/ci-native/private'
ARTIFACTS = APP / '.local/ci-native/artifacts'
sys.path.insert(0, str(APP / 'deploy/release'))
from bundle import ReleaseError, canonical, file_sha, require
from pg_native import clean_runner_environment, native_environment, psql_environment, read_toolchain
from build_production_release import build

# These four cases cannot be replaced by a portable pointer double. A native
# claim needs their actual discovered IDs and terminal pass outcomes.
LINUX_REQUIRED_TESTS = tuple('test_deployment_boundary.BrokerReleaseTests.' + name for name in (
    'test_preflight_and_live_service_use_the_same_literal_binary_and_configuration',
    'test_initial_switched_candidate_is_allowed_only_from_the_anchored_pending_record',
    'test_changed_configuration_or_broker_pin_cannot_be_launched',
    'test_unrecorded_and_relative_pointer_targets_are_never_resolved'))
POSIX_REQUIRED_TEST = 'test_native_release.TransitionTests.test_stage_public_ancestors_remain_traversable_under_private_umask'
PYTHON_SUITES = {'release': APP / 'deploy/release', 'bootstrap': APP / 'deploy/bootstrap', 'scripts': APP / 'scripts'}


def child_env():
    return child_env_from(os.environ)


def child_env_from(value):
    # In particular PG*, loader and Python injection variables never reach a
    # tool, test, build or cleanup merely because they existed in the runner.
    return clean_runner_environment(value)


def native_run(command, name, env=None, cwd=ROOT, stdin=None, *, native=False):
    log = PRIVATE / (name + '.log')
    environment = dict(env or {}) if native else {**child_env(), **(env or {})}
    try:
        with log.open('xb') as stream:
            result = subprocess.run(command, cwd=cwd, env=environment, input=stdin,
                                    stdin=subprocess.DEVNULL if stdin is None else None,
                                    stdout=stream, stderr=subprocess.STDOUT)
    except (OSError, subprocess.SubprocessError):
        raise ReleaseError('Native CI command failed; private diagnostics retained.') from None
    require(result.returncode == 0, 'Native CI command failed; private diagnostics retained.')
    return {'name': name, 'exit_code': 0, 'raw_log_sha256': file_sha(log)}


def python_suite_inventory(name):
    require(name in PYTHON_SUITES, 'Unknown Python CI suite.')
    directory = PYTHON_SUITES[name]
    rows = []
    # Every test_*.py is inventoried. scripts also contains historical native
    # scenario CLI wrappers with import-time DB/build effects: do not import
    # those as unittest modules or report their import as a test pass.
    for path in sorted(directory.glob('test_*.py')):
        tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
        uses_unittest = any((isinstance(node, ast.Import) and any(alias.name == 'unittest' for alias in node.names))
                            or (isinstance(node, ast.ImportFrom) and node.module == 'unittest') for node in tree.body)
        selected = name != 'scripts' or uses_unittest
        rows.append({'path': path.relative_to(ROOT).as_posix(), 'module': path.stem, 'source_sha256': file_sha(path),
                     'selected': selected, 'classification': 'unittest-tool-contract' if selected else 'scenario-cli-not-unittest',
                     'disposition': 'discover-all-test-ids' if selected else 'deferred-scenario-cli; separate-backend-suite-is-not-equivalent-proof'})
    require(rows and any(row['selected'] for row in rows), 'Python CI suite has no selected test sources.')
    return rows


def _flatten_tests(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _flatten_tests(item)
        else:
            yield item


class EvidenceResult(unittest.TextTestResult):
    """Record every discovered test outcome, not just a successful glob command."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.outcomes, self.started = {}, {}

    def startTest(self, test):
        self.started[test.id()] = time.monotonic()
        super().startTest(test)

    def outcome(self, test, state, **extra):
        previous = self.outcomes.get(test.id(), {})
        if previous.get('state') in ('failure', 'error') and state == 'pass':
            return
        self.outcomes[test.id()] = {'id': test.id(), 'state': state,
                                   'elapsed_ms': max(0, round((time.monotonic() - self.started.get(test.id(), time.monotonic())) * 1000)), **extra}

    def addSuccess(self, test):
        self.outcome(test, 'pass')
        super().addSuccess(test)

    def addSkip(self, test, reason):
        # Full raw reason stays in the private log. Public evidence retains an
        # exact digest rather than echoing arbitrary exceptions or credentials.
        self.outcome(test, 'skip', skip_reason_sha256=hashlib.sha256(str(reason).encode()).hexdigest(),
                     skip_reason='See source-bound private test log; not executed.')
        super().addSkip(test, reason)

    def addFailure(self, test, err):
        self.outcome(test, 'failure')
        super().addFailure(test, err)

    def addError(self, test, err):
        self.outcome(test, 'error')
        super().addError(test, err)

    def addExpectedFailure(self, test, err):
        self.outcome(test, 'expected-failure')
        super().addExpectedFailure(test, err)

    def addUnexpectedSuccess(self, test):
        self.outcome(test, 'unexpected-success')
        super().addUnexpectedSuccess(test)

    def addSubTest(self, test, subtest, err):
        if err is not None:
            self.outcome(test, 'failure' if issubclass(err[0], test.failureException) else 'error')
        super().addSubTest(test, subtest, err)


def run_python_suite(name, evidence_path):
    rows = python_suite_inventory(name)
    directory = PYTHON_SUITES[name]
    sys.path.insert(0, str(directory))
    importlib.invalidate_caches()
    loader, suite = unittest.TestLoader(), unittest.TestSuite()
    for row in rows:
        if row['selected']:
            suite.addTests(loader.loadTestsFromName(row['module']))
    ids = [test.id() for test in _flatten_tests(suite)]
    require(ids and len(ids) == len(set(ids)), 'Python CI discovery is empty or has duplicate test IDs.')
    result = unittest.TextTestRunner(verbosity=2, resultclass=EvidenceResult).run(suite)
    outcomes = [result.outcomes.get(identifier, {'id': identifier, 'state': 'not-run'}) for identifier in ids]
    unexpected = [value for identifier, value in result.outcomes.items() if identifier not in ids]
    for row in rows:
        row['discovered_test_ids'] = [identifier for identifier in ids if identifier.startswith(row['module'] + '.')]
        row['discovered_count'] = len(row['discovered_test_ids'])
    states = {state: sum(row['state'] == state for row in outcomes) for state in sorted({row['state'] for row in outcomes})}
    evidence = {'format': 1, 'suite': name, 'platform': sys.platform, 'source_files': rows,
                'discovered_count': len(ids), 'tests_run': result.testsRun, 'outcomes': outcomes,
                'unexpected_outcomes': unexpected, 'state_counts': states,
                'all_discovered_passed': (all(value['state'] == 'pass' for value in outcomes) and not unexpected
                                          and all(row['discovered_count'] for row in rows if row['selected'])),
                'native_systemd_executed': False, 'discovery_errors': bool(loader.errors)}
    with Path(evidence_path).open('xb') as stream:
        stream.write(canonical(evidence))
    return evidence


def native_python_proof(evidence):
    require(evidence.get('suite') == 'release' and evidence.get('platform') == 'linux'
            and evidence.get('all_discovered_passed') and not evidence.get('discovery_errors'),
            'Native Linux release proof requires every discovered test to execute and pass without skips.')
    outcomes = {row['id']: row['state'] for row in evidence['outcomes']}
    require(len(outcomes) == evidence.get('discovered_count') == evidence.get('tests_run')
            and len(outcomes) == len(evidence['outcomes']) and all(state == 'pass' for state in outcomes.values())
            and all(outcomes.get(identifier) == 'pass' for identifier in (*LINUX_REQUIRED_TESTS, POSIX_REQUIRED_TEST)),
            'Required native Linux boundary tests were not discovered and passed.')
    return {'native_pointer_operations_tested': True, 'native_posix_release_permissions_tested': True,
            'native_required_test_ids': [*LINUX_REQUIRED_TESTS, POSIX_REQUIRED_TEST], 'systemd_service_execution_tested': False}


def cleanup():
    state = PRIVATE / 'cluster.json'
    if not state.exists():
        return {'cluster_started': False, 'stopped': True}
    value = json.loads(state.read_text(encoding='utf-8'))
    data = Path(value['data'])
    require(data.resolve() == (PRIVATE / 'postgres-data').resolve() and not data.is_symlink(), 'Refusing unrelated PG cleanup path.')
    if value.get('start_requested') is False:
        return {'cluster_started': False, 'stopped': True, 'start_requested': False}
    executable = Path(value['pg_bin']) / 'pg_ctl'
    if 'pg_ctl_sha256' in value:
        require(file_sha(executable) == value['pg_ctl_sha256'], 'Owned PG cleanup tool changed.')
    loader = {}
    if value.get('toolchain_manifest'):
        report = read_toolchain(Path(value['toolchain_manifest']))
        require(report['manifest_sha256'] == value['toolchain_sha256'], 'Owned PG toolchain changed before cleanup.')
        loader = report['loader_environment']
    env = native_environment(loader_environment=loader)
    try:
        status = subprocess.run([str(executable), 'status', '-D', str(data)], env=env,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if status.returncode == 0:
            lines = (data / 'postmaster.pid').read_text().splitlines()
            require(Path(lines[1]).resolve() == data.resolve(), 'PostgreSQL data identity differs.')
            pid = int(lines[0])
            require(Path('/proc/' + str(pid) + '/exe').resolve() == (Path(value['pg_bin']) / 'postgres').resolve(), 'PostgreSQL process identity differs.')
            stopped = subprocess.run([str(executable), 'stop', '-D', str(data), '-m', 'fast', '-w', '-t', '60'], env=env,
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            require(stopped.returncode == 0, 'Owned test PostgreSQL stop failed.')
        else:
            require(status.returncode == 3, 'Could not establish test-cluster state.')
        final = subprocess.run([str(executable), 'status', '-D', str(data)], env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except (OSError, subprocess.SubprocessError, ValueError, IndexError):
        raise ReleaseError('Owned PostgreSQL cleanup failed; retain restricted diagnostics.') from None
    require(final.returncode == 3, 'Owned test PostgreSQL remains active.')
    receipt = {'cluster_started': True, 'stopped': True, 'production_database_used': False}
    (PRIVATE / 'cleanup.json').write_bytes(canonical(receipt))
    return receipt


def ci_psql_environment(connection, port, password):
    env = psql_environment(connection, allow_intranet=True)
    require(type(port) is int and 1 <= port <= 65535 and port != 5432 and password
            and env['PGHOST'] == '127.0.0.1' and env['PGPORT'] == str(port)
            and env['PGUSER'] == 'postgres' and env['PGPASSWORD'] == password and env['PGDATABASE'] == 'postgres',
            'Native CI requires its exact isolated loopback database identity.')
    return env


def postgres(pg_bin, toolchain_manifest=None):
    pg_bin = Path(pg_bin).resolve(strict=True)
    required = ('postgres', 'initdb', 'pg_ctl', 'psql')
    require(all((pg_bin / name).is_file() for name in required), 'Native PostgreSQL utilities missing.')
    loader, report = {}, None
    if toolchain_manifest is not None:
        report = read_toolchain(Path(toolchain_manifest))
        require(all(report['binaries'].get(name) == str(pg_bin / name) for name in required),
                'CI binary selection differs from the opt-in reviewed toolchain manifest.')
        loader = report['loader_environment']
    env = native_environment(loader_environment=loader)
    try:
        version = subprocess.check_output([str(pg_bin / 'postgres'), '--version'], env=env,
                                          stdin=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15).decode()
    except (OSError, UnicodeError, subprocess.SubprocessError):
        raise ReleaseError('Native PostgreSQL version probe failed without exposing its arguments or environment.') from None
    require(re.search(r'PostgreSQL\) 18\.', version) is not None, 'Native PostgreSQL18 is required for this CI profile.')
    if report is not None:
        (PRIVATE / 'pg-toolchain.json').write_bytes(canonical(report))
    password, app_password = secrets.token_hex(32), secrets.token_hex(32)
    pwfile = PRIVATE / 'init-password'
    pwfile.write_text(password + '\n', encoding='ascii')
    pwfile.chmod(0o600)
    data = PRIVATE / 'postgres-data'
    cluster = {'pg_bin': str(pg_bin), 'data': str(data), 'start_requested': False,
               'pg_ctl_sha256': file_sha(pg_bin / 'pg_ctl')}
    if report is not None:
        cluster.update({'toolchain_manifest': str(Path(toolchain_manifest)), 'toolchain_sha256': report['manifest_sha256']})
    (PRIVATE / 'cluster.json').write_bytes(canonical(cluster))
    native_run([str(pg_bin / 'initdb'), '-D', str(data), '-U', 'postgres', '--auth-local=scram-sha-256',
                '--auth-host=scram-sha-256', '--pwfile=' + str(pwfile), '--encoding=UTF8', '--no-locale'], 'initdb', env, native=True)
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        port = probe.getsockname()[1]
    require(port != 5432, 'Disposable CI PostgreSQL must not use a default database port.')
    cluster['start_requested'] = True
    (PRIVATE / 'cluster.json').write_bytes(canonical(cluster))
    # TCP loopback only; native Unix sockets disabled. Durability is unchanged.
    native_run([str(pg_bin / 'pg_ctl'), 'start', '-D', str(data), '-w', '-t', '60', '-l', str(PRIVATE / 'postgres.log'),
                '-o', f'-h 127.0.0.1 -p {port} -k "" -c ssl=off -c fsync=on -c synchronous_commit=on -c full_page_writes=on'],
               'pg-start', env, native=True)
    admin = f'postgresql://postgres:{quote(password)}@127.0.0.1:{port}/postgres?sslmode=disable'
    admin_env = native_environment(ci_psql_environment(admin, port, password), loader)
    native_run([str(pg_bin / 'psql'), '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1'], 'test-role', admin_env, native=True,
               stdin=("CREATE ROLE copypaste_app LOGIN PASSWORD '" + app_password + "';\n"
                      "SELECT current_setting('port') || ':' || current_database() || ':' || current_user;\n").encode())
    require((PRIVATE / 'test-role.log').read_text().strip() == str(port) + ':postgres:postgres',
            'Native CI psql reached an unexpected database destination.')
    (PRIVATE / 'pg-target.json').write_bytes(canonical({'host': '127.0.0.1', 'port': port, 'database': 'postgres',
        'user': 'postgres', 'password_present': True, 'sslmode': 'disable', 'actual_destination_checked': True,
        'libpq_fields_explicit': True, 'uri_or_password_in_argv': False, 'linkage_observed': False,
        'toolchain_opt_in': report is not None}))
    return {'CP_TEST_ADMIN_URL': admin, 'CP_DATABASE_URL': f'postgresql://copypaste_app:{quote(app_password)}@127.0.0.1:{port}/postgres?sslmode=disable',
            'CP_ENV': 'test', 'CP_CURSOR_KEY': secrets.token_hex(32), 'CP_MFA_KEY': base64.b64encode(secrets.token_bytes(32)).decode(),
            'CP_PUBLIC_ORIGIN': 'http://127.0.0.1:8080', 'CP_HTTP_ADDR': '127.0.0.1:8080'}


def run_ci(pg_bin, toolchain_manifest=None):
    require(sys.platform == 'linux' and os.geteuid() != 0, 'Native CI requires a dedicated non-root Linux runner.')
    require(not subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=ROOT, env=child_env()), 'CI requires a clean committed checkout.')
    require(not (APP / '.local/environment.json').exists() and not PRIVATE.exists() and not ARTIFACTS.exists(), 'Use a fresh runner checkout without development identities.')
    node = subprocess.check_output(['node', '--version'], env=child_env()).decode().strip()
    require(re.fullmatch(r'v22\.(?:1[5-9]|[2-9][0-9])\.[0-9]+', node), 'Node22.15 through22.x is required.')
    os.umask(0o077)
    PRIVATE.mkdir(parents=True, mode=0o700)
    ARTIFACTS.mkdir(mode=0o700)
    results, cleanup_receipt = [], None
    python_evidence = {}
    try:
        results.append(native_run(['npm', 'ci'], 'npm-ci', cwd=APP))
        for name in PYTHON_SUITES:
            evidence_path = PRIVATE / (name + '-tests.json')
            results.append(native_run([sys.executable, '-B', str(Path(__file__).resolve()), '--python-suite', name,
                                       '--python-evidence', str(evidence_path)], name + '-tests'))
            python_evidence[name] = json.loads(evidence_path.read_bytes())
            require(python_evidence[name]['all_discovered_passed'], 'Native CI Python suites cannot skip discovered tests.')
            shutil.copyfile(evidence_path, ARTIFACTS / evidence_path.name)
        native_proof = native_python_proof(python_evidence.get('release', {}))
        env = postgres(pg_bin, toolchain_manifest)
        results.append(native_run(['go', 'test', './...', '-count=1', '-json', '-p', '1', '-parallel', '1', '-timeout', '90m'], 'backend', env, APP / 'backend'))
        records = [json.loads(line) for line in (PRIVATE / 'backend.log').read_text().splitlines() if line.startswith('{')]
        tests = [row for row in records if row.get('Test') and row.get('Action') in ('pass', 'fail', 'skip')]
        require(tests and all(value['Action'] == 'pass' for value in tests), 'Full backend CI must not skip or replace discovered tests.')
        for command in ('typecheck', 'test', 'build:weapp', 'build:tt'):
            results.append(native_run(['npm', 'run', command], command.replace(':', '-'), cwd=APP))
        # Provider keys and test DB identities are absent from artifact builds.
        original_environment = dict(os.environ)
        try:
            os.environ.clear()
            os.environ.update(child_env_from(original_environment))
            report = build(APP / '.local/ci-native/build')
        finally:
            os.environ.clear()
            os.environ.update(original_environment)
        require(not report['source']['working_tree_dirty'], 'Artifact source changed during CI.')
        for name in ('copypaste-linux-amd64.tar.gz', 'manifest.sha256', 'build.json'):
            shutil.copyfile(APP / '.local/ci-native/build' / name, ARTIFACTS / name)
        cleanup_receipt = cleanup()
        receipt = {'passed': True, 'checked_at': datetime.now(timezone.utc).isoformat(), 'checks': results,
                   'backend_result_records': len(tests), 'source_commit': report['source']['base_commit'],
                   'python_discovery': {name: {'discovered_count': value['discovered_count'], 'state_counts': value['state_counts']}
                                        for name, value in python_evidence.items()},
                   'native_linux_ci_executed': True, **native_proof, 'cleanup': cleanup_receipt,
                   'postgres_target': json.loads((PRIVATE / 'pg-target.json').read_bytes()),
                   'production_deployed': False, 'linux_isolation_accepted': False, 'real_model_invoked': False}
        (ARTIFACTS / 'ci.json').write_bytes(canonical(receipt))
        return receipt
    finally:
        if cleanup_receipt is None:
            cleanup()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pg-bin', type=Path)
    parser.add_argument('--toolchain-manifest', type=Path, help='Opt-in read-only absolute bin/libpq/extension metadata; not a loader observation.')
    parser.add_argument('--cleanup', action='store_true')
    parser.add_argument('--python-suite', choices=tuple(PYTHON_SUITES))
    parser.add_argument('--python-evidence', type=Path)
    args = parser.parse_args()
    if args.python_suite:
        require(args.python_evidence is not None and not args.cleanup, 'Python discovery needs an explicit evidence output.')
        evidence = run_python_suite(args.python_suite, args.python_evidence)
        raise SystemExit(0 if evidence['all_discovered_passed'] else 1)
    require(sys.platform == 'linux', 'This CI entry point runs only on native Linux.')
    def interrupted(*_):
        raise KeyboardInterrupt()
    signal.signal(signal.SIGTERM, interrupted)
    if args.cleanup:
        print(json.dumps(cleanup()))
        return
    pg_bin = args.pg_bin or (Path(shutil.which('initdb')).parent if shutil.which('initdb') else None)
    require(pg_bin is not None, 'Install native PostgreSQL18 and provide --pg-bin.')
    report = run_ci(pg_bin, args.toolchain_manifest)
    print(json.dumps({'passed': report['passed'], 'native_linux_ci_executed': True, 'production_deployed': False}))


if __name__ == '__main__':
    try:
        main()
    except (ReleaseError, OSError, ValueError, subprocess.SubprocessError):
        print('Native CI refused or failed; restricted diagnostics retained without credential echo.', file=sys.stderr)
        raise SystemExit(1) from None
