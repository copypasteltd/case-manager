"""Exercise initial HTTP groups not reached after the retained observation fixture panic.
Source is unchanged. Selection is independently recorded before fixture setup.
"""
from pathlib import Path
import sys,json,hashlib
ROOT=Path(__file__).resolve().parents[1]/"case-manager";sys.path.insert(0,str(ROOT/"app/scripts"))
import run_optimization_batch as batch
from development_wave import write_once
selector="Test(PlatformIntegration|ProjectTemplateInitialization)"
w=batch.Wave(171);path=w.evidence/"supplemental-selection-repair3-extra.json"
write_once(path,{"increment":171,"source_unchanged":True,"selection":selector,"packages":["./internal/httpapi"],"why":"Initial HTTP package panic prevented later platform/template groups; explicitly run previously unexecuted groups, not a passing outcome substitution.","selection_wrapper_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),"collector_sha256":batch.sha(Path(batch.__file__))})
original=batch.commands
def commands(phase,plan,env):
 if phase!="native":return original(phase,plan,env)
 go=batch.native_go(env)
 return [("native-tests",[go,"test","-buildvcs=false","-mod=readonly","./internal/httpapi","-run",selector,"-count=1","-p=1","-timeout=25m","-json"],batch.APP/"backend")]
batch.commands=commands
raise SystemExit(batch.execute(171,"native","repair3-extra"))
