"""Native Linux/root, post-apply 181 proof. No adoption, repair, deployment or writes.

The baseline is public metadata, independently SHA-pinned by the caller. Private
configuration and native command output never cross the fixed JSON boundary.
"""
import argparse
import gzip
import hashlib
import io
import ipaddress
import json
import os
from pathlib import Path
import re
import selectors
import stat
import subprocess
import sys
import time
import types
import urllib.error
import urllib.request

TOOLS = Path('/usr/local/lib/copypaste-release')
CONFIGS = Path('/etc/copypaste/configurations')
OLD_RELEASE = 'r-cd0058a1f2acbd84cfb6e0ca'
OLD_CONFIG = 'local-server-177'
OLD_CONFIG_SHA = 'bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675'
PRIOR_MANIFEST = '4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5'
LEGACY_MANIFEST = 'cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa'
TOOL_PINS = {
    'broker_service.py': '6e5af06f40a8ccd4703a37ef244ea17de81c77579ed20aa2225c396a4751deb7',
    'bundle.py': '1906490d33e41b753588c6bca95e9a4f994d2473db51eacae7bd869fd92923ad',
    'catalog.py': 'ca86a70dd92441a4cc600e94c3851d1f0aaa8855e54ceb06f61fdac671dd5232',
    'controller.py': '503ae008ac66222e46d205ad8574dc7fe5b931f51667995e917236d0a037b049',
    'pg_native.py': '4b91b11190b9b5300531c3443992f4f46b330c38e71e2ce4a0367dd4c463f831',
    'telegram_config.py': 'e1518667dbdeba2a1105a6a7b4d059dab450594e84ff0ef417be20d3ca1303a2'}
NAMES = ('api', 'notification', 'subscription', 'report-export')
UNITS = tuple('copypaste-release-' + name + '.service' for name in NAMES)
ENV_FILES = ('api.env', 'notification.env', 'subscription.env', 'report-export.env', 'migration.env')
COMPATIBILITY_SOURCES = sorted(['app/scripts/' + name + '.py' for name in (
    'compatible_release181', 'test_compatible_release181', 'owned_deploy181', 'test_owned_deploy181',
    'verify_owned_deploy181', 'test_verify_owned_deploy181')] + ['docs/development/181-batch-code-plan.json'])
PROPERTIES = ('MainPID', 'Id', 'LoadState', 'ActiveState', 'SubState', 'UnitFileState',
              'NeedDaemonReload', 'FragmentPath', 'DropInPaths', 'After', 'Requires')
PSQL = '/opt/copypaste/tools/pgsql18.6-http2/bin/psql'
PSQL_SHA = '08898c3ceea321e6d3511b7077e414dc362a25cd0b54616264af1a9b5bcd6a7e'
ORIGIN = 'http://192.168.196.204:18480'
RUNNING = ['/usr/bin/systemctl', 'list-units', '--type=service', '--state=running', '--no-legend', '--no-pager']
JOURNAL = ['/usr/bin/journalctl', '-u', UNITS[0], '--since', '5 minutes ago', '-n', '40', '--no-pager', '--output=cat']
SQL = """BEGIN READ ONLY; SELECT json_build_object(
'version',current_setting('server_version_num')::int,'role',current_user,'database',current_database(),
'port',inet_server_port(),'address',inet_server_addr()::text,'ssl',(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),
'elevated',(SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user),
'fsync',current_setting('fsync'),'full_page_writes',current_setting('full_page_writes'),
'synchronous_commit',current_setting('synchronous_commit'),'max_connections',current_setting('max_connections'),
'shared_buffers',current_setting('shared_buffers'),'transaction_read_only',current_setting('transaction_read_only'),
'schema',(SELECT json_agg(s) FROM (SELECT name,sha256 FROM public.application_schema_manifest() ORDER BY name)s))::text; COMMIT;"""
DB_COMMAND = [PSQL, '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1', '-c', SQL]


