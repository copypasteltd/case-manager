"""Build and seal Linux artifacts, or explicitly assemble exact source-bound components.

Fresh is the default. --reuse-components requires the independently pinned receipt
from one prior build; it never searches caches or compiles on a reuse failure.
"""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import stat
import subprocess
import sys
import time
import zipfile
import zlib

# A readonly CLI plan must not create local-import bytecode before planning.
if __name__ == '__main__':
    sys.dont_write_bytecode = True

APP = Path(__file__).resolve().parents[1]
ROOT = APP.parent
sys.path.insert(0, str(APP / 'deploy/release'))
sys.path.insert(0, str(APP / 'scripts'))
from bundle import canonical, digest, file_sha, inventory, read_json, require, safe_name, write_archive
from catalog import RELEASE_TOOLS, SERVICES, nginx_site, render, unit
from component_receipts import (COMPONENTS, FLAGS, RECEIPT, checked_sources, copy_matching, copy_reusable,
                                current_bindings, load_prior_components, load_reusable, no_links, plan_components,
                                runtime_dependency_inputs, seal_components, sealed_receipt)
from static_assets import copy_web, verify_static_manifest

PROFILE = 'linux-amd64'
INPUT_SCOPES = ['app/backend', 'app/web', 'app/mobile', 'app/agent-runtime', 'app/skills', 'app/packages',
                'docs/skills', 'app/package.json', 'app/package-lock.json', 'app/deploy/release',
                'app/scripts/build_production_release.py', 'app/scripts/build_native_runtime_release.py',
                'app/scripts/static_assets.py', 'app/scripts/component_receipts.py',
                'app/scripts/test_static_assets.py', 'app/scripts/test_component_receipts.py',
                'app/scripts/native_ci_release.py', 'app/scripts/npm-plan-empty183', '.github/workflows/native-release.yml']


def inputs():
    names = subprocess.check_output(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', *INPUT_SCOPES], cwd=ROOT).decode().split('\0')
    out = []
    for name in sorted(set(names) - {''}):
        path = no_links(ROOT / name)
        require(path.is_file() and path.stat().st_size <= 128 << 20, 'Build source is missing, special or oversized.')
        out.append({'path': name, 'bytes': path.stat().st_size, 'sha256': file_sha(path)})
    return checked_sources(out)


def native_tool(name):
    local = {'go': 'go/bin/go.exe' if os.name == 'nt' else 'go/bin/go',
             'npm': 'node-v22.23.4-win-x64/npm.cmd', 'node': 'node-v22.23.4-win-x64/node.exe'}
    candidate = APP / '.tools' / local[name]
    found = str(candidate) if candidate.is_file() else shutil.which(name + '.cmd' if name == 'npm' and os.name == 'nt' else name)
    require(found is not None, 'Install the declared native build tools first.')
    return str(Path(found).absolute())


def build_environment(userconfig=None):
    # Do not inherit GOFLAGS/NODE_OPTIONS/VITE_*/npm configuration or secrets into
    # a supposedly content-keyed build. Explicit versioned flags are sealed below.
    allowed = {'PATH', 'PATHEXT', 'SYSTEMROOT', 'WINDIR', 'TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE',
               'LOCALAPPDATA', 'APPDATA', 'GOPATH', 'GOCACHE', 'GOMODCACHE'}
    env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
    if os.name == 'nt':
        env['PATH'] = str(APP / '.tools/node-v22.23.4-win-x64') + os.pathsep + env.get('PATH', '')
    env.update({'GOENV': 'off', 'GOWORK': 'off', 'GOTOOLCHAIN': 'local', 'GOFLAGS': '',
                'GOPROXY': 'off', 'GOSUMDB': 'off', 'NODE_ENV': 'production', 'TZ': 'UTC',
                'SOURCE_DATE_EPOCH': '0', 'npm_config_audit': 'false', 'npm_config_fund': 'false',
                'npm_config_update_notifier': 'false', 'npm_config_offline': 'true',
                'npm_config_userconfig': str(userconfig or (APP / '.local/production-build-empty.npmrc')),
                'npm_config_globalconfig': os.devnull})
    return env


def command(args, cwd, log, extra=None):
    env = {**build_environment(log.parent / 'npm-userconfig'), **(extra or {})}
    began = time.monotonic()
    with log.open('xb') as output:
        result = subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT)
    require(result.returncode == 0, 'Native artifact build failed; retain its private log.')
    return {'command': [Path(args[0]).name, *args[1:]], 'exit_code': result.returncode,
            'elapsed_seconds': round(time.monotonic() - began, 3), 'raw_log_sha256': file_sha(log)}


