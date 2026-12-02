"""181: zero-write plan, then one exact plan-bound use of the installed172 coordinator.
No helper/unit/site replacement, migration, DB restart, reset, cleanup or retry.
Run native Linux root with python -I -B; receipts are public stdout only.
"""
import sys
sys.dont_write_bytecode = True
import argparse
import hashlib
import importlib
import json
import os
from pathlib import Path
import re
import stat
import tarfile

TOOLS_DIR = Path('/usr/local/lib/copypaste-release')
TOOL_PINS = {
    'bundle.py': '1906490d33e41b753588c6bca95e9a4f994d2473db51eacae7bd869fd92923ad',
    'catalog.py': 'ca86a70dd92441a4cc600e94c3851d1f0aaa8855e54ceb06f61fdac671dd5232',
    'controller.py': '503ae008ac66222e46d205ad8574dc7fe5b931f51667995e917236d0a037b049',
    'pg_native.py': '4b91b11190b9b5300531c3443992f4f46b330c38e71e2ce4a0367dd4c463f831',
    'telegram_config.py': 'e1518667dbdeba2a1105a6a7b4d059dab450594e84ff0ef417be20d3ca1303a2',
    'broker_service.py': '6e5af06f40a8ccd4703a37ef244ea17de81c77579ed20aa2225c396a4751deb7',
}
LEGACY_MANIFEST = 'cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa'
CURRENT_CONFIGURATION = 'local-server-177'
NEW_CONFIGURATION = 'local-server-181'
CURRENT_CONFIGURATION_SHA256 = 'bd4e8e94d5186625c73ec3d26478eb335cecf1abc30c27537773d3b58eeeb675'
PRIOR_MANIFEST = '4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5'
PSQL = Path('/opt/copypaste/tools/pgsql18.6-http2/bin/psql')
PSQL_SHA256 = '08898c3ceea321e6d3511b7077e414dc362a25cd0b54616264af1a9b5bcd6a7e'
UNITS = ('api', 'notification', 'subscription', 'report-export')
COMPATIBILITY = 'metadata/unit-compatibility181.json'
COMPATIBILITY_SOURCES = sorted([
    'app/scripts/compatible_release181.py', 'app/scripts/test_compatible_release181.py',
    'app/scripts/owned_deploy181.py', 'app/scripts/test_owned_deploy181.py',
    'app/scripts/verify_owned_deploy181.py', 'app/scripts/test_verify_owned_deploy181.py',
    'docs/development/181-batch-code-plan.json'])
HELPER_POLICY = {'installed_helpers': 'preserved-not-installed', 'packaged_release_tools': 'exact180-unchanged',
                 'legacy_release_tools': 'not-selected', 'ordinary_unit_generator': 'unchanged'}


class DeployError(Exception):
    """Only fixed classes, never exception details or private environment values."""


def need(ok, code='deployment181-refused'):
    if not ok:
        raise DeployError(code)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False) + '\n').encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def regular(path, limit):
    path = Path(path)
    need(path.is_absolute(), 'absolute-path-required')
    for part in (path, *path.parents):
        info = part.lstat()
        need(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400, 'linked-input-refused')
    info = path.lstat()
    need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and 0 <= info.st_size <= limit, 'file-bound-or-type-refused')
    return path


def file_sha(path):
    value = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1 << 20), b''):
            value.update(block)
    return value.hexdigest()


def tool_facts(directory, check_path):
    facts = {}
    for name, expected in TOOL_PINS.items():
        path = regular(Path(directory) / name, 1 << 20)
        check_path(path)
        need(file_sha(path) == expected, 'installed-tool-pin-differs')
        info = path.stat()
        attrs = {key: sha(os.getxattr(path, key)) for key in sorted(os.listxattr(path))} if hasattr(os, 'listxattr') else {}
        facts[name] = {'sha256': expected, 'mode': stat.S_IMODE(info.st_mode),
                       'uid': info.st_uid, 'gid': info.st_gid, 'xattrs_sha256': sha(canonical(attrs))}
    return facts


