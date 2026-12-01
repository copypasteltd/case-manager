"""Bounded public Web output and deterministic gzip sidecars, never source trees."""
import gzip
import io
from pathlib import Path
import re
import shutil
import stat
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deploy/release'))
from bundle import digest, require, safe_name

TEXT_EXTENSIONS = {'.js', '.css', '.txt', '.svg', '.json', '.xml', '.webmanifest'}
BINARY_EXTENSIONS = {'.png', '.jpg', '.jpeg', '.webp', '.gif', '.ico', '.avif', '.woff', '.woff2', '.ttf', '.otf'}
HASHED = re.compile(r'[A-Za-z0-9_][A-Za-z0-9_.-]*-[A-Za-z0-9_-]{8,64}\.[a-z0-9]+\Z')
MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES = 2048, 16 << 20, 128 << 20
# Initial release safety ceilings, not a performance improvement claim or wire budget.
BUDGETS = {'linux-amd64': {'total_original_bytes': 16 << 20, 'total_gzip_bytes': 8 << 20,
                            'largest_js_original_bytes': 512 << 10, 'largest_js_gzip_bytes': 192 << 10}}


def deterministic_gzip(raw):
    output = io.BytesIO()
    with gzip.GzipFile(filename='', fileobj=output, mode='wb', compresslevel=9, mtime=0) as compressed:
        compressed.write(raw)
    return output.getvalue()


def public_member(name):
    """Only flat Vite assets and a small fixed public root surface are accepted."""
    safe_name(name)
    parts = name.split('/')
    require(not any(part.startswith('.') or part.lower() in {'src', 'source', 'private', 'secrets', 'node_modules'}
                    for part in parts), 'Private Web output refused.')
    sidecar = name.endswith('.gz')
    original = name[:-3] if sidecar else name
    suffix = Path(original).suffix
    if original.startswith('assets/'):
        require(len(parts) == 2 and HASHED.fullmatch(Path(original).name) is not None
                and suffix in TEXT_EXTENSIONS | BINARY_EXTENSIONS, 'Only flat hash-named public assets are accepted.')
        require(not sidecar or suffix in TEXT_EXTENSIONS, 'Already compressed asset sidecar refused.')
    elif original.startswith('brand/'):
        require(not sidecar and name in {'brand/logo-dark.png', 'brand/logo-light.png'}, 'Unapproved public brand member refused.')
    else:
        require(not sidecar and name in {'index.html', 'theme-init.js', 'favicon.ico', 'favicon.svg', 'robots.txt', 'manifest.webmanifest'},
                'Unapproved public root member refused.')
    return original, sidecar


def public_files(root):
    root = Path(root)
    require(root.is_dir() and not root.is_symlink(), 'Compiled Web directory missing or linked.')
    rows, count, total = [], 0, 0
    # Bounded explicit traversal never follows directory links and never visits new sidecars.
    pending = [root]
    while pending:
        directory = pending.pop()
        for path in sorted(directory.iterdir(), key=lambda value: value.name):
            count += 1
            require(count <= MAX_FILES + 8, 'Public Web file count exceeds bound.')
            mode = path.lstat().st_mode
            require(not stat.S_ISLNK(mode), 'Public Web symlink refused.')
            name = path.relative_to(root).as_posix()
            if stat.S_ISDIR(mode):
                require(name in {'assets', 'brand'}, 'Unapproved public Web directory refused.')
                pending.append(path)
                continue
            require(stat.S_ISREG(mode), 'Special public Web input refused.')
            public_member(name)
            size = path.stat().st_size
            total += size
            require(size <= MAX_FILE_BYTES and total <= MAX_TOTAL_BYTES, 'Public Web byte bound exceeded.')
            rows.append((name, path))
    require(0 < len(rows) <= MAX_FILES and any(name == 'index.html' for name, _ in rows),
            'Compiled Web index or assets missing.')
    return sorted(rows)


def checked_raw(path, name):
    raw = path.read_bytes()
    require(len(raw) <= MAX_FILE_BYTES, 'Public Web input grew beyond bound.')
    require(not raw.startswith(b'\x1f\x8b'), 'Already gzip-compressed public input refused.')
    if Path(name).suffix in TEXT_EXTENSIONS | {'.html'}:
        require(b'sourceMappingURL=' not in raw and b'-----BEGIN PRIVATE KEY-----' not in raw
                and b'-----BEGIN RSA PRIVATE KEY-----' not in raw, 'Private source or source map in public text refused.')
    return raw


def static_manifest(root, profile='linux-amd64', create=False):
    require(profile in BUDGETS, 'Unsupported static budget profile.')
    files = dict(public_files(root))
    rows, expected_sidecars, pending = [], set(), []
    for name, path in sorted(files.items()):
        original, sidecar = public_member(name)
        if sidecar:
            continue
        raw = checked_raw(path, name)
        if not name.startswith('assets/') or path.suffix not in TEXT_EXTENSIONS:
            continue
        compressed = deterministic_gzip(raw)
        gzip_name = name + '.gz'
        expected_sidecars.add(gzip_name)
        target = Path(root) / gzip_name
        if gzip_name in files:
            require(target.read_bytes() == compressed, 'Existing gzip sidecar differs from deterministic original.')
        else:
            require(create, 'Expected gzip sidecar missing.')
            pending.append((target, compressed))
        rows.append({'path': name, 'sha256': digest(raw), 'bytes': len(raw),
                     'gzip_path': gzip_name, 'gzip_sha256': digest(compressed), 'gzip_bytes': len(compressed)})
    require({name for name in files if name.endswith('.gz')} <= expected_sidecars, 'Orphan or nested gzip sidecar refused.')
    js = [row for row in rows if row['path'].endswith('.js')]
    measured = {'total_original_bytes': sum(row['bytes'] for row in rows),
                'total_gzip_bytes': sum(row['gzip_bytes'] for row in rows),
                'largest_js_original_bytes': max((row['bytes'] for row in js), default=0),
                'largest_js_gzip_bytes': max((row['gzip_bytes'] for row in js), default=0)}
    budget = BUDGETS[profile]
    require(all(measured[key] <= ceiling for key, ceiling in budget.items()), 'Static asset release budget exceeded.')
    require(len(files) + len(pending) <= MAX_FILES
            and sum(path.stat().st_size for path in files.values()) + sum(len(raw) for _, raw in pending) <= MAX_TOTAL_BYTES,
            'Precompressed Web output exceeds bound.')
    for target, compressed in pending:
        with target.open('xb') as output:
            output.write(compressed)
    return {'format': 1, 'profile': profile, 'gzip': {'mtime': 0, 'filename': '', 'level': 9},
            'files': rows, 'budget': {'limits': dict(budget), 'measured': measured, 'passed': True,
            'measurement': 'artifact-bytes-only-not-wire-or-UI-performance'}}


def copy_web(source, destination, profile='linux-amd64'):
    source, destination = Path(source), Path(destination)
    require(not destination.exists() and not destination.is_symlink(), 'Use a new public Web destination.')
    files = public_files(source)
    # Check complete input before copying anything, then validate/generate once in destination.
    for name, path in files:
        if not name.endswith('.gz'):
            checked_raw(path, name)
    destination.mkdir(parents=True)
    for name, path in files:
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
    return static_manifest(destination, profile, create=True)


def verify_static_manifest(root, expected, profile='linux-amd64'):
    require(static_manifest(root, profile) == expected, 'Static precompression manifest differs from actual bytes.')
    return expected
