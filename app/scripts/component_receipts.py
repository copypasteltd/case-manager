"""Source-bound assembly of five sealed components; no cache search or stale fallback.

An independently pinned prior receipt selects one local build, not executable code.
The receipt is not a signature or an attestation of tests, Linux execution or trust.
"""
from pathlib import Path
import re
import shutil
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy/release'))
from bundle import canonical, digest, file_sha, inventory, read_json, require, safe_name, verify_tree

COMPONENTS = ('platform', 'agent-native', 'status-bridge', 'web', 'runtime')
RECEIPT = 'components.json'
MAX_RECEIPT_BYTES, MAX_SOURCE_FILES = 16 << 20, 20000
COMMON = ('app/scripts/build_production_release.py', 'app/scripts/component_receipts.py')
SCOPES = {
    **{name: ('app/backend/',) for name in COMPONENTS[:3]},
    'web': ('app/web/', 'app/packages/', 'app/scripts/static_assets.py'),
    'runtime': ('app/agent-runtime/', 'app/skills/', 'app/packages/', 'docs/skills/',
                'app/scripts/build_native_runtime_release.py'),
}
NODE_INPUTS = ('app/package.json', 'app/package-lock.json')
FLAGS = {
    **{name: {'argv': ['build', '-trimpath', '-buildvcs=false', '-mod=readonly', './cmd/' + name],
              'env': {'GOOS': 'linux', 'GOARCH': 'amd64', 'CGO_ENABLED': '0', 'GOAMD64': 'v1',
                      'GOENV': 'off', 'GOWORK': 'off', 'GOTOOLCHAIN': 'local', 'GOPROXY': 'off', 'GOSUMDB': 'off'}}
       for name in COMPONENTS[:3]},
    'web': {'argv': ['npm', 'run', 'build:web'], 'environment': 'fixed-production-v1',
            'clean': ['web/dist', 'web/tsconfig.tsbuildinfo'], 'precompression': 'gzip-mtime0-nofilename-level9-v1'},
    'runtime': {'argv': ['npm', 'run', 'build:runtime'], 'environment': 'fixed-production-v1',
                'clean': ['agent-runtime/dist']},
}


def checked_sources(source):
    require(isinstance(source, list) and 0 < len(source) <= MAX_SOURCE_FILES, 'Component source inventory exceeds bound.')
    names = []
    for row in source:
        require(isinstance(row, dict) and set(row) == {'path', 'bytes', 'sha256'}, 'Invalid component source row.')
        name = row['path']
        require(isinstance(name, str) and len(name) <= 512 and name.isascii()
                and all(re.fullmatch(r'[A-Za-z0-9_@.+-]+', part) and part not in {'.', '..'} for part in name.split('/')),
                'Unsafe component source path.')
        require(not any(part.startswith('.env') or part in {'.local', '.tools', 'node_modules', 'dist', 'build', '__pycache__'}
                        for part in name.split('/')), 'Private or generated component source refused.')
        require(type(row['bytes']) is int and 0 <= row['bytes'] <= 128 << 20
                and isinstance(row['sha256'], str) and re.fullmatch(r'[a-f0-9]{64}', row['sha256']), 'Invalid source integrity.')
        names.append(name)
    require(names == sorted(set(names)), 'Source inventory must be sorted and unique.')
    return source


def matches(name, scopes):
    return any(name.startswith(scope) if scope.endswith('/') else name == scope for scope in scopes)