def require(condition, message='Read-only verification refused.'):
    if not condition:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False) + '\n').encode()


def read_bytes(path, limit=1 << 20):
    info = Path(path).lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= limit)
    with Path(path).open('rb') as stream:
        raw = stream.read(limit + 1)
    require(len(raw) <= limit)
    return raw


def xattr_hash(path):
    return digest(canonical([[name, digest(os.getxattr(path, name, follow_symlinks=False))]
                             for name in sorted(os.listxattr(path, follow_symlinks=False))]))


def metadata(path):
    path = Path(path)
    info = path.lstat()
    require(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode))
    return {'mode': oct(stat.S_IMODE(info.st_mode)), 'uid': info.st_uid, 'gid': info.st_gid,
            'symlink': False, 'sha256': digest(read_bytes(path)) if path.is_file() else None,
            'xattr_sha256': xattr_hash(path)}


def preserved(row, path):
    actual = metadata(path)
    expected = {key: row[key] for key in actual}
    require(actual == expected, 'Baseline file metadata changed.')
    return actual


def configuration_hash(files):
    return digest(b''.join(name.encode() + b'\0' + files[name] + b'\0' for name in sorted(files)))


def rewrite_identity(raw, old_release, old_config, release, configuration):
    expected = {b'CP_RELEASE_ID': old_release.encode(), b'CP_CONFIGURATION_ID': old_config.encode()}
    replacement = {b'CP_RELEASE_ID': release.encode(), b'CP_CONFIGURATION_ID': configuration.encode()}
    require(b'\r' not in raw and b'\0' not in raw, 'Configuration identity differs.')
    found, output = set(), []
    for line in raw.splitlines(keepends=True):
        end = b'\n' if line.endswith(b'\n') else b''
        key, separator, value = line.removesuffix(b'\n').partition(b'=')
        if key in expected:
            require(separator and key not in found and value == expected[key], 'Configuration identity differs.')
            found.add(key)
            line = key + b'=' + replacement[key] + end
        output.append(line)
    require(found == set(expected), 'Configuration identity differs.')
    return b''.join(output)


def configuration_identity(old, new, old_release, old_config, release, configuration):
    require(set(old) == set(new) and 'api.env' in old, 'Configuration clone differs.')
    expected = dict(old)
    expected['api.env'] = rewrite_identity(old['api.env'], old_release, old_config, release, configuration)
    require(expected == new, 'Configuration clone differs.')
    normalized = dict(old)
    normalized['api.env'] = rewrite_identity(old['api.env'], old_release, old_config, 'r-' + '0' * 24, 'identity-only')
    return {'before_sha256': configuration_hash(old), 'after_sha256': configuration_hash(new),
            'identity_only_sha256': configuration_hash(normalized)}


def observation_disabled(files):
    # Independently parse the exact known environment files, not an installed
    # helper's boolean coercion or notification logs (workers have no identity).
    message = 'Observation configuration differs.'
    require(isinstance(files, dict) and set(ENV_FILES) <= set(files) and len(files) <= 30, message)
    names = sorted(name for name in files if name.endswith('.env'))
    for name in names:
        raw = files[name]
        require(isinstance(raw, bytes) and len(raw) <= 1 << 20 and b'\0' not in raw and b'\r' not in raw, message)
        try:
            text = raw.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError(message) from None
        seen = set()
        for line in text.split('\n'):
            if not line or line.startswith('#'):
                continue
            key, separator, value = line.partition('=')
            require(separator and re.fullmatch(r'(?:CP_[A-Z0-9_]+|PGSSLROOTCERT|PGSSLCERT|PGSSLKEY|SSL_CERT_FILE|TZ)', key)
                    and key not in seen and value and value == value.strip()
                    and not any(chr(code) in value for code in (0, 10, 13, 34, 39, 92, 96)), message)
            seen.add(key)
            require(key != 'CP_OBSERVABILITY_ENABLED' or value == 'false', message)
    return {'consumer_observation_enabled': False, 'configuration_bound': True,
            'checked_environment_files': names}


