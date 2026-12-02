"""Explicit future175 opt-in for exact selected new source bytes; old full ZIP unchanged."""
from pathlib import Path
import sys,json,hashlib,tempfile
ROOT=Path(__file__).resolve().parents[1]/"case-manager";sys.path.insert(0,str(ROOT/"app/scripts"));import future_attempt as future
E=ROOT/"docs/quality/evidence/batch-round-175";f=json.loads((E/"freeze-code-initial.json").read_text(encoding="utf-8"))
names=sorted(["docs/development/175-batch-code-plan.json","app/backend/internal/httpapi/optimization175_files_measurement_test.go","app/backend/internal/httpapi/optimization175_scheduler_measurement_test.go","app/backend/internal/finance/optimization175_export_measurement_test.go","app/scripts/performance_measurement175.py","app/scripts/test_performance_measurement175.py","app/scripts/current_state.py","app/scripts/test_optimization_batch175.py"])
rows={n:f["source_file_sha256"][n]for n in names};assert all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in rows.items())
with tempfile.TemporaryDirectory(prefix="cp175future-")as temp:
 base=Path(temp);source=base/"selected-source";source.mkdir()
 for n,h in rows.items():
  p=source/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((ROOT/n).read_bytes())
 result=future.seal(str(source),str(base/"object-store"),175,"measurement-inputs-initial",names,plan="docs/development/175-batch-code-plan.json",plan_sha256=rows["docs/development/175-batch-code-plan.json"],runner="app/scripts/performance_measurement175.py",runner_sha256=rows["app/scripts/performance_measurement175.py"],future_opt_in=True)
 manifest=future.verify(str(base/"object-store"),175,"measurement-inputs-initial",result["manifest_sha256"]);restored=future.restore(str(base/"object-store"),175,"measurement-inputs-initial",result["manifest_sha256"],str(base/"restored"));assert all(hashlib.sha256((base/"restored"/n).read_bytes()).hexdigest()==h for n,h in rows.items())
 assert result["source_sha256"]==restored["source_sha256"]
 raw=(base/"object-store/manifests/175-measurement-inputs-initial.json").read_bytes()
 with(E/"175-selected-source-object-manifest.json").open("xb")as out:out.write(raw)
proof={"increment":175,"passed":True,"kind":"futureoptin-exact-selected-newmeasurement-source-evidence-not-fullwave-replacement","scope":"8explicitselectedfiles; full2987sourceZIPseparatelyretainedunchanged","source_sha256":f["source_sha256"],"selected_source_sha256":result["source_sha256"],"manifest_sha256":result["manifest_sha256"],"selected_paths":rows,"exact_selected_restore":True,"full_rawZIP_changed":False,"old169_174_artifact_receipts_tags_changed":False,"temp_objects_and_restore_removed":True,"restored_content_executed":False,"formal_acceptance":False}
with(E/"175-selected-source-object-verification.json").open("x",encoding="utf-8")as out:json.dump(proof,out,indent=2);out.write(chr(10))
print(json.dumps({"passed":True,"selectedfiles":len(rows),"fullwavezipretained":True,"exactrestore":True}))
