"""Repair collection only against SHA-pinned original175native bytes; do not rerun DB."""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]/"case-manager";sys.path.insert(0,str(ROOT/"app/scripts"));import performance_measurement175 as perf
E=ROOT/"docs/quality/evidence/batch-round-175";P=ROOT/"app/.local/batch-round-175";sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
original_path=E/"native-initial.json";original=json.loads(original_path.read_text(encoding="utf-8"));initial=json.loads((E/"freeze-code-initial.json").read_text(encoding="utf-8"));repairpath=E/"freeze-code-repair1.json";repair=json.loads(repairpath.read_text(encoding="utf-8"))
assert original["source_sha256"]==initial["source_sha256"]and original["source_unchanged"]and original["cleanup"]["pid_absent"]
difference=[n for n,h in initial["source_file_sha256"].items()if repair["source_file_sha256"].get(n)!=h];assert set(difference)=={"app/scripts/performance_measurement175.py","app/scripts/test_performance_measurement175.py"}
assert all(sha(ROOT/n)==h for n,h in repair["source_file_sha256"].items())
checks={row["check"]:row for row in original["checks"]};testlog=P/"native-initial-selected-tests.log";benchlog=P/"native-initial-csv-benchmark.log"
assert sha(testlog)==checks["selected-tests"]["private_log_sha256"]and sha(benchlog)==checks["csv-benchmark"]["private_log_sha256"]
assert checks["selected-tests"]["status"]==checks["csv-benchmark"]["status"]=="pass"
assert original["failures"]==[{"check":"selected-tests-collection","class":"measurement_missing"}]
tests=perf.parse_go_outcomes(testlog.read_text(encoding="utf-8"));bench=perf.parse_benchmarks(benchlog.read_text(encoding="utf-8"));assert tests["counts"]["fail"]==tests["counts"]["skip"]==0 and all(x=="pass"for x in tests["packages"].values())and len(tests["measurements"])==70 and len(bench)==24
assert{m.get("kind",m.get("measurement"))for m in tests["measurements"]}=={"file_projection","subscription_scheduler","finance_csv"}
report={**original,"attempt":"repair1-reparse-original-initial","passed":True,"source_sha256":repair["source_sha256"],"tests":tests,"benchmarks":bench,"failures":[],"execution_source_sha256":initial["source_sha256"],"collector_source_sha256":repair["source_sha256"],"collector_runner_sha256":sha(ROOT/"app/scripts/performance_measurement175.py"),"raw_initial_receipt":{"path":original_path.relative_to(ROOT).as_posix(),"sha256":sha(original_path),"passed":False},"raw_log_hashes":{"selected-tests":sha(testlog),"csv-benchmark":sha(benchlog)},"collection_repaired_without_rerunning_native_measurements":True,"measured_go_sources_unchanged":True,"initial_failures_retained":original["failures"],"reparse_current_seal":{"path":repairpath.relative_to(ROOT).as_posix(),"sha256":sha(repairpath)},"effect_scope":"NoDB/process/serviceeffects; offlineexactoriginaloutputcollectiononly","checks_original_unmodified":True}
with(E/"native-repair1-reparsed.json").open("x",encoding="utf-8")as f:json.dump(report,f,indent=2);f.write(chr(10))
print(json.dumps({"passed":True,"original_native_receipt_passed":False,"reparsed_original_tests":tests["counts"],"measurement_records":len(tests["measurements"]),"benchmarks":len(bench),"native_not_rerun":True,"cleanup_pid_absent":original["cleanup"]["pid_absent"]}))
