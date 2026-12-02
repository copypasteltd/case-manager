"""Affected-only176 HTTP fixture recheck; original full-batch evidence stays immutable."""
from pathlib import Path
import argparse,importlib.util,json,os,secrets,sys,time
p=argparse.ArgumentParser();p.add_argument("--source",required=True);p.add_argument("--freeze",required=True);p.add_argument("--freeze-sha",required=True);p.add_argument("--work",required=True);a=p.parse_args()
source=Path(a.source);runner=source/"app/scripts/performance_measurement176.py";spec=importlib.util.spec_from_file_location("p176",runner);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
m.require(sys.platform=="linux"and os.geteuid()!=0,"platform");source=m.absolute(a.source);work=m.absolute(a.work);m.validate_work(work,source);binding=m.load_freeze(source,Path(a.freeze),a.freeze_sha,runner)
paths,pins,lib=m.select_tools(Path("/opt/copypaste/tools/go/bin/go"),Path("/opt/copypaste/tools/pgsql18.6-http2"));m.verify_tools(paths,pins);os.umask(0o077);work.mkdir(mode=0o700)
for name in("private","home","tmp"):(work/name).mkdir(mode=0o700)
owner={"operation":"repair1-affected-http-fixture","data":str(work/"postgres-data"),"port":m.random_port(),"uid":os.geteuid(),"tool_hashes":pins};m.write_once(work/"owner.json",owner)
base=m.clean_environment(work,paths["go"],Path("/home/carzygod/case-manager-build/verify171-repair3/module-cache"),Path("/home/carzygod/case-manager-build/verify171-repair3/go-build-cache"),lib);run=m.Runner(source,work,paths,pins,base,owner,binding,runner);admin,app=secrets.token_hex(32),secrets.token_hex(32);run.secrets=[admin,app];pg=m.pg_environment(base,owner["port"],admin);env=m.test_environment(base,owner["port"],admin,app)
result={"increment":176,"attempt":"repair1","kind":"affected-only-HTTP-export-fixture-recheck","source_sha256":m.binding_digest(binding),"freeze_json_sha256":a.freeze_sha,"runner_sha256":m.sha(runner),"observer_sha256":m.sha(Path(__file__)),"source_unchanged":False,"tests":{},"settings":{},"formal_acceptance":False,"full_measurement_batch_repeated":False}
try:
 try:
  for tool,expected in(("go","go version go1.27.3 linux/amd64"),("postgres","postgres (PostgreSQL) 18.6")):
   row,text=run.command(tool+"-version",[str(paths[tool]),"version"if tool=="go"else"--version"],timeout=15);m.require(row["status"]=="pass"and text.strip()==expected,"tool_binding")
  pw=work/"private/init-password"
  with pw.open("xb")as stream:stream.write((admin+chr(10)).encode())
  try:
   row,_=run.command("initdb",[str(paths["initdb"]),"-D",owner["data"],"-U","postgres","--auth-local=scram-sha-256","--auth-host=scram-sha-256","--pwfile="+str(pw),"--encoding=UTF8","--locale=C"],timeout=180);m.require(row["status"]=="pass","command_failed")
  finally:pw.unlink()
  run.start("pg-start");run.sql("app-role","CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD "+chr(39)+app+chr(39)+";",pg);result["settings"]=run.snapshot("settings-initial",pg)
  run.source_check();row,output=run.command("affected-test",[str(paths["go"]),"test","./internal/httpapi","-run","^TestOptimization176ExportCacheAuthority$","-p=1","-count=1","-timeout=8m","-json"],env,timeout=540);result["tests"]=m.parse_go_outcomes(output,packages=("httpapi",));m.require_test_passes(result["tests"]);m.require(row["status"]=="pass","command_failed")
 except Exception as e:run.failed("affected-recheck",getattr(e,"code","runtime"))
finally:
 try:result["cleanup"]=run.stop("pg-final-stop")
 except Exception:result["cleanup"]={"status":"fail","pid_absent":False};run.failed("cleanup","cleanup_refused")
 try:run.source_check();m.verify_tools(paths,pins);result["source_unchanged"]=True
 except Exception as e:run.failed("final-binding",getattr(e,"code","runtime"))
 result["checks"]=run.checks;result["failures"]=[{"check":r["check"],"class":r["failure_class"]}for r in run.checks if r["status"]=="fail"];result["passed"]=not result["failures"]and result["source_unchanged"]and result["cleanup"]["pid_absent"];m.write_once(work/"result.json",result)
print(json.dumps({"passed":result["passed"],"tests":result["tests"].get("counts"),"cleanup":result["cleanup"],"failures":result["failures"],"result_sha256":m.sha(work/"result.json")}));raise SystemExit(0 if result["passed"] else 1)
