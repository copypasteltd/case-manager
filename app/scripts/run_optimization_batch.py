"""Collect one entire source-sealed optimization phase on native Windows/Linux.

Never contacts production or starts virtualization. Failed steps do not suppress
other already-declared checks. Native PG fixtures retain exact identity/cleanup.
"""
from __future__ import annotations
import argparse
import base64
from datetime import datetime, timezone
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import sys
import time
from urllib.parse import quote
from development_wave import Wave, APP, ROOT, sha, write_once
from run_gap_closure_batch import environment, native_go, node_npm, native_cluster, cleanup_cluster


def commands(phase, plan, env):
    if phase in ('clients', 'runtime'):
        npm = node_npm(env)
    if phase == 'clients':
        return [(n, [*npm, 'run', *args], APP) for n, args in (
            ('typecheck', ['typecheck']), ('web-tests', ['test', '--workspace', '@copypaste/web']),
            ('mobile-tests', ['test', '--workspace', '@copypaste/mobile']),
            *(([('mobile-optimization-tests', ['test:optimization172', '--workspace', '@copypaste/mobile'])]) if plan.get('increment', 171) >= 172 else []),
            *(([('mobile-navigation-tests', ['test:navigation174', '--workspace', '@copypaste/mobile']), ('mobile-native-js-tests', ['test:native-js', '--workspace', '@copypaste/mobile'])]) if plan.get('increment', 171) >= 174 else []),
            ('mobile-home-tests', ['test:home', '--workspace', '@copypaste/mobile']),
            ('mobile-initialization-tests', ['test:project-initialization', '--workspace', '@copypaste/mobile']),
            ('web-build', ['build:web']), ('weapp-build', ['build:weapp']), ('douyin-build', ['build:tt']))]
    if phase == 'runtime':
        return [('runtime-tests', [*npm, 'run', 'test', '--workspace', '@copypaste/agent-runtime'], APP)]
    if phase == 'release':
        return [
            ('release-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/deploy/release', '-p', 'test_*.py', '-v'], ROOT),
            ('bootstrap-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/deploy/bootstrap', '-p', 'test_*.py', '-v'], ROOT),
            ('optimization-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_optimization_batch*.py', '-v'], ROOT),
            *(([('future-attempt-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_future_attempt.py', '-v'], ROOT), ('evidence-history-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_evidence_history.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 174 else []),
            *(([('performance-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_performance_measurement175.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 175 else []),
            *(([('optimization-measurement-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_performance_measurement176.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 176 else []),
            *(([('compatible-assembly-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_compatible_release177.py', '-v'], ROOT), ('owned-deploy-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_owned_deploy177.py', '-v'], ROOT), ('owned-deploy-verification-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_verify_owned_deploy177.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 177 else []),
            *(([('validation178-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_validation178.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 178 else []),
            *(([('validation179-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_validation179.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 179 else []),
            *(([('validation180-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_validation180.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 180 else []),
            *(([('compatible-assembly181-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_compatible_release181.py', '-v'], ROOT), ('owned-deploy181-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_owned_deploy181.py', '-v'], ROOT), ('owned-deploy181-verification-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_verify_owned_deploy181.py', '-v'], ROOT)]) if plan.get('increment', 171) >= 181 else []),
            *([('component-plan183-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_component_plan183.py', '-v'], ROOT), ('component-builder183-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_component_builder183.py', '-v'], ROOT), ('component-validation183-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_component_validation183.py', '-v'], ROOT), ('component-experiment183-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_run_component_experiment183.py', '-v'], ROOT), ('skill-packaging-contract-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'skill_release_packaging_test.py', '-v'], ROOT)] if plan.get('increment', 171) >= 183 else []),
            *([('ci-impact185-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_ci_impact*185.py', '-v'], ROOT)] if plan.get('increment', 171) >= 185 else []),
            ('pg-ci-contract-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_native_ci_*.py', '-v'], ROOT),
            ('current-state-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_current_state.py', '-v'], ROOT),
            ('static-asset-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_static_assets.py', '-v'], ROOT),
            ('component-receipt-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_component_receipts.py', '-v'], ROOT),
            ('wave-tool-tests', [sys.executable, '-B', '-m', 'unittest', 'discover', '-s', 'app/scripts', '-p', 'test_development_wave.py', '-v'], ROOT),
        ]
    go = native_go(env)
    if phase == 'native-unit':
        return [('native-unit-tests', [go, 'test', '-buildvcs=false', '-mod=readonly', './internal/platform', './internal/finance', './internal/jobqueue', './internal/httpapi', '-count=1', '-json', '-p=1', '-run', 'Test(DatabasePool|DatabaseBudget|DatabaseObservationDefaults|DatabaseTracer|DatabaseDuration|DatabaseTransaction|HTTPObservation|ReportKinds|ConsumerLagOptions|ConsumerLagDisabled|ConsumerLagClass|ConsumerLagValidate|Cursor|ExplicitIntranet)'], APP / 'backend')]
    if phase == 'native':
        validation = plan['validation']
        return [('native-tests', [go, 'test', '-buildvcs=false', '-mod=readonly', *validation['native_packages'], '-count=1', '-p=1', '-json', '-timeout=40m', '-run', validation['native_selector']], APP / 'backend')]
    raise ValueError('Unknown declared phase')


def windows_process_path(pid):
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.OpenProcess.restype = wintypes.HANDLE
    kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    handle = kernel.OpenProcess(0x1000, False, pid)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        value = ctypes.create_unicode_buffer(32768); length = wintypes.DWORD(len(value))
        if not kernel.QueryFullProcessImageNameW(handle, 0, value, ctypes.byref(length)):
            raise ctypes.WinError(ctypes.get_last_error())
        return Path(value.value).resolve()
    finally:
        kernel.CloseHandle(handle)


def windows_cluster(private, env, run):
    from windows_native_path import native_app
    native = native_app()
    relative = private.relative_to(APP)
    data = native / relative / 'postgres-data'
    pg = native / '.tools/pgsql/bin'
    password, app_password = secrets.token_hex(32), secrets.token_hex(32)
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0)); port = probe.getsockname()[1]
    owner = {'pg_bin': str(pg), 'data': str(data), 'port': port, 'database_created_by': 'run_optimization_batch'}
    write_once(private / 'cluster-owner.json', owner)
    pw = native / relative / 'init-password'
    def require_step(argv, name, data=None, extra=None):
        row = run(name, argv, APP / 'backend', data, extra)
        if not row['passed']:
            raise RuntimeError('Owned fixture setup step failed: ' + name)
    try:
        pw.write_text(password + chr(10), encoding='ascii')
        require_step([pg / 'initdb.exe', '-D', data, '-U', 'postgres', '-A', 'scram-sha-256', '--pwfile=' + str(pw), '--encoding=UTF8', '--locale=C'], 'pg-initdb')
        require_step([pg / 'pg_ctl.exe', '-D', data, '-l', data / 'server.log', '-o', f'-h 127.0.0.1 -p {port} -c fsync=on -c synchronous_commit=on -c full_page_writes=on', '-w', '-t', '180', 'start'], 'pg-start')
        sql = "CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD '" + app_password + "';" + chr(10)
        require_step([pg / 'psql.exe', '-h', '127.0.0.1', '-p', str(port), '-U', 'postgres', '-d', 'postgres', '-X', '-w', '-v', 'ON_ERROR_STOP=1'], 'pg-app-role', sql.encode(), {'PGPASSWORD': password})
        return {'CP_ENV': 'test', 'CP_TEST_ADMIN_URL': f'postgresql://postgres:{quote(password)}@127.0.0.1:{port}/postgres?sslmode=disable',
                'CP_DATABASE_URL': f'postgresql://copypaste_app:{quote(app_password)}@127.0.0.1:{port}/postgres?sslmode=disable',
                'CP_CURSOR_KEY': secrets.token_hex(32), 'CP_MFA_KEY': base64.b64encode(secrets.token_bytes(32)).decode(),
                'CP_PUBLIC_ORIGIN': 'http://127.0.0.1:8080', 'CP_HTTP_ADDR': '127.0.0.1:8080'}
    finally:
        pw.unlink(missing_ok=True)


def windows_cleanup(private, run):
    from windows_native_path import release
    owner = private / 'cluster-owner.json'
    if not owner.exists():
        return {'started': False, 'stopped': True}
    value = json.loads(owner.read_text(encoding='utf-8')); data = Path(value['data']); pg = Path(value['pg_bin'])
    pidfile = data / 'postmaster.pid'
    if pidfile.exists():
        rows = pidfile.read_text(encoding='utf-8').splitlines()
        if Path(rows[1]).resolve() != data.resolve() or int(rows[3]) != value['port'] or windows_process_path(int(rows[0])) != (pg / 'postgres.exe').resolve():
            raise ValueError('Owned PostgreSQL identity changed; no process was stopped')
        row = run('pg-stop', [pg / 'pg_ctl.exe', '-D', data, '-m', 'fast', '-w', '-t', '180', 'stop'], APP / 'backend')
        if not row['passed']:
            raise RuntimeError('Owned fixture cleanup failed')
    stopped = not pidfile.exists()
    started = (data / 'PG_VERSION').exists()
    if stopped:
        release()
    return {'started': started, 'stopped': stopped, 'production_database_used': False}


def execute(increment, phase, attempt, steps='', pg_bin=None):
    wave = Wave(increment); plan = wave.plan()
    frozen_path = wave.evidence / ('freeze-code-' + attempt + '.json')
    frozen = json.loads(frozen_path.read_text(encoding='utf-8'))
    if frozen['source_file_sha256'] != wave.binding(wave.sources()) or frozen['tests_executed']:
        raise ValueError('Seal the complete current code wave before checks')
    destination = wave.evidence / (phase + '-' + attempt + '.json')
    if destination.exists():
        raise ValueError('Preserve earlier execution; select a fresh attempt')
    env = environment(); env.update(GOPROXY='off', GOTOOLCHAIN='local', GOSUMDB='off', GOTELEMETRY='off', GOFLAGS='')
    # Plan creation happens before any fixture or child operation.
    chosen = commands(phase, plan, env)
    selected = set(steps.split(',')) if steps else {name for name, _, _ in chosen}
    if not selected or not selected <= {name for name, _, _ in chosen}:
        raise ValueError('Unknown declared batch step')
    private = wave.private / (phase + '-' + attempt); private.mkdir(parents=True, exist_ok=False)
    records = []; caught = cleanup_error = None; cleanup = {'started': False, 'stopped': True}
    def run(name, argv, cwd, data=None, extra=None):
        log = private / (name + '.log'); started = time.monotonic()
        with log.open('xb') as output:
            child = subprocess.Popen(list(map(str, argv)), cwd=cwd, env={**env, **(extra or {})},
                                     stdin=subprocess.PIPE if data is not None else subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                     creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
            child.communicate(data)
        row = {'step': name, 'exit_code': child.returncode, 'passed': child.returncode == 0,
               'elapsed_seconds': round(time.monotonic() - started, 3), 'private_log': log.relative_to(ROOT).as_posix(), 'log_sha256': sha(log)}
        if phase == 'release' and name.endswith('tests'):
            raw = log.read_text(encoding='utf-8')
            counts = re.findall(r'Ran ([0-9]+) tests?', raw)
            row['discovered_tests'] = int(counts[-1]) if counts else 0
            row['passed'] = row['passed'] and row['discovered_tests'] > 0
            row['skipped_tests'] = len(re.findall(r'^[^\n]+ \.{3} skipped ', raw, re.M))
            row['native_linux_capability_proven'] = sys.platform == 'linux' and row['passed'] and row['skipped_tests'] == 0
        if name in ('native-tests', 'native-unit-tests'):
            events = [json.loads(line) for line in log.read_text(encoding='utf-8').splitlines() if line.startswith('{')]
            outcomes = [e for e in events if e.get('Test') and e.get('Action') in ('pass', 'fail', 'skip')]
            row['test_results'] = outcomes
            row['passed'] = row['passed'] and bool(outcomes) and all(e['Action'] == 'pass' for e in outcomes)
        records.append(row)
        print(json.dumps({k: v for k, v in row.items() if k != 'test_results'}), flush=True)
        return row
    try:
        if phase == 'native':
            env.update(windows_cluster(private, env, run) if os.name == 'nt' else native_cluster(private, pg_bin, env))
        for name, argv, cwd in chosen:
            if name in selected:
                run(name, argv, cwd)
    except BaseException as error:
        caught = error
    finally:
        if phase == 'native':
            try:
                cleanup = windows_cleanup(private, run) if os.name == 'nt' else cleanup_cluster(private, env)
            except BaseException as error:
                cleanup_error = error; cleanup = {'started': True, 'stopped': False, 'error_type': type(error).__name__}
    same = frozen['source_file_sha256'] == wave.binding(wave.sources())
    report = {'increment': increment, 'phase': phase, 'attempt': attempt, 'steps': records, 'source_unchanged': same,
              'source_sha256': frozen['source_sha256'], 'freeze_record_sha256': sha(frozen_path),
              'runner_sha256': sha(Path(__file__)), 'native_cleanup': cleanup,
              'passed': bool(records) and all(r['passed'] for r in records) and same and caught is None and cleanup_error is None,
              'tests_executed': any(row['step'] not in {'pg-initdb', 'pg-start', 'pg-app-role', 'pg-stop'} for row in records),
              'virtualization_used': False, 'real_external_integrations_executed': False, 'formal_acceptance': False, 'production_ready': False}
    if caught: report['runner_error_type'] = type(caught).__name__
    if cleanup_error: report['cleanup_error_type'] = type(cleanup_error).__name__
    write_once(destination, report)
    if caught: raise caught
    if cleanup_error: raise cleanup_error
    return 0 if report['passed'] else 1


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--increment', type=int, default=171)
    parser.add_argument('phase', choices=('clients', 'runtime', 'release', 'native-unit', 'native'))
    parser.add_argument('--attempt', default='initial'); parser.add_argument('--steps', default=''); parser.add_argument('--pg-bin', type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}', args.attempt): raise SystemExit('Unsafe immutable attempt')
    raise SystemExit(execute(args.increment, args.phase, args.attempt, args.steps, args.pg_bin))
