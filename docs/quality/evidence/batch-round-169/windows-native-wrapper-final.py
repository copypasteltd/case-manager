"""Run the sealed native HTTP/PG batch in an owned Windows PG18 fixture."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import os
import secrets
import socket
import subprocess
import sys
from urllib.parse import quote
ROOT=Path(__file__).resolve().parents[1]/"case-manager"
APP=ROOT/"app"
sys.path.insert(0,str(APP/"scripts"))
from development_wave import Wave, write_once, sha
from windows_native_path import native_app, release
wave=Wave(169);plan=wave.plan()
frozen=json.loads((wave.evidence/"freeze-code-repair3.json").read_text())
if frozen["source_file_sha256"]!=wave.binding(wave.sources()): raise SystemExit("Sealed sources changed")
private=wave.private/"native-windows-repair3"
private.mkdir(parents=True,exist_ok=False)
native=native_app();tools=native/".tools/pgsql/bin"
data=native/".local/batch-round-169/native-windows-repair3/postgres-data"
pw=native/".local/batch-round-169/native-windows-repair3/init-password"
password=secrets.token_hex(32);app_password=secrets.token_hex(32)
with socket.socket() as probe: probe.bind(("127.0.0.1",0));port=probe.getsockname()[1]
owner={"directory":str(data),"port":port,"pg_bin":str(tools)}
write_once(private/"cluster-owner.json",owner)
env={**os.environ,"CP_ENV":"test","CP_PUBLIC_ORIGIN":"http://127.0.0.1:8080","CP_CURSOR_KEY":secrets.token_hex(32),"GOMODCACHE":str(APP/".local/go-mod-cache"),"GOCACHE":str(APP/".local/go-build-cache"),"GOPROXY":"off","GOTOOLCHAIN":"local"}
for k in list(env):
    if k.startswith("OPENAI_") or k.startswith("CP_") and k not in ("CP_ENV","CP_PUBLIC_ORIGIN","CP_CURSOR_KEY"): env.pop(k)
flags=subprocess.CREATE_NO_WINDOW
started=False;caught=None;cleanup_error=None;steps=[]
def run(cmd,name,input=None,extra=None):
    log=private/(name+".log")
    with log.open("xb") as out:
        result=subprocess.run(list(map(str,cmd)),input=input,env={**env,**(extra or {})},cwd=APP/"backend",stdout=out,stderr=subprocess.STDOUT,creationflags=flags)
    row={"step":name,"exit_code":result.returncode,"passed":result.returncode==0,"log_sha256":sha(log)}
    steps.append(row)
    if result.returncode: raise RuntimeError("Owned native fixture step failed: "+name)
    return log
try:
    pw.write_text(password,encoding="ascii")
    run([tools/"initdb.exe","-D",data,"-U","postgres","-A","scram-sha-256","--pwfile="+str(pw),"--encoding=UTF8","--locale=C"],"initdb")
    pw.unlink()
    run([tools/"pg_ctl.exe","-D",data,"-l",data/"server.log","-o",f"-h 127.0.0.1 -p {port} -c fsync=on -c synchronous_commit=on -c full_page_writes=on","-w","-t","180","start"],"pg-start")
    started=True
    admin=f"postgresql://postgres:{quote(password)}@127.0.0.1:{port}/postgres?sslmode=disable"
    sql="CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD "+chr(39)+app_password+chr(39)+";\n"
    run([tools/"psql.exe","-h","127.0.0.1","-p",str(port),"-U","postgres","-d","postgres","-X","-w","-v","ON_ERROR_STOP=1"],"app-role",sql.encode(),{"PGPASSWORD":password})
    env.update(CP_TEST_ADMIN_URL=admin,CP_DATABASE_URL=f"postgresql://copypaste_app:{quote(app_password)}@127.0.0.1:{port}/postgres?sslmode=disable")
    selector="TestProjectTemplateInitialization/disabled_scanner"
    log=run([APP/".tools/go/bin/go.exe","test","./internal/httpapi","./migrations","-p=1","-count=1","-timeout=30m","-json","-run",selector],"native-tests")
    events=[json.loads(line) for line in log.read_text(encoding="utf-8").splitlines() if line.startswith("{")]
    results=[r for r in events if r.get("Test") and r.get("Action") in ("pass","fail","skip")]
    steps[-1]["test_results"]=results
    steps[-1]["passed"]=bool(results) and all(r["Action"]=="pass" for r in results)
except BaseException as e:
    caught=e
finally:
    pw.unlink(missing_ok=True)
    try:
        if (Path(str(data))/"postmaster.pid").exists():
            lines=(Path(str(data))/"postmaster.pid").read_text().splitlines()
            if Path(lines[1]).resolve()!=data.resolve(): raise RuntimeError("Fixture data identity mismatch; no stop")
            run([tools/"pg_ctl.exe","-D",data,"-m","fast","-w","-t","180","stop"],"pg-stop")
        cleanup={"started":started,"stopped":not (data/"postmaster.pid").exists(),"production_database_used":False}
        release()
    except BaseException as e:
        cleanup_error=e;cleanup={"started":started,"stopped":False,"error_type":type(e).__name__}
same=frozen["source_file_sha256"]==wave.binding(wave.sources())
report={"increment":169,"phase":"native-windows","attempt":"repair3","steps":steps,"passed":caught is None and cleanup_error is None and same and all(s["passed"] for s in steps),"source_unchanged":same,"source_sha256":frozen["source_sha256"],"native_cleanup":cleanup,"tests_executed":any(s["step"]=="native-tests" for s in steps),"formal_acceptance":False,"real_external_integrations_executed":False,"virtualization_used":False}
if caught:report["error_type"]=type(caught).__name__
write_once(wave.evidence/"native-windows-repair3.json",report)
print(json.dumps({k:v for k,v in report.items() if k!="steps"}))
if caught:raise caught
if cleanup_error:raise cleanup_error
raise SystemExit(0 if report["passed"] else 1)