def load_installed(args):
    need(sys.platform == 'linux' and os.geteuid() == 0, 'native-linux-root-required')
    need(Path(args.installed_tools_dir) == TOOLS_DIR and stat.S_IMODE(Path('/').lstat().st_mode) == 0o777, 'fixed-target-policy-required')
    def secure(path):
        for part in (path, *path.parents):
            info = part.lstat()
            need(info.st_uid == 0 and not stat.S_ISLNK(info.st_mode)
                 and (not info.st_mode & 0o022 or part == Path('/') and stat.S_IMODE(info.st_mode) == 0o777), 'unsafe-installed-tool-path')
    tool_facts(TOOLS_DIR, secure)  # Every member verified BEFORE executing any installed source.
    names = [Path(name).stem for name in TOOL_PINS]
    need(not set(names) & sys.modules.keys(), 'preimported-release-helper-refused')
    sys.path.insert(0, str(TOOLS_DIR))
    modules = {name: importlib.import_module(name) for name in names}
    need(all(Path(module.__file__) == TOOLS_DIR / (name + '.py') for name, module in modules.items()), 'helper-import-origin-differs')
    tool_facts(TOOLS_DIR, secure)
    controller = modules['controller']
    controller.ALLOW_WRITABLE_FILESYSTEM_ROOT = True  # Explicit existing0777 exception; never chmod.
    class ExactPG18Effects(controller.NativeEffects):
        def schema(self, environment):
            return database_schema(environment, self.run, controller)
    co = controller.Coordinator(intranet_http=True, effects=ExactPG18Effects(intranet_http=True))
    return co, modules['bundle'], modules['catalog']


def database_schema(environment, run, controller):
    need(environment.get('CP_ENV') == 'intranet', 'database-policy-differs')
    controller.secure(regular(PSQL, 1 << 20))
    need(file_sha(PSQL) == PSQL_SHA256, 'psql-launcher-pin-differs')
    parsed = controller.psql_environment(environment['CP_MIGRATION_DATABASE_URL'], environment, allow_intranet=True)
    need(all(parsed.get(key) == value for key, value in {'PGHOST': '127.0.0.1', 'PGPORT': '18432',
         'PGDATABASE': 'copypaste', 'PGUSER': 'copypaste_migrator', 'PGSSLMODE': 'disable'}.items()), 'database-identity-differs')
    env = {key: parsed[key] for key in ('PGHOST', 'PGPORT', 'PGDATABASE', 'PGUSER', 'PGPASSWORD', 'PGSSLMODE')}
    env.update(PGCONNECT_TIMEOUT='5', PGAPPNAME='copypaste-plan181',
               PGOPTIONS='-c default_transaction_read_only=on -c statement_timeout=10000 -c lock_timeout=1000')
    sql = ("SELECT json_build_object('version',current_setting('server_version_num')::int,'port',inet_server_port(),"
           "'role',current_user,'database',current_database(),'ssl',(SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()),"
           "'elevated',(SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user),"
           "'fsync',current_setting('fsync'),'full_page_writes',current_setting('full_page_writes'),"
           "'synchronous_commit',current_setting('synchronous_commit'),'max_connections',current_setting('max_connections')::int,"
           "'shared_buffers',current_setting('shared_buffers'),'read_only',current_setting('transaction_read_only'),"
           "'schema',(SELECT json_agg(s) FROM (SELECT name,sha256 FROM public.application_schema_manifest() ORDER BY name)s))")
    raw = run([str(PSQL), '-X', '-w', '-qAt', '--set=ON_ERROR_STOP=1', '-c', sql], env, timeout=30)
    need(len(raw) <= 1 << 20, 'database-response-bound')
    value = json.loads(raw)
    expected = {'version': 180006, 'port': 18432, 'role': 'copypaste_migrator', 'database': 'copypaste',
                'ssl': False, 'elevated': False, 'fsync': 'on', 'full_page_writes': 'on',
                'synchronous_commit': 'on', 'max_connections': 80, 'shared_buffers': '128MB', 'read_only': 'on'}
    need(isinstance(value, dict) and {key: value.get(key) for key in expected} == expected, 'database-settings-differ')
    rows = value.get('schema')
    need(isinstance(rows, list) and len(rows) == 137, 'database-schema-differs')
    return rows


