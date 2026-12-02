"""Independent native inspection of exact177compatible archive; no installation."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess,sys
p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--archive-sha256",required=True);p.add_argument("--manifest-sha256",required=True);p.add_argument("--output",required=True);a=p.parse_args()
archive,out=Path(a.archive),Path(a.output);assert os.getuid()!=0 and archive.is_file()and hashlib.sha256(archive.read_bytes()).hexdigest()==a.archive_sha256 and not out.exists()
assert str(out).startswith("/home/carzygod/case-manager-checks/177-independent-")
tool=Path("/home/carzygod/case-manager-checks/176-source-repair1/app/deploy/release/bundle.py");assert tool.is_file()
r=subprocess.run([sys.executable,"-B",str(tool),"inspect","--archive",str(archive),"--manifest-sha256",a.manifest_sha256,"--output",str(out)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
assert r.returncode==0,"nativeinspectionfailed";v=json.loads(r.stdout);assert v["passed"]and v["schema_versions"]==137 and v["files"]==888
meta=json.loads((out/"metadata/unit-compatibility177.json").read_bytes());assert meta["kind"]=="exact172-unit-compatibility177"and meta["legacy_manifest_sha256"]=="d941ed5727b0809c57dffe500f1d670efaec13338ce8fa513a13cddf9ed5aa00"and meta["production_application_outputs"]=="exact176-unchanged"and not meta["compiled_this_attempt"]
assert meta["helper_policy"]["installed_helpers"]=="preserved-not-installed"and len(meta["selected_units"])==4
for row in meta["selected_units"]:assert hashlib.sha256((out/row["path"]).read_bytes()).hexdigest()==row["sha256"]
print(json.dumps({"increment":177,**v,"archive_sha256":a.archive_sha256,"manifest_sha256":a.manifest_sha256,"independent_native_linux":True,"uid":os.getuid(),"compatibility_verified":True,"legacy_unit_count":4,"fresh_compiler_commands":0,"deployed":False,"production_services_or_database_touched":False}))
