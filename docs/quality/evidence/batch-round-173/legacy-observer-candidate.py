"""Exercise new inspect on real old receipt with no adoption or write."""
from pathlib import Path
import hashlib,json,os,subprocess,sys
root=Path("/home/carzygod/case-manager-checks/173-repair1");script=root/"app/deploy/bootstrap/local_server.py"
paths=[Path("/var/lib/copypaste-bootstrap-local169/receipt.json"),Path("/run/copypaste-bootstrap-local169.lock"),Path("/var/lib/copypaste-release/current.json"),Path("/etc/systemd/system/copypaste-db.service")]
def hashes():return{str(p):None if not p.exists()else{"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"mode":p.stat().st_mode,"mtime_ns":p.stat().st_mtime_ns}for p in paths}
before=hashes();env={"PATH":"/usr/bin:/bin","HOME":"/nonexistent","LANG":"C.UTF-8"}
r=subprocess.run([sys.executable,"-I","-B",str(script),"inspect-failure","--intranet-http","--postgres-prefix","/opt/copypaste/tools/pgsql18.6-http2","--allow-writable-filesystem-root"],env=env,capture_output=True,timeout=15)
assert r.returncode==0;result=json.loads(r.stdout);assert result["status"]=="legacy-unproven"and result["writes"]is False and result["adoption_supported"]is False
assert before==hashes();print(json.dumps({"increment":173,"passed":True,"scope":"reallegacyreceipt-readonly-cliinspection","result":result,"before_after_exact":True,"files":before,"source_sha256":hashlib.sha256(script.read_bytes()).hexdigest(),"bootstrap_started":False,"original_legacy_receipt_changed":False,"new_tools_installed":False,"production_business_acceptance":False}))
