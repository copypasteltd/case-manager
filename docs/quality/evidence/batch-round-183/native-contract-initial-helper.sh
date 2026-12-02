#!/usr/bin/env bash
set -euo pipefail
/usr/bin/python3 -I -B /home/carzygod/case-manager-build/extract183-source.py --archive /home/carzygod/case-manager-build/source183-initial.zip --archive-sha256 ec56e13586aa92d9dfb506964775dcfbd58d4a89c8704549be124fc6cba4a1c1 --freeze /home/carzygod/case-manager-build/freeze183-initial.json --freeze-sha256 5079b53b7e451f62566fda45c9beb290a0a06617cf12816c1caa6cdd6da34cf5 --output /home/carzygod/case-manager-checks/183-source-initial
/usr/bin/python3 -I -B - <<'PY'
from pathlib import Path
import hashlib,json,unittest,io,sys,os
R=Path("/home/carzygod/case-manager-checks/183-source-initial");f=json.loads(Path("/home/carzygod/case-manager-build/freeze183-initial.json").read_text());pins={p:h for p,h in f["source_file_sha256"].items()if p.startswith("app/scripts/")};sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();assert all(sha(R/p)==h for p,h in pins.items());sys.path.insert(0,str(R/"app/scripts"));suite=unittest.TestSuite()
for name in("test_component_receipts","test_component_plan183","test_component_builder183","test_component_validation183","test_run_component_experiment183","skill_release_packaging_test","test_optimization_batch183","test_current_state","test_development_wave"):suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite);v={"increment":183,"source_attempt":"initial","source_sha256":f["source_sha256"],"source_unchanged":all(sha(R/p)==h for p,h in pins.items()),"source_pins":pins,"passed":result.wasSuccessful(),"tests":result.testsRun,"errors":len(result.errors),"failures":len(result.failures),"skips":len(result.skipped),"output":log.getvalue(),"uid":os.getuid(),"production_touched":False};print(json.dumps(v));raise SystemExit(0 if v["passed"]else 1)
PY
