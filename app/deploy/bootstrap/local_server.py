"""Native root-only, additive local-server-169 infrastructure bootstrap.

Does not install software, touch system PostgreSQL/nginx, trust a CA globally,
bootstrap application users/policies, install application units, or start them.
Incomplete operations fail closed: retain the owned receipt for manual review;
there is deliberately no reset, adoption, password rotation or recursive removal.
"""
import argparse
import base64
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import time
from urllib.parse import urlencode

sys.dont_write_bytecode = True
# The reviewed sibling module is also included in installed release-tools.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'release'))
from pg_native import PgNativeError, psql_environment as shared_psql_environment
OWNER = 'copypaste-local-server-169'
PG = Path('/opt/copypaste/tools/pgsql18.6')
STATE = Path('/var/lib/copypaste-bootstrap-local169')
LOCK = Path('/run/copypaste-bootstrap-local169.lock')
LOCK_CONTENT = (OWNER + ':bootstrap-operation-lock:v1\n').encode('ascii')
DB = Path('/var/lib/copypaste-db')
TLS = Path('/etc/ssl/copypaste')
CONFIG = Path('/etc/copypaste/configurations/local-server-169')
UNIT = Path('/etc/systemd/system/copypaste-db.service')
RELEASE_ROOT = Path('/opt/copypaste')
RELEASE_STATE = Path('/var/lib/copypaste-release')
UNIT_DIRECTORIES = tuple(Path(p) for p in ('/etc/systemd/system', '/run/systemd/system',
                                         '/usr/lib/systemd/system', '/lib/systemd/system'))
USERS = ('copypaste-db', 'copypaste-api', 'copypaste-notification',
         'copypaste-subscription', 'copypaste-report')
APP_UNITS = ('api', 'notification', 'subscription', 'report-export')
DISABLED = ('CP_STORAGE_DRIVER', 'CP_DOWNLOAD_PROVIDERS', 'CP_AGENT_FILE_PROVIDERS',
            'CP_AGENT_DRAFT_DRIVER', 'CP_TEXT_INDEX_PROVIDERS',
            'CP_MULTIPART_CLEANUP_PROVIDERS', 'CP_ORIGINAL_CLEANUP_PROVIDERS',
            'CP_PROJECT_TEMPLATE_DRAFT_DRIVER')
PUBLIC_IP = '192.168.196.204'
DB_PORT, API_PORT, HTTPS_PORT, HTTP_PORT = 18432, 18440, 18443, 18480
ALLOW_WRITABLE_FILESYSTEM_ROOT = False


class BootstrapError(Exception):
    pass


def require(condition, message):
    if not condition:
        raise BootstrapError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def secure_chain(path, private=False):
    """No symlink or writable ancestor can redirect root's fixed destinations."""
    path = Path(path)
    require(path.is_absolute(), 'An absolute owned path is required.')
    for part in [*reversed(path.parents), path]:
        if not part.exists() and not part.is_symlink():
            continue
        info = part.lstat()
        accepted_root = (ALLOW_WRITABLE_FILESYSTEM_ROOT and part == Path(part.anchor)
                         and stat.S_ISDIR(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o777)
        require(not stat.S_ISLNK(info.st_mode) and info.st_uid == 0
                and (not info.st_mode & 0o022 or accepted_root),
                'Root-owned non-writable, non-symlink paths are required.')
    if private and path.exists():
        require(not path.stat().st_mode & 0o077, 'Private root-only permissions are required.')


def public_access_chain(path, *, executable=False, missing=False):
    """Future dedicated users need traversal/read without broadening existing ACLs."""
    path = Path(path)
    secure_chain(path)
    require(path.exists() or missing, 'A public service dependency is missing.')
    for part in [*reversed(path.parents), path]:
        if not part.exists():
            continue
        info = part.lstat()
        if stat.S_ISDIR(info.st_mode):
            require(info.st_mode & 0o001, 'A public service dependency ancestor is not traversable; no existing permissions are changed.')
        else:
            require(part == path and stat.S_ISREG(info.st_mode) and info.st_mode & 0o004
                    and (not executable or info.st_mode & 0o001), 'A public service dependency is not readable/executable by future service users.')


def unit_names():
    return ('copypaste-db.service', *('copypaste-release-' + n + '.service' for n in APP_UNITS))


def dropin_names(name):
    stem = name.removesuffix('.service')
    return (name + '.d', 'service.d', *(stem[:i + 1] + '.service.d' for i, c in enumerate(stem) if c == '-'))


def write_new(path, data, mode=0o600, uid=0, gid=0):
    """Exclusive creation only; never follow, truncate or replace an existing file."""
    path = Path(path)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0)
    descriptor = os.open(path, flags, mode)
    with os.fdopen(descriptor, 'wb') as stream:
        os.fchmod(stream.fileno(), mode)
        os.fchown(stream.fileno(), uid, gid)
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def replace_receipt(path, value):
    temporary = path.with_name('.receipt-' + secrets.token_hex(12))
    write_new(temporary, canonical(value))
    os.replace(temporary, path)
    descriptor = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


class NativeEffects:
    def run(self, args, *, data=None, env=None, timeout=60, allowed=(0,)):
        # No inherited PG/proxy/loader variables, shell, argument or stderr echo.
        clean = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8',
                 'HOME': '/nonexistent', **(env or {})}
        try:
            result = subprocess.run(args, input=data, stdin=None if data is not None else subprocess.DEVNULL,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=clean, timeout=timeout)
        except (OSError, subprocess.SubprocessError):
            raise BootstrapError('Native prerequisite or infrastructure command failed; retain the private receipt.') from None
        require(result.returncode in allowed and len(result.stdout) <= 1 << 20,
                'Native infrastructure command failed; inspect only restricted target diagnostics.')
        return result.returncode, result.stdout.decode('utf-8', errors='strict')

    def account(self, name):
        import pwd
        try:
            value = pwd.getpwnam(name)
        except KeyError:
            return None
        return {'uid': value.pw_uid, 'gid': value.pw_gid, 'home': value.pw_dir,
                'shell': value.pw_shell, 'owner': value.pw_gecos}

    def group_exists(self, name):
        import grp
        try:
            grp.getgrnam(name)
            return True
        except KeyError:
            return False

    def add_account(self, name):
        self.run(['/usr/sbin/useradd', '--system', '--user-group', '--no-create-home',
                  '--home-dir', '/nonexistent', '--shell', '/usr/sbin/nologin',
                  '--comment', OWNER, name])
        value = self.account(name)
        require(value and value['owner'] == OWNER and value['shell'] == '/usr/sbin/nologin'
                and value['home'] == '/nonexistent' and value['uid'] != 0, 'Dedicated account creation failed.')
        return value


def psql_environment(connection, tls_environment=None, *, allow_intranet=False):
    """Compatibility error boundary around the one shared native PG parser."""
    try:
        return shared_psql_environment(connection, tls_environment, allow_intranet=allow_intranet)
    except PgNativeError as error:
        raise BootstrapError(str(error)) from None

def connection(user, password, *, intranet_http=False):
    require(user in ('copypaste_migrator', 'copypaste_app') and re.fullmatch('[0-9a-f]{64}', password),
            'Invalid private database identity.')
    options = {'sslmode': 'disable', 'connect_timeout': '5'} if intranet_http else {
        'sslmode': 'verify-full', 'sslrootcert': (TLS / 'ca.pem').as_posix(), 'connect_timeout': '5'}
    query = urlencode(options)
    return f'postgresql://{user}:{password}@127.0.0.1:{DB_PORT}/copypaste?{query}'


def configurations(private, *, intranet_http=False):
    runtime = connection('copypaste_app', private['app'], intranet_http=intranet_http)
    origin = f'http://{PUBLIC_IP}:{HTTP_PORT}' if intranet_http else f'https://{PUBLIC_IP}:{HTTPS_PORT}'
    worker = {'CP_ENV': 'intranet' if intranet_http else 'production', 'CP_DATABASE_URL': runtime}
    api = {**worker, 'CP_HTTP_ADDR': f'127.0.0.1:{API_PORT}',
           'CP_PUBLIC_ORIGIN': origin, 'CP_ALLOWED_ORIGINS': origin,
           'CP_CURSOR_KEY': private['cursor'], 'CP_MFA_KEY': private['mfa'],
           **{key: 'disabled' for key in DISABLED}}
    def environment(value):
        require(all(re.fullmatch('CP_[A-Z0-9_]+', key) and value
                    and not any(c in value for c in '\x00\r\n\"\'`\\') for key, value in value.items()),
                'Generated private environment is invalid.')
        return ''.join(key + '=' + value + '\n' for key, value in sorted(value.items())).encode()
    endpoint = {'transport': 'intranet-http', 'http_port': HTTP_PORT} if intranet_http else {'https_port': HTTPS_PORT, 'http_port': None}
    return {'deployment.json': canonical({'format': 1, 'units': list(APP_UNITS), 'hostname': PUBLIC_IP,
                                         'listen_address': PUBLIC_IP, 'api_port': API_PORT, **endpoint}),
            'migration.env': environment({'CP_MIGRATION_DATABASE_URL': connection('copypaste_migrator', private['migrator'], intranet_http=intranet_http),
                                          **({'CP_ENV': 'intranet'} if intranet_http else {})}),
            'api.env': environment(api), 'notification.env': environment(worker),
            'subscription.env': environment(worker), 'report-export.env': environment(worker),
            'telegram-ingress.json': b'[]\n'}