def rewrite_api(raw, old_release, old_config, new_release, new_config):
    changes = {'CP_RELEASE_ID': (old_release, new_release), 'CP_CONFIGURATION_ID': (old_config, new_config)}
    seen, out = {}, []
    for line in raw.decode('utf-8').splitlines(keepends=True):
        ending = '\r\n' if line.endswith('\r\n') else '\n' if line.endswith('\n') else ''
        body = line[:-len(ending)] if ending else line
        if body and not body.startswith('#'):
            key, separator, value = body.partition('=')
            need(separator and re.fullmatch(r'(?:CP_[A-Z0-9_]+|PGSSLROOTCERT|PGSSLCERT|PGSSLKEY|SSL_CERT_FILE|TZ)', key)
                 and key not in seen and value and value == value.strip()
                 and not any(chr(code) in value for code in (0, 10, 13, 34, 39, 92, 96)), 'configuration-lines-refused')
            seen[key] = value
            if key in changes:
                need(value == changes[key][0], 'configuration-identity-differs')
                line = key + '=' + changes[key][1] + ending
        out.append(line)
    need(changes.keys() <= seen.keys(), 'configuration-identity-missing')
    return ''.join(out).encode('utf-8')


def configuration_hash(files):
    return sha(b''.join(name.encode() + b'\0' + files[name] + b'\0' for name in sorted(files)))


def clone_preview(args, co, identity):
    need(args.expected_configuration == CURRENT_CONFIGURATION and args.new_configuration == NEW_CONFIGURATION,
         'configuration-identity181-differs')
    old = co.p.config_root / 'configurations' / args.expected_configuration
    files = sorted(old.iterdir())
    need(0 < len(files) <= 30, 'configuration-bound')
    raw = {}
    for path in files:
        co.check_path(regular(path, 1 << 20), True)
        raw[path.name] = path.read_bytes()
    need(configuration_hash(raw) == args.expected_configuration_sha256, 'configuration-pin-differs')
    need({'api.env', 'notification.env'} <= raw.keys(), 'observation-configuration-missing')
    # Private bytes stay in memory: never enable observation in any cloned environment.
    for name, value in raw.items():
        if name.endswith('.env'):
            seen = False
            for line in value.decode('utf-8').splitlines():
                if line.partition('=')[0].strip() == 'CP_OBSERVABILITY_ENABLED':
                    need(not seen and line == 'CP_OBSERVABILITY_ENABLED=false', 'observation-enabled-refused')
                    seen = True
    cloned = dict(raw)
    cloned['api.env'] = rewrite_api(raw['api.env'], args.expected_current, args.expected_configuration, identity, args.new_configuration)
    normalized = dict(raw)
    normalized['api.env'] = rewrite_api(raw['api.env'], args.expected_current, args.expected_configuration, 'r-' + '0' * 24, 'identity-only')
    after = dict(cloned)
    after['api.env'] = rewrite_api(cloned['api.env'], identity, args.new_configuration, 'r-' + '0' * 24, 'identity-only')
    need(normalized == after, 'nonidentity-configuration-change')
    return cloned, {'before_sha256': configuration_hash(raw), 'after_sha256': configuration_hash(cloned),
                    'identity_only_sha256': configuration_hash(normalized)}


def inspect_archive(args, bundle):
    path = regular(args.archive, bundle.MAX_BYTES + (8 << 20))
    need(file_sha(path) == args.archive_sha256, 'archive-pin-differs')
    observed, retained, total = {}, {}, 0
    with tarfile.open(path, mode='r|gz') as archive:
        for member in archive:
            name = bundle.safe_name(member.name)
            limit = 8 << 20 if name == bundle.MANIFEST else bundle.MAX_FILE_BYTES
            need(name not in observed and member.isreg() and not member.linkname and not member.pax_headers
                 and 0 <= member.size <= limit, 'unsafe-archive-member')
            total += member.size
            need(len(observed) < bundle.MAX_FILES + 1 and total <= bundle.MAX_BYTES + (8 << 20), 'archive-bound')
            value, blocks, count = hashlib.sha256(), [], 0
            with archive.extractfile(member) as source:
                for block in iter(lambda: source.read(1 << 20), b''):
                    count += len(block)
                    need(count <= member.size, 'archive-size-differs')
                    value.update(block)
                    if name in (bundle.MANIFEST, COMPATIBILITY):
                        need(count <= (8 << 20 if name == bundle.MANIFEST else 65536), 'metadata-bound')
                        blocks.append(block)
            need(count == member.size, 'archive-size-differs')
            observed[name] = {'path': name, 'bytes': count, 'sha256': value.hexdigest(), 'mode': member.mode}
            if blocks:
                retained[name] = b''.join(blocks)
    raw = retained[bundle.MANIFEST]
    manifest = bundle.validate_manifest(bundle.read_json(raw))
    need(sha(raw) == args.manifest_sha256 and raw == canonical(manifest)
         and observed.pop(bundle.MANIFEST)['mode'] == 0o444
         and sorted(observed.values(), key=lambda row: row['path']) == manifest['files'], 'archive-manifest-differs')
    need(file_sha(path) == args.archive_sha256, 'archive-changed-during-read')
    policy = bundle.read_json(retained[COMPATIBILITY])
    need(retained[COMPATIBILITY] == canonical(policy), 'compatibility-not-canonical')
    return manifest, policy


