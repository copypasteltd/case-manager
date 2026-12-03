"""184explicit bounded affected check after exactseal; preserve each attempt, no source edits."""
from pathlib import Path
import argparse,hashlib,json,subprocess,sys,time,os
R=Path(__file__).resolve().parents[1]/"case-manager";sys.path.insert(0,str(R/"app/scripts"));from development_wave import Wave,sha,write_once;from run_gap_closure_batch import environment,node_npm
p=argparse.ArgumentParser();p.add_argument("--attempt",required=True);p.add_argument("--freeze",default="initial");p.add_argument("--step",required=True,choices=("typecheck","web-tests","web-build","weapp-build","douyin-build","mobile-tests","mobile-native-js-tests"));p.add_argument("--seconds",required=True,type=int);a=p.parse_args();assert 30<=a.seconds<=900
w=Wave(184);w.plan();fpath=w.evidence/("freeze-code-"+a.freeze+".json");f=json.loads(fpath.read_text(encoding="utf-8"));assert f["passed"]and not f["tests_executed"]and f["source_file_sha256"]==w.binding(w.sources())
out=w.private/("bounded-"+a.attempt+"-"+a.step);assert not out.exists();out.mkdir(parents=True);env=environment();npm=node_npm(env);mapping={"typecheck":["run","typecheck"],"web-tests":["run","test","--workspace","@copypaste/web"],"web-build":["run","build:web"],"weapp-build":["run","build:weapp"],"douyin-build":["run","build:tt"],"mobile-tests":["run","test","--workspace","@copypaste/mobile"],"mobile-native-js-tests":["run","test:native-js","--workspace","@copypaste/mobile"]};argv=[*npm,*mapping[a.step]];log=out/"output.log";started=time.monotonic();timedout=False;termination=None
with log.open("xb")as stream:
 child=subprocess.Popen(list(map(str,argv)),cwd=R/"app",env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt"else 0)
 try:child.wait(timeout=a.seconds)
 except subprocess.TimeoutExpired:
  timedout=True
  if os.name=="nt":
   killed=subprocess.run([str(Path(os.environ.get("SystemRoot","C:/Windows"))/"System32/taskkill.exe"),"/PID",str(child.pid),"/T","/F"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=15);termination={"exit_code":killed.returncode,"process_tree_requested":True,"output_sha256":hashlib.sha256(killed.stdout+killed.stderr).hexdigest()}
  else:child.terminate()
  try:child.wait(timeout=15)
  except subprocess.TimeoutExpired:child.kill();child.wait(timeout=10)
unchanged=f["source_file_sha256"]==w.binding(w.sources());v={"increment":184,"attempt":a.attempt,"step":a.step,"source_attempt":a.freeze,"source_sha256":f["source_sha256"],"source_freeze_sha256":sha(fpath),"source_unchanged":unchanged,"passed":not timedout and child.returncode==0 and unchanged,"exit_code":child.returncode,"timed_out":timedout,"timeout_seconds":a.seconds,"elapsed_seconds":round(time.monotonic()-started,3),"private_log":log.relative_to(R).as_posix(),"raw_log_sha256":sha(log),"owned_process_termination":termination,"production_touched":False,"virtualization_used":False,"AndroidJS_APK_rebuilt":False,"formal_acceptance":False}
write_once(w.evidence/("184-bounded-"+a.attempt+"-"+a.step+".json"),v);print(json.dumps(v),flush=True);raise SystemExit(0 if v["passed"]else 1)