def scram(password, salt=None):
    """Send a salted verifier through psql stdin, never a plaintext SQL password."""
    salt = salt if salt is not None else secrets.token_bytes(16)
    salted = hashlib.pbkdf2_hmac('sha256', password.encode('ascii'), salt, 4096)
    client = hmac.new(salted, b'Client Key', hashlib.sha256).digest()
    server = hmac.new(salted, b'Server Key', hashlib.sha256).digest()
    encode = lambda value: base64.b64encode(value).decode('ascii')
    return 'SCRAM-SHA-256$4096:' + encode(salt) + '$' + encode(hashlib.sha256(client).digest()) + ':' + encode(server)


def database_sql(private):
    return ("SET log_statement='none'; SET log_min_error_statement='panic';\n"
            "CREATE ROLE copypaste_migrator LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '" + scram(private['migrator']) + "';\n"
            "CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD '" + scram(private['app']) + "';\n"
            "CREATE DATABASE copypaste OWNER copypaste_migrator TEMPLATE template0 ENCODING 'UTF8';\n"
            "REVOKE ALL ON DATABASE copypaste FROM PUBLIC;\n"
            "GRANT CONNECT ON DATABASE copypaste TO copypaste_app;\n")


def grants_sql():
    return """ALTER SCHEMA public OWNER TO copypaste_migrator;
REVOKE ALL ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA public TO copypaste_app;
-- Every table/sequence permission is granted explicitly by its migration.
-- Never give the application blanket privileges on future schema objects.
"""


def postgres_config(*, intranet_http=False):
    tls_settings = 'ssl = off' if intranet_http else f"""ssl = on
ssl_cert_file = '{(TLS / 'postgres/server.pem').as_posix()}'
ssl_key_file = '{(TLS / 'postgres/server.key').as_posix()}'
ssl_min_protocol_version = 'TLSv1.2'"""
    return f"""# Owned by {OWNER}; only the independent PG18 cluster reads this file.
listen_addresses = '127.0.0.1'
port = {DB_PORT}
unix_socket_directories = '{(DB / 'socket').as_posix()}'
unix_socket_permissions = 0700
{tls_settings}
password_encryption = 'scram-sha-256'
logging_collector = off
log_statement = 'none'
log_min_error_statement = 'panic'
log_connections = off
log_disconnections = off
max_connections = 80
shared_buffers = '128MB'
timezone = 'UTC'
""".encode()


def hba(*, intranet_http=False):
    host_type = 'hostnossl' if intranet_http else 'hostssl'
    return f"""# Owned by {OWNER}. No network superuser; only the explicitly selected loopback transport.
local all copypaste_dbadmin peer map=copypaste_bootstrap
local all all reject
{host_type} copypaste copypaste_migrator 127.0.0.1/32 scram-sha-256
{host_type} copypaste copypaste_app 127.0.0.1/32 scram-sha-256
host all all 0.0.0.0/0 reject
host all all ::/0 reject
""".encode()


def db_unit(*, intranet_http=False):
    mounts = DB.as_posix() + ' ' + PG.as_posix() + ('' if intranet_http else ' ' + TLS.as_posix())
    return f"""# Owned by {OWNER}; no system PostgreSQL service dependency.
[Unit]
Description=CopyPaste independent PostgreSQL18 database
After=network.target
RequiresMountsFor={mounts}
StartLimitIntervalSec=60
StartLimitBurst=3
[Service]
Type=simple
User=copypaste-db
Group=copypaste-db
ExecStart={(PG / 'bin/postgres').as_posix()} -D {(DB / 'data').as_posix()}
KillSignal=SIGINT
KillMode=mixed
TimeoutStopSec=90
Restart=on-failure
RestartSec=10
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ProtectKernelTunables=true
ProtectKernelModules=true
ProtectControlGroups=true
RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6
ReadWritePaths={DB.as_posix()}
UMask=0077
LimitCORE=0
[Install]
WantedBy=multi-user.target
""".encode()


