"""185 final immutable source, plan/execution separation and current-state integrity."""
from pathlib import Path
import hashlib,json,re,subprocess,sys,zipfile,io,unittest,time
R=Path(__file__).resolve().parents[1]/"case-manager";E=R/"docs/quality/evidence/batch-round-185";sys.path.insert(0,str(R/"app/scripts"));import current_state as c
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();load=lambda p:json.loads(p.read_text(encoding="utf-8"));ref=lambda p:{"path":p.relative_to(R).as_posix(),"sha256":sha(p)}
v=load(E/"185-final-verification.json");assert v["passed"]and v["scope"]=="readonly_impact_planning_tools_only"and not v["production_touched"]and not v["deployed_this_increment"]and not v["native_CI_or_systemd_run"]
f=load(R/v["source_freeze"]["path"]);initial=load(R/v["initial_source_freeze"]["path"]);assert len(f["source_file_sha256"])==len(initial["source_file_sha256"])==3060 and all(sha(R/p)==h for p,h in f["source_file_sha256"].items())
for freeze in(f,initial):
 assert sha(R/freeze["archive"]["file"])==freeze["archive"]["sha256"]
 with zipfile.ZipFile(R/freeze["archive"]["file"])as z:
  assert sorted(z.namelist())==sorted(freeze["source_file_sha256"])
  for name,h in freeze["source_file_sha256"].items():assert hashlib.sha256(z.read(name)).hexdigest()==h
changed={p for p in f["source_file_sha256"]if f["source_file_sha256"][p]!=initial["source_file_sha256"][p]};assert changed==set(load(E/"185-central-repair1-scope.json")["scope"])
assert v["tools"]["groups"]==27 and v["tools"]["latest_discovered"]==590 and v["tools"]["latest_pass"]==586 and v["tools"]["latest_skip"]==4 and v["tools"]["not_full_rerun"]
for item in v["tools"]["latest_steps"]:assert item["passed"]and sha(R/item["private_log"])==item["log_sha256"]and sha(R/item["receipt"]["path"])==item["receipt"]["sha256"]
for item in v["plan_outputs"]:
 assert sha(R/item["path"])==item["sha256"];plan=load(R/item["path"]);digest=plan.pop("plan_sha256");assert hashlib.sha256(json.dumps(plan,sort_keys=True,ensure_ascii=False,separators=(",",":"),allow_nan=False).encode()).hexdigest()==digest
 assert not plan["tests_executed"]and not plan["builds_executed"]and not plan["automatic_reuse"]and not plan["native_proof"]and len(plan["catalog"])==19
probe=load(R/v["actual_cli_probes"]["path"]);assert probe["passed"]and probe["probe_count"]==8 and sha(R/v["actual_cli_probes"]["path"])==v["actual_cli_probes"]["sha256"]
s=load(R/c.STATE_PATH);r=c.validate_state(s,R);assert r["valid"]and s["increment"]==185;projection,text=c.plan_projection(s,r,R,state_sha256=sha(R/c.STATE_PATH));assert(R/c.PROJECTION_PATH).read_bytes()==text.encode()
assert s["current_target"]["release_id"]=="r-bb05ec0a483ec096175bf0ec"and not s["current_target"]["observation_enabled"]and s["current_artifact"]["source"]=="final-183"and not s["current_artifact"]["deployed"]and s["current_client_artifact_184"]["source"]=="local-184"and s["client_build_scope_184"]["native_status"]=="deferred_vault_locked_before_SSH"
assert sum(o["status"]=="partial"for o in s["optimizations"])==32 and [o["id"]for o in s["optimizations"]if o["status"]=="pending"]==["OPT-13","OPT-28"]and all(g["formal_state"]=="open"for g in s["packages"])
protected=("app/backend","app/web","app/mobile","app/packages","app/agent-runtime","app/skills","app/deploy","docs/skills","app/package.json","app/package-lock.json","app/scripts/build_production_release.py","app/scripts/component_receipts.py","app/scripts/native_ci_release.py","docs/development/170-optimization-backlog.json",*["docs/quality/evidence/batch-round-"+str(i)for i in(169,171,172,173,174,175,176,177,178,179,180,181,182,183,184)])
assert not subprocess.check_output(["git","diff","--name-only","HEAD","--",*protected],cwd=R).strip();assert not subprocess.check_output(["git","ls-files","--","app/.local","app/.tools","app/node_modules",".ops"],cwd=R).strip()
decl=load(R/"docs/development/185-batch-code-plan.json");opt={o["id"]:o for o in load(R/"docs/development/170-optimization-backlog.json")["items"]}
for row in decl["packages"]:assert row["confirmed_code_tasks"]==[t["id"]for t in decl["code_tasks"]if any(row["id"]in opt[o]["gaps"]for o in t["optimization_items"]) ]
missing=[];historic=[]
for name in("README.md","docs/CHANGELOG.md","docs/development/185-batch-functional-closure.md","docs/quality/185-batch-functional-verification.md","docs/operations/20-readonly-ci-impact185.md"):
 p=R/name;raw=p.read_text(encoding="utf-8");old=subprocess.run(["git","show","HEAD:"+name],cwd=R,capture_output=True).stdout.decode("utf-8","replace")
 for m in re.finditer(r"[]][(](?:<([^>]+)>|([^ )]+))[)]",raw):
  url=(m[1]or m[2]).split("#")[0]
  if not url or url.startswith(("http:","https:","mailto:"))or(p.parent/url).exists():continue
  (historic if url in old else missing).append({"source":name,"target":url})
assert not missing,missing;assert(R/"AGENTS.md").stat().st_size<65218
out=R/"app/.local/batch-round-185/final-tool-consumers";out.mkdir(exist_ok=False);stream=io.StringIO();suite=unittest.TestSuite()
for name in("test_current_state","test_development_wave","test_optimization_batch185"):suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
start=time.monotonic();result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);log=out/"output.log";log.write_text(stream.getvalue(),encoding="utf-8");assert result.wasSuccessful()and result.testsRun==46
report={"increment":185,"passed":True,"source_sha256":f["source_sha256"],"source_files":3060,"source_unchanged":True,"initial_and_repair1_archives_verified":True,"repair_paths":sorted(changed),"current_state_valid":True,"generated_projection_exact":True,"application_bytes_unchanged":True,"current181_unchanged":True,"server183_and_Web184_artifacts_unchanged":True,"old_failures_and_deferred_layers_unchanged":True,"readonly_CLI_probes":8,"plans_are_not_execution_or_reuse":True,"catalog_entries":19,"tool_latest_coverage":590,"tool_latest_skip":4,"final_affected_tool_tests":{"tests":result.testsRun,"pass":result.testsRun-len(result.skipped),"skip":len(result.skipped),"private_log":log.relative_to(R).as_posix(),"log_sha256":sha(log),"elapsed_seconds":round(time.monotonic()-start,3)},"missing_new_links":missing,"retained_historical_missing_links":historic,"private_paths_tracked":False,"no_browser_started":True,"no_native_server_build_or_CI_executed":True,"no_deployment":True,"formal_open":23,"partial":32,"pending":2,"production_ready":False}
with(E/"185-final-source-and-delivery-checks.json").open("x",encoding="utf-8")as output:json.dump(report,output,indent=2);output.write(chr(10))
print(json.dumps({k:x for k,x in report.items()if k!="retained_historical_missing_links"}))