def tool_tree_sha(root):
    """Compiler package bytes, not only its self-reported version, invalidate reuse."""
    root = Path(root).resolve(strict=True)
    require(root.is_dir(), 'Installed compiler package missing.')
    rows, total = [], 0
    for path in sorted(root.rglob('*')):
        mode = path.lstat().st_mode
        require(not stat.S_ISLNK(mode), 'Linked installed compiler input refused.')
        if stat.S_ISDIR(mode):
            continue
        require(stat.S_ISREG(mode), 'Special installed compiler input refused.')
        size = path.stat().st_size
        total += size
        require(size <= 32 << 20 and total <= 256 << 20 and len(rows) < 10000, 'Compiler fingerprint exceeds bound.')
        rows.append({'path': path.relative_to(root).as_posix(), 'bytes': size, 'sha256': file_sha(path)})
    return digest(canonical(rows))


def tool_versions(go, npm, userconfig=None):
    env = build_environment(userconfig)
    node = native_tool('node')
    value = {name: subprocess.check_output(args, env=env).decode().strip() for name, args in
             [('go', [go, 'version']), ('npm', [npm, '--version']), ('node', [node, '--version'])]}
    goenv = json.loads(subprocess.check_output([go, 'env', '-json', 'GOTOOLDIR'], env=env))
    extension = '.exe' if os.name == 'nt' else ''
    npm_cli = Path(npm).resolve().parent / 'node_modules/npm/bin/npm-cli.js' if os.name == 'nt' else Path(npm).resolve()
    value.update({'go_binary_sha256': file_sha(go), 'node_binary_sha256': file_sha(node),
                  'go_compile_sha256': file_sha(Path(goenv['GOTOOLDIR']) / ('compile' + extension)),
                  'go_link_sha256': file_sha(Path(goenv['GOTOOLDIR']) / ('link' + extension)),
                  'npm_cli_sha256': file_sha(npm_cli), 'python': platform.python_version(), 'zlib': zlib.ZLIB_RUNTIME_VERSION})
    for name in ('typescript', 'vite'):
        path = APP / 'node_modules' / name
        metadata = read_json((path / 'package.json').read_bytes())
        value[name] = metadata['version']
        value[name + '_sha256'] = tool_tree_sha(path)
    return value


def reject_build_overrides():
    for directory in (APP, APP / 'web'):
        for path in directory.iterdir():
            require(path.name not in {'.env', '.env.local', '.env.production', '.env.production.local', '.npmrc'},
                    'Unsealed environment or npm build override refused.')


def clean_compiled(relative):
    # Only known generated build outputs, never a checkout, dependency or user path.
    require(relative in {'web/dist', 'web/tsconfig.tsbuildinfo', 'agent-runtime/dist'}, 'Unapproved build cleanup path.')
    path = no_links(APP / relative)
    require(APP.resolve() in path.resolve().parents, 'Build cleanup must remain within app.')
    if path.is_dir():
        shutil.rmtree(path)
    elif path.exists():
        require(path.is_file(), 'Special generated output refused.')
        path.unlink()


def copy_public_tree(source, destination):
    # Runtime has a distinct allowlist in its own packager; Web uses copy_web.
    source = Path(source)
    require(source.is_dir() and not source.is_symlink(), 'Compiled component directory missing.')
    for path in sorted(source.rglob('*')):
        mode = path.lstat().st_mode
        require(not stat.S_ISLNK(mode), 'Compiled component symlink refused.')
        if stat.S_ISDIR(mode):
            continue
        require(stat.S_ISREG(mode), 'Special compiled component refused.')
        relative = safe_name(path.relative_to(source).as_posix())
        require(not path.name.startswith('.env') and path.suffix.lower() not in ('.key', '.pem', '.pfx', '.jks', '.keystore'), 'Private compiled input refused.')
        target = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as output:
            output.write(path.read_bytes())