def runtime_dependency_inputs(app, packager):
    """Inventory exactly the installed dependency bytes selected by the runtime packager.

    Resolve packages with its resolver, use its OMIT/TEXT/license filters, and keep
    logical destination paths (not private host paths). No dependency code executes.
    """
    app = Path(app).resolve(strict=True)
    modules = (app / 'node_modules').resolve(strict=True)
    pending = [(name, app / 'agent-runtime') for name in read_json((app / 'agent-runtime/package.json').read_bytes())['dependencies']]
    seen, packages, files = set(), [], {}
    visited, total = 0, 0

    def visit(source, destination, ancestors=()):
        nonlocal visited, total
        resolved = source.resolve(strict=True)
        require(packager.inside(modules, resolved) and resolved not in ancestors,
                'Runtime dependency path is cyclic or outside installed modules.')
        for child in sorted(source.iterdir(), key=lambda path: path.name):
            visited += 1
            require(visited <= 20000, 'Runtime dependency traversal exceeds bound.')
            if child.name in packager.OMIT or child.name.startswith('.env') or child.name in {'.local', '.tools'}:
                continue
            name = destination + '/' + child.name
            if child.is_dir():
                visit(child, name, (*ancestors, resolved))
            elif child.suffix in packager.TEXT or child.name.upper().startswith(('LICENSE', 'LICENCE', 'NOTICE', 'COPYING')):
                path = child.resolve(strict=True)
                require(packager.inside(modules, path) and path.is_file() and path.stat().st_size <= 8 << 20,
                        'Runtime dependency input is outside, special or oversized.')
                raw = path.read_bytes()
                require(len(raw) <= 8 << 20, 'Runtime dependency input grew beyond bound.')
                row = {'path': safe_name(name), 'bytes': len(raw), 'sha256': digest(raw)}
                require(name not in files or files[name] == row, 'Conflicting runtime dependency inputs.')
                if name not in files:
                    total += len(raw)
                    require(len(files) < 10000 and total <= 256 << 20, 'Runtime dependency inventory exceeds bound.')
                    files[name] = row

    while pending:
        name, start = pending.pop()
        source = packager.resolve_package(name, start, modules)
        relative = source.relative_to(app).as_posix()
        if relative in seen:
            continue
        seen.add(relative)
        require(len(seen) <= 100, 'Runtime dependency closure exceeds bound.')
        metadata = read_json((source / 'package.json').read_bytes())
        require(metadata.get('name') == name, 'Installed runtime dependency identity differs.')
        destination = 'app/' + relative
        visit(source, destination)
        packages.append({'name': name, 'version': metadata['version'], 'path': destination})
        pending.extend((dependency, source) for dependency in metadata.get('dependencies', {})
                       if dependency not in metadata.get('optionalDependencies', {}))
    return {'packages': sorted(packages, key=lambda row: row['path']), 'files': [files[name] for name in sorted(files)]}


def current_bindings(source, versions, profile='linux-amd64', skill_inputs=None, runtime_inputs=None):
    checked_sources(source)
    require(isinstance(runtime_inputs, dict) and set(runtime_inputs) == {'packages', 'files'},
            'Current installed runtime dependency inventory is required.')
    require(profile == 'linux-amd64', 'Unsupported component build profile.')
    out = []
    for name in COMPONENTS:
        scopes = (*COMMON, *SCOPES[name], *(NODE_INPUTS if name in {'web', 'runtime'} else ()))
        rows = [row for row in source if matches(row['path'], scopes)]
        required = {'app/backend/go.mod', 'app/backend/go.sum'} if name in COMPONENTS[:3] else set(NODE_INPUTS)
        require(required <= {row['path'] for row in rows}, 'Required component lock or manifest input missing.')
        require(all(any(row['path'] == required_name for row in rows) for required_name in COMMON),
                'Component builder source missing.')
        tool_keys = ('go', 'go_binary_sha256', 'go_compile_sha256', 'go_link_sha256') if name in COMPONENTS[:3] else (
            'node', 'npm', 'typescript', 'node_binary_sha256', 'npm_cli_sha256', 'typescript_sha256')
        if name == 'web':
            tool_keys += ('vite', 'vite_sha256', 'python', 'zlib')
        require(all(isinstance(versions.get(key), str) and 0 < len(versions[key]) <= 512 for key in tool_keys),
                'Required component tool version or fingerprint missing.')
        binding = {'format': 1, 'component': name, 'profile': profile, 'target': 'linux-amd64',
                   'input_scopes': list(scopes), 'inputs': rows,
                   'locks': [row for row in rows if row['path'].endswith(('/go.mod', '/go.sum', '/package-lock.json'))],
                   'tool_versions': {key: versions[key] for key in tool_keys}, 'flags': read_json(canonical(FLAGS[name])),
                   'skill_inputs': skill_inputs if name == 'runtime' and skill_inputs is not None else {},
                   'runtime_dependencies': read_json(canonical(runtime_inputs)) if name == 'runtime' else {}}
        out.append({**binding, 'key': 'cp-component-v1-' + digest(canonical(binding))})
    return out


