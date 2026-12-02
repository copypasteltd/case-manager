"""Isolated native Linux source fixtures only; no production commands or credentials."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,os,stat,subprocess,sys,time,zipfile
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--sha256",required=True);p.add_argument("--output",required=True);p.add_argument("--steps",default="future,history,runner,state,wave");a=p.parse_args()
archive=Path(a.archive);assert hashlib.sha256(archive.read_bytes()).hexdigest()==a.sha256
out=Path(a.output);assert out.is_absolute()and str(out).startswith("/home/carzygod/case-manager-checks/")and not out.exists();out.mkdir(mode=0o700,parents=True)
with zipfile.ZipFile(archive)as z:
 for name in z.namelist():
  parts=PurePosixPath(name).parts;assert parts and not PurePosixPath(name).is_absolute()and all(x not in {"..",".",""}for x in parts)and name.startswith(("app/","docs/skills/","docs/development/174-batch-code-plan.json"))and not any(x in {"node_modules",".local",".tools"}for x in parts)
  path=out/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(z.read(name))
rows=[];env={k:v for k,v in os.environ.items()if k in {"PATH","HOME","LANG","LC_ALL","TMPDIR"}};env["PYTHONDONTWRITEBYTECODE"]="1"
checks=[("future",["-m","unittest","discover","-s","app/scripts","-p","test_future_attempt.py","-v"]),("history",["-m","unittest","discover","-s","app/scripts","-p","test_evidence_history.py","-v"]),("release",["-m","unittest","discover","-s","app/deploy/release","-p","test_*.py","-v"]),("bootstrap",["-m","unittest","discover","-s","app/deploy/bootstrap","-p","test_*.py","-v"]),("runner",["-m","unittest","discover","-s","app/scripts","-p","test_optimization_batch*.py","-v"]),("state",["-m","unittest","discover","-s","app/scripts","-p","test_current_state.py","-v"]),("wave",["-m","unittest","discover","-s","app/scripts","-p","test_development_wave.py","-v"])]
selected=set(a.steps.split(","));assert selected and selected<={name for name,_ in checks}
for name,args in checks:
 if name not in selected:continue
 began=time.monotonic();log=out/(name+".log")
 with log.open("xb")as stream:r=subprocess.run([sys.executable,"-B",*args],cwd=out,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,timeout=240)
 import re
 raw=log.read_text(encoding="utf-8");count=re.findall(r"Ran ([0-9]+) tests?",raw);skipped=len(re.findall(r"^.+ \.{3} skipped ",raw,re.M));row={"step":name,"exit_code":r.returncode,"passed":r.returncode==0 and bool(count),"tests":int(count[-1])if count else 0,"skipped":skipped,"elapsed_seconds":round(time.monotonic()-began,3),"log_sha256":hashlib.sha256(log.read_bytes()).hexdigest(),"log":str(log)};rows.append(row);print(json.dumps(row),flush=True)
result={"increment":174,"passed":all(x["passed"]for x in rows),"archive_sha256":a.sha256,"output":str(out),"checks":rows,"production_services_or_database_touched":False,"local_virtualization":False,"real_model_or_business_acceptance":False,"uid":os.getuid()}
(out/"result.json").write_text(json.dumps(result,indent=2)+chr(10),encoding="utf-8");print(json.dumps(result),flush=True);raise SystemExit(0 if result["passed"]else 1)
