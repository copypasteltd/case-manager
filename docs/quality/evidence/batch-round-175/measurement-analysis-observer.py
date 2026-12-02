"""Summarize actual bounded175baseline; never invent speedup/p95 or production tuning."""
from pathlib import Path
import argparse,json,hashlib,statistics
ROOT=Path(__file__).resolve().parents[1]/"case-manager";p=argparse.ArgumentParser();p.add_argument("--attempt",required=True);a=p.parse_args();E=ROOT/"docs/quality/evidence/batch-round-175";path=E/("native-"+a.attempt+".json");r=json.loads(path.read_text(encoding="utf-8"))
measurements=r.get("tests",{}).get("measurements",[]);files=[m for m in measurements if m.get("kind")=="file_projection"];scheduler=[m for m in measurements if m.get("kind")=="subscription_scheduler"];csv=[m for m in measurements if m.get("measurement")=="finance_csv"]
groups={}
for m in files:groups.setdefault((m["scenario"],m["page_size"],m["page"]),[]).append(m)
summary=[]
for key,rows in sorted(groups.items()):
 counts=[v["sql_client_observed"]for v in rows];times=[v["wall_ns"]for v in rows];summary.append({"scenario":key[0],"requested_page_size":key[1],"page":key[2],"repeats":len(rows),"returned_rows":[v["rows"]for v in rows],"sql_client_observed":counts,"wall_ms_min":min(times)/1e6,"wall_ms_median":statistics.median(times)/1e6,"wall_ms_max":max(times)/1e6,"all_oracles_equal":all(v["oracle_equal"]for v in rows),"not_p95_or_production_latency":True})
bench=[]
for b in r.get("benchmarks",[]):
 m=b["metrics"];bench.append({"name":b["name"],"iterations":b["iterations"],"wall_ms_op":m.get("ns/op",0)/1e6,"allocated_MiB_op":m.get("B/op",0)/(1<<20),"allocs_op":m.get("allocs/op"),"rendercalls_op":m.get("rendercalls/op"),"chunks_op":m.get("chunks/op"),"fullprocessed_MiB_op":m.get("fullprocessedbytes/op",0)/(1<<20),"raw_metrics":m})
result={"increment":175,"attempt":a.attempt,"native_receipt":{"path":path.relative_to(ROOT).as_posix(),"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"passed":r.get("passed")},"source_sha256":r.get("source_sha256"),"file_baseline":summary,"scheduler_baseline":scheduler,"csv_dimensions":csv,"csv_benchmarks":bench,"normal_restart_sentinel":r.get("sentinel"),"restart_seconds":r.get("restart"),"effective_settings":r.get("settings"),"cleanup":r.get("cleanup"),"failure_classes":r.get("failures"),"measurement_limits":["sql_client.Observed counts client query operations, not SQL executor functions","walltime/alloc single benchmark1x not CPUtime or p95","finite singletonorg timezone groups not multiorganization fairness or starvation proof","normalrestartsentinel not wholebusinesspersistence/crash/disasterproof","no production settings or application performance logic changed","baseline alone not optimized gain"],"production_tuning_applied":False,"optimization_implemented":False,"formal_acceptance":False}
output=E/("175-measurement-analysis-"+a.attempt+".json")
with output.open("x",encoding="utf-8")as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write(chr(10))
print(json.dumps({"nativepassed":r.get("passed"),"file_groups":len(summary),"scheduler_records":len(scheduler),"csv_dimensions":len(csv),"benchmarks":len(bench),"cleanup":r.get("cleanup"),"failures":r.get("failures"),"no_gain_claim":True}))