def belongs(component, name):
    if component in COMPONENTS[:3]:
        return name == 'bin/' + component
    if component == 'web':
        return name.startswith('web/') or name == 'metadata/static-assets.json'
    return name.startswith('runtime/') or name == 'metadata/runtime.json'


def seal_components(package, bindings):
    require([row['component'] for row in bindings] == list(COMPONENTS), 'Incomplete component bindings.')
    files = inventory(package)
    out = []
    for binding in bindings:
        name = binding['component']
        outputs = [row for row in files if belongs(name, row['path'])]
        required = {'bin/' + name} if name in COMPONENTS[:3] else (
            {'web/index.html', 'metadata/static-assets.json'} if name == 'web' else
            {'runtime/app/agent-runtime/dist/worker.js', 'metadata/runtime.json'})
        require(required <= {row['path'] for row in outputs}, 'Required sealed component output missing.')
        out.append({**binding, 'outputs': outputs})
    return out


def sealed_receipt(package, source, bindings, manifest_sha256):
    checked_sources(source)
    return {'format': 1, 'kind': 'source-bound-sealed-component-assembly',
            'source': source, 'source_sha256': digest(canonical(source)),
            'package_manifest_sha256': manifest_sha256, 'components': seal_components(package, bindings)}


def no_links(path):
    path = Path(path).absolute()
    require(not any(parent.is_symlink() for parent in (path, *path.parents)), 'Linked component build path refused.')
    return path


def load_reusable(prior, expected_sha256, bindings):
    """Validate everything before any copy; never trust current dist or a stale key."""
    prior = no_links(prior)
    require(prior.is_dir() and isinstance(expected_sha256, str)
            and re.fullmatch(r'[a-f0-9]{64}', expected_sha256), 'A pinned prior component receipt is required.')
    path = no_links(prior / RECEIPT)
    require(path.is_file() and path.stat().st_size <= MAX_RECEIPT_BYTES, 'Component receipt missing or oversized.')
    raw = path.read_bytes()
    require(digest(raw) == expected_sha256, 'Component receipt digest differs.')
    value = read_json(raw)
    require(isinstance(value, dict) and set(value) == {'format', 'kind', 'source', 'source_sha256',
            'package_manifest_sha256', 'components'} and value['format'] == 1
            and value['kind'] == 'source-bound-sealed-component-assembly' and canonical(value) == raw, 'Unsupported component receipt.')
    checked_sources(value['source'])
    require(digest(canonical(value['source'])) == value['source_sha256'], 'Prior component source seal differs.')
    package = no_links(prior / 'package')
    require(package.is_dir() and re.fullmatch(r'[a-f0-9]{64}', value['package_manifest_sha256']), 'Prior package seal missing.')
    manifest = verify_tree(package, value['package_manifest_sha256'])
    require(manifest['source']['inputs_sha256'] == value['source_sha256']
            and (package / 'metadata/source-inputs.json').read_bytes() == canonical(value['source']), 'Prior package is not bound to its full sources.')
    components = value['components']
    require(isinstance(components, list) and len(components) == len(COMPONENTS), 'Incomplete prior component set.')
    require([row.get('component') for row in components if isinstance(row, dict)] == list(COMPONENTS), 'Invalid prior component order.')
    # Current keys include source/locks/tool fingerprints/flags/profile. Global source
    # equality is deliberately NOT used: an unrelated mobile-only edit may assemble.
    for row, current in zip(components, bindings):
        require(set(row) == {*current, 'outputs'} and {key: row[key] for key in current} == current,
                'Component inputs, locks, tools, flags or profile drifted; build fresh.')
    require(seal_components(package, bindings) == components, 'Component exact outputs or checksums differ.')
    require((package / 'metadata/component-inputs.json').read_bytes() == canonical(components), 'Packaged component binding differs.')
    return value