def verify_status(status, release, configuration):
    require(status.get('committed_release_id') == release and status.get('configuration_id') == configuration
            and status.get('pointers_match_committed') is True and status.get('maintenance_closed') is False
            and all(status.get(key) is None for key in ('pending_operation', 'pending_target_release_id',
                    'pending_target_manifest_sha256', 'pending_target_configuration_id', 'pending_target_configuration_sha256'))
            and status.get('forward_repair_count') == 0, 'Committed deployment differs.')
    return {key: status[key] for key in ('committed_release_id', 'configuration_id', 'pointers_match_committed',
                                        'maintenance_closed', 'pending_operation')}


def properties(raw):
    rows = [line.partition('=') for line in raw.splitlines()]
    value = {key: text for key, separator, text in rows if separator}
    require(len(rows) == len(value) and set(value) == set(PROPERTIES), 'Incomplete service observation.')
    return value


def verify_service(actual, before, name, path, database=False):
    require(all(actual.get(key) == value for key, value in {'Id': name, 'LoadState': 'loaded', 'ActiveState': 'active',
            'SubState': 'running', 'UnitFileState': 'enabled', 'NeedDaemonReload': 'no', 'FragmentPath': str(path),
            'DropInPaths': ''}.items()), 'Loaded service identity differs.')
    require(re.fullmatch(r'[1-9][0-9]*', actual['MainPID']) is not None, 'Service PID unavailable.')
    for key in ('After', 'Requires'):
        require(set(actual[key].split()) == set(before[key].split()), 'Legacy service dependency basis changed.')
        require(database or 'copypaste-db.service' not in actual[key].split(), 'Legacy service dependency basis changed.')
    require(not database or actual['MainPID'] == before['MainPID'], 'Database PID changed.')
    return {'name': name, 'loaded_active_enabled': True, 'need_daemon_reload': False,
            'legacy_dependencies_preserved': True, **({'pid': int(actual['MainPID']), 'pid_unchanged': True} if database else {})}


def service_subset(before, after):
    require(isinstance(before, list) and isinstance(after, list)
            and 1 <= len(before) <= len(after) <= 512
            and all(isinstance(name, str) and len(name) <= 255
                    and re.fullmatch(r'[A-Za-z0-9_.@:\\-]+\.service', name) for name in (*before, *after))
            and len(before) == len(set(before)) and len(after) == len(set(after))
            and set(before) <= set(after), 'Baseline running service subset changed.')
    return {'baseline_count': len(before), 'baseline_subset_preserved': True, 'current_count': len(set(after))}


