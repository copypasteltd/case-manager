#!/usr/bin/env bash
set -euo pipefail
/usr/bin/python3 -I -B - <<'PY'
from pathlib import Path
import json,hashlib,subprocess,time,os,zipfile
R=Path("/home/carzygod/case-manager-checks/182-source-repair1");A=R/"app";E=R/"182-native-client-builds-repair1";E.mkdir(exist_ok=False);f=json.loads(Path("/home/carzygod/case-manager-build/freeze182-repair1.json").read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def pin():return all(sha(R/p)==h for p,h in f["source_file_sha256"].items())
assert pin();node=Path("/opt/copypaste/tools/node-v22.23.4-linux-x64/bin/node");npm=(node.parent/"../lib/node_modules/npm/bin/npm-cli.js").resolve();env={"PATH":str(node.parent)+":/usr/bin:/bin","HOME":str(Path.home()),"CI":"true","TZ":"UTC","npm_config_offline":"true","npm_config_audit":"false","npm_config_fund":"false","npm_config_update_notifier":"false","CP_MOBILE_BUILD_PROFILE":"local","CP_MOBILE_API_ORIGIN":"http://127.0.0.1:18480"};rows=[]
for name,command,target in(("weapp-build","build:weapp","weapp"),("douyin-build","build:tt","tt")):
 log=E/(name+".log");start=time.monotonic();timedout=False
 with log.open("xb")as out:
  try:r=subprocess.run([str(node),str(npm),"run",command],cwd=A,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,timeout=240);code=r.returncode
  except subprocess.TimeoutExpired:code=None;timedout=True
 files=[];dist=A/"mobile/dist"/target
 if code==0:
  assert dist.is_dir()
  for p in sorted(dist.rglob("*")):
   if p.is_file():assert not p.is_symlink();files.append({"path":p.relative_to(dist).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
  archive=E/(target+"-182-repair1.zip")
  with zipfile.ZipFile(archive,"x",zipfile.ZIP_DEFLATED)as z:
   for row in files:z.write(dist/row["path"],row["path"])
 row={"step":name,"passed":code==0 and pin(),"exit_code":code,"timed_out":timedout,"elapsed_seconds":round(time.monotonic()-start,3),"source_sha256":f["source_sha256"],"source_unchanged":pin(),"raw_log_sha256":sha(log),"raw_log":log.read_text(encoding="utf-8",errors="replace"),"local_build_profile":"loopback-local","production_touched":False,"files":files}
 if code==0:row.update(archive=str(archive),archive_sha256=sha(archive),archive_bytes=archive.stat().st_size)
 rows.append(row)
value={"increment":182,"source_attempt":"repair1","source_sha256":f["source_sha256"],"source_unchanged":pin(),"native_linux":True,"uid":os.getuid(),"node_version":subprocess.check_output([str(node),"--version"],text=True).strip(),"passed":all(x["passed"]for x in rows),"steps":rows,"production_touched":False,"existing_permissions_changed":False,"AndroidJS_APK_rebuilt":False,"real_platform_acceptance":False}
(E/"result.json").write_text(json.dumps(value,indent=2)+chr(10));print(json.dumps(value))
PY
