"""Publish reviewed177tools only into a new root-owned directory; preserve installed closure."""
from pathlib import Path
import argparse,hashlib,json,os,stat
p=argparse.ArgumentParser();p.add_argument("--request",required=True);p.add_argument("--request-sha256",required=True);a=p.parse_args();req=Path(a.request);raw=req.read_bytes();assert hashlib.sha256(raw).hexdigest()==a.request_sha256;v=json.loads(raw);assert os.geteuid()==0 and v["increment"]==177
parent=Path("/var/lib/copypaste-release");out=parent/v["directory"];assert v["directory"].startswith("integration177-tools-")and "/"not in v["directory"]and not out.exists()
expected={"owned_deploy177.py","verify_owned_deploy177.py"};assert set(v["files"])==expected
inputs={}
for name,pin in v["files"].items():
 src=Path("/home/carzygod/case-manager-build")/v["upload_names"][name];i=src.lstat();assert stat.S_ISREG(i.st_mode)and not src.is_symlink()and i.st_size<=256<<10;data=src.read_bytes();assert hashlib.sha256(data).hexdigest()==pin;inputs[name]=data
os.umask(0o077);out.mkdir(mode=0o700)
for name,data in inputs.items():
 fd=os.open(out/name,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
 with os.fdopen(fd,"wb")as f:f.write(data);f.flush();os.fsync(f.fileno())
 assert hashlib.sha256((out/name).read_bytes()).hexdigest()==v["files"][name]
print(json.dumps({"passed":True,"directory":str(out),"tools":v["files"],"installed_tools_replaced":False,"existing_permissions_changed":False}))
