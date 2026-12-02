"""Read bounded owned178process/result/log state only; no cancellation or retries."""
from pathlib import Path
import argparse,json,hashlib,re
p=argparse.ArgumentParser();p.add_argument("--attempt",required=True);a=p.parse_args();assert re.fullmatch(r"initial|repair[1-9][0-9]*",a.attempt)
b=Path("/home/carzygod/case-manager-checks");invoke=b/("178-invocation-"+a.attempt);work=b/("178-native-"+a.attempt);launch=json.loads((invoke/"launch.json").read_bytes());proc=Path("/proc")/str(launch["pid"])
state={"attempt":a.attempt,"pid":launch["pid"],"proc_exists":proc.exists(),"work_exists":work.is_dir(),"result_exists":(work/"publicresult.json").is_file(),"private_logs":[{"name":p.name,"bytes":p.stat().st_size}for p in(work/"private").iterdir()]if(work/"private").is_dir()else[]}
if state["result_exists"]:
 raw=(work/"publicresult.json").read_bytes();r=json.loads(raw);state["result_sha256"]=hashlib.sha256(raw).hexdigest();state["summary"]={k:r.get(k)for k in("passed","failures","cleanup","source_unchanged","sentinel","restart","measurement_kind_counts")};state["test_counts"]=r.get("tests",{}).get("counts");state["measurement_count"]=len(r.get("tests",{}).get("measurements",[]));state["benchmark_count"]=len(r.get("benchmarks",[]))
else:
 for name in("stdout.log","stderr.log"):
  f=invoke/name;state[name+"_bytes"]=f.stat().st_size if f.is_file()else None
print(json.dumps(state))
