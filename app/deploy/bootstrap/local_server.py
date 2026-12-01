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
from urllib.parse import parse_qs, unquote, urlencode, urlsplit

sys.dont_write_bytecode = True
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
    """Expand one verified-TLS URI into literal libpq defaults, never conninfo argv.

    PGDATABASE is a database name, not a URI-expansion entry point. Keep this
    standalone helper in sync with the other native deployment entry point.
    """
    message = 'Production database identities require verified TLS and no address/login overrides.'
    def plain(value):
        return isinstance(value, str) and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value)
    require(plain(connection) and 0 < len(connection) <= 16384 and connection == connection.strip(), message)
    try:
        require(not re.search(r'%(?![0-9a-fA-F]{2})', connection), message)
        connection.encode('utf-8', errors='strict')
        parsed = urlsplit(connection)
        query = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True,
                         errors='strict', max_num_fields=16)
        mapped = {'sslmode': 'PGSSLMODE', 'sslrootcert': 'PGSSLROOTCERT',
                  'sslcert': 'PGSSLCERT', 'sslkey': 'PGSSLKEY',
                  'ssl_min_protocol_version': 'PGSSLMINPROTOCOLVERSION',
                  'ssl_max_protocol_version': 'PGSSLMAXPROTOCOLVERSION',
                  'application_name': 'PGAPPNAME', 'connect_timeout': 'PGCONNECT_TIMEOUT'}
        require(parsed.scheme in ('postgres', 'postgresql') and not parsed.fragment
                and parsed.netloc.count('@') == 1 and parsed.path.startswith('/')
                and set(query) <= mapped.keys()
                and all(len(values) == 1 and values[0] for values in query.values())
                and query.get('sslmode') == (['disable'] if allow_intranet else ['verify-full']), message)
        host = unquote(parsed.hostname or '', errors='strict').lower()
        user = unquote(parsed.username or '', errors='strict')
        password = unquote(parsed.password or '', errors='strict')
        database = unquote(parsed.path[1:], errors='strict')
        port = parsed.port if parsed.port is not None else 5432
        require(host and user and database and 1 <= port <= 65535
                and not parsed.netloc.rsplit('@', 1)[1].endswith(':')
                and '=' not in database
                and not database.lower().startswith(('postgres://', 'postgresql://')), message)
        authority = parsed.netloc.rsplit('@', 1)[1]
        if ':' in host:
            import ipaddress
            require(re.fullmatch(r'\[[^]\[]+\](?::[0-9]+)?', authority)
                    and re.fullmatch(r'[0-9a-f:.]+', host), message)
            ipaddress.IPv6Address(host)
        else:
            require(re.fullmatch(r'[^:]+(?::[0-9]+)?', authority)
                    and re.fullmatch(r'[a-z0-9][a-z0-9.-]{0,252}', host), message)
        values = (host, user, password, database, *(v[0] for v in query.values()))
        require(all(plain(value) for value in values), message)
        for value in values:
            value.encode('utf-8', errors='strict')
        if allow_intranet:
            import ipaddress
            require(ipaddress.ip_address(host).is_loopback
                    and not (set(query) - {'sslmode', 'application_name', 'connect_timeout'})
                    and not any(key in (tls_environment or {}) for key in ('PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY')),
                    'Explicit intranet database transport must use loopback without TLS configuration.')
        timeout = query.get('connect_timeout', ['5'])[0]
        require(re.fullmatch(r'[0-9]{1,10}', timeout) and 0 < int(timeout) <= 2147483647, message)
        versions = ('TLSv1', 'TLSv1.1', 'TLSv1.2', 'TLSv1.3')
        minimum = query.get('ssl_min_protocol_version', [None])[0]
        maximum = query.get('ssl_max_protocol_version', [None])[0]
        require((minimum is None or minimum in versions) and (maximum is None or maximum in versions), message)
        require(minimum is None or maximum is None or versions.index(minimum) <= versions.index(maximum), message)
        env = {'PGHOST': host, 'PGPORT': str(port), 'PGUSER': user, 'PGPASSWORD': password,
               'PGDATABASE': database, 'PGSSLMODE': 'disable' if allow_intranet else 'verify-full', 'PGCONNECT_TIMEOUT': timeout}
        # Only these three explicit configuration fallbacks retain their libpq
        # meaning. URI options override them; never forward PGSERVICE/PGOPTIONS
        # or arbitrary PGSSL-prefixed variables, nor inherit the process env.
        for key in ('PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY'):
            if tls_environment is not None and key in tls_environment:
                value = tls_environment[key]
                require(plain(value) and value, message)
                value.encode('utf-8', errors='strict')
                env[key] = value
        env.update({mapped[key]: values[0] for key, values in query.items()})
        return env
    except (ValueError, TypeError, UnicodeError):
        raise BootstrapError(message) from None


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


def main(argv=None):
    global ALLOW_WRITABLE_FILESYSTEM_ROOT, PG
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('plan', 'dry-run', 'apply'))
    parser.add_argument('--plan-sha256')
    parser.add_argument('--postgres-prefix', choices=('/opt/copypaste/tools/pgsql18.6', '/opt/copypaste/tools/pgsql18.6-http2'), default='/opt/copypaste/tools/pgsql18.6', help='Select a separately installed native toolchain; never modify its existing permissions.')
    parser.add_argument('--confirm', action='store_true')
    parser.add_argument('--intranet-http', action='store_true', help='Explicit private HTTP and loopback-only non-TLS PostgreSQL transport.')
    parser.add_argument('--allow-writable-filesystem-root', action='store_true', help='Explicitly accept only a root-owned real filesystem root directory with mode0777.')
    args = parser.parse_args(argv)
    ALLOW_WRITABLE_FILESYSTEM_ROOT = args.allow_writable_filesystem_root
    PG = Path(args.postgres_prefix)
    os.umask(0o077)
    try:
        bootstrap = Bootstrap(intranet_http=args.intranet_http)
        result = bootstrap.apply(args.plan_sha256, args.confirm) if args.action == 'apply' else bootstrap.plan()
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
