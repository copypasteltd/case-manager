"""183 experiment orchestration fixtures: no compiler, SSH or production effects."""
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
import hashlib
import ast
import json
import tempfile
import unittest
import run_component_experiment183 as runner
from bundle import ReleaseError, canonical, digest

class Experiment183Tests(unittest.TestCase):
 def setUp(self):
  temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name);self.file=self.root/runner.FIXTURE_PATH;self.file.parent.mkdir(parents=True);self.file.write_bytes(b"canonical source");self.original=self.file.read_bytes();self.freeze={"increment":183,"passed":True,"tests_executed":False,"source_file_sha256":{runner.FIXTURE_PATH:digest(self.original)}};h=hashlib.sha256();h.update(runner.FIXTURE_PATH.encode()+bytes([0])+digest(self.original).encode()+bytes([0]));self.freeze["source_sha256"]=h.hexdigest();self.fp=self.root/"freeze.json";self.fp.write_bytes(canonical(self.freeze));self.output=self.root/"app/.local/experiment"
 def inputs(self):return [{"path":runner.FIXTURE_PATH,"bytes":self.file.stat().st_size,"sha256":digest(self.file.read_bytes())}]
 def context(self,fail=None,concurrent=False):
  from contextlib import ExitStack
  stack=ExitStack();calls=[];stack.enter_context(patch.object(runner,"ROOT",self.root));stack.enter_context(patch.object(runner,"os",SimpleNamespace(name="posix",getuid=lambda:1000)));stack.enter_context(patch.object(runner.builder,"inputs",side_effect=self.inputs));stack.enter_context(patch.object(runner.builder,"plan_reuse",side_effect=lambda *args:{"compiler_count":0 if self.file.read_bytes()==self.original else 1}));stack.enter_context(patch.object(runner,"validate_component_experiment",return_value={"recorded":True}));stack.enter_context(patch.object(runner.subprocess,"check_output",return_value=b"a"*40))
  def build(path,**kwargs):
   path=Path(path);calls.append(path.name);path.mkdir(parents=True);(path/"components.json").write_bytes(canonical({"fixture":path.name}));matching=bool(kwargs);names=runner.builder.COMPONENTS;fresh=5 if not matching else (0 if self.file.read_bytes()==self.original else 1)
   if path.name=="candidate-matching" and concurrent:self.file.write_bytes(b"concurrent unexpected change")
   if path.name==fail:raise ReleaseError("fixture compile refused")
   return {"component_receipt_sha256":"a"*64,"commands":[{}]*fresh,"component_builds":[{"component":name,"status":"fresh"if not matching or fresh and name=="web"else"reused"}for name in names]}
  stack.enter_context(patch.object(runner.builder,"build",side_effect=build));return stack,calls
 def test_exact_declared_fixture_is_restored_and_four_builds_are_separate(self):
  context,calls=self.context()
  with context:value=runner.run(self.output,self.fp,digest(self.fp.read_bytes()))
  self.assertEqual(calls,["baseline-fresh","unchanged-matching","candidate-matching","candidate-fresh"]);self.assertEqual(self.file.read_bytes(),self.original);self.assertTrue(value["candidate_is_fixture_only"]);self.assertTrue(value["source_unchanged_after_restoration"]);self.assertEqual(value["candidate"]["path"],runner.FIXTURE_PATH);self.assertFalse(value["production_touched"]);self.assertTrue((self.output/"experiment.json").is_file())
 def test_candidate_compile_failure_restores_exact_original_without_success_receipt(self):
  context,calls=self.context(fail="candidate-matching")
  with context,self.assertRaises(ReleaseError):runner.run(self.output,self.fp,digest(self.fp.read_bytes()))
  self.assertEqual(self.file.read_bytes(),self.original);self.assertNotIn("candidate-fresh",calls);self.assertFalse((self.output/"experiment.json").exists())
 def test_concurrent_unexpected_candidate_is_not_overwritten_or_marked_passed(self):
  context,calls=self.context(concurrent=True)
  with context,self.assertRaises(ReleaseError):runner.run(self.output,self.fp,digest(self.fp.read_bytes()))
  self.assertEqual(self.file.read_bytes(),b"concurrent unexpected change");self.assertFalse((self.output/"experiment.json").exists())
 def test_wrong_pin_wrong_increment_or_already_used_output_refuse_before_compile(self):
  for mode in("pin","increment","output"):
   with self.subTest(mode=mode):
    context,calls=self.context();pin=digest(self.fp.read_bytes())
    if mode=="pin":pin="0"*64
    if mode=="increment":self.freeze["increment"]=182;self.fp.write_bytes(canonical(self.freeze));pin=digest(self.fp.read_bytes())
    if mode=="output":self.output.mkdir(parents=True)
    with context,self.assertRaises(ReleaseError):runner.run(self.output,self.fp,pin)
    self.assertEqual(calls,[]);self.assertEqual(self.file.read_bytes(),self.original)
    if mode=="increment":self.freeze["increment"]=183;self.fp.write_bytes(canonical(self.freeze))
 def test_source_seal_rejects_traversal_alias_missing_and_changed_bytes(self):
  self.assertTrue(runner.verify_sources(self.root,self.freeze))
  for name in("../other","/absolute","C:/drive","app//web","app/./web","app/../web","app"+chr(92)+"web"):
   with self.subTest(name=name),self.assertRaises(ReleaseError):runner.verify_sources(self.root,{**self.freeze,"source_file_sha256":{name:"a"*64}})
  self.file.write_bytes(b"changed")
  with self.assertRaises(ReleaseError):runner.verify_sources(self.root,self.freeze)
 def test_isolated_entry_declares_local_tool_path_before_import(self):
  tree=ast.parse(Path(runner.__file__).read_text(encoding="utf-8"));binding=next(n for n in tree.body if isinstance(n,ast.Expr)and isinstance(n.value,ast.Call)and isinstance(n.value.func,ast.Attribute)and n.value.func.attr=="insert");first=next(n for n in tree.body if isinstance(n,ast.Import)and any(x.name=="build_production_release"for x in n.names));self.assertLess(binding.lineno,first.lineno);self.assertEqual(binding.value.args[0].value,0);self.assertIn("resolve",ast.unparse(binding));self.assertIn("__file__",ast.unparse(binding))
 def test_cli_forwards_explicit_source_and_output_without_executing_build(self):
  value={"increment":183,"passed":True,"source_sha256":"a"*64,"candidate_is_fixture_only":True,"summary":{}}
  with patch.object(runner,"run",return_value=value)as run,patch("sys.stdout"):runner.main(["--output",str(self.output),"--freeze",str(self.fp),"--freeze-sha256","b"*64])
  run.assert_called_once_with(self.output,self.fp,"b"*64)

if __name__=="__main__":unittest.main()
