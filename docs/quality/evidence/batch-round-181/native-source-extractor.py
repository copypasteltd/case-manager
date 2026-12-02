"""Extract exact181sealedsource into a fresh user tree, no target effects."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,zipfile
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--freeze",required=True);p.add_argument("--freeze-sha256",required=True);p.add_argument("--output",required=True);a=p.parse_args()
archive,freeze,out=Path(a.archive),Path(a.freeze),Path(a.output);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert sha(archive)==a.archive_sha256 and sha(freeze)==a.freeze_sha256
f=json.loads(freeze.read_bytes());assert f["increment"]==181 and f["passed"]and f["code_wave_complete"]and not f["tests_executed"]and f["archive"]["sha256"]==a.archive_sha256
assert out.is_absolute()and str(out).startswith("/home/carzygod/case-manager-checks/181-source-")and not out.exists();out.mkdir(mode=0o700)
with zipfile.ZipFile(archive)as z:
 names=z.namelist();assert len(names)==len(set(names))and sorted(names)==sorted(f["source_file_sha256"])
 for name in names:
  parts=PurePosixPath(name).parts;assert not PurePosixPath(name).is_absolute()and all(n not in{"..",".",""}for n in parts)and not any(n in{".local",".tools","node_modules",".git","__pycache__"}for n in parts)
  raw=z.read(name);assert len(raw)<=64<<20 and hashlib.sha256(raw).hexdigest()==f["source_file_sha256"][name];path=out/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  with path.open("xb")as stream:stream.write(raw)
assert all(sha(out/n)==h for n,h in f["source_file_sha256"].items());print(json.dumps({"passed":True,"source_files":len(names),"source_sha256":f["source_sha256"],"output":str(out),"production_touched":False}))
