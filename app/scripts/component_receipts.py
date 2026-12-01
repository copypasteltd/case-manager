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
