"""Synthetic offline current-state fixtures; execute only after the whole-wave seal.

No services, commands, network, credentials, repository receipt rewrites or
real deployment are needed. These fixtures are not execution evidence.
"""
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import current_state as current


class CurrentStateBoundary(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.sources = []
        self.source_hash = hashlib.sha256(b"synthetic-source").hexdigest()
        self.inventory = {"app/synthetic.py": self.source_hash}
        digest = hashlib.sha256()
        for name, value in self.inventory.items():
            digest.update(name.encode() + b"\0" + value.encode() + b"\0")
        self.digest = digest.hexdigest()
        scope = {"required_clients": ["Web", "WeChat", "Douyin", "Android"], "items": [
            {"id": identifier, "name": "Synthetic " + identifier, "status": "excluded" if identifier in current.EXCLUDED_IDS else "active", "priority": "P1"}
            for identifier in current.REGISTERED_IDS]}
        backlog = {"excluded_gap_ids": list(current.EXCLUDED_IDS), "items": [
            {"id": identifier, "title": "Synthetic " + identifier, "priority": "P1", "gaps": ["GAP-01"], "dependencies": []}
            for identifier in current.OPT_IDS]}
        plan = {"increment": 171, "packages": [{"id": identifier} for identifier in current.ACTIVE_IDS],
                "optimization_dispositions": [{"id": identifier} for identifier in current.OPT_IDS],
                "code_wave_complete": False, "code_tasks": [{"id": "C171-01", "state": "in_progress"}]}
        self.add_source("scope", "scope", "docs/delivery/scope.json", scope)
        self.add_source("backlog", "backlog", "docs/development/backlog.json", backlog)
        self.add_source("plan", "plan", "docs/development/plan.json", plan, retention="snapshot", increment=171)
        freeze = self.add_source("freeze", "source-freeze", "docs/quality/evidence/freeze.json",
                                 {"source_file_sha256": self.inventory, "source_sha256": self.digest, "code_wave_complete": True})
        freeze["digest_binding"] = {"algorithm": "path-nul-sha256-nul", "files_pointer": "/source_file_sha256", "digest_pointer": "/source_sha256"}
        deploy = self.add_source("deploy", "deployment", "docs/quality/evidence/deploy.json",
                                 {"deployed": True, "formal_open": True, "production_ready": False, "source_sha256": self.digest})
        deploy["source_links"] = [{"pointer": "/source_sha256", "source": "freeze", "source_pointer": "/source_sha256"}]
        self.sources.append({"id": "future", "role": "future-result", "increment": 171, "retention": "future", "sha256": None,
                             "path": "docs/quality/evidence/future.json", "expected_projections": []})
        self.binding = self.ref("freeze", "/source_sha256", self.digest)
        self.state = {"format": 1, "increment": 171, "delivery_phase": "in_progress", "backlog_source": "backlog", "plan_source": "plan",
                      "scope": {"source": "scope", "registered_ids": list(current.REGISTERED_IDS), "active_ids": list(current.ACTIVE_IDS),
                                "excluded_ids": list(current.EXCLUDED_IDS), "required_clients": scope["required_clients"], "formal_acceptance_state": "open"},
                      "sources": self.sources,
                      "baseline_layers": {
                          "code": self.layer("partial", "reused", [self.ref("freeze", "/code_wave_complete", True)], self.binding),
                          "local-test": self.layer(), "deployed": self.layer("recorded", "reused", [self.ref("deploy", "/deployed", True)]),
                          "config": self.layer(), "accepted": self.layer("open", "reused", [self.ref("deploy", "/formal_open", True)])},
                      "baseline_facts": [{"key": "production_ready", "layer": "accepted", "evidence": "reused", "ref": self.ref("deploy", "/production_ready", False)}],
                      "packages": [], "optimizations": []}
        for identifier in current.ACTIVE_IDS:
            self.state["packages"].append({"id": identifier, "name": "Synthetic " + identifier, "priority": "P1", "formal_state": "open",
                                          "remaining": "Company decision and independent acceptance remain open", "company_inputs": ["Synthetic policy"],
                                          "layers": {name: self.layer("open" if name == "accepted" else "not_assessed") for name in current.LAYERS}})
        for row in backlog["items"]:
            self.state["optimizations"].append({**row, "initial_status": "pending", "status": "pending", "plan_disposition": "declared_current_wave",
                                               "this_round": {"planned_task_ids": ["C171-01"], "planned_scope": [row["title"]], "implemented_scope": [], "evidence_refs": []},
                                               "next_work": "Pending exact source-bound evidence", "company_inputs": ["Synthetic policy"],
                                               "measurement": {"status": "not_measured", "required_check": "No fabricated timing", "observations": []},
                                               "layers": {name: self.layer("open" if name == "accepted" else "pending") for name in current.LAYERS}})
        self.save_state()

    @staticmethod
    def ref(source, pointer, equals):
        return {"source": source, "pointer": pointer, "equals": equals}

    @staticmethod
    def layer(state="not_assessed", evidence="deferred", refs=None, binding=None):
        result = {"state": state, "evidence": evidence, "refs": refs or [], "note": "Explicit synthetic boundary; not full acceptance"}
        if binding:
            result["source_hash_ref"] = binding
        return result

    def save(self, name, value):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(current.canonical(value))
        return current.sha256(target.read_bytes())

    def add_source(self, identity, role, name, value, retention="immutable", increment=169):
        source = {"id": identity, "role": role, "path": name, "retention": retention, "increment": increment,
                  "sha256": self.save(name, value), "expected_projections": []}
        self.sources.append(source)
        return source

    def save_state(self):
        return self.save(current.STATE_PATH, self.state)

    def validate(self):
        return current.validate_state(self.state, self.root)

    def plan(self):
        digest = self.save_state()
        return current.plan_projection(self.state, self.validate(), self.root, state_sha256=digest)

    def adopt_result(self):
        future = self.sources[-1]
        future["sha256"] = self.save(future["path"], {"source_sha256": self.digest, "specific": {"implemented": True, "passed": True}})
        future["expected_projections"] = [{"pointer": "/specific/passed", "equals": True}]
        future["source_links"] = [{"pointer": "/source_sha256", "source": "freeze", "source_pointer": "/source_sha256"}]
        row = self.state["optimizations"][0]
        row["status"] = "partial"
        row["layers"]["code"] = self.layer("partial", "fresh", [self.ref("future", "/specific/implemented", True)], self.ref("future", "/source_sha256", self.digest))
        row["this_round"]["implemented_scope"] = ["Only the exact synthetic subtask"]
        row["this_round"]["evidence_refs"] = [self.ref("future", "/specific/implemented", True)]

    def test_new_increment_requires_exact_plan_and_does_not_relabel_prior_facts(self):
        self.adopt_result()
        self.state["increment"] = 172
        with self.assertRaisesRegex(current.StateError, "Plan increment differs"):
            self.validate()
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":172,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()
        self.state["optimizations"][0]["layers"]["code"]["evidence"] = "reused"
        report = self.validate()
        self.assertTrue(report["valid"])
        self.assertIn("# 172", current.render_markdown(self.state, report))
        for bad in (True, 172.0, "172", 186):
            self.state["increment"] = bad
            with self.assertRaisesRegex(current.StateError, "Unsupported"):
                self.validate()

    def test_complete_original_register_and_missing_future_stay_pending(self):
        report = self.validate()
        self.assertEqual(report["counts"], {"registered": 28, "active": 23, "excluded": 5, "optimizations": 34, "formal_open": 23})
        self.assertEqual(report["sources"]["future"]["state"], "pending")
        self.assertTrue(all(row["status"] == "pending" for row in self.state["optimizations"]))

    def test_immutable_exact_byte_change_rejected(self):
        path = self.root / self.sources[4]["path"]
        path.write_bytes(path.read_bytes() + b"\r\n")
        with self.assertRaisesRegex(current.StateError, "SHA-256 mismatch"):
            self.validate()

    def test_plan_drift_warns_but_independently_pinned_result_still_validates(self):
        self.adopt_result()
        self.save(self.sources[2]["path"], {"increment": 171, "code_wave_complete": True})
        report = self.validate()
        self.assertEqual(report["sources"]["plan"]["state"], "snapshot_drift")
        self.assertEqual(report["sources"]["future"]["state"], "verified")
        self.assertEqual(self.state["optimizations"][1]["status"], "pending")

    def test_available_unpinned_result_is_not_implementation(self):
        self.save(self.sources[-1]["path"], {"passed": True, "code_wave_complete": True})
        self.assertEqual(self.validate()["sources"]["future"]["state"], "available_unpinned")
        self.assertEqual(self.state["optimizations"][0]["status"], "pending")

    def test_future_fact_without_pinning_is_rejected(self):
        self.save(self.sources[-1]["path"], {"passed": True})
        self.state["optimizations"][0]["layers"]["local-test"] = self.layer("partial", "fresh", [self.ref("future", "/passed", True)], self.binding)
        with self.assertRaises(current.StateError):
            self.validate()

    def test_explicit_projection_must_match_actual_type_and_value(self):
        self.sources[4]["expected_projections"] = [{"pointer": "/production_ready", "equals": 0}]
        with self.assertRaisesRegex(current.StateError, "differs from actual"):
            self.validate()

    def test_source_inventory_digest_and_receipt_link_are_verified(self):
        freeze = self.sources[3]
        freeze["sha256"] = self.save(freeze["path"], {"source_file_sha256": self.inventory, "source_sha256": "f" * 64, "code_wave_complete": True})
        with self.assertRaises(current.StateError):
            self.validate()

    def test_aggregate_or_plan_title_cannot_promote_all_work(self):
        row = self.state["optimizations"][0]
        row["this_round"]["implemented_scope"] = [row["title"]]
        row["this_round"]["evidence_refs"] = [self.ref("plan", "/code_wave_complete", False)]
        with self.assertRaisesRegex(current.StateError, "plan declaration"):
            self.validate()

    def test_positive_optimization_needs_source_inventory_not_arbitrary_hash(self):
        self.adopt_result()
        self.sources[-1].pop("source_links")
        with self.assertRaisesRegex(current.StateError, "verified source inventory"):
            self.validate()

    def test_historical_receipt_cannot_be_relabelled_fresh(self):
        self.state["baseline_layers"]["deployed"]["evidence"] = "fresh"
        self.state["baseline_layers"]["deployed"]["source_hash_ref"] = self.binding
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()

    def test_23_open_and_5_excluded_cannot_be_closed_or_removed(self):
        for mutation in (lambda: self.state["scope"]["excluded_ids"].pop(),
                         lambda: self.state["packages"][0].update(formal_state="done"),
                         lambda: self.state["packages"].pop(),
                         lambda: self.state["optimizations"][0].update(status="done")):
            with self.subTest(mutation=mutation):
                saved = copy.deepcopy(self.state)
                mutation()
                with self.assertRaises(current.StateError):
                    self.validate()
                self.state = saved

    def test_pointer_escapes_null_and_strict_array_indexes(self):
        document = {"a/b": {"~x": [None, False]}}
        self.assertIsNone(current.pointer(document, "/a~1b/~0x/0"))
        self.assertIs(current.pointer(document, "/a~1b/~0x/1"), False)
        for path in ("/a~2b", "/a~1b/~0x/01", "/a~1b/~0x/-", "/missing"):
            with self.assertRaises(current.StateError):
                current.pointer(document, path)

    def test_private_traversal_absolute_and_alternate_stream_paths_rejected(self):
        for path in ("../README.md", "docs/delivery/../../AGENTS.md", "C:/private.json", "app/.local/private.json", "docs/delivery/.env.json", "docs/delivery/credential.json", "docs\\delivery\\scope.json"):
            with self.subTest(path=path), self.assertRaises(current.StateError):
                current.controlled_path(self.root, path)
        with patch.object(Path, "is_symlink", return_value=True), self.assertRaisesRegex(current.StateError, "Symbolic-link"):
            current.controlled_path(self.root, "docs/delivery/scope.json")

    def test_duplicate_keys_and_nonfinite_json_rejected(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":Infinity}'):
            with self.subTest(raw=raw), self.assertRaises(current.StateError):
                current.decode(raw)

    def test_plan_is_read_only_and_apply_requires_exact_plan(self):
        plan, text = self.plan()
        self.assertFalse((self.root / current.PROJECTION_PATH).exists())
        with self.assertRaisesRegex(current.StateError, "plan changed"):
            current.apply_projection(plan, text, "0" * 64, self.root)
        result = current.apply_projection(plan, text, plan["plan_sha256"], self.root)
        self.assertTrue(result["writes_applied"])
        self.assertTrue((self.root / current.PROJECTION_PATH).read_text(encoding="utf-8").startswith(current.MARKER))
        next_plan, next_text = self.plan()
        self.assertEqual(next_plan["targets"][0]["operation"], "unchanged")
        self.assertFalse(current.apply_projection(next_plan, next_text, next_plan["plan_sha256"], self.root)["writes_applied"])

    def test_unowned_or_changed_destination_is_not_overwritten(self):
        path = self.root / current.PROJECTION_PATH
        path.write_text("user-authored historical text\n", encoding="utf-8")
        with self.assertRaisesRegex(current.StateError, "unowned"):
            self.plan()
        path.write_bytes((current.MARKER + "\r\nDraft\r\n").encode("utf-8"))
        plan, text = self.plan()
        path.write_text(current.MARKER + "\nConcurrent edit\n", encoding="utf-8")
        with self.assertRaisesRegex(current.StateError, "destination changed"):
            current.apply_projection(plan, text, plan["plan_sha256"], self.root)

    def test_state_or_future_input_changed_after_plan_rejected(self):
        plan, text = self.plan()
        self.save(self.sources[-1]["path"], {"passed": True})
        with self.assertRaisesRegex(current.StateError, "Evidence changed"):
            current.apply_projection(plan, text, plan["plan_sha256"], self.root)
        plan, text = self.plan()
        self.state["delivery_phase"] = "source_complete"
        self.save_state()
        with self.assertRaisesRegex(current.StateError, "Current-state changed"):
            current.apply_projection(plan, text, plan["plan_sha256"], self.root)

    def test_render_escapes_source_text_and_distinguishes_layers(self):
        self.state["optimizations"][0]["next_work"] = "<script>not code</script>|future"
        report = self.validate()
        text = current.render_markdown(self.state, report)
        self.assertNotIn("<script>", text)
        self.assertIn("&lt;script&gt;", text)
        self.assertIn("local-test", text)
        self.assertIn("not_measured", text)

    def test_owned_operations_increment_keeps_exact_current_plan_and_reused_receipts(self):
        self.state["increment"] = 173
        self.sources[2]["increment"] = 173
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":173,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        report = self.validate()
        self.assertTrue(report["valid"])
        self.assertIn("# 173", current.render_markdown(self.state, report))
        # Source support is not target activation or formal acceptance.
        self.assertEqual(self.state["baseline_layers"]["deployed"]["evidence"], "reused")
        self.state["optimizations"][0]["status"] = "partial"
        self.state["optimizations"][0]["layers"]["code"] = self.layer("partial", "fresh", [self.ref("freeze", "/code_wave_complete", True)], self.binding)
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()

    def test_navigation_evidence_increment_remains_explicit_and_source_bound(self):
        self.state["increment"] = 174
        self.sources[2]["increment"] = 174
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":174,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        report = self.validate()
        self.assertTrue(report["valid"])
        self.assertIn("# 174", current.render_markdown(self.state, report))
        self.state["optimizations"][0]["status"] = "partial"
        self.state["optimizations"][0]["layers"]["code"] = self.layer("partial", "fresh", [self.ref("freeze", "/code_wave_complete", True)], self.binding)
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()

    def test_measurement_increment_does_not_promote_prior_evidence_or_tuning(self):
        self.state["increment"] = 175
        self.sources[2]["increment"] = 175
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":175,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 175", current.render_markdown(self.state, self.validate()))
        self.state["optimizations"][0]["status"] = "partial"
        self.state["optimizations"][0]["layers"]["local-test"] = self.layer("partial", "fresh", [self.ref("freeze", "/code_wave_complete", True)], self.binding)
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()

    def test_optimization_increment_requires_exact_new_source_not_baseline_measurement(self):
        self.state["increment"] = 176
        self.sources[2]["increment"] = 176
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":176,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 176", current.render_markdown(self.state, self.validate()))
        self.state["optimizations"][0]["status"] = "partial"
        self.state["optimizations"][0]["layers"]["local-test"] = self.layer("partial", "fresh", [self.ref("freeze", "/code_wave_complete", True)], self.binding)
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()

    def test_compatible_deployment_increment_requires_exact_new_plan_and_receipts(self):
        self.state["increment"] = 177
        self.sources[2]["increment"] = 177
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":177,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 177", current.render_markdown(self.state, self.validate()))
        self.state["optimizations"][0]["status"] = "partial"
        self.state["optimizations"][0]["layers"]["deployed"] = self.layer("partial", "fresh", [self.ref("freeze", "/code_wave_complete", True)], self.binding)
        with self.assertRaisesRegex(current.StateError, "Historical evidence"):
            self.validate()

    def target178_fixture(self):
        self.state["increment"] = 178
        self.sources[2]["increment"] = 178
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":178,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        inventory = {"app/artifact.py": "a" * 64}
        bound = hashlib.sha256(b"app/artifact.py\0" + b"a" * 64 + b"\0").hexdigest()
        freeze = self.add_source("artifact-freeze", "source-freeze", "docs/quality/evidence/artifact-freeze.json", {"source_file_sha256":inventory,"source_sha256":bound})
        freeze["digest_binding"] = {"algorithm":"path-nul-sha256-nul","files_pointer":"/source_file_sha256","digest_pointer":"/source_sha256"}
        manifest = "b" * 64
        receipt = {"deployed":True,"source_sha256":self.digest,"artifact_source_sha256":bound,
                   "artifact":{"release_id":"r-"+manifest[:24],"manifest_sha256":manifest},
                   "target":{"verified":True,"configuration_id":"synthetic-current","configuration_sha256":"c"*64}}
        source = self.add_source("current-deployment", "deployment", "docs/quality/evidence/current-deployment.json", receipt, increment=177)
        source["source_links"] = [{"pointer":"/source_sha256","source":"freeze","source_pointer":"/source_sha256"},
                                  {"pointer":"/artifact_source_sha256","source":"artifact-freeze","source_pointer":"/source_sha256"}]
        values = {"release_id":receipt["artifact"]["release_id"],"manifest_sha256":manifest,
                  "configuration_id":"synthetic-current","configuration_sha256":"c"*64,
                  "artifact_source_sha256":bound,"observer_source_sha256":self.digest}
        paths = {"release_id":"/artifact/release_id","manifest_sha256":"/artifact/manifest_sha256",
                 "configuration_id":"/target/configuration_id","configuration_sha256":"/target/configuration_sha256",
                 "artifact_source_sha256":"/artifact_source_sha256","observer_source_sha256":"/source_sha256"}
        self.state["current_target"] = {**values,"source":"current-deployment","evidence":"reused","formal_acceptance":False,
                 "refs":{k:self.ref("current-deployment",paths[k],v) for k,v in values.items()},
                 "deployed_ref":self.ref("current-deployment","/deployed",True),
                 "verified_ref":self.ref("current-deployment","/target/verified",True)}
        return receipt, source

    def test_current_target_exact_receipt_and_historical_baseline_render_separately(self):
        self.target178_fixture()
        report = self.validate()
        text = current.render_markdown(self.state, report)
        self.assertIn("Current verified deployment", text)
        self.assertIn("synthetic-current", text)
        self.assertIn("Historical169 facts, not the current target", text)
        self.assertLess(text.index("Current verified deployment"), text.index("Historical169 facts"))
        self.assertEqual(text, current.render_markdown(self.state, self.validate()))
        self.assertFalse(self.state["current_target"]["formal_acceptance"])

    def test_current_target_each_identity_near_miss_or_unpinned_ref_fails(self):
        self.target178_fixture()
        good = copy.deepcopy(self.state["current_target"])
        for key in good["refs"]:
            self.state["current_target"] = copy.deepcopy(good)
            self.state["current_target"][key] = "near-miss"
            with self.subTest(key=key), self.assertRaises(current.StateError):
                self.validate()
        for key, value in (("evidence","fresh"),("formal_acceptance",True),("source","plan"),("refs",{})):
            self.state["current_target"] = {**copy.deepcopy(good),key:value}
            with self.subTest(key=key), self.assertRaises(current.StateError):
                self.validate()
        self.state["current_target"] = copy.deepcopy(good)
        self.state["current_target"]["refs"]["manifest_sha256"]["source"] = "future"
        with self.assertRaises(current.StateError):
            self.validate()

    def test_current_target_requires_affirmative_deployed_and_verified_exact_source(self):
        receipt, source = self.target178_fixture()
        good = copy.deepcopy(receipt)
        for path in ("deployed","verified"):
            changed = copy.deepcopy(good)
            if path == "deployed": changed["deployed"] = False
            else: changed["target"]["verified"] = False
            source["sha256"] = self.save(source["path"],changed)
            with self.subTest(path=path), self.assertRaises(current.StateError):
                self.validate()
        source["sha256"] = self.save(source["path"],good)
        for key in ("deployed_ref","verified_ref"):
            original = self.state["current_target"][key]
            self.state["current_target"][key] = self.ref("deploy","/deployed",True)
            with self.subTest(key=key), self.assertRaises(current.StateError):
                self.validate()
            self.state["current_target"][key] = original
        source["source_links"] = source["source_links"][:1]
        with self.assertRaises(current.StateError):
            self.validate()

    def test_observation179_support_does_not_enable_or_redeploy_retained_target(self):
        self.target178_fixture()
        self.state["increment"] = 179
        self.sources[2]["increment"] = 179
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":179,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        report = self.validate()
        text = current.render_markdown(self.state, report)
        self.assertIn("# 179", text)
        self.assertIn("synthetic-current", text)
        self.assertEqual(self.state["current_target"]["evidence"], "reused")
        self.state["current_target"]["evidence"] = "fresh"
        with self.assertRaises(current.StateError):
            self.validate()

    def test_projection180_optimization_never_promotes_new_source_to_current_target(self):
        self.target178_fixture()
        self.state["increment"] = 180
        self.sources[2]["increment"] = 180
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":180,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 180", current.render_markdown(self.state, self.validate()))
        self.state["current_target"]["source"] = "plan"
        with self.assertRaises(current.StateError):
            self.validate()

    def test_compatible181_requires_exact_actual_target_receipt_and_separate_sources(self):
        self.target178_fixture()
        self.state["increment"] = 181
        self.sources[2]["increment"] = 181
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":181,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 181", current.render_markdown(self.state, self.validate()))
        self.state["current_target"]["deployed_ref"]["equals"] = False
        with self.assertRaises(current.StateError):
            self.validate()

    def test_client182_read_presentation_never_promotes_current_deployment(self):
        self.target178_fixture()
        self.state["increment"] = 182
        self.sources[2]["increment"] = 182
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":182,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 182", current.render_markdown(self.state, self.validate()))
        self.state["current_target"]["formal_acceptance"] = True
        with self.assertRaises(current.StateError):
            self.validate()

    def test_component183_local_builds_do_not_promote_current_deployment(self):
        self.target178_fixture()
        self.state["increment"] = 183
        self.sources[2]["increment"] = 183
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":183,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 183", current.render_markdown(self.state, self.validate()))
        self.state["current_target"]["verified_ref"]["equals"] = False
        with self.assertRaises(current.StateError):
            self.validate()

    def test_runtime184_projection_cannot_promote_installed_configuration_or_deployment(self):
        self.target178_fixture()
        self.state["increment"] = 184
        self.sources[2]["increment"] = 184
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":184,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 184", current.render_markdown(self.state, self.validate()))
        self.state["current_target"]["formal_acceptance"] = True
        with self.assertRaises(current.StateError):
            self.validate()

    def test_impact185_plan_cannot_promote_native_results_or_deployment(self):
        self.target178_fixture()
        self.state["increment"] = 185
        self.sources[2]["increment"] = 185
        self.sources[2]["sha256"] = self.save(self.sources[2]["path"], {"increment":185,"packages":[{"id":i} for i in current.ACTIVE_IDS],"optimization_dispositions":[{"id":i} for i in current.OPT_IDS]})
        self.assertTrue(self.validate()["valid"])
        self.assertIn("# 185", current.render_markdown(self.state, self.validate()))
        self.state["current_target"]["formal_acceptance"] = True
        with self.assertRaises(current.StateError):
            self.validate()

    def test_current_target_is_required_only_for_explicit178_projection(self):
        self.target178_fixture()
        del self.state["current_target"]
        with self.assertRaises(current.StateError):
            self.validate()

    def test_cli_render_without_apply_only_plans(self):
        with patch.object(current, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(current.main(["render"]), 0)
        self.assertFalse(json.loads(output.getvalue())["writes_applied"])
        self.assertFalse((self.root / current.PROJECTION_PATH).exists())
        with patch.object(current, "ROOT", self.root), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(current.main(["render", "--apply"]), 2)


if __name__ == "__main__":
    unittest.main()
