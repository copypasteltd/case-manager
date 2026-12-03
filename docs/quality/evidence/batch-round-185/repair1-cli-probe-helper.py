"""Actual185readonly CLI probes after the whole source wave is sealed."""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys,tempfile,time
R=Path(__file__).resolve().parents[1]/"case-manager";E=R/"docs/quality/evidence/batch-round-185";sys.path.insert(0,str(R/"app/scripts"));from development_wave import Wave,sha,write_once
w=Wave(185);w.plan();fp=E/"freeze-code-repair1.json";f=json.loads(fp.read_text(encoding="utf-8"));assert f["source_file_sha256"]==w.binding(w.sources());P=w.private/"readonly-probes-repair1";P.mkdir(parents=True,exist_ok=False);rows=[]
python=sys.executable;core=R/"app/scripts/ci_impact185.py";wave=R/"app/scripts/development_wave.py";env={k:v for k,v in os.environ.items()if k.upper()in {"PATH","PATHEXT","SYSTEMROOT","WINDIR","HOME","USERPROFILE","TEMP","TMP","LANG","LC_ALL"}};env["PYTHONUTF8"]="1";assert "PYTHONDONTWRITEBYTECODE"not in env
def inspect():
 files={}
 for base in (R/"app/scripts",P):
  for p in base.rglob("*"):
   if p.is_file():files[p.relative_to(R).as_posix()]=sha(p)
 return files
def call(name,before,after,mode="affected",current=False,badpin=False):
 cmd=[python,str(wave),"--increment","185","impact"]if current else[python,str(core)]
 cmd += ["--before",str(before),"--before-sha256",("0"*64 if badpin else sha(before)),"--after",str(after),"--after-sha256",sha(after),("--impact-mode"if current else"--mode"),mode]
 original=inspect();start=time.monotonic();child=subprocess.run(cmd,cwd=R,env=env,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=120);same=inspect()==original;assert same,"readonlyCLIwrotefile"
 if badpin:
  assert child.returncode==2 and not child.stdout and child.stderr and b"private"not in child.stderr;value=None
 else:
  assert child.returncode==0,(name,child.returncode,child.stderr.decode("utf-8","replace"));value=json.loads(child.stdout);assert not value["tests_executed"]and not value["builds_executed"]and not value["automatic_reuse"]and not value["native_proof"];digest=value.pop("plan_sha256");assert hashlib.sha256(json.dumps(value,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()==digest;value["plan_sha256"]=digest
  write_once(E/("185-plan-"+name+".json"),value)
 row={"name":name,"exit_code":child.returncode,"passed":True,"mode":mode,"current_wave_entry":current,"stdout_sha256":hashlib.sha256(child.stdout).hexdigest(),"stderr_sha256":hashlib.sha256(child.stderr).hexdigest(),"elapsed_seconds":round(time.monotonic()-start,3),"source_and_cache_unchanged":same,"command_has_no_B_flag":True,"result_is_plan_not_execution_proof":True};rows.append(row);return value
b=R/"docs/quality/evidence/batch-round-184/freeze-code-initial.json";a=R/"docs/quality/evidence/batch-round-184/freeze-code-repair1.json"
v=call("184actual-six-client-files",b,a);assert len(v["changes"])==6;assert {r["id"]for r in v["catalog"]if r["required"]}=={"client-types","web-tests","web-build","mobile-tests","mobile-optimization-tests","mobile-navigation-tests","mobile-native-js-tests","mobile-home-tests","mobile-initialization-tests","weapp-build","douyin-build","android-js-build"}
v=call("185complete-current",a,fp,current=True);assert v["current_wave_verified"]and v["input_snapshots"]["after"]["source_sha256"]==f["source_sha256"]and all(r["required"]for r in v["catalog"])
call("bad-pin",a,fp,current=True,badpin=True)
v=call("same-affected",a,a);assert not v["changes"]and not any(r["required"]for r in v["catalog"])
v=call("same-full",a,a,mode="full");assert not v["changes"]and all(r["required"]for r in v["catalog"])
def synthetic(name,binding):
 value={"passed":True,"increment":185,"attempt":"synthetic-"+name,"code_wave_complete":True,"tests_executed":False,"source_file_sha256":binding,"source_sha256":Wave.digest(binding),"archive":{"file":"synthetic/not-an-archive.zip","sha256":"f"*64}};path=P/(name+".json");write_once(path,value);return path
old=synthetic("old",{"app/web/src/sample.ts":"a"*64,"app/packages/contracts/src/sample.ts":"b"*64});new=synthetic("shared",{"app/web/src/sample.ts":"a"*64,"app/packages/contracts/src/sample.ts":"c"*64});v=call("synthetic-shared-all-four",old,new);required={r["id"]for r in v["catalog"]if r["required"]};assert {"web-tests","weapp-build","douyin-build","android-js-build","runtime-tests","backend-full"}<=required
new=synthetic("deleted",{"app/packages/contracts/src/sample.ts":"b"*64});v=call("synthetic-deleted-full",old,new);assert all(r["required"]for r in v["catalog"])and v["changes"][0]["kind"]=="deleted"
new=synthetic("unknown",{"app/web/src/sample.ts":"a"*64,"app/packages/contracts/src/sample.ts":"b"*64,"unknown/new.file":"d"*64});v=call("synthetic-unknown-full",old,new);assert all(r["required"]for r in v["catalog"])
assert f["source_file_sha256"]==w.binding(w.sources());report={"increment":185,"passed":all(r["passed"]for r in rows),"source_sha256":f["source_sha256"],"source_unchanged":True,"source_freeze_sha256":sha(fp),"actual_cli_probes":rows,"probe_count":len(rows),"original184sources_preserved":True,"native_tests_executed":False,"client_tests_or_builds_executed":False,"plans_not_actual_test_proof":True,"virtualization_used":False,"production_touched":False,"formal_acceptance":False};write_once(E/"185-readonly-cli-probes-repair1.json",report);print(json.dumps({"passed":report["passed"],"actual_cli_probes":len(rows),"source_unchanged":True,"no_app_or_cache_write":True,"no_production_change":True}))
