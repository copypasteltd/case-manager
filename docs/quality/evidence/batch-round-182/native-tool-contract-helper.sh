#!/usr/bin/env bash
set -euo pipefail
/usr/bin/python3 -I -B /home/carzygod/case-manager-build/extract182-source.py --archive /home/carzygod/case-manager-build/source182-repair1.zip --archive-sha256 85d68e4039545ff9bc0e866f6ebe0fcc3a0d04e2a295bd76b6b008b92faf13e9 --freeze /home/carzygod/case-manager-build/freeze182-repair1.json --freeze-sha256 b471788a33e43abc31c11c41de4e7ab15d45717b9e12143edf60cc7c56772680 --output /home/carzygod/case-manager-checks/182-source-repair1
/usr/bin/python3 -I -B - <<'PY'
from pathlib import Path
import hashlib,json,unittest,io,sys,os
root=Path("/home/carzygod/case-manager-checks/182-source-repair1");scripts=root/"app/scripts"
pins=json.loads("{\"current_state.py\":\"f346ece9af630ce9256b9b4fd8fec51551202d299f012adfa490dc2361701a08\",\"test_current_state.py\":\"386254f25d445061800155eb761e3083b848e4995cffb9c5bfbfe93ee0471c64\",\"development_wave.py\":\"c4662723be19f8587575264ecf8f58851d73c0787022c9d1b7c7a7221af316ff\",\"test_development_wave.py\":\"32209dc9912e0f5527b6a39bc6e4cd8f02df3b7181b1d0a09a7178c612845156\",\"run_optimization_batch.py\":\"777032f154516db2646dda245e5ddf8737ca938a05bc9e67ccef93d84b671f7d\",\"test_optimization_batch182.py\":\"9ddbbcc984e672fe762511ebd66a76e8b2781d9dbcde97af35adb6696d942b4a\"}")
assert all(hashlib.sha256((scripts/n).read_bytes()).hexdigest()==h for n,h in pins.items())
sys.path.insert(0,str(scripts));suite=unittest.TestSuite()
for name in("test_current_state","test_development_wave","test_optimization_batch182"):suite.addTests(unittest.defaultTestLoader.loadTestsFromName(name))
log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
print(json.dumps({"increment":182,"source_attempt":"repair1","source_sha256":"5f8a9d292524d09f20b16f82d9430b13412f68c459b319ed320944d7286443cb","source_pins":pins,"passed":result.wasSuccessful(),"tests":result.testsRun,"errors":len(result.errors),"failures":len(result.failures),"skips":len(result.skipped),"output":log.getvalue(),"log_sha256":hashlib.sha256(log.getvalue().encode()).hexdigest(),"uid":os.getuid(),"production_touched":False,"client_tests_repeated":False}))
raise SystemExit(0 if result.wasSuccessful()else 1)
PY