def copy_reusable(prior, destination, receipt):
    source, destination = no_links(Path(prior) / 'package'), no_links(destination)
    require(destination.is_dir(), 'New assembly package directory missing.')
    rows = [row for component in receipt['components'] for row in component['outputs']]
    for row in rows:
        name = safe_name(row['path'])
        target = destination / name
        require(not target.exists() and not target.is_symlink(), 'Component assembly refuses existing output.')
        path = no_links(source / name)
        require(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size == row['bytes']
                and file_sha(path) == row['sha256'], 'Component changed before assembly.')
    for row in rows:
        target = destination / row['path']
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / row['path'], target)
        require(target.stat().st_size == row['bytes'] and file_sha(target) == row['sha256'], 'Component changed during assembly.')
    require(sorted(rows, key=lambda row: row['path']) == inventory(destination), 'Copied component set differs.')


# Matching assembly is opt-in. The legacy all-five admission/copy above stays strict.
def _json183(value, depth=0):
    require(depth <= 16, 'Component JSON nesting exceeds bound.')
    if type(value) is dict:
        require(len(value) <= MAX_SOURCE_FILES and all(type(key) is str and 0 < len(key) <= 512
                and key not in {'__proto__', 'prototype', 'constructor'} for key in value), 'Invalid component JSON member.')
        for item in value.values():
            _json183(item, depth + 1)
    elif type(value) is list:
        require(len(value) <= MAX_SOURCE_FILES, 'Component JSON collection exceeds bound.')
        for item in value:
            _json183(item, depth + 1)
    else:
        require(value is None or type(value) in {bool, int, float, str}, 'Invalid component JSON value.')
        require(type(value) is not str or len(value) <= 4096, 'Component JSON string exceeds bound.')
    try:
        require(len(canonical(value)) <= MAX_RECEIPT_BYTES, 'Component JSON exceeds bound.')
    except (ValueError, TypeError, UnicodeError, OverflowError):
        require(False, 'Invalid canonical component JSON.')


def _tool_keys183(name):
    if name in COMPONENTS[:3]:
        return ('go', 'go_binary_sha256', 'go_compile_sha256', 'go_link_sha256')
    return ('node', 'npm', 'typescript', 'node_binary_sha256', 'npm_cli_sha256', 'typescript_sha256') + (
        ('vite', 'vite_sha256', 'python', 'zlib') if name == 'web' else ())


def _dependencies183(value):
    require(type(value) is dict and set(value) == {'packages', 'files'}
            and type(value['packages']) is list and len(value['packages']) <= 100
            and type(value['files']) is list and len(value['files']) <= 10000, 'Invalid runtime dependency inventory.')
    paths = []
    for row in value['packages']:
        require(type(row) is dict and set(row) == {'name', 'version', 'path'}
                and all(type(row[key]) is str and 0 < len(row[key]) <= 512 for key in row), 'Invalid runtime package.')
        require(re.fullmatch(r'(?:@[A-Za-z0-9_.-]+/)?[A-Za-z0-9_.-]+', row['name'])
                and safe_name(row['path']).startswith('app/node_modules/')
                and row['path'].endswith('/node_modules/' + row['name']), 'Invalid runtime package path.')
        paths.append(row['path'])
    require(paths == sorted(set(paths)), 'Runtime packages must be sorted and unique.')
    names, total = [], 0
    for row in value['files']:
        require(type(row) is dict and set(row) == {'path', 'bytes', 'sha256'}
                and type(row['bytes']) is int and 0 <= row['bytes'] <= 8 << 20
                and type(row['sha256']) is str and re.fullmatch(r'[a-f0-9]{64}', row['sha256']), 'Invalid runtime dependency file.')
        name = safe_name(row['path'])
        require(any(name.startswith(path + '/') for path in paths)
                and not any(part.startswith('.env') or part in {'.local', '.tools', '.git'} for part in name.split('/')),
                'Unbound or private runtime dependency file.')
        names.append(name)
        total += row['bytes']
    require(names == sorted(set(names)) and total <= 256 << 20, 'Runtime dependency files exceed bound or repeat.')
    require(all(path + '/package.json' in names for path in paths), 'Runtime package metadata missing.')