class Bootstrap:
    def __init__(self, effects=None, *, intranet_http=False):
        self.effects = effects or NativeEffects()
        self.intranet_http = intranet_http

    def policy(self):
        return {'transport': 'intranet-http' if self.intranet_http else 'production-https',
                'filesystem_root_risk_accepted': ALLOW_WRITABLE_FILESYSTEM_ROOT, 'postgres_prefix': str(PG)}

    def owned_targets(self):
        return (STATE, DB, *(() if self.intranet_http else (TLS,)), CONFIG, UNIT)

    def generated_configurations(self, private):
        return configurations(private, intranet_http=self.intranet_http)

    def prerequisites(self):
        require(sys.platform == 'linux' and os.geteuid() == 0, 'Run directly as native Linux root; containers are unsupported.')
        release = Path('/etc/os-release').read_text(encoding='utf-8')
        require(re.search(r'^ID=ubuntu$', release, re.M) and re.search(r'^VERSION_ID="22\.04"$', release, re.M),
                'This bootstrap is pinned to the reviewed Ubuntu22.04 target.')
        require(Path('/proc/1/comm').read_text().strip() == 'systemd'
                and not Path('/run/systemd/container').exists() and not Path('/.dockerenv').exists(),
                'A native systemd host, not a container, is required.')
        code, _ = self.effects.run(['/usr/bin/systemd-detect-virt', '--container', '--quiet'], allowed=(0, 1))
        require(code == 1, 'Containers are unsupported.')
        _, version = self.effects.run(['/usr/bin/systemctl', '--version'])
        require(re.match(r'systemd (\d+)', version) and int(re.match(r'systemd (\d+)', version)[1]) >= 249,
                'systemd249 or newer is required for the selected non-broker services.')
        binaries = {}
        for name in ('postgres', 'initdb', 'psql', 'pg_isready', 'pg_config'):
            binary = PG / 'bin' / name
            public_access_chain(binary, executable=True)
            require(binary.is_file() and os.access(binary, os.X_OK), 'The independently installed PostgreSQL18 toolset is required.')
            _, value = self.effects.run([str(binary), '--version'])
            match = re.search(r'PostgreSQL\)? (\d+)(?:\.(\d+))?', value)
            require(match and int(match[1]) >= 18, 'Every selected PostgreSQL binary must be version18 or newer.')
            binaries[name] = file_sha(binary)
        _, shared = self.effects.run([str(PG / 'bin/pg_config'), '--sharedir'])
        extension = Path(shared.strip()) / 'extension/pg_trgm.control'
        require('..' not in extension.parts and extension.is_relative_to(PG), 'Only the independent PostgreSQL extension directory is allowed.')
        public_access_chain(extension)
        if not self.intranet_http:
            public_access_chain(TLS / 'ca.pem', missing=True)
        require(extension.is_file(), 'The installed PostgreSQL pg_trgm extension is required; nothing will be installed automatically.')
        executables = ('/usr/sbin/useradd', '/usr/sbin/runuser', '/usr/bin/ss')
        for executable in (*executables, *(() if self.intranet_http else ('/usr/bin/openssl',))):
            secure_chain(executable)
            require(Path(executable).is_file(), 'Native root tools are required.')
        return {'postgres_binaries_sha256': binaries, 'systemd_major': int(re.match(r'systemd (\d+)', version)[1])}

    def require_no_deployment(self, prepared=False):
        # A bootstrap receipt never authorizes adoption of an application release.
        for path in (RELEASE_ROOT / 'current', CONFIG.parent.parent / 'active', RELEASE_STATE):
            secure_chain(path.parent)
            require(not path.exists() and not path.is_symlink(), 'An existing application release/controller state was found; first-install bootstrap cannot adopt it.')
        if CONFIG.parent.exists() or CONFIG.parent.is_symlink():
            secure_chain(CONFIG.parent)
            require(CONFIG.parent.is_dir(), 'The configuration parent must be a regular directory.')
            allowed = {CONFIG.name} if prepared else set()
            require({p.name for p in CONFIG.parent.iterdir()} <= allowed, 'Other application configurations already exist; first-install bootstrap cannot adopt them.')

    def require_absent_units(self):
        for name in unit_names():
            _, loaded = self.effects.run(['/usr/bin/systemctl', 'show', name, '--property=LoadState', '--value'], allowed=(0, 1, 3, 4))
            require(loaded.strip() == 'not-found', 'An existing database/application unit name was found; retain the existing service.')
            for directory in UNIT_DIRECTORIES:
                for candidate in (name, *dropin_names(name)):
                    path = directory / candidate
                    require(not path.exists() and not path.is_symlink(), 'An existing unit, alias, mask or applicable drop-in was found; no unit will be adopted.')

    def verify_effective_db_unit(self):
        for directory in UNIT_DIRECTORIES:
            for candidate in dropin_names('copypaste-db.service'):
                path = directory / candidate
                require(not path.exists() and not path.is_symlink(), 'An unknown database unit drop-in was found; do not start or repair automatically.')
        _, raw = self.effects.run(['/usr/bin/systemctl', 'show', 'copypaste-db.service', '--property=FragmentPath', '--property=DropInPaths'])
        values = dict(row.split('=', 1) for row in raw.splitlines() if '=' in row)
        require(values == {'FragmentPath': str(UNIT), 'DropInPaths': ''}, 'The effective database unit differs from its owned fragment or includes unknown overrides.')

    def probe_database_tools(self):
        for name in ('postgres', 'initdb', 'psql', 'pg_config'):
            _, raw = self.effects.run(['/usr/sbin/runuser', '-u', 'copypaste-db', '--', str(PG / 'bin' / name), '--version'])
            match = re.search(r'PostgreSQL\)? (\d+)', raw)
            require(match and int(match[1]) >= 18, 'The dedicated database user cannot run the reviewed PostgreSQL18 toolchain.')

    def probe_service_tls(self):
        public_access_chain(TLS / 'ca.pem')
        for name in USERS:
            self.effects.run(['/usr/sbin/runuser', '-u', name, '--', '/usr/bin/test', '-r', str(TLS / 'ca.pem')])
            for path in (TLS / 'private/ca.key', TLS / 'privkey.pem'):
                code, _ = self.effects.run(['/usr/sbin/runuser', '-u', name, '--', '/usr/bin/test', '-r', str(path)], allowed=(0, 1))
                require(code == 1, 'A service user can read a root-only TLS private key.')
            code, _ = self.effects.run(['/usr/sbin/runuser', '-u', name, '--', '/usr/bin/test', '-r', str(TLS / 'postgres/server.key')], allowed=(0, 1))
            require(code == (0 if name == 'copypaste-db' else 1), 'The database TLS key is not exclusive to its dedicated user.')

    def inventory(self):
        prerequisites = self.prerequisites()
        receipt = STATE / 'receipt.json'
        if STATE.exists() or STATE.is_symlink():
            secure_chain(STATE, True)
            require(receipt.is_file(), 'Unknown existing bootstrap state refused.')
            secure_chain(receipt, True)
            value = json.loads(receipt.read_bytes())
            require(value.get('owner') == OWNER and value.get('phase') == 'complete',
                    'Incomplete or unknown infrastructure receipt: stop for manual review; no reset or adoption is supported.')
            require(value.get('source_sha256') == file_sha(__file__), 'Bootstrap source differs from the completed owner receipt.')
            require(all(value.get(key) == expected for key, expected in self.policy().items()),
                    'Bootstrap transport or accepted filesystem-root policy differs from its receipt.')
            self.require_no_deployment(prepared=True)
            require(value.get('postgres_binaries_sha256') == prerequisites['postgres_binaries_sha256'], 'The independent PostgreSQL toolchain differs from the owner receipt.')
            self.verify_manifest(value)
            self.verify_effective_db_unit()
            self.probe_database_tools()
            if not self.intranet_http:
                self.probe_service_tls()
            return {**prerequisites, **self.policy(), 'owner': OWNER, 'status': 'already_prepared', 'receipt_sha256': file_sha(receipt)}
        self.require_no_deployment()
        for path in self.owned_targets():
            secure_chain(path)
            require(not path.exists() and not path.is_symlink(), 'An unknown existing owned target was found; no adoption or overwrite is supported.')
        for name in USERS:
            require(self.effects.account(name) is None and not self.effects.group_exists(name),
                    'An unknown existing service account/group was found; no account is modified.')
        self.require_absent_units()
        _, listening = self.effects.run(['/usr/bin/ss', '-H', '-ltn'])
        for row in listening.splitlines():
            columns = row.split()
            require(len(columns) >= 4, 'Cannot inventory current TCP listeners safely.')
            match = re.search(r':(\d+)$', columns[3])
            require(match, 'Cannot inventory current TCP listeners safely.')
            require(int(match[1]) not in (DB_PORT, API_PORT, HTTP_PORT if self.intranet_http else HTTPS_PORT), 'A selected owned port is already listening; no listener is stopped.')
        return {**prerequisites, **self.policy(), 'owner': OWNER, 'status': 'fresh', 'source_sha256': file_sha(__file__),
                'targets': [str(p) for p in self.owned_targets()], 'service_users': list(USERS),
                'database': {'host': '127.0.0.1', 'port': DB_PORT, 'name': 'copypaste', 'minimum_major': 18, 'sslmode': 'disable' if self.intranet_http else 'verify-full'},
                'application_origin': f'http://{PUBLIC_IP}:{HTTP_PORT}' if self.intranet_http else f'https://{PUBLIC_IP}:{HTTPS_PORT}', 'api_address': f'127.0.0.1:{API_PORT}',
                'application_units_started': [], 'external_integrations_enabled': [], 'global_trust_modified': False}

    def plan(self):
        value = self.inventory()
        return {**value, 'plan_sha256': sha(canonical(value)), 'writes': False}

    def verify_manifest(self, receipt):
        require(all(receipt.get(key) == expected for key, expected in self.policy().items()),
                'Bootstrap transport or accepted filesystem-root policy differs from its receipt.')
        require(set(receipt.get('users', {})) == set(USERS), 'Owner account receipt is incomplete.')
        for name, expected in receipt['users'].items():
            require(self.effects.account(name) == expected, 'Owned service account differs from its receipt.')
        files = receipt.get('files')
        required_files = {str(p) for p in (UNIT, STATE / 'secrets.json', STATE / 'bootstrap-password',
                          *(DB / 'data' / name for name in ('postgresql.conf', 'pg_hba.conf', 'pg_ident.conf')))}
        if not self.intranet_http:
            required_files.update(str(TLS / name) for name in ('ca.pem', 'private/ca.key', 'fullchain.pem', 'privkey.pem',
                                                              'postgres/server.pem', 'postgres/server.key'))
        required_files.update(str(CONFIG / name) for name in self.generated_configurations({'app': '0'*64, 'migrator': '0'*64, 'cursor': 'x'*64, 'mfa': 'x'*44}))
        require(isinstance(files, dict) and set(files) == required_files, 'Owned file receipt is incomplete.')
        for path, expected in files.items():
            path = Path(path)
            require(path in (UNIT, DB / 'data/postgresql.conf', DB / 'data/pg_hba.conf', DB / 'data/pg_ident.conf')
                    or path.is_relative_to(TLS) or path.is_relative_to(CONFIG) or path == STATE / 'secrets.json'
                    or path == STATE / 'bootstrap-password', 'Receipt names an unapproved path.')
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) and not path.is_symlink() and info.st_uid == expected['uid']
                    and info.st_gid == expected['gid'] and stat.S_IMODE(info.st_mode) == expected['mode']
                    and file_sha(path) == expected['sha256'], 'An owned file differs from its receipt; no repair or overwrite is automatic.')
        require(set(p.name for p in CONFIG.iterdir()) == set(self.generated_configurations({'app': '0'*64, 'migrator': '0'*64, 'cursor': 'x'*64, 'mfa': 'x'*44})),
                'The private release configuration contains unknown or missing files.')
        directories = receipt.get('directories', {})
        owned_directories = (STATE, DB, DB / 'data', DB / 'socket', CONFIG,
                             *(() if self.intranet_http else (TLS, TLS / 'private', TLS / 'postgres')))
        require(set(directories) == {str(p) for p in owned_directories},
                'Owned directory receipt is incomplete.')
        for name, expected in directories.items():
            directory = Path(name)
            info = directory.lstat()
            require(stat.S_ISDIR(info.st_mode) and not directory.is_symlink()
                    and info.st_uid == expected['uid'] and info.st_gid == expected['gid']
                    and stat.S_IMODE(info.st_mode) == expected['mode'], 'Owned directory was replaced or permissions changed.')
        for parent in (DB.parent, CONFIG.parent, UNIT.parent, *(() if self.intranet_http else (TLS.parent,))):
            secure_chain(parent)

    def psql(self, database, sql, *, runtime=None, allowed=(0,)):
        if runtime is not None:
            env = psql_environment(runtime, allow_intranet=self.intranet_http)
            require(env['PGDATABASE'] == database, 'The runtime database differs from the requested literal database.')
            return self.effects.run([str(PG / 'bin/psql'), '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1'],
                                    data=sql.encode(), env=env, allowed=allowed)
        return self.effects.run(['/usr/sbin/runuser', '-u', 'copypaste-db', '--', str(PG / 'bin/psql'),
                                 '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1', '-h', str(DB / 'socket'),
                                 '-p', str(DB_PORT), '-U', 'copypaste_dbadmin', '-d', database],
                                data=sql.encode(), allowed=allowed)

    def certificates(self, db_account):
        (TLS / 'private').mkdir(mode=0o700)
        (TLS / 'postgres').mkdir(mode=0o750)
        os.chown(TLS / 'postgres', 0, db_account['gid'])
        os.chmod(TLS / 'postgres', 0o750)
        def run(*args):
            self.effects.run(['/usr/bin/openssl', *map(str, args)], timeout=180)
        ca_key, ca = TLS / 'private/ca.key', TLS / 'ca.pem'
        run('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:3072', '-out', ca_key)
        os.chmod(ca_key, 0o600)
        run('req', '-new', '-x509', '-sha256', '-days', '3650', '-key', ca_key, '-out', ca,
            '-subj', '/CN=CopyPaste local-server-169 private CA',
            '-addext', 'basicConstraints=critical,CA:TRUE,pathlen:0',
            '-addext', 'keyUsage=critical,keyCertSign,cRLSign')
        os.chmod(ca, 0o644)
        for label, certificate, key, san in (
            ('https', TLS / 'fullchain.pem', TLS / 'privkey.pem', 'IP:' + PUBLIC_IP),
            ('postgres', TLS / 'postgres/server.pem', TLS / 'postgres/server.key', 'IP:127.0.0.1,DNS:localhost')):
            csr, leaf, extension = (STATE / (label + suffix) for suffix in ('.csr', '.pem', '.ext'))
            write_new(extension, ('[leaf]\nbasicConstraints=critical,CA:FALSE\nkeyUsage=critical,digitalSignature,keyEncipherment\nextendedKeyUsage=serverAuth\nsubjectAltName=' + san + '\n').encode())
            run('genpkey', '-algorithm', 'RSA', '-pkeyopt', 'rsa_keygen_bits:3072', '-out', key)
            os.chmod(key, 0o600)
            run('req', '-new', '-sha256', '-key', key, '-out', csr, '-subj', '/CN=CopyPaste ' + label)
            run('x509', '-req', '-sha256', '-in', csr, '-CA', ca, '-CAkey', ca_key,
                '-set_serial', '0x' + secrets.token_hex(16), '-days', '397', '-extfile', extension, '-extensions', 'leaf', '-out', leaf)
            write_new(certificate, leaf.read_bytes() + ca.read_bytes(), 0o644)
            run('verify', '-CAfile', ca, '-purpose', 'sslserver', '-verify_ip', PUBLIC_IP if label == 'https' else '127.0.0.1', certificate)
            if label == 'postgres':
                run('verify', '-CAfile', ca, '-verify_hostname', 'localhost', certificate)
                os.chown(key, db_account['uid'], db_account['gid'])

    def verify_database(self, private):
        _, value = self.psql('postgres', "SELECT json_build_object('major',current_setting('server_version_num')::int/10000,'ssl',current_setting('ssl'),'port',current_setting('port'),'listen',current_setting('listen_addresses'))::text;")
        observed = json.loads(value)
        major = observed.pop('major', None)
        require(type(major) is int and major >= 18 and observed == {'ssl': 'off' if self.intranet_http else 'on', 'port': str(DB_PORT), 'listen': '127.0.0.1'}, 'Independent PostgreSQL TLS/listener identity verification failed.')
        _, value = self.psql('postgres', "SELECT json_agg(json_build_object('role',rolname,'super',rolsuper,'createdb',rolcreatedb,'createrole',rolcreaterole,'bypass',rolbypassrls,'replication',rolreplication,'login',rolcanlogin) ORDER BY rolname)::text FROM pg_roles WHERE rolname IN ('copypaste_app','copypaste_migrator');")
        roles = json.loads(value)
        require(roles == [{'role': name, 'super': False, 'createdb': False, 'createrole': False,
                           'bypass': False, 'replication': False, 'login': True}
                          for name in ('copypaste_app', 'copypaste_migrator')], 'Dedicated PostgreSQL role privilege verification failed.')
        _, available = self.psql('copypaste', "SELECT EXISTS(SELECT 1 FROM pg_available_extension_versions WHERE name='pg_trgm');")
        require(available.strip() == 't', 'Independent PostgreSQL pg_trgm is unavailable; install its matching contrib dependency before any migrations.')
        for name in ('app', 'migrator'):
            _, value = self.psql('copypaste', "SELECT current_user || ':' || ssl::text FROM pg_stat_ssl WHERE pid=pg_backend_pid();",
                                  runtime=connection('copypaste_' + name, private[name], intranet_http=self.intranet_http))
            require(value.strip() == 'copypaste_' + name + (':false' if self.intranet_http else ':true'), 'Verified-TLS runtime/migration login check failed.')

    @contextmanager
    def locked(self):
        import fcntl
        # /run/lock is intentionally world-writable on Ubuntu. Use the secure
        # /run ancestor instead; never relax secure_chain or chmod global paths.
        secure_chain(LOCK)
        flags = os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK
        try:
            fd = os.open(LOCK, flags | os.O_CREAT | os.O_EXCL, 0o600)
            created = True
        except FileExistsError:
            fd = os.open(LOCK, flags)
            created = False
        try:
            info, observed = os.fstat(fd), LOCK.lstat()
            require(info.st_uid == 0 and stat.S_ISREG(info.st_mode) and stat.S_IMODE(info.st_mode) == 0o600
                    and info.st_nlink == 1 and (info.st_dev, info.st_ino) == (observed.st_dev, observed.st_ino),
                    'Private root bootstrap lock required.')
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise BootstrapError('Another bootstrap operation holds the owned lock; no concurrent adoption is allowed.') from None
            if created:
                require(info.st_size == 0 and os.write(fd, LOCK_CONTENT) == len(LOCK_CONTENT),
                        'Bootstrap lock ownership marker could not be created; retain it for manual review.')
                os.fsync(fd)
            else:
                require(info.st_size == len(LOCK_CONTENT) and os.read(fd, len(LOCK_CONTENT) + 1) == LOCK_CONTENT,
                        'Unknown bootstrap lock refused; no adoption, truncation or reset is supported.')
            yield
        finally:
            os.close(fd)

    def apply(self, expected, confirm):
        require(sys.platform == 'linux' and os.geteuid() == 0, 'Run directly as native Linux root; containers are unsupported.')
        require(confirm and re.fullmatch('[0-9a-f]{64}', expected or ''), 'Explicit --confirm and the exact reviewed --plan-sha256 are required.')
        with self.locked():
            plan = self.plan()
            require(plan['plan_sha256'] == expected, 'Target inventory changed after the reviewed plan; generate and review a fresh plan.')
            if plan['status'] == 'already_prepared':
                private = json.loads((STATE / 'secrets.json').read_bytes())
                self.verify_database(private)
                return self.public_receipt('already_prepared')
            STATE.mkdir(mode=0o700)
            receipt = {'format': 1, 'owner': OWNER, **self.policy(), 'phase': 'incomplete', 'source_sha256': file_sha(__file__),
                       'plan_sha256': expected, 'postgres_binaries_sha256': plan['postgres_binaries_sha256'], 'users': {}, 'files': {}}
            write_new(STATE / 'receipt.json', canonical(receipt))
            for name in USERS:
                receipt['users'][name] = self.effects.add_account(name)
                replace_receipt(STATE / 'receipt.json', receipt)
            self.probe_database_tools()
            db_account = receipt['users']['copypaste-db']
            DB.mkdir(mode=0o700)
            os.chown(DB, db_account['uid'], db_account['gid'])
            (DB / 'socket').mkdir(mode=0o700)
            os.chown(DB / 'socket', db_account['uid'], db_account['gid'])
            if not self.intranet_http:
                TLS.mkdir(mode=0o755)
                # This invocation exclusively created the public CA directory.
                os.chmod(TLS, 0o755)
            for parent in (CONFIG.parent.parent, CONFIG.parent):
                if not parent.exists():
                    parent.mkdir(mode=0o755 if parent == CONFIG.parent.parent else 0o700)
            CONFIG.mkdir(mode=0o700)
            private = {'app': secrets.token_hex(32), 'migrator': secrets.token_hex(32),
                       'cursor': secrets.token_hex(32), 'mfa': base64.b64encode(secrets.token_bytes(32)).decode('ascii')}
            write_new(STATE / 'secrets.json', canonical(private))
            write_new(STATE / 'bootstrap-password', (secrets.token_urlsafe(36) + '\n').encode())
            if not self.intranet_http:
                self.certificates(db_account)
                self.probe_service_tls()
            self.effects.run(['/usr/sbin/runuser', '-u', 'copypaste-db', '--', str(PG / 'bin/initdb'),
                              '-D', str(DB / 'data'), '--username=copypaste_dbadmin', '--auth-local=peer',
                              '--auth-host=reject', '--encoding=UTF8', '--locale=C.UTF-8', '--no-instructions'], timeout=180)
            # initdb files are freshly generated by this invocation, not existing data.
            for name, data in (('postgresql.conf', postgres_config(intranet_http=self.intranet_http)), ('pg_hba.conf', hba(intranet_http=self.intranet_http)),
                               ('pg_ident.conf', b'copypaste_bootstrap copypaste-db copypaste_dbadmin\n')):
                path = DB / 'data' / name
                require(path.is_file() and not path.is_symlink() and path.stat().st_uid == db_account['uid'], 'Fresh initdb output identity changed.')
                with path.open('wb') as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                os.chmod(path, 0o600)
            write_new(UNIT, db_unit(intranet_http=self.intranet_http), 0o644)
            self.require_no_deployment(prepared=True)
            self.effects.run(['/usr/bin/systemctl', 'daemon-reload'])
            self.verify_effective_db_unit()
            self.effects.run(['/usr/bin/systemctl', 'start', 'copypaste-db.service'])
            for attempt in range(60):
                code, _ = self.psql('postgres', 'SELECT 1;', allowed=(0, 2))
                if code == 0:
                    break
                require(attempt < 59, 'Independent PostgreSQL did not become ready; retain incomplete receipt and cluster.')
                time.sleep(0.25)
            self.psql('postgres', database_sql(private))
            self.psql('copypaste', grants_sql())
            self.verify_database(private)
            for name, data in self.generated_configurations(private).items():
                write_new(CONFIG / name, data)
            # Successful preparation persists DB across reboots; never enables app services.
            self.effects.run(['/usr/bin/systemctl', 'enable', 'copypaste-db.service'])
            owned = [UNIT, STATE / 'secrets.json', STATE / 'bootstrap-password',
                     *(DB / 'data' / name for name in ('postgresql.conf', 'pg_hba.conf', 'pg_ident.conf')),
                     *(() if self.intranet_http else sorted(p for p in TLS.rglob('*') if p.is_file())), *sorted(CONFIG.iterdir())]
            for path in owned:
                info = path.lstat()
                receipt['files'][str(path)] = {'sha256': file_sha(path), 'uid': info.st_uid, 'gid': info.st_gid,
                                             'mode': stat.S_IMODE(info.st_mode)}
            receipt['directories'] = {}
            for path in (STATE, DB, DB / 'data', DB / 'socket', CONFIG,
                         *(() if self.intranet_http else (TLS, TLS / 'private', TLS / 'postgres'))):
                info = path.lstat()
                receipt['directories'][str(path)] = {'uid': info.st_uid, 'gid': info.st_gid, 'mode': stat.S_IMODE(info.st_mode)}
            receipt['phase'] = 'complete'
            replace_receipt(STATE / 'receipt.json', receipt)
            self.verify_manifest(receipt)
            self.verify_effective_db_unit()
            return self.public_receipt('prepared')

    def public_receipt(self, status):
        return {'status': status, 'owner': OWNER, **self.policy(), 'receipt_path': str(STATE / 'receipt.json'),
                'receipt_sha256': file_sha(STATE / 'receipt.json'),
                **({} if self.intranet_http else {'public_ca_path': str(TLS / 'ca.pem')}),
                'configuration_path': str(CONFIG), 'bootstrap_password_path': str(STATE / 'bootstrap-password'),
                'database_unit': 'copypaste-db.service', 'database_endpoint': '127.0.0.1:' + str(DB_PORT),
                'application_units_started': [], 'global_trust_modified': False, 'secrets_printed': False,
                'next_step': 'Use the release controller for reviewed stage/migrate/activate; initialize the administrator separately through platform bootstrap stdin.'}


