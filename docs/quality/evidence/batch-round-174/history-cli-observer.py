from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[1]/"case-manager";E=ROOT/"docs/quality/evidence/batch-round-174";request="docs/quality/evidence/batch-round-174/174-history-request-repair1.json"
r=json.loads((ROOT/request).read_text(encoding="utf-8"));paths=[request,*[s["path"]for s in r["sources"]if(ROOT/s["path"]).is_file()]];before={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()for p in paths}
outputs={}
for fmt in("json","markdown"):
 result=subprocess.run([sys.executable,"-I","-B",str(ROOT/"app/scripts/evidence_history.py"),"--root",str(ROOT),"--request",request,"--format",fmt],capture_output=True,text=True,timeout=120);assert result.returncode==0,result.stderr;outputs[fmt]=result.stdout
 path=E/("174-history-index.json"if fmt=="json"else"174-history-index.md");assert not path.exists();path.write_text(result.stdout,encoding="utf-8")
v=json.loads(outputs["json"]);assert v["read_only"]and v["promotion"]=="none"and v["remote_availability"]=="not_assessed"and v["input_bytes_unchanged"]
assert any(x["status"]=="unavailable_local"for x in v["facts"]["freeze"]);assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items())
report={"increment":174,"passed":True,"actual_CLI":True,"explicit_local_sources":len(r["sources"]),"input_sha256_before_after":before,"input_unchanged":True,"missing_local_record_marked_unavailable":True,"remote_existence_inferred":False,"current_state_promoted":False,"json_and_markdown_written_to_new_observer_outputs":True,"not_a_complete_freeze_catalog":True,"formal_acceptance":False}
with(E/"174-history-CLI-verification.json").open("x",encoding="utf-8")as f:json.dump(report,f,indent=2);f.write(chr(10))
print(json.dumps({"passed":True,"actual_cli":True,"readonly":True,"sources":len(r["sources"]),"remote_not_assessed":True}))
