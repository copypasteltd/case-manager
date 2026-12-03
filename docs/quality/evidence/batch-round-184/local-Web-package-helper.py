"""Package only the exact local184Webbuild, not Linux server or deployment acceptance."""
from pathlib import Path
import hashlib,json,sys,zipfile
R=Path(__file__).resolve().parents[1]/"case-manager";sys.path.insert(0,str(R/"app/scripts"));from development_wave import Wave,sha,write_once
w=Wave(184);w.plan();f=json.loads((w.evidence/"freeze-code-repair1.json").read_text(encoding="utf-8"));assert f["source_file_sha256"]==w.binding(w.sources());b=json.loads((w.evidence/"184-bounded-repair1-web-build.json").read_text(encoding="utf-8"));assert b["passed"]and b["source_sha256"]==f["source_sha256"]and sha(R/b["private_log"])==b["raw_log_sha256"]
D=R/"app/web/dist";out=w.private/"web-package-repair1";out.mkdir(exist_ok=False);files=[]
for p in sorted(D.rglob("*")):
 if p.is_file():
  assert not p.is_symlink();files.append({"path":p.relative_to(D).as_posix(),"bytes":p.stat().st_size,"sha256":sha(p)})
assert files and any(row["path"]=="index.html"for row in files)and len(files)<2000
z=out/"copypaste-web184-repair1.zip"
with zipfile.ZipFile(z,"x",zipfile.ZIP_DEFLATED)as saved:
 for row in files:
  raw=(D/row["path"]).read_bytes();assert hashlib.sha256(raw).hexdigest()==row["sha256"];saved.writestr(row["path"],raw)
with zipfile.ZipFile(z)as saved:
 assert saved.namelist()==[r["path"]for r in files]
 for row in files:assert hashlib.sha256(saved.read(row["path"])).hexdigest()==row["sha256"]
assert f["source_file_sha256"]==w.binding(w.sources());v={"increment":184,"passed":True,"source_attempt":"repair1","source_sha256":f["source_sha256"],"source_unchanged":True,"build_receipt_sha256":sha(w.evidence/"184-bounded-repair1-web-build.json"),"archive":z.relative_to(R).as_posix(),"archive_sha256":sha(z),"files":files,"file_count":len(files),"not_server_package":True,"native_Linux_server_inspection":False,"deployed":False,"current181_unchanged":True,"formal_acceptance":False};write_once(w.evidence/"184-Web-artifact-repair1.json",v);print(json.dumps({"passed":True,"file_count":len(files),"archive":v["archive"],"archive_sha256":v["archive_sha256"],"not_server_package":True}))