def unit_facts(co, catalog, old_root, old_manifest, incoming, policy):
    names = ['systemd/' + catalog.unit(name) for name in UNITS]
    old, new = ({row['path']: row for row in value['files']} for value in (old_manifest, incoming))
    selected = [old[name] for name in names]
    expected_policy = {'format': 1, 'kind': 'exact177-unit-compatibility181', 'legacy_manifest_sha256': LEGACY_MANIFEST,
                       'legacy_release_id': 'r-' + LEGACY_MANIFEST[:24], 'selected_units': selected,
                       'prior_manifest_sha256': PRIOR_MANIFEST, 'helper_policy': HELPER_POLICY,
                       'production_application_outputs': 'exact180-unchanged', 'compiled_this_attempt': False}
    need(isinstance(policy, dict) and set(policy) == {*expected_policy, 'compatibility_sources', 'assembler_source_sha256'}
         and all(policy.get(key) == value for key, value in expected_policy.items()), 'compatibility-policy-differs')
    sources = policy['compatibility_sources']
    need(isinstance(sources, list) and len(sources) == len(COMPATIBILITY_SOURCES)
         and all(isinstance(row, dict) and set(row) == {'path', 'bytes', 'sha256'} and type(row['bytes']) is int
                 and 0 < row['bytes'] <= 16 << 20 and re.fullmatch('[a-f0-9]{64}', row['sha256']) for row in sources)
         and [row['path'] for row in sources] == COMPATIBILITY_SOURCES
         and policy['assembler_source_sha256'] == sources[0]['sha256'], 'compatibility-source-differs')
    props = ('LoadState', 'ActiveState', 'SubState', 'UnitFileState', 'FragmentPath', 'DropInPaths', 'NeedDaemonReload', 'After', 'Requires')
    observations = {}
    for name in names:
        path = regular(co.p.units / Path(name).name, 65536)
        co.check_path(path)
        raw = path.read_bytes()
        need(old[name] == new[name] and old[name]['sha256'] == sha(raw) and old[name]['bytes'] == len(raw)
             and raw == regular(old_root / name, 65536).read_bytes(), 'configured-unit-bytes-differ')
        text = co.effects.run(['/usr/bin/systemctl', 'show', path.name, '--no-pager', *('--property=' + key for key in props)])
        rows = [line.partition('=') for line in text.splitlines()]
        facts = {key: value for key, separator, value in rows if separator}
        need(len(text) <= 65536 and len(rows) == len(facts) == len(props) and set(facts) == set(props)
             and all(facts[key] == value for key, value in zip(props[:7],
                     ('loaded', 'active', 'running', 'enabled', str(path), '', 'no'))), 'configured-unit-state-differs')
        for key in ('After', 'Requires'):
            declared = {item for line in raw.decode('utf-8').splitlines() if line.startswith(key + '=')
                        for item in line.partition('=')[2].split()}
            need(declared <= set(facts[key].split()), 'loaded-unit-dependency-differs')
            facts[key] = sorted(set(facts[key].split()))
        observations[path.name] = {'sha256': sha(raw), 'mode': stat.S_IMODE(path.stat().st_mode), **facts}
    return observations


