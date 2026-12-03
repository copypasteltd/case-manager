"""185read-only Wave CLI contracts; execution collectors remain separate."""
import contextlib
import hashlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import development_wave as wave
import ci_impact185 as impact

class ImpactWaveBoundaryTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.app=self.root/"app";self.app.mkdir();self.addCleanup(patch.stopall);patch.object(wave,"ROOT",self.root).start();patch.object(wave,"APP",self.app).start()
  self.source=self.app/"web/src/App.tsx";self.source.parent.mkdir(parents=True);self.source.write_bytes(b"source-A")
  self.plan_path=self.root/"docs/development/185-batch-code-plan.json";self.plan_path.parent.mkdir(parents=True);scope=self.root/"docs/delivery/04-current-scope.json";scope.parent.mkdir();scope.write_text(json.dumps({"items":[{"id":"GAP-01","status":"active"}]}))
  self.audit=self.root/"docs/development/185-audit/GAP-01.md";self.audit.parent.mkdir();self.audit.write_text("scope-reviewed")
  self.declared={"increment":185,"code_wave_complete":True,"code_tasks":[{"id":"C185","state":"implemented"}],"packages":[{"id":"GAP-01","audit_state":"reviewed","audit_record":self.audit.relative_to(self.root).as_posix(),"implementation_locations":[self.source.relative_to(self.root).as_posix()],"acceptance_state":"open"}]};self.save_plan()
  self.names=[self.source.relative_to(self.root).as_posix(),self.plan_path.relative_to(self.root).as_posix()];patch.object(wave.Wave,"sources",return_value=self.names).start();self.w=wave.Wave(185);self.before=self.root/"before.json";self.after=self.root/"after.json";self.write_record(self.before);self.write_record(self.after)
 def save_plan(self):self.plan_path.write_text(json.dumps(self.declared),encoding="utf-8")
 def record(self,binding=None,increment=185):
  binding=self.w.binding(self.names)if binding is None else binding;return {"passed":True,"increment":increment,"attempt":"initial","code_wave_complete":True,"tests_executed":False,"source_file_sha256":binding,"source_sha256":self.w.digest(binding),"archive":{"file":"docs/quality/evidence/batch-round-185/code-wave-initial.zip","sha256":"a"*64}}
 def write_record(self,path,record=None):path.write_bytes(impact.canonical(self.record()if record is None else record))
 def invoke(self,mode="affected"):return self.w.impact(self.before,wave.sha(self.before),self.after,wave.sha(self.after),mode)
 def tree(self):return {p.relative_to(self.root).as_posix():p.read_bytes()for p in self.root.rglob("*")if p.is_file()}
 def test_valid_plan_has_current_wave_binding_without_any_process_or_output_write(self):
  before=self.tree()
  with patch.object(wave.subprocess,"run")as run,patch.object(wave.subprocess,"Popen")as child:
   result=self.invoke()
  run.assert_not_called();child.assert_not_called();self.assertEqual(self.tree(),before);self.assertFalse(self.w.private.exists());self.assertFalse(self.w.evidence.exists());self.assertTrue(result["current_wave_verified"]);self.assertEqual(result["current_wave_increment"],185);self.assertFalse(result["tests_executed"]);self.assertFalse(result["automatic_reuse"]);digest=result.pop("plan_sha256");self.assertEqual(hashlib.sha256(impact.canonical(result)).hexdigest(),digest)
 def test_bad_pin_is_rejected_before_checking_or_creating_current_wave(self):
  with patch.object(self.w,"plan")as plan,patch.object(wave.subprocess,"run")as child:
   with self.assertRaises(ValueError):self.w.impact(self.before,"0"*64,self.after,wave.sha(self.after))
  plan.assert_not_called();child.assert_not_called();self.assertFalse(self.w.private.exists())
 def test_after_record_must_match_complete_actual_current_wave(self):
  self.source.write_bytes(b"changedafterseal")
  with patch.object(wave.subprocess,"Popen")as child:
   with self.assertRaisesRegex(ValueError,"complete current"):self.invoke()
  child.assert_not_called();self.assertFalse(self.w.private.exists())
 def test_missing_current_input_and_wrong_after_increment_are_refused(self):
  binding=self.w.binding(self.names);binding.pop(self.names[0]);self.write_record(self.after,self.record(binding))
  with self.assertRaisesRegex(ValueError,"complete current"):self.invoke()
  self.write_record(self.after,self.record(increment=184))
  with self.assertRaisesRegex(ValueError,"complete current"):self.invoke()
 def test_incomplete_numbered_review_and_last_task_cannot_generate_current_plan(self):
  for mutate in(lambda:self.declared["packages"][0].update(audit_state="pending"),lambda:self.declared["code_tasks"][0].update(state="pending")):
   mutate();self.save_plan();self.write_record(self.after)
   with self.assertRaises(ValueError):self.invoke()
   self.declared["packages"][0]["audit_state"]="reviewed";self.declared["code_tasks"][0]["state"]="implemented"
 def test_full_mode_is_explicit_and_does_not_call_execute(self):
  with patch.object(wave.Wave,"execute")as execute:
   result=self.invoke("full")
  execute.assert_not_called();self.assertEqual(result["mode"],"full");self.assertFalse(result["tests_executed"]);self.assertFalse(result["native_proof"])
 def test_main_requires_four_pins_and_rejects_execution_steps(self):
  for args in(["--increment","185","impact"],["--increment","185","impact","--before","before","--before-sha256","a"*64,"--after","after","--after-sha256","b"*64,"--steps","web-tests"]):
   with patch.object(sys,"argv",["wave",*args]),patch.object(wave.Wave,"impact")as planner,contextlib.redirect_stderr(io.StringIO()):
    with self.assertRaises(SystemExit)as caught:wave.main()
   self.assertEqual(caught.exception.code,2);planner.assert_not_called()
 def test_main_rejects_impact_flags_on_freeze_and_preserves_old_execution(self):
  with patch.object(sys,"argv",["wave","--increment","185","freeze","--before","before"]),patch.object(wave.Wave,"freeze")as freeze,contextlib.redirect_stderr(io.StringIO()):
   with self.assertRaises(SystemExit):wave.main()
  freeze.assert_not_called()
  with patch.object(sys,"argv",["wave","--increment","185","release","--steps","wave-tool-tests"]),patch.object(wave.Wave,"execute",return_value=7)as execute:
   self.assertEqual(wave.main(),7)
  execute.assert_called_once_with("release","initial","wave-tool-tests")
 def test_main_prints_exact_plan_but_generic_error_does_not_echo_input_secrets(self):
  args=["wave","--increment","185","impact","--before",str(self.before),"--before-sha256",wave.sha(self.before),"--after",str(self.after),"--after-sha256",wave.sha(self.after)]
  with patch.object(sys,"argv",args),contextlib.redirect_stdout(io.StringIO())as out:
   self.assertEqual(wave.main(),0)
  result=json.loads(out.getvalue());self.assertTrue(result["current_wave_verified"]);self.assertFalse(result["tests_executed"])
  with patch.object(sys,"argv",args),patch.object(wave.Wave,"impact",side_effect=ValueError("private-test-secret")),contextlib.redirect_stdout(io.StringIO())as out,contextlib.redirect_stderr(io.StringIO())as err:
   self.assertEqual(wave.main(),2)
  self.assertEqual(out.getvalue(),"");self.assertNotIn("private-test-secret",err.getvalue())
 def test_importing_planner_during_readonly_call_does_not_enable_bytecode_writes(self):
  old=sys.dont_write_bytecode
  try:
   sys.dont_write_bytecode=False;self.invoke();self.assertFalse(sys.dont_write_bytecode)
  finally:sys.dont_write_bytecode=old
 def test_catalog_keeps_existing_five_native_required_ids_without_claiming_execution(self):
  import native_ci_release as ci
  result=self.invoke("full");row=next(row for row in result["catalog"]if row["id"]=="linux-release-boundaries")
  self.assertEqual(row["required_test_ids"],[*ci.LINUX_REQUIRED_TESTS,ci.POSIX_REQUIRED_TEST]);self.assertTrue(row["required"]);self.assertFalse(row["environment_requirements"]["implicit_windows_skip"]);self.assertFalse(row["native_proof"]);self.assertEqual(row["execution_state"],"not_run")
 def test_release_consumers_include_planner_and_all_new_cases_not_mobile_source(self):
  names=["app/scripts/ci_impact185.py","app/scripts/test_ci_impact185.py","app/scripts/test_ci_impact_integration185.py","app/scripts/test_optimization_batch185.py","app/web/src/App.tsx"]
  with patch.object(wave.Wave,"sources",return_value=names):self.assertEqual(self.w.consumers("release"),names[:-1])

if __name__=="__main__":unittest.main()
