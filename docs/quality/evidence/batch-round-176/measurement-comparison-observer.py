"""Compare source-bound175baseline against fresh176 execution, not theoretical speedups."""
from pathlib import Path
import argparse,json,hashlib,statistics
R=Path(__file__).resolve().parents[1]/"case-manager";p=argparse.ArgumentParser();p.add_argument("--attempt",required=True);a=p.parse_args();E=R/"docs/quality/evidence/batch-round-176";npath=E/("native-"+a.attempt+".json");n=json.loads(npath.read_text(encoding="utf-8"));bpath=R/"docs/quality/evidence/batch-round-175/native-repair1-reparsed.json";b=json.loads(bpath.read_text(encoding="utf-8"));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert n["increment"]==176 and n["source_unchanged"]and b["passed"]
old=b["tests"]["measurements"];now=n.get("tests",{}).get("measurements",[]);comparisons=[]
for kind in("file_projection","subscription_scheduler"):
 def identity(m):return(m.get("scenario"),m.get("page_size"),m.get("page"))if kind=="file_projection"else(m.get("scenario"),m.get("call"))
 before={};after={}
 for m in old:
  if m.get("kind")==kind:before.setdefault(identity(m),[]).append(m)
 for m in now:
  if m.get("kind")==kind and m["source_producer"]["producer_increment"]==176:after.setdefault(identity(m),[]).append(m)
 for key,rows in sorted(after.items()):
  previous=before.get(key);item={"kind":kind,"case":list(key),"current_samples":len(rows),"current_sql":[r["sql_client_observed"]for r in rows],"current_wall_ms_median":statistics.median(r["wall_ns"]for r in rows)/1e6,"finite_synthetic_only":True}
  if previous:
   item.update(baseline_sql=[r["sql_client_observed"]for r in previous],baseline_wall_ms_median=statistics.median(r["wall_ns"]for r in previous)/1e6,same_returned_rows=([r.get("rows")for r in rows]==[r.get("rows")for r in previous])if kind=="file_projection"else None,same_enqueued=([r.get("enqueued")for r in rows]==[r.get("enqueued")for r in previous])if kind=="subscription_scheduler"else None)
  comparisons.append(item)
oldbench={r["name"]:r for r in b["benchmarks"]};cache=[]
for row in n.get("benchmarks",[]):
 parts=row["name"].split("/");size,mode,operation=parts[-3:];legacy="BenchmarkOptimization175CSVRebuild/"+size+"/Full"if operation=="Full"else"BenchmarkOptimization175CSVDownload/"+size+"/"+operation
 metric=row["metrics"];baseline=oldbench[legacy]["metrics"];cache.append({"size":size,"mode":mode,"operation":operation,"iterations":row["iterations"],"current_wall_ms":metric["ns/op"]/1e6,"baseline_wall_ms":baseline["ns/op"]/1e6,"current_allocated_MiB":metric["B/op"]/(1<<20),"baseline_allocated_MiB":baseline["B/op"]/(1<<20),"current_render_calls":metric["rendercalls/op"],"baseline_render_calls":baseline["rendercalls/op"],"current_metrics":metric,"baseline_metrics":baseline,"baseline_kind":"pure_snapshot_rebuild_perchunk","current_kind":"pure_current_snapshot_validation_plus_cache_perchunk","not_http_latency_CPU_peakRSS_or_p95":True})
result={"increment":176,"attempt":a.attempt,"current_receipt":{"path":npath.relative_to(R).as_posix(),"sha256":sha(npath),"passed":n.get("passed")},"baseline_receipt":{"path":bpath.relative_to(R).as_posix(),"sha256":sha(bpath),"execution_source_sha256":b["execution_source_sha256"],"collector_source_sha256":b["collector_source_sha256"]},"source_sha256":n["source_sha256"],"query_comparisons":comparisons,"csv_comparisons":cache,"new_measurement_records":now,"test_counts":n.get("tests",{}).get("counts"),"failures":n["failures"],"cleanup":n["cleanup"],"normal_restart":n.get("sentinel"),"pg_pool_worker_parameters_increased":False,"schema":137,"formal_acceptance":False,"limits":["Samecasesandquerycountconventionbutseparatefreshnativeclustersandtimes","3repeatwallmedianisnotp95;benchmark1xelapsednotCPUtimeorpeakmemory","CachewarmstillrawhashJSONdecode/currentguardwork;notO(chunk)claim","Singletonorgfinite3timezoneprogressnotcontinuousarrivalfairness","Normalrestartsentinelnotbusinessrecovery/disaster","No targetactivation fromlocaltests"]}
with(E/("176-measurement-comparison-"+a.attempt+".json")).open("x",encoding="utf-8")as out:json.dump(result,out,indent=2);out.write(chr(10))
print(json.dumps({"current_passed":n.get("passed"),"query_cases":len(comparisons),"benchmarks":len(cache),"tests":result["test_counts"],"failures":n["failures"],"cleanup":n["cleanup"]}))
