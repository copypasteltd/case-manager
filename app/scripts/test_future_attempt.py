"""Synthetic stdlib fixtures. Do not run before the whole 174 wave's raw-source seal.

Generated properties use fixed seeds, no Hypothesis/dependency, and byte oracles.
Only temporary synthetic roots are inspected. Real symlinks are capability-gated;
the junction/reparse refusal branch is also exercised deterministically everywhere.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import random
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import future_attempt as future


def sha(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


class FutureAttemptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="future-attempt-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.source, self.store = self.base / "source", self.base / "store"
        self.files = {"plan.json": b"{}\n", "runner.py": b"raise AssertionError('never execute restored source')\n",
                      "src/crlf.txt": b"one\r\ntwo\r\n", "src/bom.txt": b"\xef\xbb\xbfhello\r\n",
                      "src/raw.bin": bytes(range(256)), "src/same.bin": bytes(range(256)),
                      "src/empty.txt": b"", "文档/安全-é.txt": "原始字节\r\n".encode("utf-8")}
        self.write_sources()

    def write_sources(self):
        for name, data in self.files.items():
            path = self.source.joinpath(*name.split("/"))
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)

    def seal(self, attempt="one", **changes):
        args = dict(source_root=self.source, store=self.store, increment=175, attempt=attempt,
                    source_files=list(self.files), plan="plan.json", plan_sha256=sha(self.files["plan.json"]),
                    runner="runner.py", runner_sha256=sha(self.files["runner.py"]), future_opt_in=True)
        args.update(changes)
        return future.seal(**args)

    def verify(self, receipt):
        return future.verify(self.store, 175, receipt["attempt"], receipt["manifest_sha256"])

    def manifest_path(self, attempt="one"):
        return self.store / "manifests" / ("175-" + attempt + ".json")

    def change_manifest(self, data):
        self.manifest_path().write_bytes(data)
        return sha(data)

    def tree(self, root):
        return {p.relative_to(root).as_posix(): p.read_bytes() for p in root.rglob("*") if p.is_file()}

    def test_roundtrip_original_bytes_and_existing_source_digest_algorithm(self):
        receipt = self.seal()
        manifest = self.verify(receipt)
        target = self.base / "restored"
        result = future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)
        self.assertEqual(result["status"], "restored")
        self.assertEqual(self.tree(target), self.files)
        expected = hashlib.sha256()
        for name, data in sorted(self.files.items()):
            expected.update(name.encode("utf-8") + b"\0" + sha(data).encode("ascii") + b"\0")
        self.assertEqual(manifest["source_sha256"], expected.hexdigest())
        self.assertEqual([row["path"] for row in manifest["source_files"]], sorted(self.files))
        self.assertEqual(self.manifest_path().read_bytes(), canonical(manifest))
        self.assertNotIn(str(self.source), self.manifest_path().read_text(encoding="utf-8"))
        self.assertEqual(len(list((self.store / "objects").iterdir())), len({sha(v) for v in self.files.values()}))
        self.assertEqual(set(manifest), {"format", "increment", "attempt", "plan", "runner", "source_files", "source_sha256"})

    def test_pinned_plan_allowlist_and_explicit_source_never_scans_private(self):
        self.files["plan.json"] = canonical({"source_files": list(reversed(list(self.files)))})
        self.write_sources()
        (self.source / ".env").write_bytes(b"synthetic-private-not-an-input")
        (self.source / "node_modules").mkdir()
        (self.source / "node_modules" / "unlisted.txt").write_bytes(b"must-not-read")
        original = future._read
        observed = []

        def tracked(path, *args):
            observed.append(path)
            return original(path, *args)

        with mock.patch.object(future, "_read", side_effect=tracked):
            receipt = self.seal(source_files=None)
        manifest = self.verify(receipt)
        self.assertEqual({r["path"] for r in manifest["source_files"]}, set(self.files))
        self.assertTrue(all(".env" not in p.parts and "node_modules" not in p.parts for p in observed))
        with self.assertRaises(ValueError):
            self.seal("wrong-pin", plan_sha256="0" * 64)
        with self.assertRaises(ValueError):
            self.seal("missing-pin", source_files=["src/crlf.txt"])

    def test_dedup_deleted_file_not_inherited_and_no_gc(self):
        first = self.seal()
        original_manifest = self.manifest_path().read_bytes()
        old_objects = {p.name: p.read_bytes() for p in (self.store / "objects").iterdir()}
        del self.files["文档/安全-é.txt"]
        (self.source / "文档/安全-é.txt").unlink()
        second = self.seal("two")
        manifest = self.verify(second)
        self.assertNotIn("文档/安全-é.txt", [row["path"] for row in manifest["source_files"]])
        self.assertEqual(self.manifest_path().read_bytes(), original_manifest)
        self.assertEqual({p.name: p.read_bytes() for p in (self.store / "objects").iterdir()}, old_objects)
        target = self.base / "deleted-restore"
        future.restore(self.store, 175, "two", second["manifest_sha256"], target)
        self.assertEqual(self.tree(target), self.files)
        self.assertNotEqual(first["source_sha256"], second["source_sha256"])

    def test_duplicate_attempt_empty_attempt_and_explicit_future_gate(self):
        receipt = self.seal()
        before = self.tree(self.store)
        for args in ({}, {"attempt": ""}, {"increment": 174}, {"future_opt_in": False},
                     {"source_files": []}, {"source_files": ["plan.json", "plan.json"]}):
            with self.subTest(args=args), self.assertRaises((ValueError, FileExistsError)):
                self.seal(**args)
        self.assertEqual(self.tree(self.store), before)
        self.assertEqual(self.verify(receipt)["attempt"], "one")

    def test_tampered_and_missing_objects_fail_before_restore_target_exists(self):
        receipt = self.seal()
        object_path = self.store / "objects" / sha(self.files["src/raw.bin"])
        original = object_path.read_bytes()
        for mode in ("tamper", "missing"):
            with self.subTest(mode=mode):
                if mode == "tamper":
                    object_path.write_bytes(b"X" * len(original))
                else:
                    object_path.unlink()
                target = self.base / (mode + "-target")
                with self.assertRaises((ValueError, FileNotFoundError)):
                    future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)
                self.assertFalse(target.exists())
                object_path.write_bytes(original)
        object_path.write_bytes(b"bad-existing-object")
        with self.assertRaises(ValueError):
            self.seal("existing-object")
        self.assertEqual(object_path.read_bytes(), b"bad-existing-object")
        self.assertFalse(self.manifest_path("existing-object").exists())

    def test_manifest_hash_canonical_duplicate_key_and_nonfinite_refusals(self):
        receipt = self.seal()
        original = self.manifest_path().read_bytes()
        with self.assertRaises(ValueError):
            future.verify(self.store, 175, "one", "0" * 64)
        malformed = [b'{"attempt":"one","attempt":"two"}\n', b'{"x":NaN}\n',
                     b'{"x":Infinity}\n', b'{"x":-Infinity}\n', b'{"x":1e9999}\n',
                     b'\xef\xbb\xbf' + original, original + b" ", b"[]\n"]
        for data in malformed:
            with self.subTest(data=data[:32]):
                digest = self.change_manifest(data)
                with self.assertRaises(ValueError):
                    future.verify(self.store, 175, "one", digest)
        self.change_manifest(original)
        self.assertEqual(self.verify(receipt)["increment"], 175)

    def test_strict_manifest_shape_paths_pins_bounds_and_full_digest(self):
        receipt = self.seal()
        original = self.manifest_path().read_bytes()
        mutations = [lambda m: m.update(credentials="not-allowed"), lambda m: m.update(targetprivate="not-allowed"),
                     lambda m: m.update(source_sha256="0" * 64), lambda m: m.update(increment=True),
                     lambda m: m.update(source_files=[]), lambda m: m["source_files"].reverse(),
                     lambda m: m["source_files"][0].update(bytes=True), lambda m: m["source_files"][0].update(bytes=-1),
                     lambda m: m["source_files"][0].update(bytes=future.MAX_FILE_BYTES + 1),
                     lambda m: m["source_files"][0].update(path=".env"),
                     lambda m: m["source_files"].append(dict(m["source_files"][0])),
                     lambda m: m["plan"].update(path="unlisted.txt"), lambda m: m["runner"].update(sha256="0" * 64)]
        for mutate in mutations:
            manifest = json.loads(original)
            mutate(manifest)
            digest = self.change_manifest(canonical(manifest))
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                future.verify(self.store, 175, "one", digest)
        self.change_manifest(original)
        self.assertEqual(self.verify(receipt)["format"], future.FORMAT)

    def test_source_drift_and_return_to_original_bytes_are_detected(self):
        original = future._objects
        path = self.source / "src/crlf.txt"
        for revert in (False, True):
            mutated = False

            def drifting(store, rows):
                nonlocal mutated
                original(store, rows)
                if not mutated:
                    mutated = True
                    before = path.stat()
                    path.write_bytes(b"drift")
                    if revert:
                        path.write_bytes(self.files["src/crlf.txt"])
                    os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns + 1000000000))

            with mock.patch.object(future, "_objects", side_effect=drifting), self.assertRaises(ValueError):
                self.seal("drift-" + str(int(revert)))
            self.assertFalse(self.manifest_path("drift-" + str(int(revert))).exists())
            path.write_bytes(self.files["src/crlf.txt"])

    def test_late_source_drift_during_pending_write_refuses_commit(self):
        original = future._write_new

        def late_drift(path, data):
            original(path, data)
            if path.suffix == ".pending":
                (self.source / "runner.py").write_bytes(b"late source drift")

        with mock.patch.object(future, "_write_new", side_effect=late_drift), self.assertRaises(ValueError):
            self.seal()
        self.assertFalse(self.manifest_path().exists())
        self.assertTrue(self.manifest_path().with_suffix(".pending").exists())

    def test_interrupt_keeps_claim_pending_and_never_publishes_success(self):
        with mock.patch.object(future.os, "link", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.seal()
        self.assertFalse(self.manifest_path().exists())
        self.assertTrue(self.manifest_path().with_suffix(".claim").exists())
        self.assertTrue(self.manifest_path().with_suffix(".pending").exists())
        with self.assertRaises(FileExistsError):
            self.seal()
        with mock.patch.object(future, "_objects", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.seal("interrupted-object")
        self.assertFalse(self.manifest_path("interrupted-object").exists())

    def test_partial_restore_retained_and_prior_target_never_overwritten(self):
        receipt = self.seal()
        existing = self.base / "already-there"
        existing.mkdir()
        (existing / "sentinel").write_bytes(b"preserve me")
        with self.assertRaises(ValueError):
            future.restore(self.store, 175, "one", receipt["manifest_sha256"], existing)
        self.assertEqual((existing / "sentinel").read_bytes(), b"preserve me")
        target = self.base / "partial-target"
        original = future._write_new

        def interrupted(path, data):
            if path.name == "raw.bin":
                raise OSError("synthetic disk interruption")
            return original(path, data)

        with mock.patch.object(future, "_write_new", side_effect=interrupted), self.assertRaisesRegex(future.RestoreError, "restore_failed_partial"):
            future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)
        self.assertTrue(target.is_dir())
        self.assertTrue((target / "plan.json").is_file())
        before = self.tree(target)
        with self.assertRaises(ValueError):
            future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)
        self.assertEqual(self.tree(target), before)

    def test_readonly_verify_and_object_drift_after_initial_verify(self):
        receipt = self.seal()
        before = self.tree(self.store)
        metadata = {p: (p.stat().st_mtime_ns, stat.S_IMODE(p.stat().st_mode)) for p in self.store.rglob("*")}
        self.verify(receipt)
        self.assertEqual(self.tree(self.store), before)
        self.assertEqual({p: (p.stat().st_mtime_ns, stat.S_IMODE(p.stat().st_mode)) for p in metadata}, metadata)
        original = future.verify

        def drift(*args):
            manifest = original(*args)
            (self.store / "objects" / manifest["source_files"][0]["sha256"]).write_bytes(b"changed-after-verify")
            return manifest

        target = self.base / "after-verify-target"
        with mock.patch.object(future, "verify", side_effect=drift), self.assertRaises(future.RestoreError):
            future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)
        self.assertTrue(target.is_dir())

    def test_dangerous_store_checkout_restore_and_unowned_directories_refused(self):
        for path in (self.source, self.source / "nested", self.base, Path.home(), Path(self.base.anchor), future.CHECKOUT):
            with self.subTest(path=path), self.assertRaises(ValueError):
                self.seal("danger", store=path)
        unowned = self.base / "unowned"
        unowned.mkdir()
        (unowned / "objects").mkdir()
        (unowned / "manifests").mkdir()
        with self.assertRaises(ValueError):
            self.seal(store=unowned)
        receipt = self.seal()
        checkout = self.base / "other-checkout"
        checkout.mkdir()
        (checkout / ".git").write_bytes(b"gitdir: synthetic\n")
        for target in (checkout, checkout / "new-child", future.CHECKOUT / "new-future-restore", self.store / "child"):
            with self.subTest(target=target), self.assertRaises(ValueError):
                future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)

    def test_paths_private_reserved_aliases_and_portable_unicode(self):
        bad = ["", "/abs", "a//b", "a/./b", "a/../b", "../b", "C:/b", "C:b",
               "//host/share/b", "a\\b", "a:stream", "a.", "a ", "a/CON.txt",
               "aux", "LPT1.log", "COM¹.txt", "a/clock$", "a/CONOUT$", "a\x00b", "a\nb",
               ".env", "a/.env.production", "a/.local/data", ".tools/tool", "node_modules/x",
               ".git/config", ".ssh/key", "credentials.json", "target_private/data", "a/id_rsa", "a/key.pem",
               "e\u0301.txt", "x" * 241]
        for name in bad:
            with self.subTest(name=name), self.assertRaises(ValueError):
                future._names([name])
        for names in (["a", "a"], ["Dir/a", "dir/b"], ["a", "a/b"],
                      ["Straße/a", "STRASSE/b"], ["Ｋ/a", "K/b"]):
            with self.subTest(names=names), self.assertRaises(ValueError):
                future._names(names)
        self.assertEqual(future._names(["文档/安全-é.txt", "a/b.txt"]), ["a/b.txt", "文档/安全-é.txt"])
        for names in ([*self.files, "SRC/crlf.txt"], ["plan.json", "runner.py", "SRC/crlf.txt"]):
            with self.assertRaises(ValueError):
                self.seal(source_files=names)

    def test_regular_files_only_symlink_and_junction_reparse_refusal(self):
        original = Path.lstat
        directory = self.source / "src"

        def reparse(path, *args, **kwargs):
            if path == directory:
                return SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=0x400)
            return original(path, *args, **kwargs)

        with mock.patch.object(Path, "lstat", new=reparse), self.assertRaises(ValueError):
            self.seal("junction")
        file_path = self.source / "src/crlf.txt"
        outside = self.base / "outside.txt"
        outside.write_bytes(self.files["src/crlf.txt"])
        file_path.unlink()
        try:
            file_path.symlink_to(outside)
        except (OSError, NotImplementedError):
            file_path.write_bytes(self.files["src/crlf.txt"])  # Native symlink unavailable; deterministic reparse branch above still covered.
        else:
            with self.assertRaises(ValueError):
                self.seal("symlink")
            file_path.unlink()
            file_path.write_bytes(self.files["src/crlf.txt"])
        with self.assertRaises(ValueError):
            self.seal("directory", source_files=[*self.files, "src"])

    def test_windows_cross_api_ctime_representation_and_identity_drift(self):
        path, data = self.source / "src/crlf.txt", self.files["src/crlf.txt"]
        values = dict(st_dev=7, st_ino=9, st_size=len(data), st_mtime_ns=100, st_ctime_ns=200,
                      st_birthtime_ns=300, st_mode=stat.S_IFREG | 0o600, st_nlink=1)

        def snapshot(**changes):
            return SimpleNamespace(**{**values, **changes})

        before, opened = snapshot(), snapshot(st_ctime_ns=201)
        with mock.patch.object(future, "WINDOWS", True):
            with mock.patch.object(future, "_guard", side_effect=[before, before]), \
                    mock.patch.object(future.os, "fstat", side_effect=[opened, opened]):
                actual, stamp = future._read(path)
            self.assertEqual(actual, data)
            self.assertEqual(stamp, future._stamp(before))
            common = ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns")
            for field in common:
                with self.subTest(cross_field=field):
                    changed = snapshot(**{field: values[field] + 1, "st_ctime_ns": 201})
                    with mock.patch.object(future, "_guard", return_value=before), \
                            mock.patch.object(future.os, "fstat", return_value=changed), self.assertRaises(ValueError):
                        future._read(path)
            for side in ("path", "handle"):
                for field in (*common, "st_ctime_ns"):
                    with self.subTest(side=side, field=field):
                        path_after, handle_after = snapshot(), snapshot(st_ctime_ns=201)
                        changed = path_after if side == "path" else handle_after
                        setattr(changed, field, getattr(changed, field) + 1)
                        with mock.patch.object(future, "_guard", side_effect=[before, path_after]), \
                                mock.patch.object(future.os, "fstat", side_effect=[opened, handle_after]), self.assertRaises(ValueError):
                            future._read(path)
            for side in ("path", "handle", "both"):
                left, right = snapshot(), snapshot(st_ctime_ns=201)
                for item in ((left, right) if side == "both" else (left,) if side == "path" else (right,)):
                    del item.st_birthtime_ns
                with self.subTest(missing_birthtime=side), self.assertRaises(ValueError):
                    future._same_file(left, right)
        with mock.patch.object(future, "WINDOWS", False):
            self.assertFalse(future._same_file(before, opened))  # POSIX ctime still binds APIs.
            self.assertTrue(future._same_file(before, snapshot()))

    def test_count_perfile_total_and_manifest_bounds(self):
        count, total, maximum = len(self.files), sum(map(len, self.files.values())), max(map(len, self.files.values()))
        for field, bound in (("MAX_FILES", count - 1), ("MAX_FILE_BYTES", maximum - 1), ("MAX_TOTAL_BYTES", total - 1),
                             ("MAX_MANIFEST_BYTES", 100)):
            with self.subTest(field=field), mock.patch.object(future, field, bound), self.assertRaises(ValueError):
                self.seal("bound-" + field.lower().replace("_", "-"))
        with mock.patch.multiple(future, MAX_FILES=count, MAX_FILE_BYTES=maximum, MAX_TOTAL_BYTES=total):
            receipt = self.seal("exact-bound")
            self.verify(receipt)

    def test_cli_json_seal_verify_restore_and_safe_error(self):
        base = ["--store", str(self.store), "--increment", "175", "--attempt", "cli"]
        pin_args = ["--source-root", str(self.source), "--plan", "plan.json", "--plan-sha256", sha(self.files["plan.json"]),
                    "--runner", "runner.py", "--runner-sha256", sha(self.files["runner.py"]), "--source-files", *self.files]
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            self.assertEqual(future.main(["seal", *base, "--future-opt-in", *pin_args]), 0)
        receipt = json.loads(output.getvalue())
        for command, extra in (("verify", []), ("restore", ["--target", str(self.base / "cli-target")])):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(future.main([command, *base, "--manifest-sha256", receipt["manifest_sha256"], *extra]), 0)
            self.assertEqual(json.loads(output.getvalue())["status"], "verified" if command == "verify" else "restored")
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            self.assertEqual(future.main(["verify", *base, "--manifest-sha256", "0" * 64]), 2)
        self.assertEqual(output.getvalue(), "")
        self.assertEqual(json.loads(errors.getvalue())["status"], "refused")
        self.assertNotIn(str(self.source), errors.getvalue())

    def test_generated_roundtrip_dedup_and_allowlist_permutation_properties(self):
        generator = random.Random(17404)
        for case in range(12):
            self.source, self.store = self.base / ("source-" + str(case)), self.base / ("store-" + str(case))
            self.files = {"plan.json": b"{}\n", "runner.py": b"# inert\n"}
            for index in range(1 + case % 4):
                self.files[f"safe{index}/文档-é-{case}.bin"] = bytes(generator.randrange(256) for _ in range((case * 37 + index) % 257))
            self.files["dedup.bin"] = self.files[next(reversed(self.files))]
            self.write_sources()
            names = list(self.files)
            generator.shuffle(names)
            receipt = self.seal(source_files=names)
            other = self.seal("permutation", source_files=list(reversed(names)))
            self.assertEqual(receipt["source_sha256"], other["source_sha256"])
            target = self.base / ("target-" + str(case))
            future.restore(self.store, 175, "one", receipt["manifest_sha256"], target)
            self.assertEqual(self.tree(target), self.files)
            self.assertEqual(len(list((self.store / "objects").iterdir())), len({sha(v) for v in self.files.values()}))

    def test_generated_safe_paths_and_alias_rejection_properties(self):
        generator = random.Random(17504)
        for case in range(200):
            segment = "".join(generator.choice("abcxyz0123456789") for _ in range(1 + case % 12))
            name = f"group{case}/文档-{segment}.bin"
            self.assertEqual(future._names([name]), [name])
            for invalid in (name + ".", "../" + name, name + ":ads", name + " "):
                with self.assertRaises(ValueError):
                    future._names([invalid])
            with self.assertRaises(ValueError):
                future._names([name, name.upper()])


if __name__ == "__main__":
    unittest.main()