def build_plan(args, co, bundle, catalog):
    need(all(re.fullmatch('[a-f0-9]{64}', value) for value in
             (args.archive_sha256, args.manifest_sha256, args.expected_configuration_sha256)), 'explicit-pins-required')
    need(args.expected_current == 'r-' + LEGACY_MANIFEST[:24] and args.expected_configuration == CURRENT_CONFIGURATION
         and args.expected_configuration_sha256 == CURRENT_CONFIGURATION_SHA256, 'current177-binding-differs')
    need(args.new_configuration == NEW_CONFIGURATION, 'new-configuration-refused')
    tools = tool_facts(co.p.tools, co.check_path)
    status, current = co.status(), co.current()  # Never controller.main(), locked(), diagnose() or a CLI.
    need(status['pending_operation'] is None and not status['maintenance_closed'] and status['pointers_match_committed']
         and status['committed_release_id'] == args.expected_current and status['configuration_id'] == args.expected_configuration, 'current-state-differs')
    config, environment = co.configuration(args.expected_configuration)
    need(config['configuration_sha256'] == args.expected_configuration_sha256 and config['units'] == list(UNITS)
         and config.get('transport') == 'intranet-http' and 'db' not in catalog.SERVICES, 'configuration-policy-differs')
    identity = 'r-' + args.manifest_sha256[:24]
    for path in (co.p.root / 'releases' / identity, co.p.config_root / 'configurations' / args.new_configuration):
        need(not path.exists() and not path.is_symlink(), 'new-target-already-exists')
        co.check_path(path.parent)
    old_root, old = co.staged(args.expected_current, LEGACY_MANIFEST)
    raw = regular(old_root / 'release.json', 8 << 20).read_bytes()
    need(sha(raw) == LEGACY_MANIFEST and raw == canonical(old)
         and current == {'release_id': args.expected_current, 'manifest_sha256': LEGACY_MANIFEST, **config, 'schema': old['schema']}, 'committed-record-differs')
    incoming, policy = inspect_archive(args, bundle)
    need(len(incoming['schema']) == 137 and incoming['schema'] == old['schema']
         and co.effects.schema(environment) == incoming['schema'], 'exact-schema-differs')
    co.check_path(regular(PSQL, 1 << 20))
    need(file_sha(PSQL) == PSQL_SHA256, 'psql-launcher-pin-differs')
    units = unit_facts(co, catalog, old_root, old, incoming, policy)
    co.check_path(regular(co.p.nginx, 1 << 20))
    site = co.p.nginx.read_bytes()
    need(site == catalog.nginx_http_site(config).encode('utf-8'), 'site-bytes-differ')
    _, clone = clone_preview(args, co, identity)
    assets = []
    for row in incoming['files']:
        if row['path'].startswith('web/assets/'):
            name = row['path'].removeprefix('web/assets/')
            need('/' not in name, 'flat-assets-required')
            path = co.p.root / 'assets' / name
            exists = path.exists() or path.is_symlink()
            if exists:
                co.check_path(regular(path, bundle.MAX_FILE_BYTES))
                need(file_sha(path) == row['sha256'], 'existing-asset-collision')
            assets.append({'path': name, 'sha256': row['sha256'], 'already_present': exists})
    paths = [co.p.root, co.p.root / 'releases', co.p.root / 'assets', co.p.state, co.p.config_root,
             co.p.config_root / 'configurations', co.p.config_root / 'configurations' / args.expected_configuration,
             co.p.tools, co.p.units, co.p.nginx, PSQL]
    for path in paths:
        co.check_path(path)
    plan = {'format': 1, 'kind': 'owned-deploy181-plan', 'release_id': identity, 'manifest_sha256': args.manifest_sha256,
            'archive': str(Path(args.archive)), 'archive_sha256': args.archive_sha256, 'expected_current': args.expected_current,
            'expected_configuration': args.expected_configuration, 'new_configuration': args.new_configuration,
            'current_record_sha256': sha(canonical(current)), 'configuration': clone, 'installed_tools': tools,
            'psql_sha256': PSQL_SHA256, 'units': units, 'site_sha256': sha(site), 'assets_sha256': sha(canonical(assets)),
            'schema_entries': 137, 'schema_sha256': sha(canonical(incoming['schema'])),
            'existing_modes': {str(path): stat.S_IMODE(path.stat().st_mode) for path in paths},
            'writes': False, 'lock_taken': False, 'migration': False, 'database_restart': False,
            'unit_site_tool_replacement': False, 'tls_changes': False, 'observation_enabled': False, 'rollback_owner': 'original-installed172-coordinator'}
    return {**plan, 'plan_sha256': sha(canonical(plan))}


