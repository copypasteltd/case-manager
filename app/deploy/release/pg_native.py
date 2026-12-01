"""Shared native PostgreSQL destination and read-only toolchain contracts.

No imports from bootstrap/controller, no deployment mutation, and no ambient
libpq/loader settings. Toolchain manifests are optional, caller-reviewed local
metadata; hashes and POSIX mode observations do NOT prove runtime linkage or
service-user execution. No ldd, loader, binary or extension code is executed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
from urllib.parse import parse_qs, unquote, urlsplit


class PgNativeError(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise PgNativeError(message)


def psql_environment(connection, tls_environment=None, *, allow_intranet=False):
    """Return explicit libpq fields, never a URI or conninfo argv.

    Legacy URIs may omit port/password: materialize 5432/empty explicitly,
    so process defaults cannot choose a different identity. Cleartext is an
    explicit loopback-only policy; verified TLS remains the default policy.
    """
    message = 'Production database identities require verified TLS and no address/login overrides.'
    def plain(value):
        return isinstance(value, str) and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in value)
    _require(plain(connection) and 0 < len(connection) <= 16384 and connection == connection.strip(), message)
    try:
        _require(not re.search(r'%(?![0-9a-fA-F]{2})', connection), message)
        connection.encode('utf-8', errors='strict')
        parsed = urlsplit(connection)
        query = parse_qs(parsed.query, keep_blank_values=True, strict_parsing=True,
                         errors='strict', max_num_fields=16)
        mapped = {'sslmode': 'PGSSLMODE', 'sslrootcert': 'PGSSLROOTCERT',
                  'sslcert': 'PGSSLCERT', 'sslkey': 'PGSSLKEY',
                  'ssl_min_protocol_version': 'PGSSLMINPROTOCOLVERSION',
                  'ssl_max_protocol_version': 'PGSSLMAXPROTOCOLVERSION',
                  'application_name': 'PGAPPNAME', 'connect_timeout': 'PGCONNECT_TIMEOUT'}
        _require(parsed.scheme in ('postgres', 'postgresql') and not parsed.fragment
                and parsed.netloc.count('@') == 1 and parsed.path.startswith('/')
                and set(query) <= mapped.keys()
                and all(len(values) == 1 and values[0] for values in query.values())
                and query.get('sslmode') == (['disable'] if allow_intranet else ['verify-full']), message)
        host = unquote(parsed.hostname or '', errors='strict').lower()
        user = unquote(parsed.username or '', errors='strict')
        password = unquote(parsed.password or '', errors='strict')
        database = unquote(parsed.path[1:], errors='strict')
        port = parsed.port if parsed.port is not None else 5432
        _require(host and user and database and 1 <= port <= 65535
                and not parsed.netloc.rsplit('@', 1)[1].endswith(':')
                and '=' not in database
                and not database.lower().startswith(('postgres://', 'postgresql://')), message)
        authority = parsed.netloc.rsplit('@', 1)[1]
        if ':' in host:
            import ipaddress
            _require(re.fullmatch(r'\[[^]\[]+\](?::[0-9]+)?', authority)
                    and re.fullmatch(r'[0-9a-f:.]+', host), message)
            ipaddress.IPv6Address(host)
        else:
            _require(re.fullmatch(r'[^:]+(?::[0-9]+)?', authority)
                    and re.fullmatch(r'[a-z0-9][a-z0-9.-]{0,252}', host), message)
        values = (host, user, password, database, *(v[0] for v in query.values()))
        _require(all(plain(value) for value in values), message)
        for value in values:
            value.encode('utf-8', errors='strict')
        if allow_intranet:
            import ipaddress
            _require(ipaddress.ip_address(host).is_loopback
                    and not (set(query) - {'sslmode', 'application_name', 'connect_timeout'})
                    and not any(key in (tls_environment or {}) for key in ('PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY')),
                    'Explicit intranet database transport must use loopback without TLS configuration.')
        timeout = query.get('connect_timeout', ['5'])[0]
        _require(re.fullmatch(r'[0-9]{1,10}', timeout) and 0 < int(timeout) <= 2147483647, message)
        versions = ('TLSv1', 'TLSv1.1', 'TLSv1.2', 'TLSv1.3')
        minimum = query.get('ssl_min_protocol_version', [None])[0]
        maximum = query.get('ssl_max_protocol_version', [None])[0]
        _require((minimum is None or minimum in versions) and (maximum is None or maximum in versions), message)
        _require(minimum is None or maximum is None or versions.index(minimum) <= versions.index(maximum), message)
        env = {'PGHOST': host, 'PGPORT': str(port), 'PGUSER': user, 'PGPASSWORD': password,
               'PGDATABASE': database, 'PGSSLMODE': 'disable' if allow_intranet else 'verify-full', 'PGCONNECT_TIMEOUT': timeout}
        # Only these three explicit configuration fallbacks retain their libpq
        # meaning. URI options override them; never forward PGSERVICE/PGOPTIONS
        # or arbitrary PGSSL-prefixed variables, nor inherit the process env.
        for key in ('PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY'):
            if tls_environment is not None and key in tls_environment:
                value = tls_environment[key]
                _require(plain(value) and value, message)
                value.encode('utf-8', errors='strict')
                env[key] = value
        env.update({mapped[key]: values[0] for key, values in query.items()})
        return env
    except (ValueError, TypeError, UnicodeError):
        raise PgNativeError(message) from None

# Builders may preserve ordinary runner settings; native PG commands use only
# this fixed base plus parsed fields and an explicitly verified loader path.
NATIVE_ENVIRONMENT = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'HOME': '/nonexistent'}


def clean_runner_environment(value):
    denied = ('PG', 'LD_', 'DYLD_', 'CP_', 'VITE_', 'TARO_APP_', 'OPENAI_', 'AWS_',
              'ALIYUN_', 'CLOUDFLARE_', 'TELEGRAM_', 'PYTHON')
    return {key: item for key, item in value.items() if not key.upper().startswith(denied)}


def native_environment(pg_environment=None, loader_environment=None):
    allowed = {'PGHOST', 'PGPORT', 'PGUSER', 'PGPASSWORD', 'PGDATABASE', 'PGSSLMODE',
               'PGSSLROOTCERT', 'PGSSLCERT', 'PGSSLKEY', 'PGSSLMINPROTOCOLVERSION',
               'PGSSLMAXPROTOCOLVERSION', 'PGAPPNAME', 'PGCONNECT_TIMEOUT'}
    _require((pg_environment is None or isinstance(pg_environment, dict)) and set(pg_environment or {}) <= allowed
             and all(isinstance(value, str) and not any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value)
                     for value in (pg_environment or {}).values()),
             'Native PostgreSQL environment contains unreviewed options.')
    loader = loader_environment or {}
    _require((loader_environment is None or isinstance(loader_environment, dict))
             and set(loader) <= {'LD_LIBRARY_PATH'},
             'Native PostgreSQL loader environment contains unreviewed options.')
    if loader:
        _absolute_path(loader['LD_LIBRARY_PATH'])
    return {**NATIVE_ENVIRONMENT, **(pg_environment or {}), **loader}


def _file_digest(path):
    value = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            value.update(block)
    return value.hexdigest()


def _absolute_path(value):
    message = 'Toolchain paths must be explicit absolute local paths without traversal.'
    _require(isinstance(value, str) and value and len(value) <= 4096
             and not any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in value), message)
    path = Path(value)
    _require(path.is_absolute() and '..' not in path.parts and str(path) == value, message)
    return path


def _manifest_record(value):
    message = 'Each toolchain file needs one absolute path and SHA-256 digest.'
    _require(isinstance(value, dict) and set(value) == {'path', 'sha256'}, message)
    path = _absolute_path(value['path'])
    _require(isinstance(value['sha256'], str) and re.fullmatch(r'[a-f0-9]{64}', value['sha256']), message)
    return path


def _reachable(path, identity, executable):
    # This is only a traditional POSIX mode check. ACL/LSM/mount/loader rules
    # and the effective process identity are NOT established by these bits.
    if os.name != 'posix':
        return None
    uid, groups = identity['uid'], set(identity['groups'])
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        needed = 1 if part != path or executable else 4
        if uid == 0:
            permitted = not executable or part != path or bool(info.st_mode & 0o111)
        else:
            shift = 6 if uid == info.st_uid else 3 if info.st_gid in groups else 0
            permitted = ((info.st_mode >> shift) & needed) == needed
        if not permitted:
            return False
    return True


def inspect_toolchain(manifest, *, reader_uid=None):
    """Verify explicit file digests and report reachability without executing tools.

    Schema: format=1; binaries maps names to {path,sha256}; libpq is the same
    record; extensions maps names to records (include pg_trgm control, SQL and
    native library); loader_environment is {} or LD_LIBRARY_PATH naming only
    the declared libpq parent; service_identities records exact uid/groups.
    Every directory/file must already exist; no permissions are ever changed.
    """
    message = 'Invalid read-only PostgreSQL toolchain manifest.'
    _require(isinstance(manifest, dict) and set(manifest) == {
        'format', 'binaries', 'libpq', 'extensions', 'loader_environment', 'service_identities'}
        and type(manifest['format']) is int and manifest['format'] == 1, message)
    binaries, extensions = manifest['binaries'], manifest['extensions']
    _require(isinstance(binaries, dict) and 'psql' in binaries and 1 <= len(binaries) <= 16
             and isinstance(extensions, dict) and 1 <= len(extensions) <= 64, message)
    _require(all(isinstance(name, str) and re.fullmatch(r'[a-z][a-z0-9_.-]{0,63}', name)
                 for name in (*binaries, *extensions)), message)
    identities = manifest['service_identities']
    _require(isinstance(identities, list) and len(identities) <= 32, message)
    names = set()
    for identity in identities:
        _require(isinstance(identity, dict) and set(identity) == {'name', 'uid', 'groups'}
                 and isinstance(identity['name'], str) and re.fullmatch(r'[a-z_][a-z0-9_-]{0,63}', identity['name'])
                 and identity['name'] not in names and type(identity['uid']) is int and identity['uid'] > 0
                 and isinstance(identity['groups'], list) and 1 <= len(identity['groups']) <= 64
                 and all(type(group) is int and group >= 0 for group in identity['groups'])
                 and len(set(identity['groups'])) == len(identity['groups']), message)
        names.add(identity['name'])
    entries = [('binary', name, value, True) for name, value in binaries.items()]
    entries += [('libpq', 'libpq', manifest['libpq'], False)]
    entries += [('extension', name, value, False) for name, value in extensions.items()]
    paths, rows = set(), []
    try:
        for kind, name, record, executable in entries:
            path = _manifest_record(record)
            _require(str(path) not in paths, message)
            paths.add(str(path))
            for part in [*reversed(path.parents), path]:
                info = part.lstat()
                _require(not stat.S_ISLNK(info.st_mode), 'Toolchain symlink metadata is not an immutable file binding.')
                _require(stat.S_ISDIR(info.st_mode) if part != path else stat.S_ISREG(info.st_mode), message)
            before = path.stat()
            actual = _file_digest(path)
            after = path.stat()
            _require((before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
                     == (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
                     and actual == record['sha256'], 'PostgreSQL toolchain file identity differs from the reviewed manifest.')
            rows.append({'kind': kind, 'name': name, 'path': str(path), 'sha256': actual,
                         'bytes': after.st_size, 'reader_readable': True,
                         'root_mode_reachable': _reachable(path, {'uid': 0, 'groups': []}, executable),
                         'service_mode_reachable': {identity['name']: _reachable(path, identity, executable)
                                                    for identity in identities}})
        loader = manifest['loader_environment']
        _require(isinstance(loader, dict) and set(loader) <= {'LD_LIBRARY_PATH'}, message)
        if loader:
            libpq = _manifest_record(manifest['libpq'])
            _require(loader['LD_LIBRARY_PATH'] == str(libpq.parent),
                     'Only the reviewed libpq parent may be an explicit loader directory.')
        encoded = (json.dumps(manifest, sort_keys=True, separators=(',', ':'), ensure_ascii=True) + '\n').encode()
        return {'format': 1, 'manifest_sha256': hashlib.sha256(encoded).hexdigest(), 'files': rows,
                'reader_uid': reader_uid if reader_uid is not None else os.geteuid() if hasattr(os, 'geteuid') else None,
                'loader_environment': dict(loader), 'binaries': {name: value['path'] for name, value in binaries.items()},
                'service_identities': identities, 'read_only': True, 'linkage_observed': False,
                'root_execution_probed': False, 'service_execution_probed': False,
                'reachability_basis': 'posix-mode-bits-only' if os.name == 'posix' else 'unavailable-on-this-platform',
                'limitations': ['No dynamic loader or extension code was executed.',
                                'Declared file hashes do not establish loaded libpq or the full dependency closure.',
                                'POSIX mode observations exclude ACL, LSM, mount flags and actual runuser probes.']}
    except (OSError, ValueError, TypeError, KeyError):
        raise PgNativeError('Read-only PostgreSQL toolchain inspection failed; retain the reviewed metadata.') from None


def read_toolchain(path):
    try:
        path = _absolute_path(str(path))
        _require(path.is_file() and not path.is_symlink() and path.stat().st_size <= 1 << 20,
                 'A bounded regular PostgreSQL toolchain manifest is required.')
        def unique(pairs):
            result = {}
            for key, value in pairs:
                _require(key not in result, 'Duplicate toolchain manifest fields are forbidden.')
                result[key] = value
            return result
        value = json.loads(path.read_bytes(), object_pairs_hook=unique)
        return inspect_toolchain(value)
    except (OSError, ValueError, TypeError):
        raise PgNativeError('Read-only PostgreSQL toolchain inspection failed; retain the reviewed metadata.') from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path, help='Explicit local manifest; inspection never executes the selected tools.')
    args = parser.parse_args()
    try:
        print(json.dumps(read_toolchain(args.manifest), sort_keys=True))
    except PgNativeError:
        print('Read-only PostgreSQL toolchain inspection refused.', file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == '__main__':
    main()
