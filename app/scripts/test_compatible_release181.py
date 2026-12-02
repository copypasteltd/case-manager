"""Synthetic 181 package contracts; no production build or native command runs."""
from contextlib import ExitStack, redirect_stderr
from copy import deepcopy
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import compatible_release181 as assembly
import component_receipts as components
from bundle import ReleaseError, canonical, digest, file_sha, inventory, read_json, verify_tree


PINNED_PRIOR180 = assembly.PRIOR_MANIFEST
PINNED_CURRENT177 = assembly.LEGACY_MANIFEST
ORIGINAL172_MANIFEST = "d941ed5727b0809c57dffe500f1d670efaec13338ce8fa513a13cddf9ed5aa00"


def put(root, name, raw=b"fixture"):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def sources():
    names = (*components.COMMON, "app/backend/go.mod", "app/backend/go.sum", "app/backend/cmd/platform/main.go",
             "app/web/src/App.tsx", "app/package.json", "app/package-lock.json", "app/agent-runtime/src/worker.ts")
    return [{"path": name, "bytes": len(name), "sha256": digest(name.encode())} for name in sorted(names)]


def versions():
    return {key: digest(key.encode()) if key.endswith("_sha256") else "fixture-180" for key in
            ("go", "npm", "node", "typescript", "vite", "python", "zlib", "go_binary_sha256", "go_compile_sha256",
             "go_link_sha256", "node_binary_sha256", "npm_cli_sha256", "typescript_sha256", "vite_sha256")}


def package(root, source, bindings, unit_prefix):
    for name in ("bin/platform", "bin/agent-native", "bin/status-bridge", "bin/agent-native-launch", "web/index.html",
                 "web/assets/app-Ab12cd34.js", "web/assets/app-Ab12cd34.js.gz", "metadata/static-assets.json",
                 "runtime/app/agent-runtime/dist/worker.js", "metadata/runtime.json", "metadata/nginx.conf.template"):
        put(root, name, ("180:" + name).encode())
    for name in assembly.SELECTED_UNITS:
        put(root, name, (unit_prefix + name).encode())
    put(root, "systemd/copypaste-release-agent-native.service", b"unselected unit stays180")
    put(root, "metadata/release-tools/catalog.py", (unit_prefix + "public future helper").encode())
    put(root, "metadata/source-inputs.json", canonical(source))
    put(root, "metadata/component-inputs.json", canonical(components.seal_components(root, bindings)))
    return seal(root, source)


def seal(root, source):
    manifest = {"format": 1, "target": "linux-amd64",
                "source": {"base_commit": "a" * 40, "inputs_sha256": digest(canonical(source)), "working_tree_dirty": True},
                "schema": [{"name": str(n).zfill(4) + "_fixture.sql", "sha256": "b" * 64} for n in range(1, 138)],
                "files": inventory(root)}
    path = put(root, "release.json", canonical(manifest))
    return manifest, file_sha(path)


class CompatibleAssemblyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.app = self.root / "app"
        self.prior, self.legacy = self.app / ".local/prior180", self.app / ".local/current177/package"
        self.out = self.app / ".local/new181"
        self.source, self.tools = sources(), versions()
        self.bindings = components.current_bindings(self.source, self.tools,
                            skill_inputs={"approved": [], "trust_policy_sha256": None},
                            runtime_inputs={"packages": [], "files": []})
        self.manifest, self.prior_pin = package(self.prior / "package", self.source, self.bindings, "future180:")
        self.old_manifest, self.legacy_pin = package(self.legacy, self.source, self.bindings, "current177:")
        for name in assembly.ADDED_SOURCES:
            put(self.root, name, ("181 source:" + name).encode())
        put(self.root, "docs/development/181-batch-code-plan.json",
            canonical({"increment": 181, "schema_target": 137, "base_commit": "e" * 40}))
        put(self.prior, "source-before.json", canonical(self.source))
        self.receipt = components.sealed_receipt(self.prior / "package", self.source, self.bindings, self.prior_pin)
        put(self.prior, components.RECEIPT, canonical(self.receipt))
        self.build = {"passed": True, "profile": "linux-amd64", "manifest_sha256": self.prior_pin,
                      "migrations": 137, "source_files": self.source, "source": self.manifest["source"],
                      "files": len(self.manifest["files"]), "bytes": sum(row["bytes"] for row in self.manifest["files"]),
                      "component_receipt_sha256": file_sha(self.prior / components.RECEIPT),
                      "tool_versions": self.tools, "all_skills_remain_draft": True}
        self.repin_build()
        stack = ExitStack()
        self.addCleanup(stack.close)
        for name, value in (("ROOT", self.root), ("APP", self.app), ("PRIOR_MANIFEST", self.prior_pin),
                            ("LEGACY_MANIFEST", self.legacy_pin)):
            stack.enter_context(patch.object(assembly, name, value))
        self.current = stack.enter_context(patch.object(assembly.production, "inputs", return_value=self.source))
        self.compiler = stack.enter_context(patch.object(assembly.production, "command", side_effect=AssertionError("compiler forbidden")))

    def repin_build(self):
        self.build_pin = file_sha(put(self.prior, "build.json", canonical(self.build)))

    def assemble(self, **kwargs):
        args = {"prior_build": self.prior, "prior_build_sha256": self.build_pin, "legacy_package": self.legacy,
                "legacy_manifest_sha256": self.legacy_pin, "output": self.out}
        return assembly.assemble(**{**args, **kwargs})

    def test_exact_four_units_five_components_global_source_and_old_inputs_preserved(self):
        snapshot = {str(path): path.read_bytes() for root in (self.prior, self.legacy) for path in root.rglob("*") if path.is_file()}
        report = self.assemble()
        target = self.out / "package"
        manifest = verify_tree(target, report["manifest_sha256"])
        for row in self.manifest["files"]:
            if row["path"] == "metadata/source-inputs.json":
                continue
            original = self.legacy if row["path"] in assembly.SELECTED_UNITS else self.prior / "package"
            self.assertEqual((target / row["path"]).read_bytes(), (original / row["path"]).read_bytes())
        selected = read_json((target / "metadata/source-inputs.json").read_bytes())
        self.assertEqual({row["path"] for row in selected} - {row["path"] for row in self.source}, set(assembly.ADDED_SOURCES))
        self.assertEqual(manifest["source"]["inputs_sha256"], digest(canonical(selected)))
        self.assertNotEqual(report["manifest_sha256"], self.prior_pin)
        self.assertEqual(manifest["source"]["base_commit"], "e" * 40)
        self.assertEqual(report["source_layers"]["prior_build_base_commit"], "a" * 40)
        self.assertEqual(report["commands"], [])
        self.assertFalse(report["compiled_this_attempt"])
        self.assertEqual(len(report["component_builds"]), 5)
        self.assertTrue(all(row["status"] == "reused" and not row["compiled_this_attempt"] for row in report["component_builds"]))
        receipt = components.load_reusable(self.out, report["component_receipt_sha256"], self.bindings)
        self.assertEqual(receipt["components"], self.receipt["components"])
        self.assertEqual(receipt["source"], selected)
        self.assertEqual(len(manifest["files"]), len(self.manifest["files"]) + 1)
        self.assertEqual(report["kind"], "compatible-release181-assembly")
        self.assertEqual(report["tool_versions"], self.tools)
        self.assertEqual(report["tool_versions_provenance"], "retained180-not-executed-this-attempt")
        policy = report["compatibility"]
        self.assertEqual(policy["kind"], "exact177-unit-compatibility181")
        self.assertEqual(policy["legacy_manifest_sha256"], self.legacy_pin)
        self.assertEqual(policy["prior_manifest_sha256"], self.prior_pin)
        self.assertEqual(policy["production_application_outputs"], "exact180-unchanged")
        self.assertEqual(policy["helper_policy"], {"installed_helpers": "preserved-not-installed",
                         "packaged_release_tools": "exact180-unchanged", "legacy_release_tools": "not-selected",
                         "ordinary_unit_generator": "unchanged"})
        self.assertEqual([row["path"] for row in policy["compatibility_sources"]], sorted(assembly.ADDED_SOURCES))
        old_rows = {row["path"]: row for row in self.old_manifest["files"]}
        self.assertEqual(policy["selected_units"], [old_rows[name] for name in assembly.SELECTED_UNITS])
        self.assertEqual(read_json((target / "metadata/unit-compatibility181.json").read_bytes()), policy)
        helper = "metadata/release-tools/catalog.py"
        self.assertEqual((target / helper).read_bytes(), (self.prior / "package" / helper).read_bytes())
        self.assertNotEqual((target / helper).read_bytes(), (self.legacy / helper).read_bytes())
        self.assertTrue(all(row["mode"] == 0o444 for row in report["compatibility"]["selected_units"]))
        self.assertEqual((self.out / "assembly.json").read_bytes(), (self.out / "build.json").read_bytes())
        self.assertEqual(snapshot, {str(path): path.read_bytes() for root in (self.prior, self.legacy) for path in root.rglob("*") if path.is_file()})
        self.compiler.assert_not_called()

    def test_bad_explicit_pins_and_wrong_legacy_refused_before_output(self):
        self.assertEqual(PINNED_PRIOR180, "4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5")
        self.assertEqual(PINNED_CURRENT177, "cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa")
        self.assertEqual(assembly.COMPATIBILITY, "metadata/unit-compatibility181.json")
        self.assertEqual(set(assembly.ADDED_SOURCES), {"app/scripts/compatible_release181.py",
                         "app/scripts/test_compatible_release181.py", "app/scripts/owned_deploy181.py",
                         "app/scripts/test_owned_deploy181.py", "app/scripts/verify_owned_deploy181.py",
                         "app/scripts/test_verify_owned_deploy181.py", "docs/development/181-batch-code-plan.json"})
        for kwargs in ({"prior_build_sha256": "0" * 64}, {"prior_build_sha256": None}, {"legacy_manifest_sha256": "0" * 64},
                       {"legacy_manifest_sha256": ORIGINAL172_MANIFEST}, {"legacy_manifest_sha256": self.prior_pin},
                       {"legacy_package": self.prior / "package"}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ReleaseError):
                self.assemble(**kwargs)
            self.assertFalse(self.out.exists())
        old172 = self.app / ".local/original172/package"
        package(old172, self.source, self.bindings, "current177:")
        put(old172, "metadata/release-tools/catalog.py", b"original172 helper root is not current177")
        _, old172_pin = seal(old172, self.source)
        self.assertNotEqual(old172_pin, self.legacy_pin)
        for name in assembly.SELECTED_UNITS:
            self.assertEqual((old172 / name).read_bytes(), (self.legacy / name).read_bytes())
        for pin in (old172_pin, self.legacy_pin):
            with self.subTest(old172_pin=pin), self.assertRaises(ReleaseError):
                self.assemble(legacy_package=old172, legacy_manifest_sha256=pin)
        self.build["manifest_sha256"] = self.legacy_pin
        self.repin_build()
        with self.assertRaises(ReleaseError):
            self.assemble()
        self.assertFalse(self.out.exists())

    def test_current_production_or_source_before_drift_refused(self):
        self.current.return_value = self.source[:-1]
        with self.assertRaises(ReleaseError):
            self.assemble()
        changed = deepcopy(self.source)
        changed[0]["sha256"] = "0" * 64
        self.current.return_value = changed
        with self.assertRaises(ReleaseError):
            self.assemble()
        self.current.return_value = self.source
        put(self.prior, "source-before.json", canonical(self.source[:-1]))
        with self.assertRaises(ReleaseError):
            self.assemble()
        self.assertFalse(self.out.exists())

    def test_missing_component_duplicate_component_and_source_rows_refused(self):
        for mutate in (lambda value: value["components"].pop(),
                       lambda value: value["components"].__setitem__(1, value["components"][0]),
                       lambda value: value["source"].insert(0, value["source"][0]),
                       lambda value: value["components"][0]["outputs"][0].__setitem__("sha256", "0" * 64),
                       lambda value: value["components"][0]["inputs"][0].__setitem__("sha256", "0" * 64)):
            value = deepcopy(self.receipt)
            mutate(value)
            put(self.prior, components.RECEIPT, canonical(value))
            self.build["component_receipt_sha256"] = file_sha(self.prior / components.RECEIPT)
            self.repin_build()
            with self.subTest(mutate=mutate), self.assertRaises(ReleaseError):
                self.assemble()
            self.assertFalse(self.out.exists())

    def test_tampered_missing_and_extra_members_refused(self):
        path = self.prior / "package/web/index.html"
        raw = path.read_bytes()
        for mutation in (lambda: path.write_bytes(b"tampered"), lambda: path.unlink()):
            mutation()
            with self.assertRaises((ReleaseError, OSError)):
                self.assemble()
            put(self.prior / "package", "web/index.html", raw)
        for name in ("web/unapproved.js", "metadata/.env", "metadata/private.pem"):
            extra = put(self.prior / "package", name)
            with self.assertRaises(ReleaseError):
                self.assemble()
            extra.unlink()
        self.assertFalse(self.out.exists())

    def test_duplicate_json_and_drifted_tool_bindings_refused(self):
        raw = (self.prior / "build.json").read_bytes()
        duplicate = b'{"passed":true,' + raw[1:]
        put(self.prior, "build.json", duplicate)
        with self.assertRaises(ReleaseError):
            self.assemble(prior_build_sha256=digest(duplicate))
        noncanonical = b" " + raw
        put(self.prior, "build.json", noncanonical)
        with self.assertRaises(ReleaseError):
            self.assemble(prior_build_sha256=digest(noncanonical))
        self.repin_build()
        receipt_raw = canonical(self.receipt)
        put(self.prior, components.RECEIPT, b" " + receipt_raw)
        self.build["component_receipt_sha256"] = file_sha(self.prior / components.RECEIPT)
        self.repin_build()
        with self.assertRaises(ReleaseError):
            self.assemble()
        put(self.prior, components.RECEIPT, receipt_raw)
        self.build["component_receipt_sha256"] = file_sha(self.prior / components.RECEIPT)
        self.build["tool_versions"] = {**self.tools, "go_compile_sha256": "c" * 64}
        self.repin_build()
        with self.assertRaises(ReleaseError):
            self.assemble()
        self.assertFalse(self.out.exists())

    def test_legacy_missing_unit_and_invalid_declared_mode_refused(self):
        path = self.legacy / assembly.SELECTED_UNITS[0]
        raw = path.read_bytes()
        path.unlink()
        with self.assertRaises(ReleaseError):
            self.assemble()
        path.write_bytes(raw + b"\nunit variation must fail exact current177 manifest\n")
        with self.assertRaises(ReleaseError):
            self.assemble()
        path.write_bytes(raw)
        wrong = deepcopy(self.old_manifest)
        next(row for row in wrong["files"] if row["path"] == assembly.SELECTED_UNITS[0])["mode"] = 0o555
        put(self.legacy, "release.json", canonical(wrong))
        pin = file_sha(self.legacy / "release.json")
        with patch.object(assembly, "LEGACY_MANIFEST", pin), self.assertRaises(ReleaseError):
            self.assemble(legacy_manifest_sha256=pin)
        self.assertFalse(self.out.exists())

    def test_missing_181_source_and_output_existing_outside_or_nested_refused(self):
        extra = self.root / assembly.ADDED_SOURCES[-1]
        extra.unlink()
        with self.assertRaises(OSError):
            self.assemble()
        put(self.root, assembly.ADDED_SOURCES[-1])
        self.out.mkdir(parents=True)
        for target in (self.out, self.root / "outside", self.prior / "nested", self.legacy / "nested",
                       self.prior / "../prior180/nested"):
            with self.subTest(target=target), self.assertRaises(ReleaseError):
                self.assemble(output=target)

    def test_mutation_during_copy_and_source_drift_after_copy_cannot_succeed(self):
        original = assembly.copy_verified
        def changed(source, target, row):
            original(source, target, row)
            if row["path"] == "web/index.html":
                (self.root / assembly.ADDED_SOURCES[0]).write_bytes(b"late181change")
        with patch.object(assembly, "copy_verified", side_effect=changed), self.assertRaises(ReleaseError):
            self.assemble()
        self.assertFalse((self.out / "assembly.json").exists())
        self.assertTrue(self.out.exists())

    def test_source_inventory_changed_after_snapshot_refused(self):
        self.current.side_effect = [self.source, self.source[:-1]]
        with self.assertRaises(ReleaseError):
            self.assemble()
        self.assertFalse((self.out / "assembly.json").exists())

    def test_hardlinks_and_symlink_inputs_refused(self):
        original = self.prior / "package/web/index.html"
        linked = self.root / "hardlink"
        os.link(original, linked)
        with self.assertRaises(ReleaseError):
            self.assemble()
        linked.unlink()
        alias = self.app / ".local/alias180"
        try:
            alias.symlink_to(self.prior, target_is_directory=True)
        except OSError:
            return  # Windows may lack the symlink creation privilege; hardlink assertion still ran.
        with self.assertRaises(ReleaseError):
            self.assemble(prior_build=alias)

    def test_cli_missing_duplicate_and_abbreviated_options_refused(self):
        arguments = ["--prior-build", str(self.prior), "--prior-build-sha256", self.build_pin,
                     "--legacy-package", str(self.legacy), "--legacy-manifest-sha256", self.legacy_pin,
                     "--output", str(self.out)]
        self.assertEqual(assembly.parser().parse_args(arguments).prior_build, self.prior)
        for invalid in (arguments[:-2], [*arguments, "--output", str(self.out)], ["--prior", str(self.prior), *arguments[2:]]):
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                assembly.parser().parse_args(invalid)


if __name__ == "__main__":
    unittest.main()