def clone_configuration(args, co, identity, expected):
    cloned, facts = clone_preview(args, co, identity)
    need(facts == expected, 'clone-plan-differs')
    target = co.p.config_root / 'configurations' / args.new_configuration
    target.mkdir(mode=0o700)  # Exclusive; partial state is retained on every failure.
    need(not co.strict or stat.S_IMODE(target.stat().st_mode) == 0o700, 'new-directory-mode-differs')
    for name, raw in sorted(cloned.items()):
        fd = os.open(target / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, 'O_NOFOLLOW', 0), 0o600)
        with os.fdopen(fd, 'wb') as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        need(not co.strict or stat.S_IMODE((target / name).stat().st_mode) == 0o600, 'new-file-mode-differs')
    need(clone_preview(args, co, identity)[1] == expected, 'source-configuration-changed')
    config, _ = co.configuration(args.new_configuration)
    need(config['configuration_sha256'] == expected['after_sha256'], 'new-configuration-hash-differs')


def safe_status(co):
    try:
        value = co.status()
        return {'committed_release_id': value['committed_release_id'] if re.fullmatch('r-[a-f0-9]{24}', value['committed_release_id'] or '') else None,
                'configuration_id': value['configuration_id'] if re.fullmatch('[a-z][a-z0-9-]{2,63}', value['configuration_id'] or '') else None,
                'pending': value['pending_operation'] is not None, 'maintenance_closed': value['maintenance_closed'] is True,
                'pointers_match_committed': value['pointers_match_committed'] is True}
    except Exception:
        return {'state': 'unavailable'}


def apply(args, co, bundle, catalog):
    plan = build_plan(args, co, bundle, catalog)
    need(args.plan_sha256 == plan['plan_sha256'], 'plan-hash-differs')  # Before even opening the original lock.
    phase = 'lock-started'
    try:
        with co.locked():
            need(build_plan(args, co, bundle, catalog) == plan, 'locked-plan-differs')
            phase = 'stage-started'
            co.stage(Path(args.archive), args.manifest_sha256)
            co.staged(plan['release_id'], args.manifest_sha256)
            phase = 'clone-started'
            clone_configuration(args, co, plan['release_id'], plan['configuration'])
            need(sha(canonical(co.current())) == plan['current_record_sha256'], 'current-changed-before-activation')
            phase = 'activation-started'
            result = co.activate(plan['release_id'], args.manifest_sha256, args.new_configuration, args.expected_current, False)
            need(result.get('state') == 'committed' and result.get('release_id') == plan['release_id']
                 and re.fullmatch('[a-f0-9]{32}', result.get('operation_id', '')), 'activation-outcome-unknown')
            return {'increment': 181, 'state': 'committed', 'plan_sha256': plan['plan_sha256'],
                    'activation': {key: result[key] for key in ('state', 'release_id', 'operation_id')},
                    'configuration_id': args.new_configuration, 'configuration_sha256': plan['configuration']['after_sha256'],
                    'staging_retained': True, 'rollback_owner': plan['rollback_owner'], 'production_ready': False}
    except Exception:
        return {'increment': 181, 'state': 'incomplete', 'failure_class': 'owned-deployment181-incomplete',
                'phase': phase, 'effects': 'possible-retained', 'automatic_retry': False, 'status': safe_status(co)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    class Once(argparse.Action):
        def __call__(self, parser, namespace, value, option_string=None):
            if getattr(namespace, self.dest, None) is not None:
                parser.error('Duplicate explicit option refused.')
            setattr(namespace, self.dest, value)
    parser.add_argument('action', choices=('plan', 'apply'))
    for flag in ('archive', 'archive-sha256', 'manifest-sha256', 'expected-current', 'expected-configuration',
                 'expected-configuration-sha256', 'new-configuration', 'installed-tools-dir'):
        parser.add_argument('--' + flag, required=True, action=Once)
    parser.add_argument('--plan-sha256', action=Once)
    args = parser.parse_args(argv)
    co = None
    try:
        need((args.action == 'apply') == (args.plan_sha256 is not None), 'action-plan-binding-required')
        co, bundle, catalog = load_installed(args)
        result = build_plan(args, co, bundle, catalog) if args.action == 'plan' else apply(args, co, bundle, catalog)
    except Exception:
        result = {'increment': 181, 'state': 'refused', 'failure_class': 'owned-deployment181-refused', 'automatic_retry': False}
        if co is not None:
            result['status'] = safe_status(co)
    print(canonical(result).decode(), end='')
    return 0 if result.get('state') == 'committed' or result.get('kind') == 'owned-deploy181-plan' else 1


if __name__ == '__main__':
    sys.exit(main())
