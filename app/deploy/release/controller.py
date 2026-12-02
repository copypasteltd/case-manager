"""Native single-host release coordinator. CLI writes require Linux root.

Portable tests inject process effects; they do not execute/emulate systemd/Linux.
The database is never rolled back. Interrupted operations retain a closed gate.
"""
import argparse
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import selectors
import socket
from ssl import cert_time_to_seconds
import stat
import subprocess
import sys
sys.dont_write_bytecode = True
import tarfile
import time
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
import uuid

from bundle import ReleaseError, canonical, digest, extract_archive, file_sha, read_json, require, validate_manifest, verify_tree
from catalog import ENDPOINT_KEYS, RELEASE_TOOLS, SERVICES, TELEGRAM_CREDENTIALS, deployment_endpoint, nginx_http_site, nginx_site, unit

ALLOW_WRITABLE_FILESYSTEM_ROOT = False
from telegram_config import validate_telegram_file
from pg_native import PgNativeError, psql_environment as shared_psql_environment


UNIT_PROPERTIES = ('LoadState', 'ActiveState', 'SubState', 'Result', 'FragmentPath', 'DropInPaths', 'After', 'Requires', 'NeedDaemonReload')


def remaining(deadline):
    budget = deadline - time.monotonic()
    if budget <= 0:
        raise TimeoutError()
    return budget


def release_id(value):
    require(isinstance(value, str) and re.fullmatch(r'r-[a-f0-9]{24}', value), 'Invalid release identity.')
    return value


def configuration_id(value):
    require(isinstance(value, str) and re.fullmatch(r'[a-z][a-z0-9-]{2,63}', value), 'Invalid configuration identity.')
    return value


def secure(path, private=False):
    path = Path(path)
    require(path.is_absolute(), 'Absolute operator path required.')
    for part in [*reversed(path.parents), path]:
        s = part.lstat()
        accepted_root = (ALLOW_WRITABLE_FILESYSTEM_ROOT and part == Path(part.anchor)
                         and stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode) == 0o777)
        require(not stat.S_ISLNK(s.st_mode) and s.st_uid == 0 and (not s.st_mode & 0o022 or accepted_root),
                'Operator path must be root-owned, non-writable and contain no symlinks.')
    if private:
        require(not path.stat().st_mode & 0o077, 'Private configuration permissions required.')


def sync_directory(path):
    if os.name != 'nt':
        descriptor = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def atomic_json(path, value):
    temporary = path.with_name('.' + path.name + '-' + uuid.uuid4().hex)
    with temporary.open('xb') as stream:
        os.chmod(temporary, 0o600)
        stream.write(canonical(value))
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    sync_directory(path.parent)


@dataclass
class Paths:
    root: Path = Path('/opt/copypaste')
    config_root: Path = Path('/etc/copypaste')
    state: Path = Path('/var/lib/copypaste-release')
    units: Path = Path('/etc/systemd/system')
    nginx: Path = Path('/etc/nginx/conf.d/copypaste-release.conf')
    tools: Path = Path('/usr/local/lib/copypaste-release')


class NativePointers:
    def get(self, pointer):
        if not pointer.exists() and not pointer.is_symlink():
            return None
        require(pointer.is_symlink(), 'Unmanaged current pointer refused.')
        return pointer.resolve(strict=True)

    def replace(self, pointer, target):
        temporary = pointer.with_name('.pointer-' + uuid.uuid4().hex)
        temporary.symlink_to(target, target_is_directory=True)
        os.replace(temporary, pointer)
        sync_directory(pointer.parent)


def psql_environment(connection, tls_environment=None, *, allow_intranet=False):
    """Compatibility error boundary around the one shared native PG parser."""
    try:
        return shared_psql_environment(connection, tls_environment, allow_intranet=allow_intranet)
    except PgNativeError as error:
        raise ReleaseError(str(error)) from None

def database_identity(connection, *, allow_intranet=False):
    env = psql_environment(connection, allow_intranet=allow_intranet)
    return digest(canonical({'host': env['PGHOST'], 'port': int(env['PGPORT']), 'database': env['PGDATABASE']}))


