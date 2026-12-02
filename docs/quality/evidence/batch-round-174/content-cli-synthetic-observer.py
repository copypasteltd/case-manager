"""Actual CLI exercise using temporary synthetic source only; never historical evidence."""
from pathlib import Path
import hashlib,json,os,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]/"case-manager";E=ROOT/"docs/quality/evidence/batch-round-174"
sha=lambda b:hashlib.sha256(b).hexdigest()
with tempfile.TemporaryDirectory(prefix="cp174synthetic-")as temp:
 base=Path(temp);source=base/"source";source.mkdir();store=base/"objects";restored=base/"restored"
 data={"runner.py":b"# not executed synthetic runner\n","data/crlf.txt":b"alpha\r\nbeta\r\n","data/raw.bin":bytes(range(256)),"data/bom.txt":bytes([239,187,191])+"逐字还原".encode()}
 names=sorted([*data,"plan.json"]);data["plan.json"]=(json.dumps({"source_files":names},sort_keys=True)+chr(10)).encode()
 for name,raw in data.items():p=source/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 commands=[]
 def invoke(name,args,expected=0):
  r=subprocess.run([sys.executable,"-I","-B",str(ROOT/"app/scripts/future_attempt.py"),*args],cwd=base,capture_output=True,text=True,timeout=120);commands.append({"step":name,"exit_code":r.returncode,"stdout":r.stdout,"stderr":r.stderr});assert r.returncode==expected,(name,r.stderr);return json.loads(r.stdout)if r.stdout else None
 seal=invoke("seal",["seal","--store",str(store),"--increment","175","--attempt","synthetic-cli","--future-opt-in","--source-root",str(source),"--plan","plan.json","--plan-sha256",sha(data["plan.json"]),"--runner","runner.py","--runner-sha256",sha(data["runner.py"])])
 common=["--store",str(store),"--increment","175","--attempt","synthetic-cli","--manifest-sha256",seal["manifest_sha256"]]
 verified=invoke("verify",["verify",*common]);result=invoke("restore",["restore",*common,"--target",str(restored)]);assert all((restored/name).read_bytes()==raw for name,raw in data.items())
 invoke("restore-existing-target-refused",["restore",*common,"--target",str(restored)],2)
 before={name:sha(raw)for name,raw in data.items()};assert all(sha((source/name).read_bytes())==h for name,h in before.items())
 report={"increment":174,"passed":True,"kind":"actual-futureCLI-synthetic-increment175-not-real175applicationattempt","source_and_restore_files":len(data),"source_sha256":seal["source_sha256"],"manifest_sha256":seal["manifest_sha256"],"exact_raw_bytes_restored":True,"verify_full_digest":verified["source_sha256"]==result["source_sha256"]==seal["source_sha256"],"source_unchanged":True,"checkout_or_historical_evidence_written":False,"temp_source_store_restore_removed_after_check":True,"commands":commands,"application_or_production_data_used":False}
with(E/"174-content-CLI-synthetic.json").open("x",encoding="utf-8")as out:json.dump(report,out,indent=2,ensure_ascii=False);out.write(chr(10))
print(json.dumps({"passed":True,"exact_restore":True,"source_files":report["source_and_restore_files"],"actual_cli":True,"synthetic_only":True}))