def run(argv, env=None):
    show = (len(argv) == 5 and argv[:2] == ['/usr/bin/systemctl', 'show'] and argv[2] in (*UNITS, 'copypaste-db.service')
            and argv[3:] == ['--no-pager', '--property=' + ','.join(PROPERTIES)])
    require(show or argv == RUNNING or argv == JOURNAL or argv == DB_COMMAND, 'Non-read-only command refused.')
    clean = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/nonexistent', **(env or {})}
    with subprocess.Popen(argv, env=clean, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
        try:
            output, deadline = b'', time.monotonic() + 30
            with selectors.DefaultSelector() as ready:
                ready.register(process.stdout, selectors.EVENT_READ)
                while ready.get_map():
                    budget = deadline - time.monotonic()
                    require(budget > 0 and ready.select(budget), 'Read-only command unavailable.')
                    chunk = os.read(process.stdout.fileno(), 4096)
                    if not chunk:
                        ready.unregister(process.stdout)
                    output += chunk
                    require(len(output) <= 65536, 'Read-only command output exceeds bound.')
            require(process.wait(timeout=max(0.001, deadline - time.monotonic())) == 0, 'Read-only command unavailable.')
            return output.decode('utf-8')
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def load_installed():
    # Pin every sibling before any executes; never use pyc or a source-tree fallback.
    source = {}
    for name, expected in TOOL_PINS.items():
        path = TOOLS / name
        for part in (path, *path.parents):
            info = part.lstat()
            root_exception = part == Path('/') and stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o777
            require(not stat.S_ISLNK(info.st_mode) and info.st_uid == 0 and (not info.st_mode & 0o022 or root_exception))
        source[name] = read_bytes(path)
        require(digest(source[name]) == expected and Path(path).stem not in sys.modules, 'Installed helper pin differs.')
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(TOOLS))
    for name in ('bundle', 'catalog', 'pg_native', 'telegram_config', 'controller', 'broker_service'):
        module = types.ModuleType(name)
        module.__file__ = str(TOOLS / (name + '.py'))
        sys.modules[name] = module
        exec(compile(source[name + '.py'], module.__file__, 'exec'), module.__dict__)
    require(all(sys.modules[name[:-3]].__file__ == str(TOOLS / name) and digest(read_bytes(TOOLS / name)) == pin
                for name, pin in TOOL_PINS.items()), 'Installed helper closure changed.')
    controller = sys.modules['controller']
    controller.ALLOW_WRITABLE_FILESYSTEM_ROOT = True
    return controller


def loopback_host(value):
    require(isinstance(value, str), "Database host proof differs.")
    try:
        address = ipaddress.ip_interface(value)
    except ValueError:
        raise ValueError("Database host proof differs.") from None
    require(str(address.ip) in ("127.0.0.1", "::1")
            and address.network.prefixlen == address.max_prefixlen, "Database host proof differs.")
    return str(address.ip)


def validate_database(value, role, schema):
    require(value.get('version') == 180006 and value.get('role') == role and value.get('database') == 'copypaste'
            and value.get('port') == 18432 and loopback_host(value.get('address')) in ('127.0.0.1', '::1')
            and value.get('ssl') is False and value.get('elevated') is False and value.get('schema') == schema
            and all(value.get(key) == 'on' for key in ('fsync', 'full_page_writes', 'synchronous_commit', 'transaction_read_only'))
            and value.get('max_connections') == '80' and value.get('shared_buffers') == '128MB', 'Database proof differs.')
    return {'role': role, 'schema_entries': len(schema), 'exact_schema_hashes': True, 'version': 180006,
            'non_elevated': True, 'loopback_port': 18432, 'ssl': False, 'read_only': True, 'fsync': 'on',
            'full_page_writes': 'on', 'synchronous_commit': 'on', 'max_connections': 80, 'shared_buffers': '128MB'}


def request_samples(text, release, configuration):
    records = []
    for line in text.splitlines()[-40:]:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or row.get('msg') != 'request' or row.get('release') != release or row.get('configuration') != configuration:
            continue
        require(not {'path', 'raw_path', 'url', 'query', 'raw_query', 'body', 'request_body'} & row.keys(), 'Request log contains raw request data.')
        if row.get('route') not in ('GET /health/ready', '/health/ready', 'GET /v1/auth/miniapps', '/v1/auth/miniapps'):
            continue
        require(row.get('method') == 'GET' and row.get('status') == 200 and row.get('error_code', '') == ''
                and row.get('database_observation_enabled') is False, 'Request observation differs.')
        records.append({key: row[key] for key in ('method', 'route', 'status', 'release', 'configuration', 'database_observation_enabled')})
    require(records, 'Current anonymous request observation missing.')
    return records[:6]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def verify_static_response(row, code, raw, headers, gzip_code, zipped, gzip_headers):
    with gzip.GzipFile(fileobj=io.BytesIO(zipped)) as compressed:
        expanded = compressed.read(len(raw) + 1)
    def cache_directives(header):
        return {part.strip().lower() for part in header.get('Cache-Control', '').split(',') if part.strip()}
    controls = [cache_directives(header) for header in (headers, gzip_headers)]
    # The independently pinned legacy172 site promises one-year hash-addressed
    # caching. It never promised an immutable directive; do not change that site
    # merely to satisfy a stronger assertion invented by this observer.
    require(code == gzip_code == 200 and headers.get('Content-Encoding') is None
            and gzip_headers.get('Content-Encoding') == 'gzip'
            and digest(raw) == row['sha256'] and digest(zipped) == row['gzip_sha256'] and expanded == raw
            and 'accept-encoding' in gzip_headers.get('Vary', '').lower()
            and all('max-age=31536000' in values and not values & {'no-store', 'no-cache', 'private'} for values in controls),
            'Static gzip/cache proof differs.')
    return {'path': row['path'], 'sha256': digest(raw), 'gzip_sha256': digest(zipped),
            'original_bytes': len(raw), 'gzip_bytes': len(zipped), 'exact_decompressed_content': True,
            'legacy_one_year_cache_preserved': True, 'immutable_directive_present': all('immutable' in values for values in controls)}


