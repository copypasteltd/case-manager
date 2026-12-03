"""Source-pinned selected184 recheck, no application edits or relaxed assertions."""
from pathlib import Path
import argparse,json,subprocess,time,sys
R=Path(__file__).resolve().parents[1]/"case-manager";sys.path.insert(0,str(R/"app/scripts"));from development_wave import Wave,sha,write_once;from run_gap_closure_batch import environment,node_npm
p=argparse.ArgumentParser();p.add_argument("--attempt",required=True);p.add_argument("--kind",required=True,choices=("api-deadline","runtime-Web"));a=p.parse_args();w=Wave(184);fpath=w.evidence/"freeze-code-repair1.json";f=json.loads(fpath.read_text(encoding="utf-8"));assert f["source_file_sha256"]==w.binding(w.sources());env=environment();npm=node_npm(env);private=w.private/("selected-"+a.attempt);private.mkdir(exist_ok=False);log=private/"output.log";names=["src/api-deadline.test.ts"]if a.kind=="api-deadline"else["src/runtime-readiness.test.ts","src/runtime-readiness184.render.test.tsx"]
args=[*npm,"run","test","--workspace","@copypaste/web","--",*names];start=time.monotonic()
with log.open("xb")as out:r=subprocess.run(args,cwd=R/"app",env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=subprocess.STDOUT,timeout=180)
v={"increment":184,"attempt":a.attempt,"kind":a.kind,"files":names,"exit_code":r.returncode,"passed":r.returncode==0 and f["source_file_sha256"]==w.binding(w.sources()),"source_sha256":f["source_sha256"],"source_attempt":"repair1","source_unchanged":f["source_file_sha256"]==w.binding(w.sources()),"elapsed_seconds":round(time.monotonic()-start,3),"private_log":log.relative_to(R).as_posix(),"log_sha256":sha(log),"assertions_or_global_timeout_changed":False,"production_touched":False}
write_once(w.evidence/("184-selected-"+a.attempt+".json"),v);print(json.dumps(v));raise SystemExit(0 if v["passed"]else 1)
