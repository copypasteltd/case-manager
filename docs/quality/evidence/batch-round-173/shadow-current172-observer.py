"""Observe current172 with separately staged173source, never install or repair."""
from pathlib import Path
import argparse,hashlib,json,os,stat,subprocess,sys
p=argparse.ArgumentParser();p.add_argument("--source-root",required=True);a=p.parse_args();root=Path(a.source_root)
assert str(root).startswith("/home/carzygod/case-manager-checks/173-")and(root/"app/deploy/release/controller.py").is_file()
sys.path.insert(0,str(root/"app/deploy/release"));import controller
controller.ALLOW_WRITABLE_FILESYSTEM_ROOT=True;co=controller.Coordinator(intranet_http=True)
paths=[co.p.state/"current.json",co.p.state/"pending.json",co.p.state/"operation.lock",co.p.state/"maintenance",co.p.nginx,*[co.p.units/("copypaste-release-"+n+".service")for n in("api","notification","subscription","report-export")],co.p.units/"copypaste-db.service"]
def capture():
 rows={}
 for path in paths:
  if not path.exists():rows[str(path)]=None;continue
  s=path.lstat();rows[str(path)]={"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"inode":s.st_ino,"mode":stat.S_IMODE(s.st_mode),"mtime_ns":s.st_mtime_ns}
 return rows
before=capture();result=co.diagnose("r-d941ed5727b0809c57dffe50","local-server-172",15);after=capture()
assert before==after and result["writes"]is False
print(json.dumps({"increment":173,"kind":"shadow173source-readonly-current172-observation-not-installation","passed":True,"diagnosis":result,"current172files_unchanged":True,"selected_file_facts":before,"173tools_installed":False,"173futureunits_installed":False,"services_restarted":False,"bootstrap_started":False,"formal_acceptance":False}))
