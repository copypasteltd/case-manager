"""Run explicitly sealed increment169 consumer batches on native Windows/Linux.

This runner never contacts production or invokes virtualization. Native tests use
a new owned loopback PostgreSQL18 cluster and retain failure/cleanup evidence.
"""
from __future__ import annotations
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import subprocess
import sys
import time
from urllib.parse import quote
from development_wave import Wave, APP, ROOT, sha, write_once

def environment():
    allowed={'PATH','PATHEXT','SYSTEMROOT','WINDIR','HOME','USERPROFILE','TEMP','TMP','LANG','LC_ALL','SSL_CERT_FILE','SSL_CERT_DIR','HTTPS_PROXY','HTTP_PROXY','NO_PROXY','GOPROXY','GOMODCACHE','GOCACHE','GOTOOLCHAIN','NPM_CONFIG_CACHE'}
    env={k:v for k,v in os.environ.items() if k.upper() in allowed}
    node=APP/'.tools/node-v22.23.4-win-x64'
    go=APP/'.tools/go/bin'
    if os.name=='nt': env['PATH']=str(node)+os.pathsep+str(go)+os.pathsep+env.get('PATH','')
    env.setdefault('GOMODCACHE',str(APP/'.local/go-mod-cache'))
    env.setdefault('GOCACHE',str(APP/'.local/go-build-cache'))
    env.setdefault('GOPROXY','https://goproxy.cn,https://proxy.golang.org,direct')
    env.setdefault('GOTOOLCHAIN','local')
    env.update(CI='true',TARO_CHECK_UPDATE='false',CP_MOBILE_BUILD_PROFILE='local',CP_MOBILE_API_ORIGIN='http://127.0.0.1:18080',PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1')
    return env

def node_npm(env):
    node=shutil.which('node',path=env.get('PATH'))
    if not node: raise ValueError('Declared native Node22 is required')
    version=subprocess.check_output([node,'--version'],env=env).decode().strip()
    # Accept22.15+, never inherit the host Node20/24 for builds.
    parts=version.removeprefix('v').split('.')
    if len(parts)!=3 or not all(p.isdigit() for p in parts) or parts[0]!='22' or int(parts[1])<15:
        raise ValueError('Use Node >=22.15 and <23')
    npm=Path(node).parent/'node_modules/npm/bin/npm-cli.js' if os.name=='nt' else Path(node).parent.parent/'lib/node_modules/npm/bin/npm-cli.js'
    if not npm.is_file(): raise ValueError('Pinned Node distribution must include npm')
    return [node,str(npm)]

def native_go(env):
    local=APP/".tools/go/bin"/("go.exe" if os.name=="nt" else "go")
    command=str(local) if local.is_file() else shutil.which("go",path=env.get("PATH"))
    if not command: raise ValueError("Install the declared native Go toolchain first")
    return command

def native_cluster(directory, pg_bin, env):
    if sys.platform!='linux' or os.geteuid()==0: raise ValueError('Native PG batch requires non-root Linux; no fallback')
    pg_bin=Path(pg_bin).resolve(strict=True)
    version=subprocess.check_output([str(pg_bin/'postgres'),'--version'],env=env).decode()
    if not re.search(r'PostgreSQL\) 18[.]',version): raise ValueError('Native PostgreSQL18 fixture required')
    data=directory/'postgres-data'; pw=directory/'init-password'; log=directory/'postgres.log'
    password=secrets.token_hex(32); app_password=secrets.token_hex(32)
    pw.write_text(password+'\n',encoding='ascii');pw.chmod(0o600)
    with socket.socket() as probe: probe.bind(('127.0.0.1',0));port=probe.getsockname()[1]
    owner={'pg_bin':str(pg_bin),'data':str(data),'port':port}
    write_once(directory/'cluster-owner.json',owner)
    def run(args,label,extra=None,stdin=None):
        with (directory/(label+'.log')).open('xb') as output:
            result=subprocess.run(list(map(str,args)),env={**env,**(extra or {})},input=stdin,stdout=output,stderr=subprocess.STDOUT)
        if result.returncode: raise ValueError('Native fixture step failed: '+label)
    try:
        run([pg_bin/'initdb','-D',data,'-U','postgres','--auth-host=scram-sha-256','--auth-local=scram-sha-256','--pwfile='+str(pw),'--encoding=UTF8','--no-locale'],'initdb')
        run([pg_bin/'pg_ctl','start','-D',data,'-w','-t','60','-l',log,'-o',f'-h 127.0.0.1 -p {port} -k "" -c fsync=on -c synchronous_commit=on -c full_page_writes=on'],'pg-start')
        admin=f'postgresql://postgres:{quote(password)}@127.0.0.1:{port}/postgres?sslmode=disable'
        run([pg_bin/'psql','-h','127.0.0.1','-p',str(port),'-U','postgres','-d','postgres','-X','-w','--set=ON_ERROR_STOP=1'],'app-role',{'PGPASSWORD':password},("CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD '"+app_password+"';\n").encode())
        return {'CP_ENV':'test','CP_TEST_ADMIN_URL':admin,'CP_DATABASE_URL':f'postgresql://copypaste_app:{quote(app_password)}@127.0.0.1:{port}/postgres?sslmode=disable','CP_CURSOR_KEY':secrets.token_hex(32),'CP_MFA_KEY':base64.b64encode(secrets.token_bytes(32)).decode(),'CP_PUBLIC_ORIGIN':'http://127.0.0.1:8080','CP_HTTP_ADDR':'127.0.0.1:8080'}
    finally:
        pw.unlink(missing_ok=True)

def cleanup_cluster(directory, env):
    owner=directory/'cluster-owner.json'
    if not owner.exists(): return {'started':False,'stopped':True}
    value=json.loads(owner.read_text());data=Path(value['data']);pg=Path(value['pg_bin'])
    if data.resolve()!=(directory/'postgres-data').resolve() or data.is_symlink(): raise ValueError('Unrelated fixture directory refused')
    status=subprocess.run([str(pg/'pg_ctl'),'status','-D',str(data)],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    if status.returncode==0:
        pid=int((data/'postmaster.pid').read_text().splitlines()[0])
        if Path('/proc/'+str(pid)+'/exe').resolve()!=(pg/'postgres').resolve(): raise ValueError('Unrelated native process refused')
        result=subprocess.run([str(pg/'pg_ctl'),'stop','-D',str(data),'-m','fast','-w','-t','60'],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        if result.returncode: raise ValueError('Owned test cluster cleanup failed')
    elif status.returncode!=3: raise ValueError('Could not establish owned cluster state')
    return {'started':True,'stopped':True,'production_database_used':False}

def execute(phase, attempt, pg_bin=None, select=''):
    wave=Wave(169);plan=wave.plan();frozen=json.loads((wave.evidence/f'freeze-code-{attempt}.json').read_text())
    before=wave.binding(wave.sources())
    if frozen['source_file_sha256']!=before or frozen['tests_executed']: raise ValueError('Seal the entire unchanged wave first')
    destination=wave.evidence/f'{phase}-{attempt}.json'
    if destination.exists(): raise ValueError('Existing batch result refused; preserve it')
    private=wave.private/(phase+'-'+attempt)
    env=environment();python=sys.executable
    # Resolve npm inside the recorded preflight, after validating named steps.
    npm=['<native-node>', '<native-npm>']
    commands={
      'clients':[('typecheck',npm+['run','typecheck']),('web-tests',npm+['run','test','--workspace','@copypaste/web']),('mobile-tests',npm+['run','test','--workspace','@copypaste/mobile']),('initialization-client-tests',npm+['run','test:project-initialization','--workspace','@copypaste/mobile']),('web-build',npm+['run','build:web']),('weapp-build',npm+['run','build:weapp']),('douyin-build',npm+['run','build:tt'])],
      'runtime':[('runtime-tests',npm+['run','test','--workspace','@copypaste/agent-runtime']),('skill-packaging-tests',[python,'-B','scripts/skill_release_packaging_test.py'])],
      'release':[('wave-tests',[python,'-B','-m','unittest','discover','-s','scripts','-p','test_development_wave.py','-v']),('batch-runner-tests',[python,'-B','-m','unittest','discover','-s','scripts','-p','test_gap_closure_batch.py','-v']),('release-tests',[python,'-B','-m','unittest','discover','-s','deploy/release','-p','test_*.py','-v']),('bootstrap-tests',[python,'-B','-m','unittest','discover','-s','deploy/bootstrap','-p','test_*.py','-v'])],
      'native-unit':[('native-unit-tests',['go','test','./internal/project','./internal/files','./internal/storageconfig','-p=1','-count=1','-timeout=10m','-json','-run','TestTemplateFilesLegacyDigestAndBounds|TestTemplateFileJobFixedInput|TestProjectTemplateWriterSeparateCredentials'])],
      'native':[('native-tests',['go','test','./internal/project','./internal/files','./internal/storageconfig','./internal/httpapi','./migrations','-p=1','-count=1','-timeout=30m','-json','-run',plan['validation']['native_selector']])]
    }[phase]
    selected=set(select.split(',')) if select else {name for name,_ in commands}
    if not selected or not selected<={name for name,_ in commands}: raise ValueError('Unknown batch step selected')
    private.mkdir(parents=True,exist_ok=False,mode=0o700)
    if os.name!='nt': private.chmod(0o700)
    records=[];started=datetime.now(timezone.utc).isoformat();cleanup={'started':False,'stopped':True}
    caught=None;cleanup_error=None;tests_started=False
    try:
        actual_npm=node_npm(env)
        commands=[(name, actual_npm+command[2:] if command[:2]==npm else command) for name,command in commands]
        if phase in ("native","native-unit"):
            commands=[(name,[native_go(env),*command[1:]]) for name,command in commands]
        if phase=='native': env.update(native_cluster(private,pg_bin,env))
        for name,command in commands:
            if name not in selected: continue
            log=private/(name+'.log');begin=time.monotonic()
            descriptor=os.open(log,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(descriptor,'wb') as handle:
                process=subprocess.Popen(command,cwd=APP/'backend' if phase in ('native','native-unit') else APP,env=env,stdout=handle,stderr=subprocess.STDOUT)
                tests_started=True
                process.wait()
            row={'step':name,'exit_code':process.returncode,'passed':process.returncode==0,'elapsed_seconds':round(time.monotonic()-begin,3),'log_sha256':sha(log),'private_log':str(log.relative_to(ROOT))}
            records.append(row)
            if phase in ('native','native-unit'):
                try:
                    events=[json.loads(line) for line in log.read_text(encoding='utf-8').splitlines() if line.startswith('{')]
                    results=[e for e in events if e.get('Test') and e.get('Action') in ('pass','fail','skip')]
                    row['test_results']=results;row['passed']=row['passed'] and bool(results) and all(e['Action']=='pass' for e in results)
                except (ValueError,UnicodeError) as parse_error:
                    row['passed']=False;row['result_parse_error_type']=type(parse_error).__name__
            print(json.dumps({k:v for k,v in row.items() if k!='test_results'}),flush=True)
    except BaseException as error:
        caught=error
    finally:
        if phase=='native':
            try: cleanup=cleanup_cluster(private,env)
            except BaseException as error:
                cleanup_error=error
                cleanup={'started':(private/'cluster-owner.json').exists(),'stopped':False,'error_type':type(error).__name__}
    same=before==wave.binding(wave.sources())
    report={'increment':169,'phase':phase,'attempt':attempt,'started_at':started,'steps':records,'source_unchanged':same,'source_sha256':wave.digest(before),'freeze_record_sha256':sha(wave.evidence/f'freeze-code-{attempt}.json'),'passed':bool(records) and all(r['passed'] for r in records) and same and caught is None and cleanup_error is None,'tests_executed':tests_started,'native_cleanup':cleanup,'formal_acceptance':False,'production_ready':False,'virtualization_used':False,'real_external_integrations_executed':False}
    if caught: report['runner_error_type']=type(caught).__name__
    write_once(destination,report)
    if caught: raise caught
    if cleanup_error: raise cleanup_error
    return 0 if report['passed'] else 1

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['clients','runtime','release','native-unit','native']);p.add_argument('--attempt',default='initial');p.add_argument('--pg-bin',type=Path);p.add_argument('--steps',default='');a=p.parse_args()
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,63}',a.attempt): raise SystemExit('Unsafe attempt')
    raise SystemExit(execute(a.phase,a.attempt,a.pg_bin,a.steps))
