"""Extract exact176ZIP in an absent isolated user tree; never execute unpinned bytes."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,zipfile
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--freeze",required=True);p.add_argument("--freeze-sha256",required=True);p.add_argument("--output",required=True);a=p.parse_args()
zpath,fpath,out=Path(a.archive),Path(a.freeze),Path(a.output);assert hashlib.sha256(zpath.read_bytes()).hexdigest()==a.archive_sha256 and hashlib.sha256(fpath.read_bytes()).hexdigest()==a.freeze_sha256
f=json.loads(fpath.read_bytes());assert f["increment"]==176 and f["passed"]and f["code_wave_complete"]and not f["tests_executed"]and f["archive"]["sha256"]==a.archive_sha256
assert out.is_absolute()and str(out).startswith("/home/carzygod/case-manager-checks/176-source-")and not out.exists();out.mkdir(mode=0o700)
with zipfile.ZipFile(zpath)as z:
 names=z.namelist();assert len(names)==len(set(names))and sorted(names)==sorted(f["source_file_sha256"])
 for name in names:
  parts=PurePosixPath(name).parts;assert not PurePosixPath(name).is_absolute()and all(n not in{"..",".",""}for n in parts)and name.startswith(("app/","docs/skills/","docs/development/176-batch-code-plan.json"))and not any(n in{".local",".tools","node_modules",".git","__pycache__"}for n in parts)
  raw=z.read(name);assert len(raw)<=64<<20 and hashlib.sha256(raw).hexdigest()==f["source_file_sha256"][name]
  target=out/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  with target.open("xb")as stream:stream.write(raw)
assert all(hashlib.sha256((out/n).read_bytes()).hexdigest()==h for n,h in f["source_file_sha256"].items());print(json.dumps({"passed":True,"source_files":len(names),"source_sha256":f["source_sha256"],"output":str(out),"production_touched":False}))
