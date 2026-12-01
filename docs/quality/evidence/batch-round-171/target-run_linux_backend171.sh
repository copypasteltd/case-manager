#!/usr/bin/env bash
set -euo pipefail
python3 -B - <<'PY'
from pathlib import Path,PurePosixPath
import os,sys,json,hashlib,subprocess,zipfile,tarfile,time
base=Path('/home/carzygod/case-manager-build');root=base/'verify171-repair3';assert not root.exists();root.mkdir(mode=0o700)
archive=base/'verification171-repair3.zip';seed=base/'go-module-seed171.tar'
assert hashlib.sha256(archive.read_bytes()).hexdigest()=='6530e35ea0e9f254d006e0b2a4738712f6971dd5b477124bea3c8f18809bbc30'
assert hashlib.sha256(seed.read_bytes()).hexdigest()=='bc35169180bf8e91e7241049ff36d1093eb5de3407a249547278ab4b575b1683'
selected={}
with zipfile.ZipFile(archive)as z:
 for member in z.infolist():
  name=PurePosixPath(member.filename);assert not name.is_absolute()and'..'not in name.parts and member.file_size<4*1024*1024
  if member.filename.startswith(('app/backend/','app/scripts/','app/deploy/')):
   p=root/member.filename;p.parent.mkdir(parents=True,exist_ok=True);raw=z.read(member);p.write_bytes(raw);selected[member.filename]=hashlib.sha256(raw).hexdigest()
cache=root/'module-cache/cache/download';cache.mkdir(parents=True)
with tarfile.open(seed)as t:
 for m in t:
  name=PurePosixPath(m.name);assert not name.is_absolute()and'..'not in name.parts and m.isreg()and m.size<20*1024*1024
  p=cache/m.name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(t.extractfile(m).read())
sys.path.insert(0,str(root/'app/scripts'));import native_ci_release as ci
private=root/'private';private.mkdir(mode=0o700);ci.PRIVATE=private;ci.ARTIFACTS=root/'artifacts';ci.ARTIFACTS.mkdir(mode=0o700)
prefix=Path('/opt/copypaste/tools/pgsql18.6-http2')
def rec(p):return {'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
extensions={}
for p in sorted((prefix/'share/extension').glob('pg_trgm*')):extensions['trgm-'+str(len(extensions))]=rec(p)
extensions['trgm-library']=rec(prefix/'lib/pg_trgm.so')
manifest={'format':1,'binaries':{n:rec(prefix/'bin'/n)for n in('postgres','initdb','pg_ctl','psql')},'libpq':rec(prefix/'lib/libpq.so.5.18'),'extensions':extensions,'loader_environment':{'LD_LIBRARY_PATH':str(prefix/'lib')},'service_identities':[{'name':'isolated-probe-user','uid':os.geteuid(),'groups':list(set(os.getgroups()+[os.getegid()]))}]}
pin=private/'toolchain.json';pin.write_bytes(ci.canonical(manifest))
selector='Test(PlatformIntegration|FinancialReportKindsLifecycleAndAuthority|FinancialReportsAndExports|Database.*|HTTPObservation.*|ConsumerLag.*|ReportKinds.*|ProjectTemplateInitialization|AgentProjectTemplateInitialization|Cursor.*|ExplicitIntranet.*)'
log=private/'native-tests.log';began=time.monotonic();error=None;code=None;cleanup=None
try:
 test_env=ci.postgres(prefix/'bin',pin)
 env={'PATH':'/opt/copypaste/tools/go/bin:/usr/bin:/bin','HOME':str(root),'LANG':'C.UTF-8','GOENV':'off','GOWORK':'off','GOTOOLCHAIN':'local','GOPROXY':'off','GOSUMDB':'off','GOTELEMETRY':'off','GOCACHE':str(root/'go-build-cache'),'GOMODCACHE':str(root/'module-cache'),'CGO_ENABLED':'0','GOMAXPROCS':'2',**test_env}
 with log.open('xb')as out:
  p=subprocess.run(['/opt/copypaste/tools/go/bin/go','test','-buildvcs=false','-mod=readonly','./internal/httpapi','./internal/platform','./internal/finance','./internal/jobqueue','-run',selector,'-count=1','-p=1','-timeout=8m','-json'],cwd=root/'app/backend',env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,timeout=540)
 code=p.returncode
except BaseException as e:error=type(e).__name__
finally:
 try:cleanup=ci.cleanup()
 except BaseException as e:cleanup={'stopped':False,'error_type':type(e).__name__}
events=[];failures=[]
if log.exists():
 for line in log.read_text(errors='replace').splitlines():
  try:v=json.loads(line)
  except ValueError:continue
  if v.get('Test')and v.get('Action')in('pass','fail','skip'):events.append(v)
  if v.get('OutputType')=='error':failures.append(v.get('Output','')[:1000])
same=all(hashlib.sha256((root/name).read_bytes()).hexdigest()==digest for name,digest in selected.items())
result={'increment':171,'source_attempt':'repair3','kind':'native-linux-exact-sealed-backend-with-isolated-pg18','source_archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'dependency_seed_sha256':hashlib.sha256(seed.read_bytes()).hexdigest(),'selected_source_files':len(selected),'source_projection_unchanged':same,'selector':selector,'packages':['./internal/httpapi','./internal/platform','./internal/finance','./internal/jobqueue'],'test_results':events,'native_cleanup':cleanup,'exit_code':code,'error_type':error,'elapsed_seconds':round(time.monotonic()-began,3),'production_database_used':False,'production_services_touched':False,'virtualization_used':False,'full_native_ci_executed':False,'log_sha256':hashlib.sha256(log.read_bytes()).hexdigest()if log.exists()else None,'failed_output':failures,'passed':code==0 and error is None and bool(events)and all(e['Action']=='pass'for e in events)and cleanup.get('stopped')is True and same}
(root/'result.json').write_bytes(ci.canonical(result));print(json.dumps(result));raise SystemExit(0 if result['passed']else 1)
PY
