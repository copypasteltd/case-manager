"""Supplementary Windows native PostgreSQL collector for sealed follow-up checks.

No production/cloud/model/SSH access. Every invocation keeps its exact collector
bytes, source pin, raw process output, all test outcomes and cleanup status.
"""
from pathlib import Path
import argparse
from datetime import datetime,timezone
import ctypes
from ctypes import wintypes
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
from development_wave import Wave,write_once,sha
from windows_native_path import native_app,release

def process_path(pid):
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.OpenProcess.restype=wintypes.HANDLE
    kernel.OpenProcess.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]
    kernel.QueryFullProcessImageNameW.argtypes=[wintypes.HANDLE,wintypes.DWORD,wintypes.LPWSTR,ctypes.POINTER(wintypes.DWORD)]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.OpenProcess(0x1000,False,pid)
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    try:
        buffer=ctypes.create_unicode_buffer(32768);length=wintypes.DWORD(len(buffer))
        if not kernel.QueryFullProcessImageNameW(handle,0,buffer,ctypes.byref(length)):raise ctypes.WinError(ctypes.get_last_error())
        return Path(buffer.value).resolve()
    finally:kernel.CloseHandle(handle)

def execute(attempt,selector):
    wave=Wave(169);plan=wave.plan()
    freeze=wave.evidence/("freeze-code-"+attempt+".json")
    frozen=json.loads(freeze.read_text(encoding="utf-8"))
    if frozen["source_file_sha256"]!=wave.binding(wave.sources()):raise ValueError("Sealed sources changed")
    destination=wave.evidence/("native-windows-"+attempt+".json")
    if destination.exists():raise ValueError("Earlier execution must be retained")
    private=wave.private/("native-windows-"+attempt)
    private.mkdir(parents=True,exist_ok=False)
    collector=Path(__file__).read_bytes()
    (private/"collector.py").write_bytes(collector)
    native=native_app();tools=native/".tools/pgsql/bin"
    native_private=native/(".local/batch-round-169/native-windows-"+attempt)
    data=native_private/"postgres-data";pw=native_private/"init-password"
    password=secrets.token_hex(32);app_password=secrets.token_hex(32)
    with socket.socket()as probe:probe.bind(("127.0.0.1",0));port=probe.getsockname()[1]
    write_once(private/"cluster-owner.json",{"directory":str(data),"port":port,"pg_bin":str(tools)})
    env={k:v for k,v in os.environ.items()if not k.startswith(("CP_","OPENAI_","DASHSCOPE_","ANTHROPIC_"))}
    env.update(CP_ENV="test",CP_PUBLIC_ORIGIN="http://127.0.0.1:8080",CP_CURSOR_KEY=secrets.token_hex(32),GOMODCACHE=str(APP/".local/go-mod-cache"),GOCACHE=str(APP/".local/go-build-cache"),GOPROXY="off",GOTOOLCHAIN="local")
    started=False;caught=None;cleanup_error=None;steps=[]
    def run(command,name,input=None,extra=None):
        path=private/(name+".log")
        began=datetime.now(timezone.utc).isoformat()
        with path.open("xb")as output:
            child=subprocess.Popen(list(map(str,command)),env={**env,**(extra or {})},cwd=APP/"backend",stdout=output,stderr=subprocess.STDOUT,stdin=subprocess.PIPE if input is not None else subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
            child.communicate(input)
        row={"step":name,"started_at":began,"exit_code":child.returncode,"passed":child.returncode==0,"private_log":path.relative_to(ROOT).as_posix(),"log_sha256":sha(path)}
        steps.append(row)
        return row,path
    def require_step(command,name,input=None,extra=None):
        row,path=run(command,name,input,extra)
        if not row["passed"]:raise RuntimeError("Owned native fixture step failed: "+name)
        return row,path
    try:
        pw.write_text(password,encoding="ascii")
        require_step([tools/"initdb.exe","-D",data,"-U","postgres","-A","scram-sha-256","--pwfile="+str(pw),"--encoding=UTF8","--locale=C"],"initdb")
        pw.unlink()
        require_step([tools/"pg_ctl.exe","-D",data,"-l",data/"server.log","-o",f"-h 127.0.0.1 -p {port} -c fsync=on -c synchronous_commit=on -c full_page_writes=on","-w","-t","180","start"],"pg-start")
        started=True
        sql="CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD "+chr(39)+app_password+chr(39)+";\n"
        require_step([tools/"psql.exe","-h","127.0.0.1","-p",str(port),"-U","postgres","-d","postgres","-X","-w","-v","ON_ERROR_STOP=1"],"app-role",sql.encode(),{"PGPASSWORD":password})
        env.update(CP_TEST_ADMIN_URL=f"postgresql://postgres:{quote(password)}@127.0.0.1:{port}/postgres?sslmode=disable",CP_DATABASE_URL=f"postgresql://copypaste_app:{quote(app_password)}@127.0.0.1:{port}/postgres?sslmode=disable")
        row,path=run([APP/".tools/go/bin/go.exe","test","./internal/httpapi","./internal/project","-p=1","-count=1","-timeout=30m","-json","-run",selector],"native-tests")
        try:
            events=[json.loads(line)for line in path.read_text(encoding="utf-8").splitlines()if line.startswith("{")]
            results=[e for e in events if e.get("Test")and e.get("Action")in("pass","fail","skip")]
            row["test_results"]=results;row["passed"]=row["passed"]and bool(results)and all(r["Action"]=="pass"for r in results)
        except (ValueError,UnicodeError)as error:
            row["passed"]=False;row["result_parse_error_type"]=type(error).__name__
    except BaseException as error:caught=error
    finally:
        pw.unlink(missing_ok=True)
        try:
            pidfile=data/"postmaster.pid"
            if pidfile.exists():
                lines=pidfile.read_text(encoding="utf-8").splitlines()
                if Path(lines[1]).resolve()!=data.resolve()or int(lines[3])!=port or process_path(int(lines[0]))!=(tools/"postgres.exe").resolve():raise RuntimeError("Fixture identity changed; no process stop")
                require_step([tools/"pg_ctl.exe","-D",data,"-m","fast","-w","-t","180","stop"],"pg-stop")
            cleanup={"started":started,"stopped":not pidfile.exists(),"production_database_used":False}
            if cleanup["stopped"]:release()
        except BaseException as error:
            cleanup_error=error;cleanup={"started":started,"stopped":False,"error_type":type(error).__name__}
    same=frozen["source_file_sha256"]==wave.binding(wave.sources())
    report={"increment":169,"phase":"native-windows","attempt":attempt,"selector":selector,"steps":steps,"passed":caught is None and cleanup_error is None and same and bool(steps)and all(s["passed"]for s in steps),"source_unchanged":same,"source_sha256":frozen["source_sha256"],"source_freeze_sha256":sha(freeze),"collector_sha256":hashlib.sha256(collector).hexdigest(),"collector_was_initial_sealed_source":False,"native_cleanup":cleanup,"tests_executed":any(s["step"]=="native-tests"for s in steps),"formal_acceptance":False,"real_external_integrations_executed":False,"virtualization_used":False}
    if caught:report["error_type"]=type(caught).__name__
    write_once(destination,report)
    print(json.dumps({k:v for k,v in report.items()if k!="steps"}))
    if caught:raise caught
    if cleanup_error:raise cleanup_error
    return 0 if report["passed"]else 1

if __name__=="__main__":
    import re
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--attempt",required=True);p.add_argument("--selector",required=True);a=p.parse_args()
    if not re.fullmatch("[a-z0-9][a-z0-9-]{0,63}",a.attempt):raise SystemExit("Unsafe attempt")
    if not a.selector or len(a.selector)>1000:raise SystemExit("Bounded explicit selector required")
    raise SystemExit(execute(a.attempt,a.selector))
