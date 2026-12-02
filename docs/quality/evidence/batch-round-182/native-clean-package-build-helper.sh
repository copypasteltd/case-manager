#!/usr/bin/env bash
set -euo pipefail
/usr/bin/python3 -I -B - <<'PY'
from pathlib import Path
import json,hashlib,subprocess,os,time
R=Path("/home/carzygod/case-manager-checks/182-source-repair1");A=R/"app";f=json.loads(Path("/home/carzygod/case-manager-build/freeze182-repair1.json").read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert all(sha(R/p)==h for p,h in f["source_file_sha256"].items())
assert subprocess.check_output(["git","rev-parse","HEAD"],cwd=R,text=True).strip()=="a14b8996cf567a451c0853c075dc3dd36ec6caee"
cached="app/mobile/.swc/plugins/v7_linux_x86_64_0.104.8/5eae119c3ba6a4931a287e13d3900696c2e12409e15324dc3444a9e27818e172";assert sha(R/cached)=="22e359154c66c1cd91c11a0868db919838eb6217592e62a11cc0f357184e9d16";subprocess.run(["git","rm","--cached","--",cached],cwd=R,check=True,stdout=subprocess.PIPE);exclude=R/".git/info/exclude";exclude.write_text(exclude.read_text()+".swc/\n")
subprocess.run(["git","-c","user.name=Source reconstruction","-c","user.email=source-reconstruction@local.invalid","commit","-qm","Exclude generated miniapp SWC cache from exact182 source input index"],cwd=R,check=True);reconstructed=subprocess.check_output(["git","rev-parse","HEAD"],cwd=R,text=True).strip()
node=Path("/opt/copypaste/tools/node-v22.23.4-linux-x64/bin");go=Path("/opt/copypaste/tools/go/bin");out=A/".local/server-package-182-repair1-native-clean";assert not out.exists();env={"PATH":str(go)+":"+str(node)+":/usr/bin:/bin","HOME":str(Path.home()),"GOMODCACHE":"/home/carzygod/case-manager-build/verify171-repair3/module-cache","GOCACHE":str(R/"182-native-go-cache"),"GOPROXY":"off","GOSUMDB":"off","GOTOOLCHAIN":"local","GOTELEMETRY":"off","GOFLAGS":""}
log=R/"182-native-package-repair1-clean.log";start=time.monotonic()
with log.open("xb")as stream:r=subprocess.run(["/usr/bin/python3","-I","-B",str(A/"scripts/build_production_release.py"),"--output",str(out)],cwd=R,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,timeout=480)
same=all(sha(R/p)==h for p,h in f["source_file_sha256"].items());v={"increment":182,"passed":r.returncode==0 and same,"exit_code":r.returncode,"source_sha256":f["source_sha256"],"source_unchanged":same,"native_linux":True,"uid":os.getuid(),"elapsed_seconds":round(time.monotonic()-start,3),"log_sha256":sha(log),"log_preview":log.read_text(errors="replace")[-6000:],"build_receipt":str(out/"build.json"),"production_touched":False,"source_repository":"new isolated reconstruction, not upstreamGit history","upstream_base_commit":"6da7d2dfd23661ba31635882862a927f180bcf9f","reconstructed_commit":reconstructed,"prior_reconstructed_commit":"a14b8996cf567a451c0853c075dc3dd36ec6caee","generated_cache_excluded_from_index":cached,"application_source_changed":False}
(R/"182-native-package-repair1-clean-result.json").write_text(json.dumps(v,indent=2)+chr(10));print(json.dumps(v))
PY