def parse_env(path):
    result = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        key, separator, value = line.partition('=')
        require(separator and re.fullmatch(r'(?:CP_[A-Z0-9_]+|PGSSLROOTCERT|PGSSLCERT|PGSSLKEY|SSL_CERT_FILE|TZ)', key)
                and key not in result and value and value == value.strip()
                and not any(c in value for c in '\x00\r\n\"\'`\\'), 'Use unique, plain KEY=value environment entries.')
        result[key] = value
    return result


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class NativeEffects:
    def __init__(self, *, intranet_http=False):
        self.intranet_http = intranet_http

    def run(self, command, env=None, timeout=60):
        # Never inherit a deployment identity, provider token, proxy or loader variable.
        clean = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/nonexistent'}
        result = subprocess.run(command, env={**clean, **(env or {})}, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
        require(result.returncode == 0 and len(result.stdout) < 8 << 20, 'Native release command failed; inspect restricted service diagnostics.')
        return result.stdout.decode('utf-8')

    def diagnostic_run(self, command, deadline, env=None):
        # Only fixed read-only callers use this runner; cap retained output while reading.
        clean = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/nonexistent'}
        with subprocess.Popen(command, env={**clean, **(env or {})}, stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as process:
            try:
                output = b''
                with selectors.DefaultSelector() as ready:
                    ready.register(process.stdout, selectors.EVENT_READ)
                    while ready.get_map():
                        if not ready.select(remaining(deadline)):
                            raise TimeoutError()
                        chunk = os.read(process.stdout.fileno(), 4096)
                        if not chunk:
                            ready.unregister(process.stdout)
                        output += chunk
                        require(len(output) <= 65536, 'Diagnostic output exceeds bound.')
                require(process.wait(timeout=remaining(deadline)) == 0, 'Diagnostic command unavailable.')
                return output.decode('utf-8')
            finally:
                if process.poll() is None:
                    process.kill()
                    process.wait()

    def observe_units(self, names, deadline):
        require(set(names) <= {unit(n) for n in SERVICES} | {'copypaste-db.service'}, 'Unknown diagnostic unit.')
        observations = {}
        for name in names:
            raw = self.diagnostic_run(['/usr/bin/systemctl', 'show', name, '--no-pager',
                                       *('--property=' + key for key in UNIT_PROPERTIES)], deadline)
            remaining(deadline)
            require(len(raw) <= 65536, 'Unit observation exceeds bound.')
            rows = [line.partition('=') for line in raw.splitlines()]
            value = {key: text for key, separator, text in rows if separator}
            require(len(rows) == len(value) and set(value) == set(UNIT_PROPERTIES), 'Incomplete unit observation.')
            observations[name] = value
        return observations

    def database_ready(self, environment, deadline):
        env = psql_environment(environment['CP_DATABASE_URL'], environment, allow_intranet=self.intranet_http)
        env.update(PGCONNECT_TIMEOUT=str(max(1, min(60, int(remaining(deadline))))), PGAPPNAME='copypaste-diagnose')
        result = self.diagnostic_run(['/usr/bin/psql', '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1', '-c', 'SELECT 1'],
                                     deadline, env)
        remaining(deadline)
        return result.strip() == '1'

    def api_ready(self, configuration, deadline):
        # Literal loopback socket: no proxy, DNS, redirect, cookies or external health probes.
        address = deployment_endpoint(configuration)['api_address']
        port = int(address.removeprefix('127.0.0.1:'))
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as stream:
            stream.settimeout(remaining(deadline))
            stream.connect(('127.0.0.1', port))
            stream.settimeout(remaining(deadline))
            stream.sendall(('GET /health/ready HTTP/1.0\r\nHost: ' + address + '\r\nConnection: close\r\n\r\n').encode('ascii'))
            raw = b''
            while True:
                stream.settimeout(remaining(deadline))
                chunk = stream.recv(min(4096, 12289 - len(raw)))
                if not chunk:
                    break
                raw += chunk
                require(len(raw) <= 12288, 'Readiness response exceeds bound.')
        remaining(deadline)
        head, separator, body = raw.partition(b'\r\n\r\n')
        require(separator and len(head) <= 8192 and len(body) <= 4096, 'Invalid readiness response.')
        if not re.fullmatch(rb'HTTP/1\.[01] 200 [^\r\n]*', head.split(b'\r\n')[0]):
            return False
        require(not re.search(rb'(?im)^(transfer-encoding|content-encoding):', head), 'Encoded readiness response refused.')
        return read_json(body) == {'status': 'ready'}

    def schema(self, environment):
        connection = environment['CP_MIGRATION_DATABASE_URL']
        require(not self.intranet_http or environment.get('CP_ENV') == 'intranet', 'Explicit intranet schema probes require the intranet environment.')
        env = psql_environment(connection, environment, allow_intranet=self.intranet_http)
        base = ['/usr/bin/psql', '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1', '-c']
        def probe(sql):
            try:
                return self.run([*base, sql], env)
            except (OSError, ValueError, subprocess.SubprocessError):
                raise ReleaseError('Native migration schema probe failed; inspect restricted service diagnostics.') from None
        version = probe('SHOW server_version_num').strip()
        require(version.isdecimal() and int(version) >= 180000, 'Production requires an independently provisioned PostgreSQL18 or newer database.')
        present = probe("SELECT to_regclass('public.schema_migrations') IS NOT NULL").strip()
        require(present in ('t', 'f'), 'Cannot identify database migration state.')
        if present == 'f':
            return []
        raw = probe("SELECT COALESCE(json_agg(v),'[]'::json) FROM (SELECT name,sha256 FROM public.schema_migrations ORDER BY name) v")
        value = read_json(raw)
        require(isinstance(value, list) and len(value) <= 1000, 'Invalid database schema response.')
        return value

    def stop(self, names):
        for name in reversed(names):
            self.run(['/usr/bin/systemctl', 'stop', unit(name)], timeout=90)

    def start(self, names):
        for name in names:
            self.run(['/usr/bin/systemctl', 'start', unit(name)], timeout=90)

    def preflight(self, root, configuration, paths):
        for name in configuration['units']:
            installed = paths.units / unit(name)
            secure(installed)
            require(file_sha(installed) == file_sha(root / 'systemd' / unit(name)), 'Installed unit differs from reviewed package unit.')
        secure(paths.nginx)
        if configuration.get('transport') == 'intranet-http':
            require(self.intranet_http, 'HTTP preflight requires explicit intranet transport consent.')
            require(paths.nginx.read_text(encoding='utf-8') == nginx_http_site(configuration),
                    'Installed intranet HTTP/maintenance site differs from the reviewed site.')
            self.run(['/usr/sbin/nginx', '-t'])
            return
        require(not self.intranet_http, 'Selected transport differs from the reviewed configuration.')
        require(paths.nginx.read_text(encoding='utf-8') == nginx_site(configuration), 'Installed TLS/maintenance site differs from the reviewed site.')
        certificate, key = Path('/etc/ssl/copypaste/fullchain.pem'), Path('/etc/ssl/copypaste/privkey.pem')
        secure(certificate)
        secure(key, True)
        require(certificate.is_file() and key.is_file(), 'Regular TLS certificate and private key required.')
        endpoint = deployment_endpoint(configuration)
        import ipaddress
        try:
            ipaddress.IPv4Address(endpoint['hostname'])
            match = '-checkip'
        except ipaddress.AddressValueError:
            match = '-checkhost'
        # These fixed commands are Linux-only; portable process fixtures must
        # retain the same POSIX argv rather than render Windows separators.
        certificate_argument = certificate.as_posix()
        dates = self.run(['/usr/bin/openssl', 'x509', '-in', certificate_argument, '-noout', '-startdate', '-enddate'])
        rows = [line.partition('=') for line in dates.splitlines()]
        require(len(rows) == 2 and {row[0] for row in rows} == {'notBefore', 'notAfter'}
                and all(row[1] == '=' for row in rows), 'Explicit TLS certificate validity dates required.')
        validity = {row[0]: cert_time_to_seconds(row[2]) for row in rows}
        require(validity['notBefore'] <= time.time() < validity['notAfter'], 'TLS certificate is not currently valid.')
        self.run(['/usr/bin/openssl', 'x509', '-in', certificate_argument, '-noout', '-checkend', '0'])
        matched = self.run(['/usr/bin/openssl', 'x509', '-in', certificate_argument, '-noout', match, endpoint['hostname']])
        label = 'IP' if match == '-checkip' else 'Hostname'
        require(matched.strip() == label + ' ' + endpoint['hostname'] + ' does match certificate',
                'TLS certificate does not match the exact deployment DNS/IP identity.')
        if 'agent-native' in configuration['units']:
            for name in RELEASE_TOOLS:
                installed = paths.tools / name
                secure(installed)
                require(file_sha(installed) == file_sha(root / 'metadata/release-tools' / name),
                        'Installed broker/release helper differs from the reviewed package tool.')
        self.run(['/usr/sbin/nginx', '-t'])

    def migrate(self, root, environment):
        self.run([str(root / 'bin/platform'), 'migrate'], environment, timeout=1800)

    def healthy(self, names, configuration):
        endpoint = deployment_endpoint(configuration)
        opener = build_opener(ProxyHandler({}), NoRedirect())
        for _ in range(30):
            try:
                # is-active across multiple units succeeds if ANY unit is active; check each.
                for name in names:
                    self.run(['/usr/bin/systemctl', 'is-active', '--quiet', unit(name)])
                with opener.open('http://' + endpoint['api_address'] + '/health/ready', timeout=2) as response:
                    require(response.status == 200 and read_json(response.read(4096)) == {'status': 'ready'}, 'API is not ready.')
                return
            except (ReleaseError, OSError, ValueError):
                time.sleep(1)
        raise ReleaseError('Candidate did not become ready; maintenance remains closed unless exact rollback succeeds.')


class Coordinator:
    def __init__(self, paths=None, effects=None, strict=True, pointers=None, *, intranet_http=False):
        self.p = paths or Paths()
        self.intranet_http = intranet_http
        self.effects = effects or NativeEffects(intranet_http=intranet_http)
        self.strict = strict
        self.pointers = pointers or NativePointers()

    def check_path(self, path, private=False):
        if self.strict:
            secure(path, private)

    @contextmanager
    def locked(self):
        for path in (self.p.root, self.p.config_root, self.p.state, self.p.units):
            self.check_path(path)
        require(not self.strict or self.p.state.stat().st_mode & 0o005 == 0o005
                and self.p.root.stat().st_mode & 0o005 == 0o005, 'Maintenance and public asset ancestors require Nginx traversal.')
        with (self.p.state / 'operation.lock').open('a+b') as stream:
            if os.name == 'nt':
                import msvcrt
                stream.seek(0)
                if not stream.read(1):
                    stream.write(b'0')
                    stream.flush()
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            try:
                yield
            finally:
                if os.name == 'nt':
                    stream.seek(0)
                    msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)

    def configuration(self, name):
        root = self.p.config_root / 'configurations' / configuration_id(name)
        self.check_path(root, True)
        files = sorted(root.iterdir())
        require(0 < len(files) <= 30 and all(f.is_file() and not f.is_symlink() and f.stat().st_size <= 1 << 20 for f in files), 'Invalid configuration directory.')
        for file in files:
            self.check_path(file, True)
        value = read_json((root / 'deployment.json').read_bytes())
        require(isinstance(value, dict) and {'format', 'units', 'hostname'} <= set(value)
                and set(value) <= {'format', 'units', 'hostname', *ENDPOINT_KEYS} and type(value['format']) is int and value['format'] == 1
                and isinstance(value['units'], list) and 'api' in value['units']
                and len(value['units']) == len(set(value['units'])) and set(value['units']) <= SERVICES.keys(), 'Invalid enabled-service set.')
        endpoint = deployment_endpoint(value)
        require((value.get('transport') == 'intranet-http') == self.intranet_http,
                'Intranet HTTP requires explicit CLI consent matching the configuration transport.')
        require(not self.intranet_http or not set(value['units']) & {'agent-native', 'agent', 'agent-reconcile'},
                'The intranet deployment does not enable the native agent broker.')
        require(not set(value['units']) & {'agent', 'agent-reconcile'} or 'agent-native' in value['units'], 'Agent worker requires its broker.')
        ordered = [n for n in SERVICES if n in value['units']]
        required = {'deployment.json', 'migration.env'}
        database_ids, runtime_users = set(), set()
        for name in ordered:
            env_file = SERVICES[name][2]
            if env_file:
                required.add(env_file)
                env = parse_env(root / env_file)
                credential_keys = {key + suffix for key, _ in TELEGRAM_CREDENTIALS.values() for suffix in ('', '_FILE')}
                require(not credential_keys & env.keys(), 'Telegram sources are fixed private service credentials, not environment entries.')
                if name in TELEGRAM_CREDENTIALS:
                    key, filename = TELEGRAM_CREDENTIALS[name]
                    required.add(filename)
                    validate_telegram_file(root / filename, key)
                require(env.get('CP_ENV') == ('intranet' if self.intranet_http else 'production')
                        and 'CP_MIGRATION_DATABASE_URL' not in env, 'Runtime environment must match the explicit transport and exclude migration credentials.')
                require(not self.intranet_http or not {'PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY', 'SSL_CERT_FILE'} & env.keys(),
                        'Intranet HTTP does not accept TLS configuration.')
                if name == 'project-template':
                    allowed = {'CP_ENV', 'CP_DATABASE_URL', 'CP_STORAGE_DRIVER', 'CP_PROJECT_TEMPLATE_DRAFT_DRIVER', 'PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY', 'SSL_CERT_FILE', 'TZ'}
                    allowed.update('CP_' + provider + '_' + key for provider in ('OSS', 'R2') for key in ('ENDPOINT', 'REGION', 'BUCKET'))
                    allowed.update('CP_' + provider + '_' + role + '_' + field for provider in ('OSS', 'R2')
                                   for role in ('UPLOAD_SIGNER', 'UPLOAD_INSPECTOR', 'PROJECT_TEMPLATE_DRAFT_WRITER')
                                   for field in ('ACCESS_KEY_ID', 'ACCESS_KEY_SECRET', 'SESSION_TOKEN'))
                    require(set(env) <= allowed, 'Project template worker accepts only its independent storage purposes and runtime database identity.')
                    primary = env.get('CP_STORAGE_DRIVER', 'disabled')
                    template = env.get('CP_PROJECT_TEMPLATE_DRAFT_DRIVER', 'disabled')
                    require(primary in ('disabled', 'oss', 'r2') and template in ('disabled', 'oss', 'r2')
                            and template == primary, 'Project template worker draft storage must match its explicit active provider.')
                if name == 'api':
                    require(env.get('CP_HTTP_ADDR') == endpoint['api_address'] and env.get('CP_PUBLIC_ORIGIN') == endpoint['origin'], 'API must bind the selected loopback address and its exact public HTTPS origin.')
                else:
                    require(not {'CP_MFA_KEY', 'CP_CURSOR_KEY'} & env.keys(), 'Worker must not receive browser security keys.')
                database_ids.add(database_identity(env.get('CP_DATABASE_URL', ''), allow_intranet=self.intranet_http))
                runtime_user = psql_environment(env['CP_DATABASE_URL'], env, allow_intranet=self.intranet_http)['PGUSER']
                require(runtime_user and runtime_user not in ('postgres', 'root'), 'Runtime must use a dedicated non-admin database login.')
                runtime_users.add(runtime_user)
            else:
                required.add(name + '.json')
        require(required == {p.name for p in files}, 'Configuration contains missing or unapproved files.')
        migration = parse_env(root / 'migration.env')
        allowed_migration = {'CP_MIGRATION_DATABASE_URL', 'CP_ENV'} if self.intranet_http else {'CP_MIGRATION_DATABASE_URL', 'PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY'}
        require('CP_MIGRATION_DATABASE_URL' in migration and set(migration) <= allowed_migration
                and (not self.intranet_http or migration.get('CP_ENV') == 'intranet'), 'Dedicated migration environment matching the transport is required.')
        database_ids.add(database_identity(migration['CP_MIGRATION_DATABASE_URL'], allow_intranet=self.intranet_http))
        require(len(database_ids) == 1, 'Runtime and migration identities must address the same database.')
        migration_user = psql_environment(migration['CP_MIGRATION_DATABASE_URL'], migration, allow_intranet=self.intranet_http)['PGUSER']
        require(migration_user and migration_user not in runtime_users, 'Migration and runtime database logins must be separate.')
        return {'configuration_id': root.name, 'configuration_sha256': digest(b''.join(f.name.encode() + b'\0' + f.read_bytes() + b'\0' for f in files)),
                'hostname': value['hostname'], **{key: value[key] for key in ENDPOINT_KEYS if key in value},
                'database_identity_sha256': next(iter(database_ids)), 'units': ordered}, migration

    def staged(self, identity, expected):
        root = self.p.root / 'releases' / release_id(identity)
        self.check_path(root)
        require(identity == 'r-' + expected[:24], 'Release identity does not match pinned manifest.')
        value = verify_tree(root, expected)
        if self.strict:
            require(stat.S_IMODE(root.stat().st_mode) == 0o555, 'Release root must remain frozen.')
            modes = {v['path']: v['mode'] for v in value['files']}
            modes['release.json'] = 0o444
            for path in root.rglob('*'):
                self.check_path(path)
                expected_mode = 0o555 if path.is_dir() else modes[path.relative_to(root).as_posix()]
                require(stat.S_IMODE(path.stat().st_mode) == expected_mode, 'Staged release permissions differ from the frozen inventory.')
        return root, value

    def stage(self, archive, expected, operation=None):
        pending = self.pending()
        if pending:
            require(operation == pending['operation_id'] and (self.p.state / 'maintenance').is_file(),
                    'Staging during maintenance requires its exact pending operation identity.')
            self.check_path(self.p.state / 'maintenance')
            self.check_recovery_pointers(pending)
        else:
            require(operation is None, 'No pending operation accepts this staging identity.')
        releases = self.p.root / 'releases'
        self.public_directory(releases)
        identity = 'r-' + expected[:24]
        destination = releases / release_id(identity)
        require(not destination.exists(), 'Release identity already staged; verify it instead of overwriting.')
        temporary = releases / ('.incoming-' + uuid.uuid4().hex)
        value = extract_archive(archive, temporary, expected)
        # Keep content-addressed Web assets for already-open clients across switches.
        assets = self.p.root / 'assets'
        self.public_directory(assets)
        for row in value['files']:
            if not row['path'].startswith('web/assets/'):
                continue
            relative = row['path'].removeprefix('web/assets/')
            require('/' not in relative, 'Only flat Vite assets are supported.')
            target = assets / relative
            if target.exists() or target.is_symlink():
                self.check_path(target)
                require(target.is_file() and file_sha(target) == row['sha256'], 'Existing static asset collision.')
            else:
                with target.open('xb') as stream:
                    stream.write((temporary / row['path']).read_bytes())
                    stream.flush()
                    os.fsync(stream.fileno())
                target.chmod(0o444)
        sync_directory(assets)
        for row in value['files']:
            (temporary / row['path']).chmod(row['mode'])
        (temporary / 'release.json').chmod(0o444)
        for path in sorted(temporary.rglob('*'), reverse=True):
            if path.is_dir():
                path.chmod(0o555)
        temporary.chmod(0o555)
        temporary.rename(destination)
        sync_directory(releases)
        return {'release_id': identity, 'manifest_sha256': expected, 'files': len(value['files'])}

    def public_directory(self, path):
        created = not path.exists()
        if created:
            path.mkdir(mode=0o700)
        self.check_path(path)
        require(path.is_dir(), 'Public release ancestor must be a directory.')
        if created:
            # CLI deliberately uses umask077; service-readable ancestors need an explicit mode.
            path.chmod(0o755)
            sync_directory(path.parent)
        require(not self.strict or stat.S_IMODE(path.stat().st_mode) == 0o755,
                'Public release and asset ancestors require explicit0755 permissions.')

    def current(self):
        path = self.p.state / 'current.json'
        current = read_json(path.read_bytes()) if path.exists() else None
        pointers = [(self.p.root / 'current', 'release_id', self.p.root / 'releases'),
                    (self.p.config_root / 'active', 'configuration_id', self.p.config_root / 'configurations')]
        for pointer, key, base in pointers:
            if current:
                (release_id if key == 'release_id' else configuration_id)(current[key])
                require(self.pointers.get(pointer) == base / current[key], 'Managed pointers and committed state differ; recover first.')
            else:
                require(self.pointers.get(pointer) is None, 'Unmanaged current pointer refused.')
        return current

    def broker_command(self, root, configuration, action):
        require(action in ('check', 'serve'), 'Unsupported broker service action.')
        executable = root / 'bin/agent-native'
        config = self.p.config_root / 'configurations' / configuration_id(configuration) / 'agent-native.json'
        self.check_path(executable)
        self.check_path(config, True)
        broker = read_json(config.read_bytes())
        runtime = read_json((root / 'metadata/runtime.json').read_bytes())
        require(broker.get('release') == str(root / 'runtime') and broker.get('release_sha256') == runtime['release_sha256']
                and broker.get('broker') == {'path': str(executable), 'sha256': file_sha(executable)}
                and broker.get('entry') == str(root / 'runtime/app/agent-runtime/dist/worker.js'), 'Broker configuration must pin this exact runtime and executable.')
        return [str(executable), action, '--config', str(config)]

    def candidate(self, identity, expected, configuration):
        root, value = self.staged(identity, expected)
        config, environment = self.configuration(configuration)
        record = {'release_id': identity, 'manifest_sha256': expected, **config, 'schema': value['schema']}
        if 'agent-native' in config['units']:
            self.effects.run(self.broker_command(root, configuration, 'check'))
        self.effects.preflight(root, config, self.p)
        return record, environment

    def event(self, pending, phase):
        events = self.p.state / 'events'
        events.mkdir(mode=0o700, exist_ok=True)
        self.check_path(events, True)
        index = pending.get('event_count', 0) + 1
        require(1 <= index <= 9999, 'Operation journal requires explicit operator review before more events.')
        value = {'operation_id': pending['operation_id'], 'phase': phase, 'sequence': index,
                 'at': datetime.now(timezone.utc).isoformat(), 'previous_sha256': pending.get('event_sha256'),
                 'old': pending['old'], 'target': pending['target']}
        if pending.get('superseded_targets'):
            value['superseded_targets'] = pending['superseded_targets']
        raw = canonical(value)
        path = events / (pending['operation_id'] + '-' + str(index).zfill(4) + '.json')
        temporary = events / ('.event-' + uuid.uuid4().hex)
        with temporary.open('xb') as stream:
            os.chmod(temporary, 0o600)
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        require(not path.exists() and not path.is_symlink(), 'An immutable operation event already exists.')
        os.rename(temporary, path)
        sync_directory(events)
        pending.update(event_count=index, event_sha256=digest(raw), phase=phase)
        atomic_json(self.p.state / 'pending.json', pending)

    def pending(self):
        path = self.p.state / 'pending.json'
        if not path.exists():
            return None
        self.check_path(path, True)
        require(path.stat().st_size <= 2 << 20, 'Pending operation record is too large.')
        value = read_json(path.read_bytes())
        operation = value['operation_id']
        require(isinstance(operation, str) and re.fullmatch(r'[a-f0-9]{32}', operation), 'Invalid pending operation identity.')
        files = sorted((self.p.state / 'events').glob(operation + '-*.json'))
        count = value['event_count']
        require(type(count) is int and 1 <= count <= len(files) <= 9999, 'Pending operation journal is incomplete.')
        previous, previous_row = None, None
        for sequence, event in enumerate(files, 1):
            self.check_path(event, True)
            require(event.name == operation + '-' + str(sequence).zfill(4) + '.json'
                    and event.is_file() and event.stat().st_size <= 2 << 20, 'Invalid operation event member.')
            raw = event.read_bytes()
            row = read_json(raw)
            require(isinstance(row, dict) and {'operation_id', 'phase', 'sequence', 'at', 'previous_sha256', 'old', 'target'} <= set(row)
                    and set(row) <= {'operation_id', 'phase', 'sequence', 'at', 'previous_sha256', 'old', 'target', 'superseded_targets'}
                    and isinstance(row.get('superseded_targets', []), list) and len(row.get('superseded_targets', [])) <= 16
                    and row['operation_id'] == operation and type(row['sequence']) is int and row['sequence'] == sequence
                    and row['previous_sha256'] == previous, 'Operation event chain differs from its durable history.')
            history = row.get('superseded_targets', [])
            if previous_row is None:
                require(not history and row['phase'] == 'prepared', 'Operation history must start at its original prepared snapshot.')
            elif row['phase'] == 'forward_repair_selected':
                require(history == [*previous_row.get('superseded_targets', []), previous_row['target']]
                        and row['old'] == previous_row['old'], 'Forward repair must append the exact failed snapshot without replacing original state.')
            else:
                require(history == previous_row.get('superseded_targets', []), 'Operation cannot discard or rewrite prior repair snapshots.')
                if row['phase'] == 'recovery_previous':
                    require(row['old'] == previous_row['target'] and row['target'] == previous_row['old'], 'Previous recovery must preserve both exact application snapshots.')
                else:
                    require(row['old'] == previous_row['old'] and row['target'] == previous_row['target'], 'An operation target can change only through an explicit recovery event.')
            previous, previous_row = digest(raw), row
            if sequence == count:
                require(previous == value['event_sha256'] and all(row[key] == value[key] for key in ('phase', 'old', 'target'))
                        and row.get('superseded_targets', []) == value.get('superseded_targets', []),
                        'Pending operation differs from its journal anchor.')
        # An event rename may survive a process interruption before pending.json.
        # Adopt only the complete, anchored tail; status never writes repairs.
        return {**value, 'event_count': len(files), 'event_sha256': previous,
                **{key: row[key] for key in ('phase', 'old', 'target')},
                **({'superseded_targets': row['superseded_targets']} if 'superseded_targets' in row else {})}

    def recovery_records(self, pending):
        return [record for record in [pending['old'], pending['target'], *pending.get('superseded_targets', [])] if record is not None]

    def check_recovery_pointers(self, pending):
        for pointer, key, base in [(self.p.root / 'current', 'release_id', self.p.root / 'releases'),
                                   (self.p.config_root / 'active', 'configuration_id', self.p.config_root / 'configurations')]:
            allowed = {base / record[key] for record in self.recovery_records(pending)}
            require(self.pointers.get(pointer) is None or self.pointers.get(pointer) in allowed,
                    'Unrelated pointer blocks recovery.')

    def switch(self, record):
        for pointer, target in [(self.p.root / 'current', self.p.root / 'releases' / release_id(record['release_id'])),
                                (self.p.config_root / 'active', self.p.config_root / 'configurations' / configuration_id(record['configuration_id']))]:
            self.pointers.replace(pointer, target)

    def finish(self, pending, record, phase):
        atomic_json(self.p.state / 'current.json', record)
        self.event(pending, phase)
        (self.p.state / 'maintenance').unlink()
        sync_directory(self.p.state)
        (self.p.state / 'pending.json').unlink()
        sync_directory(self.p.state)

    def execute(self, pending, environment, migrate):
        old, target = pending['old'], pending['target']
        affected = {name for record in self.recovery_records(pending) for name in record['units']}
        names = [name for name in SERVICES if name in affected]
        gate = self.p.state / 'maintenance'
        if not gate.exists():
            with gate.open('xb') as stream:
                stream.write(b'controlled release\n')
                stream.flush()
                os.fsync(stream.fileno())
            gate.chmod(0o644)
            sync_directory(self.p.state)
        self.event(pending, 'maintenance')
        try:
            self.effects.stop(names)
            self.event(pending, 'stopped')
            actual = self.effects.schema(environment)
            require(actual == target['schema'] or migrate and target['schema'][:len(actual)] == actual, 'Database schema requires forward repair.')
            root = self.p.root / 'releases' / target['release_id']
            if actual != target['schema']:
                self.event(pending, 'migration_started')
                self.effects.migrate(root, environment)
            require(self.effects.schema(environment) == target['schema'], 'Database differs from the exact candidate schema.')
            self.event(pending, 'schema_verified')
            # Detect a changed private configuration or artifact before pointer changes.
            now, _ = self.candidate(target['release_id'], target['manifest_sha256'], target['configuration_id'])
            require(now == target, 'Candidate configuration changed during operation.')
            self.switch(target)
            self.event(pending, 'switched')
            self.effects.start(target['units'])
            self.effects.healthy(target['units'], target)
            self.finish(pending, target, 'committed')
            return {'state': 'committed', 'operation_id': pending['operation_id'], 'release_id': target['release_id']}
        except Exception as error:
            # No compensation across schema changes, incomplete stops or changed secrets.
            try:
                self.effects.stop(names)
                if old:
                    previous, old_env = self.candidate(old['release_id'], old['manifest_sha256'], old['configuration_id'])
                    require(previous == old and self.effects.schema(old_env) == old['schema'], 'Previous version is not compatible with the current database.')
                    self.switch(old)
                    self.effects.start(old['units'])
                    self.effects.healthy(old['units'], old)
                    self.finish(pending, old, 'rolled_back')
                    raise ReleaseError('Candidate failed; exact previous application/configuration restored. No database rollback occurred.')
            except ReleaseError as recovery_error:
                if not (self.p.state / 'pending.json').exists():
                    raise recovery_error from error
            except Exception:
                pass
            self.event(pending, 'forward_repair_required')
            raise ReleaseError('Release incomplete; maintenance remains closed. Inspect the operation and explicitly recover.') from error

    def activate(self, identity, expected, configuration, expected_current, migrate=False):
        require(not (self.p.state / 'pending.json').exists() and not (self.p.state / 'maintenance').exists(), 'Recover pending maintenance before activation.')
        old = self.current()
        require((old['release_id'] if old else 'none') == expected_current, 'Current release changed.')
        target, environment = self.candidate(identity, expected, configuration)
        require(old != target, 'This exact application/configuration is already current.')
        require(not old or old['database_identity_sha256'] == target['database_identity_sha256'], 'Database switching is outside normal application release.')
        actual = self.effects.schema(environment)
        require(not old or actual == old['schema'], 'Current database and committed application differ.')
        require(actual == target['schema'] or migrate and target['schema'][:len(actual)] == actual, 'Explicit upgrade consent and unchanged schema prefix required.')
        pending = {'operation_id': uuid.uuid4().hex, 'old': old, 'target': target}
        self.event(pending, 'prepared')
        return self.execute(pending, environment, migrate)

    def diagnose(self, expected_current, configuration, timeout_seconds=15):
        """One unlocked observation, not repair authority or a Linux acceptance claim."""
        result = {'state': 'refused', 'writes': False, 'database_ready': 'unknown', 'api_ready': 'unknown',
                  'database_unit_basis': 'unknown', 'manual_steps': ['review-exact-identity-and-rerun']}
        try:
            require(type(timeout_seconds) is int and 1 <= timeout_seconds <= 60, 'Invalid diagnostic budget.')
            deadline = time.monotonic() + timeout_seconds
            release_id(expected_current)
            configuration_id(configuration)
            def read(path, limit=2 << 20, private=False):
                remaining(deadline)
                self.check_path(path, private)
                info = path.lstat()
                require(stat.S_ISREG(info.st_mode) and info.st_size <= limit, 'Invalid diagnostic file.')
                with path.open('rb') as stream:
                    raw = stream.read(limit + 1)
                require(len(raw) <= limit, 'Diagnostic file exceeds bound.')
                remaining(deadline)
                return raw
            def optional(path):
                return read(path) if path.exists() or path.is_symlink() else None
            def snapshot():
                current_raw = optional(self.p.state / 'current.json')
                pending_raw = optional(self.p.state / 'pending.json')
                gate = optional(self.p.state / 'maintenance')
                try:
                    pointers = [self.pointers.get(self.p.root / 'current'), self.pointers.get(self.p.config_root / 'active')]
                except (ReleaseError, OSError):
                    require(pending_raw is not None or gate is not None, 'Unproven pointers.')
                    pointers = [None, None]
                facts = {'current_sha256': digest(current_raw) if current_raw is not None else None,
                         'pending_sha256': digest(pending_raw) if pending_raw is not None else None,
                         'maintenance_closed': gate is not None, 'maintenance_sha256': digest(gate) if gate is not None else None,
                         'pointer_sha256': digest(canonical([str(p) if p is not None else None for p in pointers])),
                         'pending_present': pending_raw is not None}
                if pending_raw is not None or gate is not None:
                    return facts, None, None
                current = read_json(current_raw) if current_raw is not None else None
                require(current and current['release_id'] == expected_current and current['configuration_id'] == configuration,
                        'Committed identity differs.')
                require(pointers == [self.p.root / 'releases' / expected_current,
                                     self.p.config_root / 'configurations' / configuration], 'Current pointers differ.')
                # Bound the inputs before reusing the ordinary private configuration validator.
                config_root = self.p.config_root / 'configurations' / configuration
                with os.scandir(config_root) as entries:
                    for count, entry in enumerate(entries, 1):
                        require(count <= 30, 'Configuration count exceeds bound.')
                        read(Path(entry.path), 1 << 20, True)
                config, _ = self.configuration(configuration)
                remaining(deadline)
                root = self.p.root / 'releases' / expected_current
                raw = read(root / 'release.json', 8 << 20)
                require(digest(raw) == current['manifest_sha256'] and expected_current == 'r-' + digest(raw)[:24], 'Manifest differs.')
                manifest = validate_manifest(read_json(raw))
                require(current == {'release_id': expected_current, 'manifest_sha256': digest(raw), **config, 'schema': manifest['schema']},
                        'Committed configuration differs.')
                facts.update(configuration_sha256=config['configuration_sha256'], manifest_sha256=digest(raw), pointers_match_committed=True)
                return facts, config, manifest
            before, config, manifest = snapshot()
            remaining(deadline)
            result.update(expected_current=expected_current, configuration_id=configuration, before=before)
            if config is None:
                after, _, _ = snapshot()
                result.update(state='recover-required' if before == after else 'raced', after=after,
                              manual_steps=['use-original-recover-protocol'])
                return result
            names = [*(unit(n) for n in config['units']), 'copypaste-db.service']
            def observe():
                rows = self.effects.observe_units(names, deadline)
                require(set(rows) == set(names), 'Incomplete diagnostic units.')
                units = {}
                inventory = {row['path']: row for row in manifest['files']}
                for name in names:
                    remaining(deadline)
                    row = rows[name]
                    require(set(row) == set(UNIT_PROPERTIES) and all(isinstance(v, str) for v in row.values()), 'Invalid unit fields.')
                    require(not row['DropInPaths'] and row['LoadState'] in ('loaded', 'not-found'), 'Unknown drop-in or masked unit.')
                    installed = self.p.units / name
                    require(row['FragmentPath'] == (str(installed) if row['LoadState'] == 'loaded' else ''), 'Unexpected fragment path.')
                    data = read(installed, 65536) if row['LoadState'] == 'loaded' else None
                    identity = 'unknown'
                    if name != 'copypaste-db.service':
                        selected = read(self.p.root / 'releases' / expected_current / 'systemd' / name, 65536)
                        require(data == selected and digest(selected) == inventory['systemd/' + name]['sha256'], 'Selected unit differs.')
                        for field in ('After', 'Requires'):
                            required = set(' '.join(line.split('=', 1)[1] for line in selected.decode('utf-8').splitlines()
                                                    if line.startswith(field + '=')).split())
                            require(required <= set(row[field].split()), 'Loaded unit dependencies differ.')
                        # Matching disk bytes alone do not establish the manager's loaded unit.
                        identity = 'selected-manifest' if row['NeedDaemonReload'] == 'no' else 'unknown'
                    fields = {key: row[key] if row[key] in ('loaded', 'not-found', 'active', 'inactive', 'failed', 'activating',
                              'deactivating', 'running', 'dead', 'exited', 'start', 'auto-restart', 'success', 'exit-code',
                              'signal', 'timeout', 'start-limit-hit', 'dependency') else 'unknown' for key in UNIT_PROPERTIES[:4]}
                    units[name] = {**fields, 'identity': identity, 'fragment_path': str(installed) if data is not None else None,
                                   'fragment_sha256': digest(data) if data is not None else None, 'dropins': [],
                                   'NeedDaemonReload': row['NeedDaemonReload'] if row['NeedDaemonReload'] in ('yes', 'no') else 'unknown',
                                   **{key: sorted(set(row[key].split()) & set(names + ['network-online.target']))
                                      for key in ('After', 'Requires')},
                                   'properties_sha256': digest(canonical(row))}
                return units
            observer = getattr(self.effects, 'observe_units', None)
            units = observe() if callable(observer) else None
            result['units'] = units
            if units is not None:
                environment = parse_env(self.p.config_root / 'configurations' / configuration / 'api.env')
                for key, method, argument in [('database_ready', 'database_ready', environment), ('api_ready', 'api_ready', config)]:
                    probe = getattr(self.effects, method, None)
                    if callable(probe):
                        try:
                            value = probe(argument, deadline)
                            remaining(deadline)
                            result[key] = 'ready' if value is True else 'not-ready' if value is False else 'unknown'
                        except (TimeoutError, subprocess.TimeoutExpired):
                            raise
                        except Exception:
                            result[key] = 'unknown'  # Never echo process/env/provider exception text.
                if units != observe():
                    result['state'] = 'raced'
                    result['after'], _, _ = snapshot()
                    return result
            after, _, _ = snapshot()
            remaining(deadline)
            result.update(after=after, state='unknown', manual_steps=['review-db-unit-basis', 'review-database-readiness',
                          'review-selected-unit-state', 'review-loopback-api-readiness', 'rerun-diagnose'])
            if units is not None and any(row['NeedDaemonReload'] != 'no' for row in units.values()):
                result['manual_steps'].insert(0, 'review-manager-unit-load')
            if before != after:
                result['state'] = 'raced'
            elif units is not None and (result['database_ready'] == 'not-ready' or result['api_ready'] == 'not-ready'
                                       or any(row['ActiveState'] != 'active' for row in units.values())):
                result['state'] = 'degraded'
        except (TimeoutError, subprocess.TimeoutExpired):
            result['state'] = 'timeout'
        except Exception:
            # A second failed identity check is a race, not permission to repair.
            result['state'] = 'raced' if 'units' in result else 'refused'
        return result

    def status(self):
        current_path = self.p.state / 'current.json'
        current = read_json(current_path.read_bytes()) if current_path.exists() else None
        pending = self.pending()
        try:
            self.current()
            consistent = True
        except (ReleaseError, OSError):
            consistent = False
        return {'committed_release_id': current['release_id'] if current else None,
                'configuration_id': current['configuration_id'] if current else None,
                'maintenance_closed': (self.p.state / 'maintenance').exists(), 'pointers_match_committed': consistent,
                'pending_operation': {key: pending[key] for key in ('operation_id', 'phase')} if pending else None,
                'pending_target_release_id': pending['target']['release_id'] if pending else None,
                'pending_target_manifest_sha256': pending['target']['manifest_sha256'] if pending else None,
                'pending_target_configuration_id': pending['target']['configuration_id'] if pending else None,
                'pending_target_configuration_sha256': pending['target']['configuration_sha256'] if pending else None,
                'forward_repair_count': len(pending.get('superseded_targets', [])) if pending else 0}

    def repair_forward(self, operation, expected_target, identity, expected, configuration, migrate=False):
        require(isinstance(operation, str) and re.fullmatch(r'[a-f0-9]{32}', operation), 'Exact pending operation identity required.')
        pending = self.pending()
        require(pending is not None and pending['operation_id'] == operation, 'Pending operation changed.')
        require(pending['phase'] in {'prepared', 'maintenance', 'stopped', 'migration_started', 'schema_verified',
                                    'switched', 'forward_repair_required', 'recovery_forward', 'recovery_previous', 'forward_repair_selected'},
                'A completed or unknown operation phase cannot select a new repair target.')
        gate = self.p.state / 'maintenance'
        self.check_path(gate)
        require(gate.is_file(), 'Forward repair requires the existing closed maintenance gate.')
        self.check_recovery_pointers(pending)
        failed = pending['target']
        require(set(expected_target) == {'release_id', 'manifest_sha256', 'configuration_id', 'configuration_sha256'}
                and all(failed.get(key) == value for key, value in expected_target.items()), 'Failed target identity or configuration changed.')
        require(len(pending.get('superseded_targets', [])) < 16, 'Forward repair history requires explicit operator investigation.')
        # Do not rerun the failed binary/preflight. Verify its original immutable
        # bytes and private inputs, and preserve that exact snapshot in the journal.
        _, failed_manifest = self.staged(failed['release_id'], failed['manifest_sha256'])
        failed_config, _ = self.configuration(failed['configuration_id'])
        require({'release_id': failed['release_id'], 'manifest_sha256': failed['manifest_sha256'],
                 **failed_config, 'schema': failed_manifest['schema']} == failed, 'Failed artifact or configuration was edited; preserve and investigate it.')
        target, environment = self.candidate(identity, expected, configuration)
        require(target not in self.recovery_records(pending), 'Repair must select a new reviewed application/configuration, not silently reuse a previous target.')
        require(target['database_identity_sha256'] == failed['database_identity_sha256'], 'Forward repair cannot switch the persistent database.')
        actual = self.effects.schema(environment)
        require(actual == target['schema'] or migrate and target['schema'][:len(actual)] == actual,
                'Forward repair requires exact current schema or explicit append-only migration consent.')
        # The operation id, original old snapshot and complete failure history are
        # retained. A crash after event publication recovers the complete new tail.
        pending = {**pending, 'target': target, 'superseded_targets': [*pending.get('superseded_targets', []), failed]}
        self.event(pending, 'forward_repair_selected')
        return self.execute(pending, environment, migrate)

    def recover(self, operation, mode, migrate=False):
        require(re.fullmatch(r'[a-f0-9]{32}', operation), 'Exact operation identity required.')
        pending = self.pending()
        require(pending is not None, 'No pending operation exists.')
        require(pending['operation_id'] == operation, 'Pending operation changed.')
        target = pending['old'] if mode == 'previous' else pending['target']
        require(target is not None, 'No previous application exists.')
        # Interrupted pointer combinations may include an explicitly superseded target.
        self.check_recovery_pointers(pending)
        now, environment = self.candidate(target['release_id'], target['manifest_sha256'], target['configuration_id'])
        require(now == target, 'Recovery candidate/configuration changed.')
        actual = self.effects.schema(environment)
        require(actual == target['schema'] or mode == 'forward' and migrate and target['schema'][:len(actual)] == actual,
                'Recovery cannot downgrade or silently change the database.')
        # For previous recovery retain the union of affected services, even when the target shrinks.
        if mode == 'previous':
            affected = {name for record in self.recovery_records(pending) for name in record['units']}
            self.effects.stop([name for name in SERVICES if name in affected])
            pending = {**pending, 'old': pending['target'], 'target': target}
        self.event(pending, 'recovery_' + mode)
        return self.execute(pending, environment, migrate and mode == 'forward')


def main(argv=None):
    global ALLOW_WRITABLE_FILESYSTEM_ROOT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--intranet-http', action='store_true')
    parser.add_argument('--allow-writable-filesystem-root', action='store_true')
    commands = parser.add_subparsers(dest='command', required=True)
    stage = commands.add_parser('stage')
    stage.add_argument('--archive', type=Path, required=True)
    stage.add_argument('--manifest-sha256', required=True)
    stage.add_argument('--operation-id', help='Stage immutable bytes only for this pending operation; never change its target.')
    commands.add_parser('status')
    diagnose = commands.add_parser('diagnose', help='Bounded read-only observation; never lock, recover or restart.')
    diagnose.add_argument('--expected-current', required=True)
    diagnose.add_argument('--configuration', required=True)
    diagnose.add_argument('--timeout-seconds', type=int, default=15, choices=range(1, 61))
    site = commands.add_parser('site', help='Print the reviewed site; never install or reload Nginx.')
    site.add_argument('--configuration', required=True)
    activate = commands.add_parser('activate')
    activate.add_argument('--release-id', required=True)
    activate.add_argument('--manifest-sha256', required=True)
    activate.add_argument('--configuration', required=True)
    activate.add_argument('--expected-current', required=True)
    activate.add_argument('--migrate', action='store_true')
    recover = commands.add_parser('recover')
    recover.add_argument('--operation-id', required=True)
    recover.add_argument('--mode', choices=('previous', 'forward'), required=True)
    recover.add_argument('--migrate', action='store_true')
    repair = commands.add_parser('repair-forward', help='Select a new reviewed forward target while retaining the failed operation and maintenance gate.')
    repair.add_argument('--operation-id', required=True)
    repair.add_argument('--expected-target-release-id', required=True)
    repair.add_argument('--expected-target-manifest-sha256', required=True)
    repair.add_argument('--expected-target-configuration-id', required=True)
    repair.add_argument('--expected-target-configuration-sha256', required=True)
    repair.add_argument('--release-id', required=True)
    repair.add_argument('--manifest-sha256', required=True)
    repair.add_argument('--configuration', required=True)
    repair.add_argument('--migrate', action='store_true')
    for command in commands.choices.values():
        command.add_argument('--intranet-http', action='store_true', default=argparse.SUPPRESS)
        command.add_argument('--allow-writable-filesystem-root', action='store_true', default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    ALLOW_WRITABLE_FILESYSTEM_ROOT = args.allow_writable_filesystem_root
    coordinator = Coordinator(intranet_http=args.intranet_http)
    if args.command == 'diagnose':
        print(json.dumps(coordinator.diagnose(args.expected_current, args.configuration, args.timeout_seconds)))
        return
    require(sys.platform == 'linux' and os.geteuid() == 0, 'Deployment writes require native Linux root; no local substitute is started.')
    os.umask(0o077)
    with coordinator.locked():
        if args.command == 'stage':
            result = coordinator.stage(args.archive, args.manifest_sha256, args.operation_id)
        elif args.command == 'status':
            result = coordinator.status()
        elif args.command == 'site':
            configuration, _ = coordinator.configuration(args.configuration)
            render = nginx_http_site if args.intranet_http else nginx_site
            if ALLOW_WRITABLE_FILESYSTEM_ROOT:
                print(json.dumps({'filesystem_root_risk_accepted': True}), file=sys.stderr)
            print(render(configuration), end='')
            return
        elif args.command == 'activate':
            result = coordinator.activate(args.release_id, args.manifest_sha256, args.configuration, args.expected_current, args.migrate)
        elif args.command == 'repair-forward':
            failed = {'release_id': args.expected_target_release_id, 'manifest_sha256': args.expected_target_manifest_sha256,
                      'configuration_id': args.expected_target_configuration_id, 'configuration_sha256': args.expected_target_configuration_sha256}
            result = coordinator.repair_forward(args.operation_id, failed, args.release_id, args.manifest_sha256, args.configuration, args.migrate)
        else:
            result = coordinator.recover(args.operation_id, args.mode, args.migrate)
    print(json.dumps({**result, 'filesystem_root_risk_accepted': ALLOW_WRITABLE_FILESYSTEM_ROOT,
                      'transport': 'intranet-http' if args.intranet_http else 'production-https'}))


if __name__ == '__main__':
    try:
        main()
    except (ReleaseError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError, tarfile.TarError):
        # Native process outputs/secret-bearing file contents are deliberately not printed.
        print('Controlled release failed. Check the root-only operation records and current maintenance state.', file=sys.stderr)
        raise SystemExit(1)