PRIVATE_SHAPE = {'app': '0'*64, 'migrator': '0'*64, 'cursor': 'x'*64, 'mfa': 'x'*44}
OWNED_PROTOCOL = 'owned-resume-v1'
OWNED_CLUSTER_DIRECTORIES = ('base', 'global', 'pg_commit_ts', 'pg_dynshmem', 'pg_logical', 'pg_multixact',
                             'pg_notify', 'pg_replslot', 'pg_serial', 'pg_snapshots', 'pg_stat', 'pg_stat_tmp',
                             'pg_subtrans', 'pg_tblspc', 'pg_twophase', 'pg_wal', 'pg_xact')
OWNED_STEPS = ('serviceaccounts', 'dedicated-toolprobe', 'private-layout-secrets',
               'initdb-configunit', 'dbprovision', 'configfinalize')


class OwnedBootstrap(Bootstrap):
    """Future fresh HTTP operations only; legacy apply remains a separate protocol.

    One serviceaccounts apply creates one account checkpoint. An interrupted mutation
    is never inferred complete from its artifacts. There is no adopt/reset API.
    """
    def source_policy(self):
        require(self.intranet_http, 'Owned resume supports explicit intranet HTTP only; other transports require manual steps.')
        return {**self.policy(), 'protocol': OWNED_PROTOCOL, 'owner': OWNER,
                'source_sha256': file_sha(__file__),
                'pg_native_sha256': file_sha(shared_psql_environment.__code__.co_filename),
                'targets': [str(p) for p in self.owned_targets()], 'users': list(USERS),
                'ports': [DB_PORT, API_PORT, HTTP_PORT], 'public_ip': PUBLIC_IP,
                'release_guards': [str(RELEASE_ROOT / 'current'), str(CONFIG.parent.parent / 'active'), str(RELEASE_STATE)]}

    def toolchain_proof(self):
        proof = self.prerequisites()
        versions = {}
        for name in ('postgres', 'initdb', 'psql', 'pg_isready', 'pg_config'):
            _, raw = self.effects.run([str(PG / 'bin' / name), '--version'])
            versions[name] = raw.strip()
        _, shared = self.effects.run([str(PG / 'bin/pg_config'), '--sharedir'])
        control = Path(shared.strip()) / 'extension/pg_trgm.control'
        require('..' not in control.parts and control.is_relative_to(PG), 'Unreviewed PostgreSQL control path refused.')
        public_access_chain(control)
        native = {}
        for name in ('/usr/sbin/runuser', '/usr/sbin/useradd', '/usr/bin/systemctl', '/usr/bin/ss', '/usr/bin/getent'):
            secure_chain(Path(name))
            native[name] = file_sha(name)
        return {**proof, 'versions': versions, 'control_path': str(control), 'control_sha256': file_sha(control),
                'launcher_path': str(PG / 'bin/psql'), 'launcher_sha256': file_sha(PG / 'bin/psql'),
                'native_sha256': native, 'library_pins': self.library_pins(),
                'dedicated_probe': 'all-five-tools-exact-root-versions-v1'}

    def library_pins(self):
        # Loader inputs are pinned too: fixing libpq in-place is not a same-pin retry.
        pins = {}
        for directory in (PG / 'lib', PG / 'lib64'):
            if not directory.exists():
                continue
            secure_chain(directory)
            for path in sorted(directory.rglob('*')):
                require(len(pins) < 4096, 'PostgreSQL library inventory exceeds the reviewed bound.')
                if path.is_symlink():
                    target = path.resolve(strict=True)
                    require(target.is_relative_to(PG), 'External PostgreSQL library link refused.')
                    public_access_chain(target)
                    pins[str(path)] = {'link': os.readlink(path), 'sha256': file_sha(target)}
                elif path.is_file():
                    public_access_chain(path)
                    pins[str(path)] = {'sha256': file_sha(path)}
                else:
                    secure_chain(path)
        return pins

    @staticmethod
    def metadata(path):
        path = Path(path)
        try:
            info = path.lstat()
            require(stat.S_ISREG(info.st_mode) or stat.S_ISDIR(info.st_mode), 'Unknown owned path type refused.')
            require(not stat.S_ISREG(info.st_mode) or info.st_nlink == 1, 'Hard-linked owned file refused.')
            value = {'uid': info.st_uid, 'gid': info.st_gid, 'mode': stat.S_IMODE(info.st_mode),
                     'device': info.st_dev, 'inode': info.st_ino}
            if stat.S_ISREG(info.st_mode):
                value['sha256'] = file_sha(path)
            if path == DB / 'data':
                names = {p.name for p in path.iterdir()} - {'postmaster.pid', 'postmaster.opts'}
                require(len(names) <= 64, 'Owned cluster root inventory exceeds its reviewed bound.')
                value['entries'] = {n: OwnedBootstrap.metadata(path / n) for n in sorted(names)}
            return value
        except OSError:
            raise BootstrapError('Owned artifact is missing or unreadable; no recreation or repair is automatic.') from None

    def begin_plan(self):
        policy = self.source_policy()
        inventory = self.inventory()
        require(inventory['status'] == 'fresh', 'Only a fresh absent bootstrap can begin owned resume; no legacy adoption.')
        proof = self.toolchain_proof()
        parents = {str(p): self.metadata(p) if p.exists() else None for target in self.owned_targets() for p in target.parents}
        value = {'protocol': OWNED_PROTOCOL, 'status': 'fresh', 'step': 'begin-owned', 'writes': False,
                 'source_policy_sha256': sha(canonical(policy)), 'toolchain_proof_sha256': sha(canonical(proof)),
                 'inventory_sha256': sha(canonical(inventory)), 'parent_identity': parents,
                 'precondition': 'all-owned-targets-accounts-units-and-selected-ports-absent',
                 'postcondition': 'private-receipt-and-empty-anchored-journal-only'}
        return {**value, 'plan_sha256': sha(canonical(value))}

    def begin_owned(self, expected, confirm):
        require(sys.platform == 'linux' and os.geteuid() == 0, 'Run directly as native Linux root; owned writes are unsupported elsewhere.')
        require(confirm and re.fullmatch('[0-9a-f]{64}', expected or ''), 'Explicit confirm and exact begin plan hash required.')
        with self.locked():
            plan = self.begin_plan()
            require(plan['plan_sha256'] == expected, 'Fresh begin inventory or pins changed; review a new plan.')
            policy, proof = self.source_policy(), self.toolchain_proof()
            require(sha(canonical(policy)) == plan['source_policy_sha256']
                    and sha(canonical(proof)) == plan['toolchain_proof_sha256'], 'Source/tool pins changed during begin.')
            STATE.mkdir(mode=0o700)
            (STATE / 'events').mkdir(mode=0o700)
            receipt = {'format': 2, 'protocol': OWNED_PROTOCOL, 'owner': OWNER, **self.policy(),
                       'operation_id': secrets.token_hex(16), 'source_policy': policy, 'toolchain_proof': proof,
                       'source_policy_sha256': plan['source_policy_sha256'],
                       'toolchain_proof_sha256': plan['toolchain_proof_sha256'], 'event_count': 0, 'event_head': '0' * 64,
                       'parent_identity': plan['parent_identity'],
                       'initial_directories': {str(p): self.metadata(p) for p in (STATE, STATE / 'events')}}
            write_new(STATE / 'receipt.json', canonical(receipt))
            return {'protocol': OWNED_PROTOCOL, 'status': 'begun', 'writes': True, 'operation_id': receipt['operation_id'],
                    'next_plan': self.resume_plan(receipt['operation_id'])}

    def read_owned(self):
        if not STATE.exists() and not STATE.is_symlink():
            return None, []
        secure_chain(STATE, True)
        path = STATE / 'receipt.json'
        secure_chain(path, True)
        require(path.is_file() and path.stat().st_nlink == 1 and path.stat().st_size <= 1 << 20, 'Missing or oversized bootstrap receipt refused.')
        raw = path.read_bytes()
        receipt = json.loads(raw)
        require(isinstance(receipt, dict), 'Invalid bootstrap receipt.')
        if receipt.get('protocol') != OWNED_PROTOCOL:
            return {'status': 'legacy-unproven'}, []
        require(raw == canonical(receipt) and receipt.get('format') == 2 and receipt.get('owner') == OWNER
                and re.fullmatch('[0-9a-f]{32}', receipt.get('operation_id', '')), 'Unknown owned receipt refused.')
        policy, proof = self.source_policy(), self.toolchain_proof()
        require(receipt.get('source_policy') == policy and receipt.get('source_policy_sha256') == sha(canonical(policy)),
                'Owned source, transport, prefix or target policy changed; no rebinding is supported.')
        require(receipt.get('toolchain_proof') == proof and receipt.get('toolchain_proof_sha256') == sha(canonical(proof)),
                'Owned toolchain, control or launcher pins changed; later tools cannot replace the original proof.')
        parents = receipt.get('parent_identity')
        require(isinstance(parents, dict) and all(Path(p) in {q for target in self.owned_targets() for q in target.parents}
                and (expected is None or self.metadata(p) == expected) for p, expected in parents.items()), 'Original owned parent identity/mode changed.')
        require(receipt.get('initial_directories') == {str(p): self.metadata(p) for p in (STATE, STATE / 'events')},
                'Owned state/journal directory identity changed.')
        count = receipt.get('event_count')
        require(type(count) is int and 0 <= count <= 1024, 'Invalid owned event count.')
        directory = STATE / 'events'
        secure_chain(directory, True)
        require({p.name for p in directory.iterdir()} == {f'{n:08d}.json' for n in range(1, count + 1)},
                'Missing or orphan owned journal event refused; no anchor repair or adoption.')
        events, previous = [], '0' * 64
        for number in range(1, count + 1):
            event_path = directory / f'{number:08d}.json'
            secure_chain(event_path, True)
            info = event_path.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= 1 << 20, 'Unsafe owned event refused.')
            data = event_path.read_bytes()
            event = json.loads(data)
            require(isinstance(event, dict), 'Invalid owned journal event.')
            require(data == canonical(event) and set(event) == {'operation_id', 'sequence', 'previous', 'step', 'account', 'event', 'evidence'}
                    and event['operation_id'] == receipt['operation_id'] and event['sequence'] == number
                    and event['previous'] == previous, 'Tampered owned journal chain refused.')
            events.append(event)
            previous = sha(data)
        require(receipt.get('event_head') == previous, 'Owned receipt/journal anchor mismatch.')
        return receipt, events

    def progress(self, receipt, events):
        actions = [(OWNED_STEPS[0], name) for name in USERS] + [(step, None) for step in OWNED_STEPS[1:]]
        cursor, pending, failed = 0, None, None
        evidence = {'users': {}, 'groups': {}, 'files': {}, 'directories': dict(receipt['initial_directories'])}
        for event in events:
            require(cursor < len(actions) and (event['step'], event['account']) == actions[cursor], 'Owned step dependency/order mismatch.')
            kind, step = event['event'], event['step']
            require(kind in ('step_started', 'step_complete', 'step_failed') and isinstance(event['evidence'], dict), 'Invalid owned event kind/evidence.')
            if kind == 'step_started':
                require(not event['evidence'] and (pending is None or step == 'dedicated-toolprobe'), 'Mutating started step cannot be replayed.')
                pending, failed = step, None
            else:
                require(pending == step, 'Orphan complete/failed event refused.')
                if kind == 'step_complete':
                    require(set(event['evidence']) == set(evidence), 'Incomplete step checkpoint evidence.')
                    expected_users = {event['account']} if step == 'serviceaccounts' else set()
                    require(set(event['evidence']['users']) == expected_users and set(event['evidence']['groups']) == expected_users, 'Account/group checkpoint is incomplete.')
                    expected_files = ({str(STATE / 'secrets.json'), str(STATE / 'bootstrap-password')} if step == 'private-layout-secrets'
                                      else {str(UNIT), *(str(DB / 'data' / n) for n in ('PG_VERSION', 'postgresql.conf', 'pg_hba.conf', 'pg_ident.conf'))}
                                      if step == 'initdb-configunit' else {str(CONFIG / n) for n in self.generated_configurations(PRIVATE_SHAPE)}
                                      if step == 'configfinalize' else set())
                    require(set(event['evidence']['files']) == expected_files, 'File checkpoint is incomplete.')
                    directories = set(map(Path, event['evidence']['directories']))
                    expected_dirs = {DB, DB / 'socket', CONFIG} if step == 'private-layout-secrets' else {DB / 'data'} if step == 'initdb-configunit' else set()
                    require(expected_dirs <= directories <= expected_dirs | ({CONFIG.parent, CONFIG.parent.parent} if step == 'private-layout-secrets' else set()),
                            'Directory checkpoint is incomplete.')
                    for key in evidence:
                        require(isinstance(event['evidence'][key], dict) and not (set(evidence[key]) & set(event['evidence'][key])), 'Duplicate checkpoint ownership refused.')
                        evidence[key].update(event['evidence'][key])
                    cursor, pending, failed = cursor + 1, None, None
                else:
                    require(event['evidence'] == {'effect_state': 'none' if step == 'dedicated-toolprobe' else 'unknown'}, 'Invalid failure effect boundary.')
                    failed = step
                    if step == 'dedicated-toolprobe':
                        pending = None
        completed = [step for step in OWNED_STEPS if all(i < cursor for i, action in enumerate(actions) if action[0] == step)]
        return actions, cursor, pending, failed, evidence, completed

    def verify_owned_inventory(self, evidence, completed):
        self.require_no_deployment(prepared=True)
        receipt = json.loads((STATE / 'receipt.json').read_bytes())
        require(all(expected is not None or not Path(p).exists() or p in evidence['directories']
                    for p, expected in receipt['parent_identity'].items()), 'An unknown previously absent parent directory appeared.')
        allowed_files = {STATE / 'secrets.json', STATE / 'bootstrap-password', UNIT, DB / 'data/PG_VERSION',
                         *(DB / 'data' / n for n in ('postgresql.conf', 'pg_hba.conf', 'pg_ident.conf')),
                         *(CONFIG / n for n in self.generated_configurations({'app': '0'*64, 'migrator': '0'*64, 'cursor': 'x'*64, 'mfa': 'x'*44}))}
        allowed_dirs = {STATE, STATE / 'events', DB, DB / 'socket', DB / 'data', CONFIG, CONFIG.parent, CONFIG.parent.parent}
        for key, allowed in (('files', allowed_files), ('directories', allowed_dirs)):
            require(set(map(Path, evidence[key])) <= allowed, 'Checkpoint names an unapproved owned path.')
            for path, expected in evidence[key].items():
                require(self.metadata(path) == expected, 'Completed owned artifact is missing, changed or replaced; never recreate it.')
        for name in USERS:
            observed = self.effects.account(name)
            require(self.group_identity(name) == evidence['groups'].get(name), 'Dedicated group gid/membership changed.')
            require(observed == evidence['users'].get(name) and (observed is not None or not self.effects.group_exists(name)),
                    'Unknown or changed dedicated account/group refused.')
        for path in (DB, CONFIG, UNIT):
            require(not path.is_symlink() and (not path.exists() or str(path) in evidence['directories'] or str(path) in evidence['files']),
                    'Unknown existing owned target refused.')
            secure_chain(path.parent)
        for directory, allowed in ((STATE, {'receipt.json', 'events', *(Path(p).name for p in evidence['files'] if Path(p).parent == STATE)}),
                                   (DB, {Path(p).name for p in evidence['directories'] if Path(p).parent == DB}),
                                   (CONFIG, {Path(p).name for p in evidence['files'] if Path(p).parent == CONFIG})):
            if directory.exists():
                require({p.name for p in directory.iterdir()} == allowed, 'Unknown or missing owned directory entry refused.')
        if (DB / 'socket').exists():
            require({p.name for p in (DB / 'socket').iterdir()} <= ({f'.s.PGSQL.{DB_PORT}', f'.s.PGSQL.{DB_PORT}.lock'} if 'dbprovision' in completed else set()),
                    'Unknown owned socket directory entry refused.')
        for name in unit_names():
            for directory in UNIT_DIRECTORIES:
                for candidate in (name, *dropin_names(name)):
                    path = directory / candidate
                    require(path == UNIT and str(UNIT) in evidence['files'] or not path.exists() and not path.is_symlink(), 'Unknown unit/alias/mask/drop-in refused.')
            if name != 'copypaste-db.service' or str(UNIT) not in evidence['files']:
                _, loaded = self.effects.run(['/usr/bin/systemctl', 'show', name, '--property=LoadState', '--value'], allowed=(0, 1, 3, 4))
                require(loaded.strip() == 'not-found', 'An unknown effective unit was found.')
        if 'initdb-configunit' in completed:
            self.verify_effective_db_unit()
            _, raw = self.effects.run(['/usr/bin/systemctl', 'show', 'copypaste-db.service', '--property=ActiveState', '--property=UnitFileState'])
            require(dict(row.split('=', 1) for row in raw.splitlines() if '=' in row) == {
                'ActiveState': 'active' if 'dbprovision' in completed else 'inactive',
                'UnitFileState': 'enabled' if 'configfinalize' in completed else 'disabled'}, 'Owned database service lifecycle changed outside its step.')
        if 'dedicated-toolprobe' in completed:
            self.dedicated_probe()
        if 'dbprovision' in completed:
            self.verify_database(json.loads((STATE / 'secrets.json').read_bytes()))
        _, listening = self.effects.run(['/usr/bin/ss', '-H', '-ltn'])
        for row in listening.splitlines():
            columns = row.split()
            match = re.search(r':(\d+)$', columns[3]) if len(columns) >= 4 else None
            require(match, 'Cannot safely inventory selected port listeners.')
            require(int(match[1]) not in (API_PORT, HTTP_PORT) and (int(match[1]) != DB_PORT or 'dbprovision' in completed), 'Unexpected selected port is listening.')

    def inspect_failure(self):
        return self.resume_plan()

    def resume_plan(self, operation=None, step=None):
        receipt, events = self.read_owned()
        if receipt is None:
            return {**self.begin_plan(), 'next_step': 'begin-owned', 'executable': False}
        if receipt.get('status') == 'legacy-unproven':
            return {'protocol': 'legacy', 'status': 'legacy-unproven', 'executable': False, 'next_step': None,
                    'writes': False, 'adoption_supported': False, 'manual_steps_required': True}
        require(operation is None or operation == receipt['operation_id'], 'Exact owned operation ID required.')
        actions, cursor, pending, failed, evidence, completed = self.progress(receipt, events)
        unknown = pending is not None and pending != 'dedicated-toolprobe'
        if not unknown:
            self.verify_owned_inventory(evidence, completed)
        require(step is None or step in OWNED_STEPS, 'Unknown owned step refused.')
        next_action = actions[cursor] if cursor < len(actions) else (None, None)
        selected = step or next_action[0]
        require(step is None or step in completed or step == next_action[0], 'Owned step dependencies are not complete.')
        value = {'protocol': OWNED_PROTOCOL, 'operation_id': receipt['operation_id'], 'writes': False,
                 'status': 'unknown' if unknown else 'complete' if cursor == len(actions) else 'failed-safe' if failed else 'ready',
                 'completed_steps': completed, 'failed_step': failed or pending, 'next_step': None if unknown else next_action[0],
                 'step': selected, 'account': next_action[1] if selected == next_action[0] else None,
                 'action': 'manual-steps-required' if unknown else 'verify-complete' if selected in completed else 'apply-one-checkpoint',
                 'executable': not unknown and selected is not None, 'event_count': receipt['event_count'], 'event_head': receipt['event_head'],
                 'receipt_sha256': file_sha(STATE / 'receipt.json'), 'source_policy_sha256': receipt['source_policy_sha256'],
                 'toolchain_proof_sha256': receipt['toolchain_proof_sha256'],
                 'precondition': 'exact-anchored-completions-and-next-effect-absence', 'postcondition': selected,
                 'manual_steps_required': unknown, 'secrets_printed': False}
        return {**value, 'plan_sha256': sha(canonical(value))}

    def append_event(self, receipt, step, account, kind, evidence):
        number = receipt['event_count'] + 1
        event = {'operation_id': receipt['operation_id'], 'sequence': number, 'previous': receipt['event_head'],
                 'step': step, 'account': account, 'event': kind, 'evidence': evidence}
        data = canonical(event)
        write_new(STATE / 'events' / f'{number:08d}.json', data)
        self.sync_events()
        receipt.update(event_count=number, event_head=sha(data))
        replace_receipt(STATE / 'receipt.json', receipt)

    def sync_events(self):
        descriptor = os.open(STATE / 'events', os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def group_identity(self, name):
        code, raw = self.effects.run(['/usr/bin/getent', 'group', name], allowed=(0, 2))
        if code == 2:
            return None
        fields = raw.strip().split(':')
        require(len(fields) == 4 and fields[0] == name and fields[2].isdigit(), 'Cannot prove dedicated group identity.')
        return {'gid': int(fields[2]), 'members': sorted(fields[3].split(',')) if fields[3] else []}

    def dedicated_probe(self):
        proof = self.toolchain_proof()
        for name, expected in proof['versions'].items():
            _, raw = self.effects.run(['/usr/sbin/runuser', '-u', 'copypaste-db', '--', str(PG / 'bin' / name), '--version'])
            require(raw.strip() == expected, 'Dedicated tool probe differs from the pinned root tool versions; only same-pin read-only retry is safe.')

    def perform_step(self, step, account, evidence):
        checkpoint = {'users': {}, 'groups': {}, 'files': {}, 'directories': {}}
        def directory(path, mode=0o700, owner=None):
            path.mkdir(mode=mode)
            if owner:
                os.chown(path, owner['uid'], owner['gid'])
            checkpoint['directories'][str(path)] = self.metadata(path)
        def record(path):
            checkpoint['files'][str(path)] = self.metadata(path)
        if step == 'serviceaccounts':
            checkpoint['users'][account] = self.effects.add_account(account)
            group = self.group_identity(account)
            require(group == {'gid': checkpoint['users'][account]['gid'], 'members': []}, 'New dedicated group identity is unproven.')
            checkpoint['groups'][account] = group
        elif step == 'dedicated-toolprobe':
            self.dedicated_probe()
        elif step == 'private-layout-secrets':
            db = evidence['users']['copypaste-db']
            directory(DB, owner=db)
            directory(DB / 'socket', owner=db)
            for parent in (CONFIG.parent.parent, CONFIG.parent):
                if not parent.exists():
                    directory(parent, 0o755 if parent == CONFIG.parent.parent else 0o700)
            directory(CONFIG)
            private = {'app': secrets.token_hex(32), 'migrator': secrets.token_hex(32), 'cursor': secrets.token_hex(32),
                       'mfa': base64.b64encode(secrets.token_bytes(32)).decode('ascii')}
            write_new(STATE / 'secrets.json', canonical(private))
            write_new(STATE / 'bootstrap-password', (secrets.token_urlsafe(36) + '\n').encode())
            record(STATE / 'secrets.json')
            record(STATE / 'bootstrap-password')
        elif step == 'initdb-configunit':
            self.effects.run(['/usr/sbin/runuser', '-u', 'copypaste-db', '--', str(PG / 'bin/initdb'),
                              '-D', str(DB / 'data'), '--username=copypaste_dbadmin', '--auth-local=peer', '--auth-host=reject',
                              '--encoding=UTF8', '--locale=C.UTF-8', '--no-instructions'], timeout=180)
            version = DB / 'data/PG_VERSION'
            major = self.toolchain_proof()['versions']['initdb']
            require(version.read_text().strip() == re.search(r'PostgreSQL\)? (\d+)', major)[1], 'Fresh initdb version is unproven.')
            record(version)
            for name, data in (('postgresql.conf', postgres_config(intranet_http=True)), ('pg_hba.conf', hba(intranet_http=True)),
                               ('pg_ident.conf', b'copypaste_bootstrap copypaste-db copypaste_dbadmin\n')):
                path = DB / 'data' / name
                info = path.lstat()
                require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_uid == evidence['users']['copypaste-db']['uid']
                        and stat.S_IMODE(info.st_mode) == 0o600, 'Fresh initdb output identity/mode changed; do not chmod existing paths.')
                with path.open('wb') as stream:
                    stream.write(data)
                    stream.flush()
                    os.fsync(stream.fileno())
                record(path)
            checkpoint['directories'][str(DB / 'data')] = self.metadata(DB / 'data')
            write_new(UNIT, db_unit(intranet_http=True), 0o644)
            record(UNIT)
            self.effects.run(['/usr/bin/systemctl', 'daemon-reload'])
            self.verify_effective_db_unit()
        elif step == 'dbprovision':
            self.effects.run(['/usr/bin/systemctl', 'start', 'copypaste-db.service'])
            for attempt in range(60):
                code, _ = self.psql('postgres', 'SELECT 1;', allowed=(0, 2))
                if code == 0:
                    break
                require(attempt < 59, 'Independent PostgreSQL readiness failed; this started mutation must not be replayed.')
                time.sleep(0.25)
            private = json.loads((STATE / 'secrets.json').read_bytes())
            self.psql('postgres', database_sql(private))
            self.psql('copypaste', grants_sql())
            self.verify_database(private)
        elif step == 'configfinalize':
            private = json.loads((STATE / 'secrets.json').read_bytes())
            for name, data in self.generated_configurations(private).items():
                write_new(CONFIG / name, data)
                record(CONFIG / name)
            self.effects.run(['/usr/bin/systemctl', 'enable', 'copypaste-db.service'])
            manifest = {**self.policy(), 'users': evidence['users'], 'files': {**evidence['files'], **checkpoint['files']},
                        'directories': {p: v for p, v in evidence['directories'].items() if Path(p) in (STATE, DB, DB / 'socket', DB / 'data', CONFIG)}}
            manifest['files'].pop(str(DB / 'data/PG_VERSION'))
            self.verify_manifest(manifest)
        return checkpoint

    def exact_step_apply(self, operation, step, expected, confirm):
        require(sys.platform == 'linux' and os.geteuid() == 0, 'Run directly as native Linux root; owned writes are unsupported elsewhere.')
        require(confirm and re.fullmatch('[0-9a-f]{32}', operation or '') and step in OWNED_STEPS
                and re.fullmatch('[0-9a-f]{64}', expected or ''), 'Explicit operation, step, plan hash and confirm required.')
        receipt, _ = self.read_owned()
        require(receipt is not None and receipt.get('operation_id') == operation, 'Only an exact fresh-owned operation may resume; legacy is unproven.')
        with self.locked():
            plan = self.resume_plan(operation, step)
            require(plan['plan_sha256'] == expected and plan['executable'], 'Owned plan changed or has unknown effects; review manual steps, never replay.')
            if plan['action'] == 'verify-complete':
                return {**plan, 'status': 'verified-complete', 'writes': False}
            receipt, events = self.read_owned()
            _, _, _, _, evidence, _ = self.progress(receipt, events)
            account = plan['account']
            self.append_event(receipt, step, account, 'step_started', {})
            try:
                checkpoint = self.perform_step(step, account, evidence)
            except Exception:
                self.append_event(receipt, step, account, 'step_failed', {'effect_state': 'none' if step == 'dedicated-toolprobe' else 'unknown'})
                raise BootstrapError('Owned step failed; inspect-failure before manual review. Only the same-pin read-only tool probe may retry.') from None
            self.append_event(receipt, step, account, 'step_complete', checkpoint)
            return {**self.resume_plan(operation), 'applied_step': step, 'applied_account': account, 'writes': True}