def _skills183(value):
    require(type(value) is dict, 'Invalid runtime Skill binding.')
    if not value:
        return
    require(set(value) == {'approved', 'trust_policy_sha256'} and type(value['approved']) is list
            and len(value['approved']) <= 8, 'Invalid runtime Skill policy binding.')
    approved, trust = value['approved'], value['trust_policy_sha256']
    require((not approved and trust is None) or (approved and type(trust) is str
            and re.fullmatch(r'[a-f0-9]{64}', trust)), 'Invalid runtime Skill trust pin.')
    ids = []
    for row in approved:
        require(type(row) is dict and set(row) == {'skill_id', 'skill_version', 'stage', 'source_skill_sha256',
                'skill_sha256', 'receipt_sha256', 'trust_policy_sha256', 'files', 'actual_model_invoked_by_producer'}
                and row['stage'] == 'published' and row['actual_model_invoked_by_producer'] is False
                and type(row['skill_id']) is str and re.fullmatch(r'[a-z][a-z0-9-]{1,63}', row['skill_id'])
                and type(row['skill_version']) is str and 0 < len(row['skill_version']) <= 512
                and all(type(row[key]) is str and re.fullmatch(r'[a-f0-9]{64}', row[key])
                        for key in ('source_skill_sha256', 'skill_sha256', 'receipt_sha256'))
                and row['trust_policy_sha256'] == trust, 'Invalid approved runtime Skill summary.')
        checked_sources(row['files'])
        ids.append(row['skill_id'])
    require(ids == sorted(set(ids)), 'Approved runtime Skills must be sorted and unique.')


def _checked_bindings183(bindings, source, tools=None):
    checked_sources(source)
    require(type(bindings) is list and len(bindings) == len(COMPONENTS)
            and [row.get('component') for row in bindings if type(row) is dict] == list(COMPONENTS), 'Invalid component binding order.')
    reference_tools = {key: 'shape-only' for name in COMPONENTS for key in _tool_keys183(name)}
    reference = current_bindings(source, reference_tools, runtime_inputs={'packages': [], 'files': []})
    if tools is not None:
        require(type(tools) is dict and all(type(key) is str and 0 < len(key) <= 512
                and key not in {'__proto__', 'prototype', 'constructor'} and type(value) is str
                and 0 < len(value) <= 512 for key, value in tools.items()), 'Invalid current tool inventory.')
    for row, expected in zip(bindings, reference):
        require(set(row) == set(expected) and type(row['format']) is int and row['format'] == 1
                and row['profile'] == row['target'] == 'linux-amd64', 'Invalid component binding fields or target.')
        checked_sources(row['inputs'])
        require(type(row['input_scopes']) is list and type(row['locks']) is list, 'Invalid component source collections.')
        require(canonical({key: row[key] for key in ('input_scopes', 'inputs', 'locks')})
                == canonical({key: expected[key] for key in ('input_scopes', 'inputs', 'locks')}), 'Component source closure differs.')
        selected = row['tool_versions']
        require(type(selected) is dict and set(selected) == set(_tool_keys183(row['component']))
                and all(type(value) is str and 0 < len(value) <= 512 for value in selected.values()), 'Invalid component tools.')
        require(tools is None or selected == {key: tools.get(key) for key in selected}, 'Component tools differ from current inventory.')
        require(type(row['flags']) is dict, 'Invalid component flags.')
        _json183(row['flags'])
        if row['component'] == 'runtime':
            _dependencies183(row['runtime_dependencies'])
            _skills183(row['skill_inputs'])
        else:
            require(row['runtime_dependencies'] == {} and row['skill_inputs'] == {}, 'Unexpected component dependencies or Skills.')
        require(row['key'] == 'cp-component-v1-' + digest(canonical({key: value for key, value in row.items() if key != 'key'})),
                'Component self key differs.')
    return bindings


