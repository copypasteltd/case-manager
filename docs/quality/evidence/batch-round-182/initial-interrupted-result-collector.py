"""Preserve actual initial182rows/loghashes after interrupted last build, never relabel pass."""
from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[1]/"case-manager";E=R/"docs/quality/evidence/batch-round-182";D=R/"app/.local/batch-round-182/clients-initial";sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();f=json.loads((E/"freeze-code-initial.json").read_text(encoding="utf-8"));clean=lambda text:re.sub(r"\x1b\[[0-9;]*m","",text)
checks=[]
for name in("typecheck","web-tests","mobile-tests","mobile-optimization-tests","mobile-navigation-tests","mobile-native-js-tests","mobile-home-tests","mobile-initialization-tests","web-build","weapp-build","douyin-build"):
 path=D/(name+".log");row={"step":name,"private_log":path.relative_to(R).as_posix(),"exists":path.is_file(),"source_attempt":"initial"}
 if path.is_file():
  text=clean(path.read_text(encoding="utf-8"));row.update(raw_log_sha256=sha(path),bytes=path.stat().st_size)
  if name=="web-tests":
   m=re.search(r"Tests\s+([0-9]+) passed",text);row.update(passed=bool(m),discovered_tests=int(m[1])if m else 0,status="pass"if m else"failed_or_incomplete")
  elif name.endswith("tests"):
   tests=[int(n)for n in re.findall(r"^# tests ([0-9]+)$",text,re.M)];passes=[int(n)for n in re.findall(r"^# pass ([0-9]+)$",text,re.M)];fails=[int(n)for n in re.findall(r"^# fail ([0-9]+)$",text,re.M)];skips=[int(n)for n in re.findall(r"^# skipped ([0-9]+)$",text,re.M)];row.update(passed=bool(tests)and tests==passes and not any(fails)and not any(skips),discovered_tests=sum(tests),test_run_groups=tests,failures=sum(fails),skips=sum(skips),status="pass"if bool(tests)and tests==passes and not any(fails)and not any(skips)else"failed_or_incomplete")
  else:row.update(passed=False,status="type_failure"if name in("typecheck","web-build")else"interrupted_build_not_completed")
 else:row.update(passed=False,status="not_executed")
 checks.append(row)
assert next(x for x in checks if x["step"]=="web-tests")["discovered_tests"]==773
assert next(x for x in checks if x["step"]=="mobile-tests")["test_run_groups"]==[244,314]
assert next(x for x in checks if x["step"]=="mobile-native-js-tests")["discovered_tests"]==8
v={"increment":182,"attempt":"initial-interrupted","passed":False,"source_sha256":f["source_sha256"],"freeze_sha256":sha(E/"freeze-code-initial.json"),"initial_source_unchanged_until_interruption":True,"steps":checks,"interrupted_owned_job":"bash-d0b0d08afaaa4f65","reason":"WeChatmini builddidnotfinishwithinboundedinitialcollection,allcompletedtest/typefailurelogsretained;Douyinnotstarted","initial_failures_preserved":True,"production_touched":False,"real_device_or_platform_acceptance":False}
with(E/"clients-initial-interrupted.json").open("x",encoding="utf-8")as out:json.dump(v,out,indent=2);out.write(chr(10))
print(json.dumps({"preserved":True,"steps":len(checks),"completed_tests":{x["step"]:x.get("discovered_tests")for x in checks if x.get("passed")},"passed":False}))