def main(argv=None):
    global ALLOW_WRITABLE_FILESYSTEM_ROOT, PG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'dry-run', 'apply', 'begin-plan', 'begin-owned',
                                          'inspect-failure', 'resume-plan', 'exact-step-apply'))
    parser.add_argument('--plan-sha256')
    parser.add_argument('--operation-id')
    parser.add_argument('--step', choices=OWNED_STEPS)
    parser.add_argument('--postgres-prefix', choices=('/opt/copypaste/tools/pgsql18.6', '/opt/copypaste/tools/pgsql18.6-http2'), default='/opt/copypaste/tools/pgsql18.6', help='Select a separately installed native toolchain; never modify its existing permissions.')
    parser.add_argument('--confirm', action='store_true')
    parser.add_argument('--intranet-http', action='store_true', help='Explicit private HTTP and loopback-only non-TLS PostgreSQL transport.')
    parser.add_argument('--allow-writable-filesystem-root', action='store_true', help='Explicitly accept only a root-owned real filesystem root directory with mode0777.')
    args = parser.parse_args(argv)
    ALLOW_WRITABLE_FILESYSTEM_ROOT = args.allow_writable_filesystem_root
    PG = Path(args.postgres_prefix)
    os.umask(0o077)
    try:
        if args.action in ('plan', 'dry-run', 'apply'):
            bootstrap = Bootstrap(intranet_http=args.intranet_http)
            result = bootstrap.apply(args.plan_sha256, args.confirm) if args.action == 'apply' else bootstrap.plan()
        else:
            bootstrap = OwnedBootstrap(intranet_http=args.intranet_http)
            if args.action == 'begin-plan':
                result = bootstrap.begin_plan()
            elif args.action == 'begin-owned':
                result = bootstrap.begin_owned(args.plan_sha256, args.confirm)
            elif args.action == 'exact-step-apply':
                result = bootstrap.exact_step_apply(args.operation_id, args.step, args.plan_sha256, args.confirm)
            else:
                result = bootstrap.resume_plan(args.operation_id, args.step)
        print(json.dumps(result, sort_keys=True))
        return 0
    except BootstrapError as error:
        print(json.dumps({'status': 'refused', 'message': str(error), 'secrets_printed': False}), file=sys.stderr)
        return 1
    except Exception:
        print(json.dumps({'status': 'refused', 'message': 'Bootstrap stopped; retain owned state for restricted manual review. No reset is performed.', 'secrets_printed': False}), file=sys.stderr)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
