"""Synthetic stdlib fixtures. Do not execute until the root whole-wave seal."""
import contextlib
import copy
import hashlib
import io
import itertools
import json
import os
from pathlib import Path
import stat
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import evidence_history as history


class EvidenceHistoryCases(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.request = "docs/quality/evidence/history-request.json"
        self.sources = []

    def save(self, name, value, raw=None):
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        data = json.dumps(value, ensure_ascii=False).encode() if raw is None else raw
        target.write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    def source(self, value, selections, name="docs/quality/evidence/legacy.json", raw=None):
        digest = self.save(name, value, raw)
        facts = [{"kind": kind, "label": label, "pointer": pointer} for kind, label, pointer in selections]
        row = {"path": name, "sha256": digest, "facts": facts}
        self.sources.append(row)
        return row

    def save_request(self):
        self.save(self.request, {"format": 1, "sources": self.sources})

    def report(self):
        self.save_request()
        return history.build_history(self.root, self.request)

    def rejected(self, code):
        self.save_request()
        with self.assertRaisesRegex(history.HistoryError, "^" + code + "$"):
            history.build_history(self.root, self.request)

    def test_traditional_freeze_packaging_business_schema_apk_and_old_failure(self):
        value = {"freeze": "v0.1.0-rc.9", "packaging": 164, "business": 163, "schema": 129,
                 "apk": {"name": "development-164", "business": 163, "schema": 129},
                 "failure": {"attempt": "initial", "status": "failed", "command": "bundle"},
                 "fresh": {"packaging": "passed"}, "cache": {"jvm": "UP-TO-DATE", "count": 28},
                 "deferred": ["new-Android-JS", "formal-acceptance"]}
        selected = [(kind, "rc.9", "/" + key) for kind, key in zip(history.KINDS,
                    ("freeze", "packaging", "business", "schema", "apk", "failure", "fresh", "cache", "deferred"))]
        source = self.source(value, selected, raw=b"\xef\xbb\xbf" + json.dumps(value).encode().replace(b", ", b",\r\n"))
        before = (self.root / source["path"]).read_bytes()
        result = self.report()
        self.assertEqual(list(result["facts"]), list(history.KINDS))
        for kind, _label, pointer in selected:
            row = result["facts"][kind][0]
            self.assertEqual(row["value"], value[pointer[1:]])
            self.assertEqual((row["source_file"], row["source_sha256"], row["json_pointer"]),
                             (source["path"], source["sha256"], pointer))
        self.assertEqual(result["facts"]["reused"][0]["value"]["jvm"], "UP-TO-DATE")
        self.assertEqual(result["facts"]["failure"][0]["value"]["status"], "failed")
        self.assertEqual(result["promotion"], "none")
        self.assertTrue(result["input_bytes_unchanged"])
        self.assertEqual((self.root / source["path"]).read_bytes(), before)

    def test_parallel_conflicts_and_typed_values_never_choose_a_winner(self):
        for index, value in enumerate((129, 137, True, 1, 1.0, None)):
            self.source({"value": value}, [("schema", "same-label", "/value")],
                        name="docs/quality/evidence/conflict-%d.json" % index)
        result = self.report()
        self.assertEqual([row["value"] for row in result["facts"]["schema"]], [129, 137, True, 1, 1.0, None])
        self.assertEqual(result["conflicts"], [{"kind": "schema", "label": "same-label"}])

    def test_missing_file_and_documented_tag_do_not_infer_remote_absence(self):
        self.sources.append({"path": "docs/quality/evidence/missing-tag-record.json", "sha256": "0" * 64,
                             "facts": [{"kind": "freeze", "label": "not-present-here", "pointer": "/tag"}]})
        self.source({"tag": {"name": "v0.1.0-rc.1", "localavailability": "unavailable_local"}},
                    [("freeze", "recorded-tag", "/tag")])
        result = self.report()
        missing, recorded = result["facts"]["freeze"]
        self.assertEqual(missing["status"], "unavailable_local")
        self.assertIsNone(missing["source_sha256"])
        self.assertEqual(missing["expected_sha256"], "0" * 64)
        self.assertNotIn("value", missing)
        self.assertEqual(recorded["value"]["localavailability"], "unavailable_local")
        self.assertEqual(result["remote_availability"], "not_assessed")
        self.assertNotIn("remote_absent", history.encoded(result))

    def test_hash_pointer_and_exact_expected_value_drift_are_refused(self):
        source = self.source({"schema": 129, "list": [1]}, [("schema", "rc.9", "/schema")])
        source["sha256"] = "0" * 64
        self.rejected("sha256_mismatch")
        source["sha256"] = hashlib.sha256((self.root / source["path"]).read_bytes()).hexdigest()
        for pointer in ("/absent", "/list/01", "/list/-1", "/list/2", "/schema/x", "/list/-"):
            source["facts"][0]["pointer"] = pointer
            self.rejected("pointer_mismatch")
        source["facts"][0].update(pointer="/schema", equals=True)
        self.rejected("value_mismatch")
        source["facts"][0]["equals"] = 129
        self.assertEqual(self.report()["facts"]["schema"][0]["value"], 129)

    def test_future_manifest_is_explicit_json_without_producer_import(self):
        self.source({"increment": 174, "attempt": "initial", "files": [{"path": "app/a.py", "sha256": "a" * 64}]},
                    [("packagingincrement", "future", "/increment"), ("freeze", "future", "/files/0/sha256")],
                    name="docs/quality/evidence/future/manifest.json")
        self.assertEqual(self.report()["facts"]["freeze"][0]["value"], "a" * 64)

    def test_no_writes_scans_processes_network_or_implicit_current_state(self):
        source = self.source({"value": "fixed"}, [("businessincrement", "only", "/value")])
        self.save("docs/development/current-state.json", {"promotion": "must-not-read"})
        self.save_request()
        tracked = [source["path"], self.request, "docs/development/current-state.json"]
        before = {name: ((self.root / name).read_bytes(), (self.root / name).stat().st_mtime_ns) for name in tracked}
        real_open = os.open
        opened = []

        def read_only(path, flags, *args):
            self.assertEqual(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND), 0)
            opened.append(Path(path).relative_to(self.root).as_posix())
            return real_open(path, flags, *args)

        with patch.object(history.os, "open", side_effect=read_only), \
             patch("builtins.open", side_effect=AssertionError("unexpected open")), \
             patch("pathlib.Path.write_bytes", side_effect=AssertionError("write")), \
             patch("pathlib.Path.mkdir", side_effect=AssertionError("mkdir")), \
             patch("os.scandir", side_effect=AssertionError("scan")), \
             patch("subprocess.Popen", side_effect=AssertionError("process")), \
             patch("socket.socket", side_effect=AssertionError("network")):
            first = history.build_history(self.root, self.request)
            self.assertEqual(first, history.build_history(self.root, self.request))
        self.assertEqual(set(opened), {source["path"], self.request})
        self.assertEqual(before, {name: ((self.root / name).read_bytes(), (self.root / name).stat().st_mtime_ns) for name in tracked})

    def test_input_changes_during_report_are_refused_before_output(self):
        source = self.source({"value": 1}, [("schema", "only", "/value")])
        self.save_request()
        original = history.read_bytes
        seen = 0

        def changing(root, name, optional=False):
            nonlocal seen
            data = original(root, name, optional)
            if name == source["path"]:
                seen += 1
                return data if seen == 1 else data + b" "
            return data

        with patch.object(history, "read_bytes", side_effect=changing):
            with self.assertRaisesRegex(history.HistoryError, "^source_changed$"):
                history.build_history(self.root, self.request)

    def test_duplicate_keys_nan_infinity_invalid_utf8_and_oversize_refused(self):
        invalid = (b'{"v":1,"v":2}', b'{"n":{"x":0,"x":1}}', b'{"n":NaN}', b'{"n":Infinity}',
                   b'{"n":-Infinity}', b'{"n":1e999}', b'\xff', b'{', b'[] trailing')
        for raw in invalid:
            with self.subTest(raw=raw), self.assertRaises(history.HistoryError):
                history.parse_json(raw)
        self.source({}, [("schema", "too-large", "")], raw=b" " * (history.MAX_FILE + 1))
        self.rejected("file_too_large")
        with self.assertRaisesRegex(history.HistoryError, "^json_bounds$"):
            history.parse_json(b"[" * (history.MAX_DEPTH + 1) + b"0" + b"]" * (history.MAX_DEPTH + 1))

    def test_exhaustive_pointer_escape_and_value_roundtrip(self):
        values = (None, False, 0, -1, 1.5, "<x>\n|`", [], {"x": [True, "y"]})
        for length in range(3):
            for chars in itertools.product(("a", "/", "~", " "), repeat=length):
                key = "".join(chars)
                pointer = "/" + key.replace("~", "~0").replace("/", "~1")
                for value in values:
                    with self.subTest(key=key, value=value):
                        raw = json.dumps({key: value}, ensure_ascii=False).encode()
                        self.assertEqual(history.pointed(history.parse_json(raw), pointer), value)
                        self.assertEqual(json.loads(history.encoded(value)), value)
        for pointer in ("x", "#", "/~", "/~2", "/x~3", "/" * (history.MAX_DEPTH + 1), "/" + "a" * 1024):
            with self.subTest(pointer=pointer), self.assertRaises(history.HistoryError):
                history.pointer_tokens(pointer)

    def test_public_paths_reject_private_traversal_drives_unc_ads_and_devices(self):
        bad = ("../receipt.json", "/docs/quality/evidence/a.json", "D:/receipt.json", "//host/a.json",
               "docs/quality/evidence/../a.json", "docs/quality/evidence/a.json:stream", "docs/quality/evidence/a\\b.json",
               "docs/quality/evidence/.env", "docs/quality/evidence/.env.json", "docs/quality/evidence/privatecredentials/a.json",
               "docs/quality/evidence/node_modules/a.json", "docs/quality/evidence/.git/a.json", "docs/quality/evidence/.local/a.json",
               "docs/quality/evidence/.tools/a.json", "docs/quality/evidence/localtools/a.json", "app/backend/secrets.json",
               "docs/quality/evidence/a.json.", "docs/quality/evidence/NUL.json", "docs/quality/evidence/a%2f.json")
        for name in bad:
            with self.subTest(name=name), self.assertRaises(history.HistoryError):
                history.public_path(name)
        for prefix in history.PUBLIC_PREFIXES:
            self.assertEqual(history.public_path(prefix + "allowed.json")[-1], "allowed.json")
        for root in ("//host/share", "\\\\host\\share", str(self.root / "..")):
            with self.assertRaisesRegex(history.HistoryError, "^invalid_root$"):
                history.build_history(root, self.request)

    def test_symlink_and_windows_junction_reparse_bits_refused_before_read(self):
        for mode, attributes in ((stat.S_IFLNK | 0o777, 0), (stat.S_IFDIR | 0o755, 0x400), (stat.S_IFREG | 0o644, 0x400)):
            with self.assertRaisesRegex(history.HistoryError, "^link_refused$"):
                history.ordinary(SimpleNamespace(st_mode=mode, st_file_attributes=attributes))
        name = "docs/quality/evidence/linked/a.json"
        link = self.root / "docs/quality/evidence/linked"
        link.parent.mkdir(parents=True)
        real_lstat = Path.lstat

        def junction(path, *args, **kwargs):
            if path == link:
                return SimpleNamespace(st_mode=stat.S_IFDIR | 0o755, st_file_attributes=0x400)
            return real_lstat(path, *args, **kwargs)

        with patch("pathlib.Path.lstat", junction), patch.object(history.os, "open", side_effect=AssertionError("opened link")):
            with self.assertRaisesRegex(history.HistoryError, "^link_refused$"):
                history.read_bytes(self.root, name, optional=True)

    @staticmethod
    def file_stamp(ctime=101):
        return SimpleNamespace(st_mode=stat.S_IFREG | 0o644, st_dev=7, st_ino=11,
                               st_size=3, st_mtime_ns=303, st_ctime_ns=ctime, st_birthtime_ns=101)

    def synthetic_read(self, before, opened, after=None, closed=None, windows=True):
        after = copy.copy(before) if after is None else after
        closed = copy.copy(opened) if closed is None else closed
        target = self.root / self.request
        with patch.object(history, "WINDOWS", windows), \
             patch.object(history, "checked_file", side_effect=[(target, before), (target, after)]), \
             patch.object(history.os, "open", return_value=81), \
             patch.object(history.os, "fstat", side_effect=[opened, closed]), \
             patch.object(history.os, "read", side_effect=[b"abc", b""]), \
             patch.object(history.os, "close") as close:
            try:
                return history.read_bytes(self.root, self.request)
            finally:
                close.assert_called_once_with(81)

    def test_windows_cross_api_ctime_representations_are_stable_not_equal(self):
        # Deterministic reproduction of root probe: path creation vs handle change.
        self.assertEqual(self.synthetic_read(self.file_stamp(101), self.file_stamp(202)), b"abc")

    def test_cross_api_each_common_identity_field_drift_refused(self):
        for field in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_birthtime_ns"):
            with self.subTest(field=field):
                before, opened = self.file_stamp(101), self.file_stamp(202)
                setattr(opened, field, getattr(opened, field) + 1)
                with self.assertRaisesRegex(history.HistoryError, "^source_changed$"):
                    self.synthetic_read(before, opened)

    def test_path_and_handle_each_full_stamp_field_drift_refused(self):
        for chain in ("path", "handle"):
            for field in ("st_dev", "st_ino", "st_size", "st_mtime_ns", "st_ctime_ns", "st_birthtime_ns"):
                with self.subTest(chain=chain, field=field):
                    before, opened = self.file_stamp(101), self.file_stamp(202)
                    after, closed = copy.copy(before), copy.copy(opened)
                    changed = after if chain == "path" else closed
                    setattr(changed, field, getattr(changed, field) + 1)
                    with self.assertRaisesRegex(history.HistoryError, "^source_changed$"):
                        self.synthetic_read(before, opened, after, closed)

    def test_missing_windows_birth_identity_refused_posix_ctime_kept(self):
        for side in ("path", "handle"):
            before, opened = self.file_stamp(101), self.file_stamp(202)
            delattr(before if side == "path" else opened, "st_birthtime_ns")
            with self.subTest(side=side), self.assertRaisesRegex(history.HistoryError, "^identity_unavailable$"):
                self.synthetic_read(before, opened)
        with self.assertRaisesRegex(history.HistoryError, "^source_changed$"):
            self.synthetic_read(self.file_stamp(101), self.file_stamp(202), windows=False)
        self.assertEqual(self.synthetic_read(self.file_stamp(), self.file_stamp(), windows=False), b"abc")

    def test_count_total_value_output_and_request_schema_bounds(self):
        row = self.source({"value": 1}, [("schema", "only", "/value")])
        self.sources = [row] * (history.MAX_SOURCES + 1)
        self.rejected("source_bounds")
        self.sources = [copy.deepcopy(row)]
        self.sources[0]["facts"] *= history.MAX_FACTS + 1
        self.rejected("fact_bounds")
        self.sources = [row]
        with patch.object(history, "MAX_TOTAL", 1):
            self.rejected("total_bytes_exceeded")
        with patch.object(history, "MAX_OUTPUT", 1):
            self.rejected("output_too_large")
        self.sources = []
        self.source({"value": "x" * 65537}, [("schema", "only", "/value")])
        self.rejected("fact_value_too_large")
        for request in ({}, {"format": True, "sources": [row]}, {"format": 1, "sources": [row], "current_state": "auto"}):
            with self.assertRaisesRegex(history.HistoryError, "^invalid_request$"):
                history.declarations(request)

    def test_cli_json_markdown_escape_and_safe_errors_without_partial_stdout(self):
        attack = '<script>alert(1)</script>\n# title | [x](javascript:x) ![img](x) `end`'
        self.source({"value": attack}, [("failure", attack, "/value")])
        self.save_request()
        args = ["--root", str(self.root), "--request", self.request]
        for output_format in ("json", "markdown"):
            out, error = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
                self.assertEqual(history.main(args + ["--format", output_format]), 0)
            self.assertEqual(error.getvalue(), "")
            self.assertNotIn("<script>", out.getvalue())
            if output_format == "json":
                self.assertEqual(json.loads(out.getvalue())["facts"]["failure"][0]["value"], attack)
            else:
                for fragment in ("[x]", "javascript:", "\n# title", "![img]", "`end`"):
                    self.assertNotIn(fragment, out.getvalue())
        for invalid_args in (args + ["--unknown", "sensitive-marker"], args + ["--format", "sensitive-marker"]):
            out, error = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
                self.assertEqual(history.main(invalid_args), 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("sensitive-marker", error.getvalue())
            self.assertEqual(json.loads(error.getvalue())["error"], "invalid_arguments")
        out, error = io.StringIO(), io.StringIO()
        with patch.object(history, "build_history", side_effect=OSError("sensitive-marker")), \
             contextlib.redirect_stdout(out), contextlib.redirect_stderr(error):
            self.assertEqual(history.main(args), 2)
        self.assertEqual(out.getvalue(), "")
        self.assertNotIn("sensitive-marker", error.getvalue())


if __name__ == "__main__":
    unittest.main()
