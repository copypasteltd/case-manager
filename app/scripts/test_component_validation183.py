"""Constructed pure JSON contracts, not actual compiler/build execution evidence."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

import component_receipts as components
import component_validation183 as collector


def sha(value):
    return components.digest(value.encode())


def sources():
    names = [*components.COMMON, *components.NODE_INPUTS,
             "app/backend/go.mod", "app/backend/go.sum", "app/backend/cmd/platform/main.go",
             "app/backend/cmd/agent-native/main.go", "app/backend/cmd/status-bridge/main.go",
             "app/web/src/App.tsx", "app/web/package.json", "app/scripts/static_assets.py",
             "app/agent-runtime/src/worker.ts", "app/scripts/build_native_runtime_release.py",
             "app/skills/fixture/manifest.json", "docs/skills/fixture.md",
             "app/packages/contracts/src/api.ts", "app/mobile/src/home.tsx",
             ".github/workflows/native-release.yml", "app/deploy/release/catalog.py"]
    return [{"path": name, "bytes": len(name), "sha256": sha(name)} for name in sorted(names)]


def tools():
    keys = ("go", "node", "npm", "typescript", "vite", "python", "zlib", "go_binary_sha256",
            "go_compile_sha256", "go_link_sha256", "node_binary_sha256", "npm_cli_sha256",
            "typescript_sha256", "vite_sha256")
    return {key: sha(key) if key.endswith("_sha256") else "fixture-183" for key in keys}


def receipt(source, manifest):
    bindings = components.current_bindings(source, tools(), skill_inputs={"approved": [], "trust_policy_sha256": None},
                                           runtime_inputs={"packages": [], "files": []})
    for row in bindings:
        name = row["component"]
        paths = ["bin/" + name] if name in components.COMPONENTS[:3] else (
            ["metadata/static-assets.json", "web/index.html"] if name == "web" else
            ["metadata/runtime.json", "runtime/app/agent-runtime/dist/worker.js"])
        row["outputs"] = [{"path": path, "bytes": 7, "sha256": sha(path),
                           "mode": 365 if path.startswith("bin/") else 292} for path in paths]
    return {"format": 1, "kind": "source-bound-sealed-component-assembly", "source": deepcopy(source),
            "source_sha256": components.digest(components.canonical(source)),
            "package_manifest_sha256": manifest, "components": bindings}


def report(name, value, fresh):
    commands = []
    for component in components.COMPONENTS:
        if component not in fresh:
            continue
        argv = ["go", "build", "-trimpath", "-buildvcs=false", "-mod=readonly", "-o",
                "/isolated/" + name + "/package/bin/" + component, "./cmd/" + component] if component in components.COMPONENTS[:3] else [
                    "npm", "run", "build:" + component]
        commands.append({"command": argv, "exit_code": 0, "elapsed_seconds": 0.125, "raw_log_sha256": sha(component)})
    return {"passed": True, "profile": "linux-amd64", "release_id": "r-" + value["package_manifest_sha256"][:24],
            "manifest_sha256": value["package_manifest_sha256"], "archive_sha256": sha("archive-" + value["package_manifest_sha256"]),
            "archive": "app/.local/" + name + "/copypaste-linux-amd64.tar.gz",
            "component_receipt": "app/.local/" + name + "/components.json",
            "component_receipt_sha256": components.digest(components.canonical(value)),
            "private_source_archive": "app/.local/" + name + "/source-before.zip", "source_archive_sha256": sha("source"),
            "source": {"base_commit": "a" * 40, "inputs_sha256": value["source_sha256"], "working_tree_dirty": True},
            "source_files": deepcopy(value["source"]), "files": 887, "bytes": 123456, "migrations": 137,
            "commands": commands, "all_skills_remain_draft": True, "tool_versions": tools(),
            "component_builds": [{"component": row["component"], "key": row["key"],
                                  "status": "fresh" if row["component"] in fresh else "reused",
                                  "compiled_this_attempt": row["component"] in fresh} for row in value["components"]],
            "reuse": None, "linux_executed": False, "systemd_executed": False, "deployed": False, "production_ready": False}


def plan(current, prior, old, new, fresh):
    bindings = [{key: value for key, value in row.items() if key != "outputs"} for row in new["components"]]
    value = {"format": 1, "kind": "matching-component-plan183", "prior_receipt_sha256": prior["component_receipt_sha256"],
             "prior_manifest_sha256": prior["manifest_sha256"], "current_source_sha256": current["source"]["inputs_sha256"],
             "current_bindings_sha256": components.digest(components.canonical(bindings)),
             "tool_versions_sha256": components.digest(components.canonical(current["tool_versions"])),
             "components": [{"component": row["component"], "current_key": row["key"], "prior_key": previous["key"],
                             "disposition": "fresh" if row["component"] in fresh else "reuse",
                             "reason": "binding-changed" if row["component"] in fresh else "exact-binding",
                             "outputs": [] if row["component"] in fresh else deepcopy(previous["outputs"])}
                            for previous, row in zip(old["components"], new["components"])], "compiler_count": len(fresh)}
    value["plan_sha256"] = components.digest(components.canonical(value))
    return value


def fixture():
    original = sources()
    candidate = deepcopy(original)
    row = next(row for row in candidate if row["path"] == "app/web/src/App.tsx")
    row["bytes"] += len("\n// SYNTHETIC 183 matching-component invalidation fixture only.\n")
    row["sha256"] = sha("synthetic-comment183")
    base_receipt = receipt(original, sha("baseline-manifest"))
    new_receipt = receipt(candidate, sha("candidate-manifest"))
    base = report("baseline", base_receipt, components.COMPONENTS)
    unchanged = report("unchanged", base_receipt, ())
    mixed = report("candidate-mixed", new_receipt, ("web",))
    fresh = report("candidate-fresh", new_receipt, components.COMPONENTS)
    reused = {"receipt_sha256": base["component_receipt_sha256"],
              "package_manifest_sha256": base["manifest_sha256"], "checksums_verified": True}
    unchanged["reuse"], mixed["reuse"] = deepcopy(reused), deepcopy(reused)
    unchanged_plan = plan(unchanged, base, base_receipt, base_receipt, ())
    candidate_plan = plan(mixed, base, base_receipt, new_receipt, ("web",))
    unchanged["matching_plan"], mixed["matching_plan"] = deepcopy(unchanged_plan), deepcopy(candidate_plan)
    return {"baseline": base, "unchanged": unchanged, "candidate_mixed": mixed, "candidate_fresh": fresh,
            "plan_unchanged": unchanged_plan, "plan_candidate": candidate_plan,
            "baseline_components": base_receipt, "unchanged_components": deepcopy(base_receipt),
            "mixed_components": new_receipt, "fresh_components": deepcopy(new_receipt)}


class ComponentExperiment183Tests(unittest.TestCase):
    def setUp(self):
        self.value = fixture()

    def reject(self, mutate):
        value = deepcopy(self.value)
        mutate(value)
        with self.assertRaisesRegex(ValueError, r"^Invalid component experiment183 evidence\.$"):
            collector.validate_component_experiment(**value)

    def test_valid_closed_scope_and_stable_result(self):
        value = collector.validate_component_experiment(**self.value)
        expected = {"format": 1, "kind": "component-experiment183", "recorded": True,
                    "baseline_compiler_commands": 5, "unchanged_compiler_commands": 0,
                    "candidate_compiler_commands": 1, "fresh_candidate_compiler_commands": 5,
                    "candidate_reused_components": ["platform", "agent-native", "status-bridge", "runtime"],
                    "fresh_components": ["web"], "exact_candidate_manifest_equal": True,
                    "exact_candidate_archive_equal": True, "all_five_component_outputs_equal": True,
                    "same_recipe_and_tools": True, "whole_application_source_unchanged": False,
                    "candidate_is_fixture_only": True, "latency_CPU_p95_claim": False, "production_touched": False}
        self.assertEqual({key: value[key] for key in expected}, expected)
        self.assertEqual(value["changed_fixture_sources"], ["app/web/src/App.tsx"])
        self.assertEqual(value, collector.validate_component_experiment(**self.value))

    def test_keyword_only_locked_signature(self):
        with self.assertRaises(TypeError):
            collector.validate_component_experiment(*self.value.values())

    def test_no_input_mutation(self):
        before = deepcopy(self.value)
        collector.validate_component_experiment(**self.value)
        self.assertEqual(self.value, before)

    def test_no_report_path_io_or_process_execution(self):
        with patch("builtins.open", side_effect=AssertionError("forbidden IO")), \
                patch.object(Path, "open", side_effect=AssertionError("forbidden IO")), \
                patch.object(Path, "read_bytes", side_effect=AssertionError("forbidden IO")):
            self.assertTrue(collector.validate_component_experiment(**self.value)["recorded"])

    def test_json_types_bounds_and_nonfinite_rejected(self):
        for invalid in (None, [], "report", float("nan"), {"extra": "x" * 4097}):
            with self.subTest(invalid=type(invalid).__name__):
                self.reject(lambda value: value.__setitem__("baseline", invalid))
        self.reject(lambda value: value["baseline"].__setitem__("source_files", [{}] * 20001))

    def test_booleans_are_not_integers(self):
        for field in ("passed", "all_skills_remain_draft"):
            self.reject(lambda value: value["baseline"].__setitem__(field, 1))
        for field in ("deployed", "production_ready", "linux_executed", "systemd_executed"):
            self.reject(lambda value: value["baseline"].__setitem__(field, 0))
        for field in ("files", "bytes", "migrations"):
            self.reject(lambda value: value["baseline"].__setitem__(field, True))
        self.reject(lambda value: value["baseline"]["component_builds"][0].__setitem__("compiled_this_attempt", 1))
        self.reject(lambda value: value["baseline_components"].__setitem__("format", True))

    def test_report_schema_target_release_and_lowercase_hashes(self):
        for field, invalid in (("profile", "windows-amd64"), ("migrations", 138), ("files", 0),
                               ("release_id", "r-" + "a" * 23), ("manifest_sha256", "A" * 64),
                               ("archive_sha256", "a" * 63), ("component_receipt_sha256", "")):
            with self.subTest(field=field):
                self.reject(lambda value: value["baseline"].__setitem__(field, invalid))

    def test_report_path_labels_never_admit_traversal_or_drive(self):
        for invalid in ("../outside.json", "/tmp/outside.json", "C:/outside.json", "app/./receipt.json", "app\\receipt.json"):
            self.reject(lambda value: value["baseline"].__setitem__("component_receipt", invalid))

    def test_source_digest_receipt_digest_and_manifest_binding(self):
        self.reject(lambda value: value["baseline"]["source"].__setitem__("inputs_sha256", "b" * 64))
        self.reject(lambda value: value["baseline_components"].__setitem__("source_sha256", "b" * 64))
        self.reject(lambda value: value["baseline_components"].__setitem__("package_manifest_sha256", "b" * 64))
        self.reject(lambda value: value["baseline_components"]["source"][0].__setitem__("sha256", "b" * 64))

    def test_source_order_uniqueness_and_private_sources(self):
        self.reject(lambda value: value["baseline"]["source_files"].reverse())
        self.reject(lambda value: value["baseline"]["source_files"].append(value["baseline"]["source_files"][-1]))
        self.reject(lambda value: value["baseline"]["source_files"][0].__setitem__("path", "app/.env"))

    def test_component_order_membership_and_build_keys(self):
        self.reject(lambda value: value["baseline"]["component_builds"].reverse())
        self.reject(lambda value: value["baseline_components"]["components"].reverse())
        self.reject(lambda value: value["candidate_mixed"]["component_builds"][3].__setitem__("key", "cp-component-v1-" + "0" * 64))
        self.reject(lambda value: value["baseline_components"]["components"].pop())

    def test_binding_self_key_flags_scopes_and_locks(self):
        for field, invalid in (("key", "cp-component-v1-" + "0" * 64), ("flags", {}),
                               ("input_scopes", []), ("locks", []), ("inputs", [])):
            self.reject(lambda value: value["baseline_components"]["components"][0].__setitem__(field, invalid))

    def test_exact_compiler_command_counts(self):
        for report_name in ("baseline", "unchanged", "candidate_mixed", "candidate_fresh"):
            self.reject(lambda value: value[report_name]["commands"].append(deepcopy(value["baseline"]["commands"][0])))
        self.reject(lambda value: value["candidate_mixed"]["commands"].clear())

    def test_web_command_must_be_exact_suffix_and_program(self):
        for invalid in (["npm", "run", "build:runtime"], ["sh", "run", "build:web"],
                        ["npm", "run", "build:web", "--", "--unsafe"]):
            self.reject(lambda value: value["candidate_mixed"]["commands"][0].__setitem__("command", invalid))
        self.value["candidate_mixed"]["commands"][0]["command"][0] = "npm.cmd"
        self.assertTrue(collector.validate_component_experiment(**self.value)["recorded"])

    def test_command_success_log_and_elapsed_strict(self):
        for field, invalid in (("exit_code", False), ("exit_code", 1), ("raw_log_sha256", "bad"),
                               ("elapsed_seconds", True), ("elapsed_seconds", float("inf")), ("elapsed_seconds", -1)):
            self.reject(lambda value: value["candidate_mixed"]["commands"][0].__setitem__(field, invalid))

    def test_reuse_status_not_inferred_from_command_shape(self):
        self.reject(lambda value: value["candidate_mixed"]["component_builds"][0].__setitem__("status", "fresh"))
        self.reject(lambda value: value["candidate_mixed"]["component_builds"][3].__setitem__("compiled_this_attempt", False))
        self.reject(lambda value: value["unchanged"]["reuse"].__setitem__("checksums_verified", 1))
        self.reject(lambda value: value["candidate_mixed"]["reuse"].__setitem__("receipt_sha256", "0" * 64))
        self.reject(lambda value: value["candidate_fresh"].__setitem__("reuse", deepcopy(value["unchanged"]["reuse"])))

    def test_plan_hash_recomputed_and_embedded_plan_exact(self):
        self.reject(lambda value: value["plan_candidate"].__setitem__("plan_sha256", "0" * 64))
        self.reject(lambda value: value["candidate_mixed"]["matching_plan"].__setitem__("compiler_count", 0))
        self.reject(lambda value: value["candidate_mixed"].pop("matching_plan"))
        self.reject(lambda value: value["candidate_fresh"].__setitem__("matching_plan", deepcopy(value["plan_candidate"])))

    def test_plan_facts_and_dispositions_not_just_hash(self):
        for field in ("prior_receipt_sha256", "prior_manifest_sha256", "current_source_sha256",
                      "current_bindings_sha256", "tool_versions_sha256"):
            self.reject(lambda value: value["plan_candidate"].__setitem__(field, "0" * 64))
        self.reject(lambda value: value["plan_unchanged"].__setitem__("compiler_count", False))
        self.reject(lambda value: value["plan_candidate"]["components"][3].__setitem__("disposition", "reuse"))
        self.reject(lambda value: value["plan_candidate"]["components"].reverse())

    def test_all_five_exact_output_oracles(self):
        for index in range(5):
            def mutate(value):
                changed = value["fresh_components"]
                changed["components"][index]["outputs"][0]["sha256"] = "0" * 64
                value["candidate_fresh"]["component_receipt_sha256"] = components.digest(components.canonical(changed))
            with self.subTest(component=components.COMPONENTS[index]):
                self.reject(mutate)

    def test_output_path_order_modes_required_members_and_size(self):
        for field, invalid in (("path", "../escape"), ("path", "bin/other"), ("mode", True),
                               ("mode", 511), ("bytes", True), ("bytes", (128 << 20) + 1), ("sha256", "A" * 64)):
            self.reject(lambda value: value["baseline_components"]["components"][0]["outputs"][0].__setitem__(field, invalid))
        self.reject(lambda value: value["baseline_components"]["components"][3]["outputs"].reverse())
        self.reject(lambda value: value["baseline_components"]["components"][3]["outputs"].pop())

    def test_candidate_artifact_and_unchanged_artifact_must_match(self):
        self.reject(lambda value: value["candidate_fresh"].__setitem__("archive_sha256", "0" * 64))
        self.reject(lambda value: value["candidate_fresh"].__setitem__("manifest_sha256", "0" * 64))
        self.reject(lambda value: value["unchanged"].__setitem__("archive_sha256", "0" * 64))

    def test_exact_candidate_fixture_scope_and_common_recipe_tools(self):
        self.reject(lambda value: value["candidate_fresh"]["source_files"][0].__setitem__("sha256", "0" * 64))
        self.reject(lambda value: value["candidate_mixed"]["tool_versions"].__setitem__("go_compile_sha256", "0" * 64))
        self.reject(lambda value: value["candidate_fresh"]["source"].__setitem__("base_commit", "b" * 40))
        self.reject(lambda value: value["mixed_components"]["components"][-1].__setitem__("runtime_dependencies", {}))


if __name__ == "__main__":
    unittest.main()
