"""Read-only path/handle metadata diagnostic, not a planner success."""
from pathlib import Path
import hashlib,json,os
R=Path(__file__).resolve().parents[1]/"case-manager";E=R/"docs/quality/evidence/batch-round-185";p=R/"docs/quality/evidence/batch-round-184/freeze-code-repair1.json"
fields=("st_dev","st_ino","st_mode","st_size","st_mtime_ns","st_ctime_ns","st_birthtime_ns","st_file_attributes")
a=p.lstat()
with p.open("rb")as h:
 b=os.fstat(h.fileno());raw=h.read();c=os.fstat(h.fileno())
d=p.lstat();get=lambda v:{k:getattr(v,k,None)for k in fields};v={"increment":185,"diagnostic_only":True,"platform":os.name,"metadata_file_sha256":hashlib.sha256(raw).hexdigest(),"path_before":get(a),"handle_opened":get(b),"handle_after":get(c),"path_after":get(d),"path_stable":get(a)==get(d),"handle_stable":get(b)==get(c),"ctime_cross_api_equal":a.st_ctime_ns==b.st_ctime_ns,"tests_passed_claim":False,"production_touched":False}
with(E/"185-readonly-file-identity-initial-diagnostic.json").open("x",encoding="utf-8")as out:json.dump(v,out,indent=2);out.write(chr(10))
print(json.dumps({"path_stable":v["path_stable"],"handle_stable":v["handle_stable"],"ctime_cross_api_equal":v["ctime_cross_api_equal"],"birthtime_equal":get(a)["st_birthtime_ns"]==get(b)["st_birthtime_ns"],"not_planner_success":True}))