def copy_release_tools(destination):
    destination = Path(destination)
    destination.mkdir()
    for name in RELEASE_TOOLS:
        shutil.copyfile(APP / 'deploy/release' / name, destination / name)


def runtime_packager():
    specification = importlib.util.spec_from_file_location('production_runtime_packaging', APP / 'scripts/build_native_runtime_release.py')
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    return module


def skill_binding(packager, skill_releases, trust_policy, trust_sha256):
    selected = packager.skill_release_inputs(APP, skill_releases, trust_policy, trust_sha256)
    return {'approved': sorted([summary for _, _, summary in selected], key=lambda row: row['skill_id']),
            'trust_policy_sha256': trust_sha256}


def check_binaries(package):
    for name in COMPONENTS[:3]:
        with (package / 'bin' / name).open('rb') as source:
            raw = source.read(20)
        require(raw[:5] == b'\x7fELF\x02' and raw[18:20] == b'\x3e\x00', 'Unexpected native server architecture.')


def plan_userconfig():
    # npm rejects the same config path for user/global; use sealed empty source.
    path = no_links(APP / 'scripts/npm-plan-empty183')
    require(path.is_file() and stat.S_ISREG(path.lstat().st_mode) and path.stat().st_size == 0,
            'Readonly planning requires the controlled empty npm configuration source.')
    return path


def plan_reuse(prior, pin, profile=PROFILE):
    """Read current inputs and one pinned prior; never stage or compile a release."""
    require(profile == PROFILE, 'Unsupported release profile.')
    reject_build_overrides()
    source = inputs()
    go, npm = native_tool('go'), native_tool('npm')
    versions = tool_versions(go, npm, plan_userconfig())
    bytecode = sys.dont_write_bytecode
    try:
        sys.dont_write_bytecode = True
        packager = runtime_packager()
    finally:
        sys.dont_write_bytecode = bytecode
    runtime_inputs = runtime_dependency_inputs(APP, packager)
    skills = {'approved': [], 'trust_policy_sha256': None}
    bindings = current_bindings(source, versions, profile, skills, runtime_inputs)
    plan = plan_components(prior, pin, bindings, source=source, tools=versions)
    require(inputs() == source, 'Build inputs changed during planning.')
    require(tool_versions(go, npm, plan_userconfig()) == versions, 'Build tools changed during planning.')
    require(runtime_dependency_inputs(APP, packager) == runtime_inputs, 'Installed runtime dependencies changed during planning.')
    return plan