def http_checks(root):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    def get(url, encoding='identity'):
        request = urllib.request.Request(url, headers={'Accept-Encoding': encoding})
        with opener.open(request, timeout=20) as response:
            raw = response.read((16 << 20) + 1)
            require(len(raw) <= 16 << 20, 'HTTP response exceeds bound.')
            return response.status, raw, response.headers
    code, raw, headers = get(ORIGIN + '/')
    require(code == 200 and b'<html' in raw.lower() and headers.get('Cache-Control') == 'no-store', 'Web proof differs.')
    code, raw, _ = get('http://127.0.0.1:18440/health/ready')
    require(code == 200 and json.loads(raw) == {'status': 'ready'}, 'API readiness differs.')
    code, raw, headers = get(ORIGIN + '/v1/auth/miniapps')
    require(code == 200 and headers.get('Cache-Control') == 'no-store', 'Anonymous API proof differs.')
    json.loads(raw)
    try:
        get(ORIGIN + '/health/ready')
        require(False, 'External health exposed.')
    except urllib.error.HTTPError as error:
        require(error.code == 404, 'External health proof differs.')
    checks = []
    for row in json.loads(read_bytes(root / 'metadata/static-assets.json'))['files'][:3]:
        require(re.fullmatch(r'assets/[A-Za-z0-9_.-]+', row['path']) is not None, 'Static asset path differs.')
        code, raw, h = get(ORIGIN + '/' + row['path'])
        code2, zipped, h2 = get(ORIGIN + '/' + row['path'], 'gzip')
        checks.append(verify_static_response(row, code, raw, h, code2, zipped, h2))
    require(len(checks) == 3, 'Three static asset proofs required.')
    return checks


