"""Extract only a pinned175rawsource archive into an absent isolated user tree."""
from pathlib import Path,PurePosixPath
import argparse,hashlib,json,stat,zipfile
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--freeze",required=True);p.add_argument("--freeze-sha256",required=True);p.add_argument("--output",required=True);a=p.parse_args()
archive,freeze,out=Path(a.archive),Path(a.freeze),Path(a.output);assert hashlib.sha256(archive.read_bytes()).hexdigest()==a.archive_sha256 and hashlib.sha256(freeze.read_bytes()).hexdigest()==a.freeze_sha256
v=json.loads(freeze.read_bytes());assert v["increment"]==175 and v["passed"]and v["code_wave_complete"]and not v["tests_executed"]and v["archive"]["sha256"]==a.archive_sha256
assert out.is_absolute()and str(out).startswith("/home/carzygod/case-manager-checks/175-source-")and not out.exists();out.mkdir(mode=0o700)
with zipfile.ZipFile(archive)as z:
 names=z.namelist();assert len(names)==len(set(names))and sorted(names)==sorted(v["source_file_sha256"])
 for name in names:
  parts=PurePosixPath(name).parts;assert not PurePosixPath(name).is_absolute()and all(n not in{"..",".",""}for n in parts)and name.startswith(("app/","docs/skills/","docs/development/175-batch-code-plan.json"))and not any(n in{".local",".tools","node_modules",".git","__pycache__"}for n in parts)
  data=z.read(name);assert len(data)<=64<<20 and hashlib.sha256(data).hexdigest()==v["source_file_sha256"][name]
  path=out/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  with path.open("xb")as f:f.write(data)
assert all(hashlib.sha256((out/n).read_bytes()).hexdigest()==h for n,h in v["source_file_sha256"].items());print(json.dumps({"passed":True,"source_files":len(names),"source_sha256":v["source_sha256"],"output":str(out),"production_touched":False}))