def build(output, skill_releases=(), trust_policy=None, trust_sha256=None,
          reuse_components=None, reuse_components_sha256=None, profile=PROFILE, *, reuse_matching_components=None):
    require(profile == PROFILE, 'Unsupported release profile.')
    require(reuse_components is None or reuse_matching_components is None, 'Choose strict or matching component reuse, not both.')
    prior = reuse_components if reuse_components is not None else reuse_matching_components
    require((prior is None) == (reuse_components_sha256 is None), 'Reuse requires an exact prior directory and receipt SHA-256.')
    if prior is not None:
        require(not skill_releases and trust_policy is None and trust_sha256 is None, 'Published Skill overlays require a fresh verified build.')
    output = Path(output).absolute()
    require(not output.exists() and not output.is_symlink() and (APP / '.local').resolve() in output.resolve().parents, 'Use a new output directory within app/.local.')
    no_links(output)
    output.mkdir(parents=True, mode=0o700)
    source = inputs()
    source_sha = digest(canonical(source))
    (output / 'source-before.json').write_bytes(canonical(source))
    with zipfile.ZipFile(output / 'source-before.zip', 'x', zipfile.ZIP_DEFLATED) as saved:
        for row in source:
            saved.write(ROOT / row['path'], row['path'])
    base_commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip()
    dirty = bool(subprocess.check_output(['git', 'status', '--porcelain', '--untracked-files=all'], cwd=ROOT))
    package, logs = output / 'package', output / 'private-logs'
    package.mkdir()
    logs.mkdir(mode=0o700)
    (logs / 'npm-userconfig').write_bytes(b'')
    commands = []
    reject_build_overrides()
    go, npm = native_tool('go'), native_tool('npm')
    versions = tool_versions(go, npm, logs / 'npm-userconfig')
    packager = runtime_packager()
    runtime_inputs = runtime_dependency_inputs(APP, packager)
    # Reuse of published overlays would also need the current trusted compiled
    # verifier. This minimal source-bound assembly deliberately refuses that mode.
    if prior is not None:
        skill_inputs = {'approved': [], 'trust_policy_sha256': None}
    else:
        skill_inputs = None
    bindings = current_bindings(source, versions, profile, skill_inputs, runtime_inputs)
    prior_receipt, matching_plan = None, None
    reused_components = set()
    if reuse_components is not None:
        prior_receipt = load_reusable(reuse_components, reuse_components_sha256, bindings)
        require(runtime_dependency_inputs(APP, packager) == runtime_inputs, 'Installed runtime dependencies drifted before reuse.')
        copy_reusable(reuse_components, package, prior_receipt)
        runtime = read_json((package / 'metadata/runtime.json').read_bytes())
        static = read_json((package / 'metadata/static-assets.json').read_bytes())
        verify_static_manifest(package / 'web', static, profile)
        reused_components = set(COMPONENTS)
    elif reuse_matching_components is not None:
        matching_plan = plan_components(prior, reuse_components_sha256, bindings, source=source, tools=versions)
        prior_receipt = load_prior_components(prior, reuse_components_sha256)
        # The displayed plan is never authority. Refresh every bound input, then
        # recompute independently against the whole pinned prior before any copy.
        reject_build_overrides()
        refreshed_source = inputs()
        refreshed_versions = tool_versions(go, npm, logs / 'npm-userconfig')
        refreshed_runtime = runtime_dependency_inputs(APP, packager)
        refreshed_bindings = current_bindings(refreshed_source, refreshed_versions, profile, skill_inputs, refreshed_runtime)
        require(refreshed_source == source and refreshed_versions == versions and refreshed_runtime == runtime_inputs,
                'Current inputs, tools or runtime dependencies drifted before matching reuse.')
        require(plan_components(prior, reuse_components_sha256, refreshed_bindings,
                                source=refreshed_source, tools=refreshed_versions) == matching_plan,
                'Matching component plan drifted before assembly.')
        selected = [row['component'] for row in matching_plan['components'] if row['disposition'] == 'reuse']
        copy_matching(prior, package, prior_receipt, selected)
        reused_components = set(selected)
        fresh_components = set(COMPONENTS) - reused_components
        (package / 'bin').mkdir(exist_ok=True)
        (package / 'metadata').mkdir(exist_ok=True)
        for name in COMPONENTS[:3]:
            if name in fresh_components:
                commands.append(command([go, 'build', '-trimpath', '-buildvcs=false', '-mod=readonly', '-o', str(package / 'bin' / name), './cmd/' + name],
                                        APP / 'backend', logs / (name + '.log'), FLAGS[name]['env']))
        if 'web' in fresh_components:
            for relative in FLAGS['web']['clean']:
                clean_compiled(relative)
            commands.append(command([npm, 'run', 'build:web'], APP, logs / 'web.log'))
            static = copy_web(APP / 'web/dist', package / 'web', profile)
            (package / 'metadata/static-assets.json').write_bytes(canonical(static))
        else:
            static = read_json((package / 'metadata/static-assets.json').read_bytes())
            verify_static_manifest(package / 'web', static, profile)
        if 'runtime' in fresh_components:
            for relative in FLAGS['runtime']['clean']:
                clean_compiled(relative)
            commands.append(command([npm, 'run', 'build:runtime'], APP, logs / 'runtime.log'))
            selected_skills = skill_binding(packager, skill_releases, trust_policy, trust_sha256)
            require(selected_skills == skill_inputs, 'Matching reuse requires the original empty approved Skill set.')
            require(current_bindings(source, versions, profile, selected_skills, runtime_inputs) == bindings,
                    'Current component bindings changed after Skill selection.')
            runtime = packager.create_release(output / 'runtime-input', skill_releases=skill_releases,
                                              trust_policy=trust_policy, trust_sha256=trust_sha256)
            copy_public_tree(output / 'runtime-input', package / 'runtime')
            (package / 'metadata/runtime.json').write_bytes(canonical({key: value for key, value in runtime.items() if key != 'created_at'}))
        else:
            runtime = read_json((package / 'metadata/runtime.json').read_bytes())
    else:
        (package / 'bin').mkdir()
        for name in COMPONENTS[:3]:
            commands.append(command([go, 'build', '-trimpath', '-buildvcs=false', '-mod=readonly', '-o', str(package / 'bin' / name), './cmd/' + name],
                                    APP / 'backend', logs / (name + '.log'), FLAGS[name]['env']))
        for name in ('web', 'runtime'):
            for relative in FLAGS[name]['clean']:
                clean_compiled(relative)
            commands.append(command([npm, 'run', 'build:' + name], APP, logs / (name + '.log')))
        static = copy_web(APP / 'web/dist', package / 'web', profile)
        # Inspect external approvals only with this build's freshly compiled verifier.
        skill_inputs = skill_binding(packager, skill_releases, trust_policy, trust_sha256)
        bindings = current_bindings(source, versions, profile, skill_inputs, runtime_inputs)
        runtime = packager.create_release(output / 'runtime-input', skill_releases=skill_releases,
                                          trust_policy=trust_policy, trust_sha256=trust_sha256)
        copy_public_tree(output / 'runtime-input', package / 'runtime')
        (package / 'metadata').mkdir()
        # Normalize ancillary packaging clock; artifact identity is byte/content based.
        (package / 'metadata/runtime.json').write_bytes(canonical({key: value for key, value in runtime.items() if key != 'created_at'}))
        (package / 'metadata/static-assets.json').write_bytes(canonical(static))
    require(runtime_dependency_inputs(APP, packager) == runtime_inputs, 'Installed runtime dependencies changed during packaging.')
    packaged_dependencies = [{'path': row['path'].removeprefix('runtime/'), 'bytes': row['bytes'], 'sha256': row['sha256']}
                             for row in inventory(package) if row['path'].startswith('runtime/') and '/node_modules/' in row['path']]
    require(packaged_dependencies == runtime_inputs['files'], 'Packaged runtime dependency bytes differ from current inputs.')
    check_binaries(package)
    metadata = package / 'metadata'
    (metadata / 'source-inputs.json').write_bytes(canonical(source))
    components = seal_components(package, bindings)
    (metadata / 'component-inputs.json').write_bytes(canonical(components))
    copy_release_tools(metadata / 'release-tools')
    (metadata / 'nginx.conf.template').write_text(nginx_site('case.example.invalid'), encoding='utf-8', newline='\n')
    units = package / 'systemd'
    units.mkdir()
    for name in SERVICES:
        (units / unit(name)).write_text(render(name), encoding='utf-8', newline='\n')
    for name, subcommand in [('agent-native-launch', 'launch'), ('agent-native-probe', 'probe')]:
        (package / 'bin' / name).write_text('#!/bin/sh\nexec /opt/copypaste/current/bin/agent-native ' + subcommand +
            ' --socket /var/lib/copypaste/agent-native/control.sock "$@"\n', encoding='utf-8', newline='\n')
    schema = [{'name': path.name, 'sha256': file_sha(path)} for path in sorted((APP / 'backend/migrations').glob('*.sql'))]
    manifest = {'format': 1, 'target': 'linux-amd64', 'source': {'base_commit': base_commit, 'inputs_sha256': source_sha, 'working_tree_dirty': dirty},
                'schema': schema, 'files': inventory(package)}
    (package / 'release.json').write_bytes(canonical(manifest))
    require(inputs() == source, 'Build inputs changed during packaging; do not publish this attempt.')
    require(runtime_dependency_inputs(APP, packager) == runtime_inputs, 'Installed runtime dependencies changed before sealing.')
    require(tool_versions(go, npm, logs / 'npm-userconfig') == versions, 'Build tools changed during packaging; do not publish this attempt.')
    archive = output / 'copypaste-linux-amd64.tar.gz'
    receipt = write_archive(package, archive)
    component_receipt = sealed_receipt(package, source, bindings, receipt['manifest_sha256'])
    (output / RECEIPT).write_bytes(canonical(component_receipt))
    report = {'passed': True, 'created_at': datetime.now(timezone.utc).isoformat(), **receipt,
              'archive': archive.relative_to(ROOT).as_posix(), 'source': manifest['source'], 'source_files': source,
              'files': len(manifest['files']), 'bytes': sum(row['bytes'] for row in manifest['files']), 'migrations': len(schema),
              'commands': commands, 'all_skills_remain_draft': runtime['all_skills_remain_draft'],
              'tool_versions': versions, 'profile': profile, 'static_assets': static,
              'component_receipt': (output / RECEIPT).relative_to(ROOT).as_posix(),
              'component_receipt_sha256': file_sha(output / RECEIPT),
              'component_builds': [{'component': row['component'], 'key': row['key'], 'status': 'reused' if row['component'] in reused_components else 'fresh',
                                    'compiled_this_attempt': row['component'] not in reused_components} for row in bindings],
              'reuse': None if prior_receipt is None else {'receipt_sha256': reuse_components_sha256,
                        'package_manifest_sha256': prior_receipt['package_manifest_sha256'], 'checksums_verified': True},
              'private_source_archive': (output / 'source-before.zip').relative_to(ROOT).as_posix(),
              'source_archive_sha256': file_sha(output / 'source-before.zip'),
              'linux_executed': False, 'systemd_executed': False, 'deployed': False, 'production_ready': False}
    if matching_plan is not None:
        report['matching_plan'] = matching_plan
    (output / 'build.json').write_bytes(canonical(report))
    (output / 'manifest.sha256').write_text(receipt['manifest_sha256'] + '\n', encoding='ascii')
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--profile', choices=(PROFILE,), default=PROFILE)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--reuse-components', type=Path, help='Prior build directory; all five current component keys must match.')
    modes.add_argument('--reuse-matching-components', type=Path, help='Copy exact matching components and compile only changed leaves.')
    modes.add_argument('--plan-components', type=Path, help='Read-only matching plan for one pinned prior build; no output directory.')
    parser.add_argument('--reuse-components-sha256', help='Independently retained SHA-256 of the prior components.json receipt.')
    parser.add_argument('--skill-release', type=Path, action='append', default=[])
    parser.add_argument('--skill-release-sha256', action='append', default=[])
    parser.add_argument('--skill-trust-policy', type=Path)
    parser.add_argument('--skill-trust-sha256')
    args = parser.parse_args(argv)
    require(len(args.skill_release) == len(args.skill_release_sha256), 'Each explicit Skill artifact requires its independently supplied release digest.')
    prior = next((value for value in (args.reuse_components, args.reuse_matching_components, args.plan_components) if value is not None), None)
    require((prior is None) == (args.reuse_components_sha256 is None), 'Reuse requires an exact prior directory and receipt SHA-256.')
    if prior is not None:
        require(not args.skill_release and args.skill_trust_policy is None and args.skill_trust_sha256 is None,
                'Published Skill overlays require a fresh verified build.')
    if args.plan_components is not None:
        require(args.output is None, 'Read-only component planning forbids an output directory.')
        plan = plan_reuse(args.plan_components, args.reuse_components_sha256, args.profile)
        print(json.dumps(plan))
        return plan
    require(args.output is not None, 'An output directory is required for a build.')
    matching = {} if args.reuse_matching_components is None else {'reuse_matching_components': args.reuse_matching_components}
    report = build(args.output, list(zip(args.skill_release, args.skill_release_sha256)),
                   args.skill_trust_policy, args.skill_trust_sha256,
                   args.reuse_components, args.reuse_components_sha256, args.profile, **matching)
    print(json.dumps({key: report[key] for key in ('passed', 'release_id', 'manifest_sha256', 'files', 'migrations', 'production_ready')}))
    return report


if __name__ == '__main__':
    main()
