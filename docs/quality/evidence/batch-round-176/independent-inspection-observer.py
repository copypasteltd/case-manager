"""Native readonly archive inspection in a new owned directory; no install."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--manifest-sha256",required=True);p.add_argument("--source-root",required=True);p.add_argument("--output",required=True);a=p.parse_args()
archive,source,out=Path(a.archive),Path(a.source_root),Path(a.output);assert os.getuid()!=0 and archive.is_file()and hashlib.sha256(archive.read_bytes()).hexdigest()==a.archive_sha256 and not out.exists()
assert str(out).startswith("/home/carzygod/case-manager-checks/176-independent-")and str(source).startswith("/home/carzygod/case-manager-checks/176-source-")
r=subprocess.run([sys.executable,"-I","-B",str(source/"app/deploy/release/bundle.py"),"inspect","--archive",str(archive),"--manifest-sha256",a.manifest_sha256,"--output",str(out)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
assert r.returncode==0,"independentinspectionfailed"
v=json.loads(r.stdout);assert v["passed"]and v["schema_versions"]==137
print(json.dumps({"increment":176,**v,"manifest_sha256":a.manifest_sha256,"archive_sha256":a.archive_sha256,"independent_native_linux":True,"uid":os.getuid(),"command":"bundle.py inspect","deployed":False,"production_services_or_database_touched":False}))
