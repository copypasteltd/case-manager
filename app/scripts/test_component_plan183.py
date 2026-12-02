"""Matching assembly contracts; finite exhaustive cases, no compiler/provider execution."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import component_receipts as c
from test_component_receipts import prior_build, sources, versions, bind, put
from bundle import ReleaseError, canonical, digest, inventory, read_json


def rekey(row):
    row["key"] = "cp-component-v1-" + digest(canonical({key: value for key, value in row.items() if key not in {"key", "outputs"}}))


class ComponentPlan183Tests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.source, self.tools = Path(temp.name), sources(), versions()
        self.bindings = bind(self.source, self.tools)
        self.prior = self.root / "prior"
        self.receipt, self.pin = prior_build(self.prior, self.source, self.bindings)

    def plan(self, source=None, tools=None, bindings=None):
        source, tools = self.source if source is None else source, self.tools if tools is None else tools
        return c.plan_components(self.prior, self.pin, bind(source, tools) if bindings is None else bindings, source=source, tools=tools)

    def fresh(self, plan):
        return {row["component"] for row in plan["components"] if row["disposition"] == "fresh"}

    def forge(self, value):
        put(self.prior, c.RECEIPT, canonical(value))
        return digest(canonical(value))

    def snapshot(self):
        return {path.relative_to(self.root).as_posix(): path.read_bytes() if path.is_file() else None
                for path in self.root.rglob("*")}

    def test_readonly_canonical_deterministic_plan_and_exact_schema(self):
        before = self.snapshot()
        with patch.object(Path, "mkdir", side_effect=AssertionError("plan wrote directory")), patch("subprocess.run", side_effect=AssertionError("plan executed")):
            first, second = self.plan(), self.plan()
        self.assertEqual(before, self.snapshot())
        self.assertEqual(canonical(first), canonical(second))
        self.assertEqual(first, read_json(canonical(first)))
        self.assertEqual(set(first), {"format", "kind", "prior_receipt_sha256", "prior_manifest_sha256", "current_source_sha256",
                         "current_bindings_sha256", "tool_versions_sha256", "components", "compiler_count", "plan_sha256"})
        self.assertEqual(first["plan_sha256"], digest(canonical({k: v for k, v in first.items() if k != "plan_sha256"})))
        self.assertEqual(first["kind"], "matching-component-plan183")
        self.assertEqual(first["current_source_sha256"], digest(canonical(self.source)))
        self.assertEqual(first["current_bindings_sha256"], digest(canonical(self.bindings)))
        self.assertEqual(first["tool_versions_sha256"], digest(canonical(self.tools)))
        self.assertEqual(first["compiler_count"], 0)
        for row, previous in zip(first["components"], self.receipt["components"]):
            self.assertEqual(row, {"component": previous["component"], "current_key": previous["key"], "prior_key": previous["key"],
                             "disposition": "reuse", "reason": "exact-binding", "outputs": previous["outputs"]})

    def test_source_closure_counts_and_unchanged_strict_admission(self):
        cases = [("app/web/src/App.tsx", {"web"}), ("app/agent-runtime/src/worker.ts", {"runtime"}),
                 ("app/backend/cmd/platform/main.go", set(c.COMPONENTS[:3])), ("app/package-lock.json", {"web", "runtime"}),
                 ("app/packages/contracts/src/api.ts", {"web", "runtime"}), ("app/mobile/src/home.tsx", set()),
                 *[(path, set(c.COMPONENTS)) for path in c.COMMON]]
        for path, expected in cases:
            with self.subTest(path=path):
                changed = deepcopy(self.source)
                next(row for row in changed if row["path"] == path)["sha256"] = "c" * 64
                plan = self.plan(source=changed)
                self.assertEqual(self.fresh(plan), expected)
                self.assertEqual(plan["compiler_count"], len(expected))
                self.assertTrue(all(row["outputs"] == [] and row["reason"] == "binding-changed" for row in plan["components"] if row["component"] in expected))
                if expected:
                    with self.assertRaises(ReleaseError):
                        c.load_reusable(self.prior, self.pin, bind(changed, self.tools))
        self.assertEqual(c.load_prior_components(self.prior, self.pin), self.receipt)

    def test_all32_independent_component_tool_change_combinations(self):
        for bits in product((False, True), repeat=5):
            changed = deepcopy(self.bindings)
            for row, bit in zip(changed, bits):
                if bit:
                    key = next(iter(row["tool_versions"]))
                    row["tool_versions"][key] += "-changed"
                    rekey(row)
            prior = self.root / ("tools-" + "".join(map(lambda bit: str(int(bit)), bits)))
            _, pin = prior_build(prior, self.source, changed)
            plan = c.plan_components(prior, pin, self.bindings, source=self.source, tools=self.tools)
            expected = {name for name, bit in zip(c.COMPONENTS, bits) if bit}
            self.assertEqual(self.fresh(plan), expected)
            self.assertEqual(plan["compiler_count"], sum(bits))

    def test_actual_shared_tool_changes_flags_and_runtime_inventory(self):
        for key, expected in [("go", set(c.COMPONENTS[:3])), ("node", {"web", "runtime"}), ("vite", {"web"}), ("python", {"web"})]:
            self.assertEqual(self.fresh(self.plan(tools={**self.tools, key: "changed"})), expected)
        changed = deepcopy(self.bindings)
        changed[0]["flags"]["argv"].append("-race")
        rekey(changed[0])
        self.assertEqual(self.fresh(self.plan(bindings=changed)), {"platform"})
        deps = {"packages": [{"name": "fixture", "version": "1", "path": "app/node_modules/fixture"}],
                "files": [{"path": "app/node_modules/fixture/package.json", "bytes": 2, "sha256": digest(b"{}") }]}
        changed = bind(self.source, self.tools, runtime_inputs=deps, skill_inputs={"approved": [], "trust_policy_sha256": None})
        self.assertEqual(self.fresh(self.plan(bindings=changed)), {"runtime"})

    def test_current_bindings_must_be_complete_self_consistent_and_current(self):
        mutations = [lambda row: row.update(key="cp-component-v1-" + "f" * 64),
                     lambda row: row.update(input_scopes=["app/"]), lambda row: row.update(inputs=[]),
                     lambda row: row.update(locks=[]), lambda row: row.update(profile="windows-amd64"),
                     lambda row: row.update(flags={"__proto__": {}}), lambda row: row.update(flags={"bad": (1, 2)}),
                     lambda row: row.update(tool_versions={"go": "fixture"}), lambda row: row.update(extra=True),
                     lambda row: row.update(skill_inputs={"approved": []}), lambda row: row.update(runtime_dependencies={"files": []})]
        for mutate in mutations:
            changed = deepcopy(self.bindings)
            mutate(changed[0])
            if "key" in changed[0] and not changed[0]["key"].endswith("f" * 64):
                rekey(changed[0])
            with self.subTest(mutation=mutate), self.assertRaises(ReleaseError):
                self.plan(bindings=changed)
        for changed in (self.bindings[::-1], self.bindings[:4], self.bindings + self.bindings[:1]):
            with self.assertRaises(ReleaseError):
                self.plan(bindings=changed)
        with self.assertRaises(ReleaseError):
            self.plan(tools={**self.tools, "go": "changed"}, bindings=self.bindings)

    def test_pinned_self_inconsistent_prior_never_becomes_fresh(self):
        mutations = [lambda value: value.update(source_sha256="f" * 64), lambda value: value.update(package_manifest_sha256="f" * 64),
                     lambda value: value["components"].reverse(), lambda value: value["components"][0].update(input_scopes=["app/"]),
                     lambda value: value["components"][0].update(key="cp-component-v1-" + "f" * 64),
                     lambda value: value["components"][0]["outputs"].clear(),
                     lambda value: value["components"][0]["outputs"][0].update(path="../outside"),
                     lambda value: value["components"][0].update(flags={"constructor": {}}),
                     lambda value: value["source"][0].update(path="../outside"),
                     lambda value: value["components"][0].update(locks=[])]
        for mutate in mutations:
            value = deepcopy(self.receipt)
            mutate(value)
            if value["components"][0]["key"] != "cp-component-v1-" + "f" * 64:
                rekey(value["components"][0])
            with self.subTest(mutation=mutate), self.assertRaises(ReleaseError):
                c.plan_components(self.prior, self.forge(value), self.bindings, source=self.source, tools=self.tools)
        put(self.prior, c.RECEIPT, canonical(self.receipt))
        with self.assertRaises(ReleaseError):
            c.load_prior_components(self.prior, "0" * 64)
        raw = canonical(self.receipt) + b" "
        put(self.prior, c.RECEIPT, raw)
        with self.assertRaises(ReleaseError):
            c.load_prior_components(self.prior, digest(raw))

    def test_copy_every_subset_copies_no_other_component(self):
        for bits in product((False, True), repeat=5):
            selected = [name for name, bit in zip(c.COMPONENTS, bits) if bit]
            destination = self.root / ("copy-" + "".join(str(int(bit)) for bit in bits))
            destination.mkdir()
            c.copy_matching(self.prior, destination, self.receipt, selected)
            expected = sorted([row for item in self.receipt["components"] if item["component"] in selected for row in item["outputs"]], key=lambda row: row["path"])
            self.assertEqual(inventory(destination) if selected else list(destination.iterdir()), expected)

    def test_copy_rejects_bad_selection_nonempty_file_and_whole_prior_tamper_before_copy(self):
        destination = self.root / "destination"
        destination.mkdir()
        for selected in (["unknown"], ["web", "web"], ["runtime", "web"], "web", {"web"}):
            with self.assertRaises(ReleaseError):
                c.copy_matching(self.prior, destination, self.receipt, selected)
        put(destination, "keep")
        with self.assertRaises(ReleaseError):
            c.copy_matching(self.prior, destination, self.receipt, [])
        (destination / "keep").unlink()
        with self.assertRaises(ReleaseError):
            c.copy_matching(self.prior, self.prior / c.RECEIPT, self.receipt, [])
        put(self.prior / "package", "runtime/app/agent-runtime/dist/worker.js", b"unselected tamper")
        with patch.object(c.shutil, "copyfile", side_effect=AssertionError("copied before full admission")):
            with self.assertRaises(ReleaseError):
                c.copy_matching(self.prior, destination, self.receipt, ["web"])
        self.assertEqual(list(destination.iterdir()), [])

    def test_copy_selected_staged_drift_preflight_and_postcopy_race_rejected(self):
        destination = self.root / "destination"
        destination.mkdir()
        actual_load = c.load_prior_components
        def drift(*args):
            admitted = actual_load(*args)
            put(self.prior / "package", "web/index.html", b"late drift")
            return admitted
        with patch.object(c, "load_prior_components", side_effect=drift), patch.object(c.shutil, "copyfile", side_effect=AssertionError("preflight failed")):
            with self.assertRaises(ReleaseError):
                c.copy_matching(self.prior, destination, self.receipt, ["web"])
        self.assertEqual(list(destination.iterdir()), [])
        self.receipt, self.pin = prior_build(self.prior, self.source, self.bindings)
        original_copy = c.shutil.copyfile
        def corrupt(source, target):
            original_copy(source, target)
            Path(target).write_bytes(b"raced output")
        with patch.object(c.shutil, "copyfile", side_effect=corrupt):
            with self.assertRaises(ReleaseError):
                c.copy_matching(self.prior, destination, self.receipt, ["web"])
        self.assertTrue(any(destination.rglob("*")))  # Refusal is not a rollback claim.

    def test_symlink_source_or_destination_is_refused(self):
        link = self.root / "linked"
        try:
            link.symlink_to(self.prior, target_is_directory=True)
        except OSError as error:
            self.skipTest("Native symlink capability unavailable: " + str(error))
        with self.assertRaises(ReleaseError):
            c.load_prior_components(link, self.pin)
        with self.assertRaises(ReleaseError):
            c.copy_matching(self.prior, link, self.receipt, [])
        linked_output = self.prior / "package/web/index.html"
        linked_output.unlink()
        linked_output.symlink_to(self.prior / "package/runtime/app/agent-runtime/dist/worker.js")
        with self.assertRaises(ReleaseError):
            c.load_prior_components(self.prior, self.pin)


if __name__ == "__main__":
    unittest.main()