def verify(args, baseline, controller):
    verify_status(baseline['status'], OLD_RELEASE, OLD_CONFIG)
    require(baseline['configuration']['configuration_sha256'] == baseline['prior_config_root_sha256'] == OLD_CONFIG_SHA)
    co = controller.Coordinator(intranet_http=True)
    status = verify_status(co.status(), args.release, args.configuration)
    config, _ = co.configuration(args.configuration)
    require(config['configuration_sha256'] == args.configuration_sha256 and tuple(config['units']) == NAMES)
    current = co.current()
    require(current['manifest_sha256'] == args.manifest_sha256 and current['configuration_sha256'] == args.configuration_sha256)
    root, manifest = co.staged(args.release, args.manifest_sha256)
    require(len(manifest['files']) == 888 and len(manifest['schema']) == 137, 'Package shape differs.')
    policy = json.loads(read_bytes(root / 'metadata/unit-compatibility181.json'))
    require(policy['format'] == 1 and policy['kind'] == 'exact177-unit-compatibility181'
            and policy['legacy_manifest_sha256'] == LEGACY_MANIFEST and policy['legacy_release_id'] == OLD_RELEASE
            and policy['prior_manifest_sha256'] == PRIOR_MANIFEST and policy['compiled_this_attempt'] is False
            and policy['production_application_outputs'] == 'exact180-unchanged'
            and policy['helper_policy'] == {'installed_helpers': 'preserved-not-installed', 'packaged_release_tools': 'exact180-unchanged',
                'legacy_release_tools': 'not-selected', 'ordinary_unit_generator': 'unchanged'}, 'Compatibility metadata differs.')
    unit_rows = {row['name']: row for row in baseline['units']}
    require(set(unit_rows) == set(NAMES))
    selected = [row for name in UNITS for row in manifest['files'] if row['path'] == 'systemd/' + name]
    require(policy['selected_units'] == selected and len(selected) == 4
            and all(row['sha256'] == unit_rows[name]['installed_sha256'] for name, row in zip(NAMES, selected)), 'Selected legacy unit differs.')
    source_paths = COMPATIBILITY_SOURCES
    require([row['path'] for row in policy['compatibility_sources']] == source_paths
            and all(set(row) == {'path', 'bytes', 'sha256'} and type(row['bytes']) is int and row['bytes'] > 0
                    and re.fullmatch(r'[a-f0-9]{64}', row['sha256']) for row in policy['compatibility_sources'])
            and policy['assembler_source_sha256'] == next(row['sha256'] for row in policy['compatibility_sources'] if row['path'] == source_paths[0]))
    rows = [*baseline['path_modes'], *baseline['units'], *[{**row, 'path': str(TOOLS / row['name'])} for row in baseline['installed_tools']],
            baseline['database_unit'], baseline['config_dir_mode'], *baseline['prior_configuration_files']]
    for row in rows:
        require('xattr_sha256' in row)
        preserved({**row, 'sha256': row.get('sha256', row.get('installed_sha256'))}, row['path'])
    old_path, new_path = CONFIGS / OLD_CONFIG, CONFIGS / args.configuration
    old = {path.name: read_bytes(path) for path in sorted(old_path.iterdir())}
    new = {path.name: read_bytes(path) for path in sorted(new_path.iterdir())}
    require(sorted(old) == sorted(row['name'] for row in baseline['prior_configuration_files']))
    identity = configuration_identity(old, new, OLD_RELEASE, OLD_CONFIG, args.release, args.configuration)
    require(identity['before_sha256'] == OLD_CONFIG_SHA and identity['after_sha256'] == args.configuration_sha256)
    require(metadata(old_path) == metadata(new_path), 'Configuration directory metadata differs.')
    private_before = {name: metadata(new_path / name) for name in new}
    require(all({key: value for key, value in private_before[name].items() if key != 'sha256'} ==
                {key: value for key, value in metadata(old_path / name).items() if key != 'sha256'} for name in old))
    observation = observation_disabled(new)
    api = controller.parse_env(new_path / 'api.env')
    require(api['CP_RELEASE_ID'] == args.release and api['CP_CONFIGURATION_ID'] == args.configuration
            and api.get('CP_OBSERVABILITY_ENABLED', 'false') == 'false' and not any(key.startswith('CP_DB_') for key in api))
    observed = []
    for name in NAMES:
        row = unit_rows[name]
        actual = properties(run(['/usr/bin/systemctl', 'show', 'copypaste-release-' + name + '.service', '--no-pager', '--property=' + ','.join(PROPERTIES)]))
        observed.append(verify_service(actual, properties(row['loaded_properties']), actual['Id'], row['path']))
    db = baseline['database_unit']
    db_actual = properties(run(['/usr/bin/systemctl', 'show', 'copypaste-db.service', '--no-pager', '--property=' + ','.join(PROPERTIES)]))
    observed.insert(0, verify_service(db_actual, db['properties'], 'copypaste-db.service', db['path'], database=True))
    require(digest(read_bytes(PSQL)) == PSQL_SHA and not Path('/etc/ssl/copypaste').exists() and not Path('/etc/ssl/copypaste').is_symlink())
    static = http_checks(root)
    databases = []
    for filename, key, role in (('api.env', 'CP_DATABASE_URL', 'copypaste_app'), ('migration.env', 'CP_MIGRATION_DATABASE_URL', 'copypaste_migrator')):
        env = controller.psql_environment(controller.parse_env(new_path / filename)[key], allow_intranet=True)
        require(env['PGHOST'] in ('127.0.0.1', '::1') and env['PGPORT'] == '18432' and env['PGUSER'] == role and env['PGSSLMODE'] == 'disable')
        env.update(PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=10000 -c lock_timeout=2000', PGCONNECT_TIMEOUT='5', PGAPPNAME='copypaste-verify181')
        databases.append(validate_database(json.loads(run(DB_COMMAND, env)), role, manifest['schema']))
    samples = request_samples(run(JOURNAL), args.release, args.configuration)
    services = service_subset(baseline['running_service_names'], [line.split()[0] for line in run(RUNNING).splitlines() if line.strip()])
    for row in rows:
        preserved({**row, 'sha256': row.get('sha256', row.get('installed_sha256'))}, row['path'])
    require(private_before == {path.name: metadata(path) for path in new_path.iterdir()}
            and co.current() == current and verify_status(co.status(), args.release, args.configuration) == status)
    final_db = properties(run(['/usr/bin/systemctl', 'show', 'copypaste-db.service', '--no-pager', '--property=' + ','.join(PROPERTIES)]))
    verify_service(final_db, db['properties'], 'copypaste-db.service', db['path'], database=True)
    return {'increment': 181, 'deployed': True, 'verified': True, 'writes': False, 'transport': 'intranet-http', 'origin': ORIGIN,
            'release_id': args.release, 'manifest_sha256': args.manifest_sha256, 'configuration_id': args.configuration,
            'configuration_sha256': args.configuration_sha256, 'baseline_sha256': args.baseline_sha256, 'status': status,
            'files': 888, 'schema': 137, 'compatibility_sources': source_paths,
            'services': observed, 'running_services': services, 'database_checks': databases,
            'configuration_identity': identity, 'private_configuration_hashes_after': private_before, 'baseline_metadata_preserved': True,
            'database_pid_unchanged': True, 'web': True, 'anonymous_api': True, 'internal_ready': True, 'external_health_hidden': True,
            'static_gzip_checks': static, 'request_log_samples': samples, 'database_observation_enabled': False,
            'consumer_observation_enabled': False, 'observation_configuration': observation,
            'pool_defaults_changed': False, 'tls_https_ca_configured': False, 'business_ui_acceptance': False,
            'model_acceptance': False, 'production_ready': False}


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError('Explicit verification inputs required.')


def main(argv=None):
    try:
        parser = Parser(description=__doc__)
        for name in ('release', 'manifest-sha256', 'configuration', 'configuration-sha256', 'baseline', 'baseline-sha256'):
            parser.add_argument('--' + name, required=True)
        args = parser.parse_args(argv)
        require(sys.platform == 'linux' and os.geteuid() == 0, 'Native Linux root required.')
        require(args.configuration == 'local-server-181' and args.release == 'r-' + args.manifest_sha256[:24]
                and all(re.fullmatch(r'[a-f0-9]{64}', value) for value in (args.manifest_sha256, args.configuration_sha256, args.baseline_sha256)))
        raw = read_bytes(args.baseline)
        require(digest(raw) == args.baseline_sha256, 'Baseline pin differs.')
        baseline = json.loads(raw)
        result = verify(args, baseline, load_installed())
        print(json.dumps(result, sort_keys=True))
        return 0
    except Exception:
        print(json.dumps({'increment': 181, 'deployed': False, 'verified': False, 'writes': False, 'error': 'readonly-verification-refused'}))
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
