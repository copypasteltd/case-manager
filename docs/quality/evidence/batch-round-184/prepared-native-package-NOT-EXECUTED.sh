#!/usr/bin/env bash
set -euo pipefail
/usr/bin/python3 -I -B - <<'PY'
from pathlib import Path
import json,hashlib,subprocess,os,time,sys
R=Path("/home/carzygod/case-manager-checks/184-source-__ATTEMPT__");A=R/"app";f=json.loads(Path("/home/carzygod/case-manager-build/freeze184-__ATTEMPT__.json").read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert all(sha(R/p)==h for p,h in f["source_file_sha256"].items())
setup=R/"184-native-package-__ATTEMPT__";setup.mkdir(exist_ok=False);node=Path("/opt/copypaste/tools/node-v22.23.4-linux-x64/bin");go=Path("/opt/copypaste/tools/go/bin");env={"PATH":str(go)+":"+str(node)+":/usr/bin:/bin","HOME":str(Path.home()),"GOMODCACHE":"/home/carzygod/case-manager-build/verify171-repair3/module-cache","GOCACHE":"/home/carzygod/case-manager-checks/182-source-repair1/182-native-go-cache","GOPROXY":"off","GOSUMDB":"off","GOTOOLCHAIN":"local","GOTELEMETRY":"off","GOFLAGS":""}
prior=Path("/home/carzygod/case-manager-checks/183-source-repair3/app/.local/component-experiment183-repair3/baseline-fresh");pin=sha(prior/"components.json");builder=A/"scripts/build_production_release.py";out=A/".local/server-package184-__ATTEMPT__";fresh=A/".local/server-package184-__ATTEMPT__-fresh-oracle";assert not out.exists()and not fresh.exists()
with(setup/"plan.log").open("xb")as stream:planned=subprocess.run(["/usr/bin/python3","-I","-B",str(builder),"--plan-components",str(prior),"--reuse-components-sha256",pin],cwd=R,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,timeout=90)
assert planned.returncode==0,"184componentplan refused;inspect retained log";plan=json.loads((setup/"plan.log").read_text());(setup/"plan.json").write_text(json.dumps(plan,indent=2)+chr(10));assert plan["compiler_count"]==2 and [x["component"]for x in plan["components"]if x["disposition"]=="fresh"]==["web","runtime"],"Unexpected component impact; refuse automatic build"
rows=[]
for label,directory,extra in(("matching",out,["--reuse-matching-components",str(prior),"--reuse-components-sha256",pin]),("fresh-oracle",fresh,[])):
 log=setup/(label+".log");started=time.monotonic()
 with log.open("xb")as stream:run=subprocess.run(["/usr/bin/python3","-I","-B",str(builder),"--output",str(directory),*extra],cwd=R,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,timeout=240)
 row={"label":label,"passed":run.returncode==0,"exit_code":run.returncode,"elapsed_seconds":round(time.monotonic()-started,3),"log_sha256":sha(log),"log_preview":log.read_text(errors="replace")[-5000:],"build_receipt":str(directory/"build.json")};rows.append(row)
 if run.returncode:break
equal=False
if len(rows)==2 and all(x["passed"]for x in rows):
 m=json.loads((out/"build.json").read_text());b=json.loads((fresh/"build.json").read_text());equal=all(m[k]==b[k]for k in("release_id","manifest_sha256","archive_sha256","files","bytes"))and(out/"components.json").read_bytes()==(fresh/"components.json").read_bytes();assert len(m["commands"])==2 and len(b["commands"])==5 and equal
value={"increment":184,"source_attempt":"__ATTEMPT__","source_sha256":f["source_sha256"],"source_unchanged":all(sha(R/p)==h for p,h in f["source_file_sha256"].items()),"passed":len(rows)==2 and all(x["passed"]for x in rows)and equal,"native_linux":True,"uid":os.getuid(),"plan":plan,"prior183_receipt_sha256":pin,"builds":rows,"same_source_matching_and_fresh_exact_manifest_archive_components":equal,"actual_compiler_counts":[2,5]if equal else[],"production_touched":False,"existing_permissions_changed":False,"isolated_reconstructed_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=R,text=True).strip(),"upstream_base_commit":"3d5fad9cabc361173e5c9174d2c3e49c0599f167","reconstructed_commit_is_not_upstream":True}
(setup/"result.json").write_text(json.dumps(value,indent=2)+chr(10));print(json.dumps(value));raise SystemExit(0 if value["passed"]else 1)
PY