def load_prior_components(prior, expected_sha256):
    """Admit a complete pinned prior on its own evidence, not current equality."""
    prior = no_links(prior)
    require(prior.is_dir() and type(expected_sha256) is str and re.fullmatch(r'[a-f0-9]{64}', expected_sha256),
            'A pinned prior component receipt is required.')
    path = no_links(prior / RECEIPT)
    require(path.is_file() and stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size <= MAX_RECEIPT_BYTES,
            'Component receipt missing or oversized.')
    raw = path.read_bytes()
    require(len(raw) <= MAX_RECEIPT_BYTES and digest(raw) == expected_sha256, 'Component receipt digest differs.')
    value = read_json(raw)
    require(type(value) is dict and set(value) == {'format', 'kind', 'source', 'source_sha256',
            'package_manifest_sha256', 'components'} and type(value['format']) is int and value['format'] == 1
            and value['kind'] == 'source-bound-sealed-component-assembly' and canonical(value) == raw, 'Unsupported component receipt.')
    checked_sources(value['source'])
    require(digest(canonical(value['source'])) == value['source_sha256'], 'Prior component source seal differs.')
    rows = value['components']
    require(type(rows) is list and len(rows) == len(COMPONENTS) and all(type(row) is dict and 'outputs' in row for row in rows),
            'Incomplete prior component set.')
    bindings = [{key: item for key, item in row.items() if key != 'outputs'} for row in rows]
    _checked_bindings183(bindings, value['source'])
    package = no_links(prior / 'package')
    require(package.is_dir() and type(value['package_manifest_sha256']) is str
            and re.fullmatch(r'[a-f0-9]{64}', value['package_manifest_sha256']), 'Prior package seal missing.')
    no_links(package / 'release.json')
    manifest = verify_tree(package, value['package_manifest_sha256'])
    require(manifest['source']['inputs_sha256'] == value['source_sha256']
            and (package / 'metadata/source-inputs.json').read_bytes() == canonical(value['source']), 'Prior package source binding differs.')
    require(canonical(seal_components(package, bindings)) == canonical(rows)
            and (package / 'metadata/component-inputs.json').read_bytes() == canonical(rows), 'Prior component outputs or metadata differ.')
    return value


def plan_components(prior, expected_sha256, bindings, *, source, tools):
    """Read-only deterministic decisions; a saved plan never grants copy authority."""
    receipt = load_prior_components(prior, expected_sha256)
    _checked_bindings183(bindings, source, tools)
    rows = []
    for current, previous in zip(bindings, receipt['components']):
        reuse = current == {key: value for key, value in previous.items() if key != 'outputs'}
        rows.append({'component': current['component'], 'current_key': current['key'], 'prior_key': previous['key'],
                     'disposition': 'reuse' if reuse else 'fresh', 'reason': 'exact-binding' if reuse else 'binding-changed',
                     'outputs': previous['outputs'] if reuse else []})
    plan = {'format': 1, 'kind': 'matching-component-plan183', 'prior_receipt_sha256': expected_sha256,
            'prior_manifest_sha256': receipt['package_manifest_sha256'], 'current_source_sha256': digest(canonical(source)),
            'current_bindings_sha256': digest(canonical(bindings)), 'tool_versions_sha256': digest(canonical(tools)),
            'components': rows, 'compiler_count': sum(row['disposition'] == 'fresh' for row in rows)}
    return read_json(canonical({**plan, 'plan_sha256': digest(canonical(plan))}))


def copy_matching(prior, destination, receipt, components):
    """Re-admit the whole prior, then preflight and copy only selected leaves."""
    require(type(components) in {list, tuple} and all(type(name) is str and name in COMPONENTS for name in components)
            and list(components) == [name for name in COMPONENTS if name in components], 'Invalid matching component selection.')
    admitted = load_prior_components(prior, digest(canonical(receipt)))
    require(admitted == receipt, 'Prior component identity differs.')
    source, destination = no_links(Path(prior) / 'package'), no_links(destination)
    require(destination.is_dir() and not any(destination.iterdir()), 'Matching assembly requires an empty directory.')
    rows = [row for component in admitted['components'] if component['component'] in components for row in component['outputs']]
    for row in rows:
        path = no_links(source / safe_name(row['path']))
        require(stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size == row['bytes']
                and file_sha(path) == row['sha256'], 'Component changed before matching assembly.')
    for row in rows:
        path, target = no_links(source / row['path']), no_links(destination / row['path'])
        require(not target.exists() and not target.is_symlink(), 'Matching assembly refuses existing output.')
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        require(stat.S_ISREG(no_links(target).lstat().st_mode) and target.stat().st_size == row['bytes']
                and file_sha(target) == row['sha256'], 'Component changed during matching assembly.')
    require(sorted(rows, key=lambda row: row['path']) == (inventory(destination) if rows else []), 'Copied matching component set differs.')
    require(not (destination / 'release.json').exists() and not (destination / 'release.json').is_symlink(),
            'Matching assembly gained an unexpected manifest.')
    require(rows or not any(destination.iterdir()), 'Empty matching selection gained unexpected outputs.')
