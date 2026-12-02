"""Pure stdlib180 contracts; subprocess/PG/network/build/service/vault remain mocked."""
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("validation180_contract", Path(__file__).with_name("validation180.py"))
V = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(V)

def metric(kind):
    bools, integers, enums, hashes = V.SCHEMAS[kind]
    value = {"kind": kind, **{k: True for k in bools}, **{k: 1 for k in integers},
             **{k: sorted(allowed)[0] for k, allowed in enums.items()}, **{k: "a" * 64 for k in hashes}}
    if kind == "report_export_list":
        value.update(page_size=20, seed_exports=101, seed_jobs=101, seed_snapshots=101, seed_snapshot_references=101)
    return value

def marker(kind):
    return "MEASUREMENT" + str(V.PRODUCER_INCREMENTS[kind]) + " "

def event(kind):
    filename, package, top = V.PRODUCERS[kind]
    return {"Action": "output", "Package": V.PACKAGE_FULL[package], "Test": top,
            "Output": "    " + filename + ":123: " + marker(kind) + json.dumps(metric(kind)) + "\n"}

def events():
    rows = [event(kind) for kind in V.PRODUCERS]
    rows += [{"Action": "pass", "Package": V.PACKAGE_FULL[p], "Test": top, "Elapsed": 0.01} for _, p, top in V.PRODUCERS.values()]
    rows += [{"Action": "pass", "Package": V.PACKAGE_FULL["internal/finance"], "Test": "TestReportExportProjectionMetadata", "Elapsed": 0.01}]
    rows += [{"Action": "pass", "Package": full, "Elapsed": 0.02} for full in V.PACKAGE_FULL.values()]
    return rows

def log(rows=None):
    return "\n".join(json.dumps(row) for row in (events() if rows is None else rows)) + "\n"

def source_fixture(root):
    source = root / "source"
    names = {V.SELF, "app/scripts/test_validation180.py", "app/backend/go.mod", "app/backend/go.sum", "app/backend/other/file.go"}
    names.update("app/backend/" + p + "/" + f for f, p, _ in V.PRODUCERS.values())
    for name in names:
        path = source / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(name.encode())
    binding = {name: V.sha(source / name) for name in names}
    freeze = root / "freeze.json"
    freeze.write_text(json.dumps({"increment": 180, "passed": True, "code_wave_complete": True, "tests_executed": False,
        "source_file_sha256": binding, "source_sha256": V.binding_digest(binding)}))
    return source, freeze, binding

class Contracts(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack(); self.addCleanup(self.stack.close)

    def test_two_packages_static_producer_increments_no_guessed_measurement_count(self):
        parsed = V.parse_go_outcomes(log()); V.require_test_passes(parsed)
        self.assertEqual(parsed["counts"], {"pass": 3, "fail": 0, "skip": 0})
        self.assertEqual(V.require_measurements(parsed), {k: 1 for k in V.PRODUCERS})
        for row in parsed["measurements"]:
            self.assertEqual((row["source_producer"]["producer_increment"], row["source_producer"]["execution_increment"]), (V.PRODUCER_INCREMENTS[row["kind"]], 180))
        rows = events(); rows.insert(0, event("report_export_list")); rows[0]["Test"] += "/synthetic-case"
        self.assertEqual(V.require_measurements(V.parse_go_outcomes(log(rows)))["report_export_list"], 2)
        self.assertEqual(V.selected_command(Path("/explicit/go")), [str(Path("/explicit/go")), "test", "./internal/finance", "./internal/httpapi",
            "-run", "^Test(ReportExportProjection|Optimization180)", "-p=1", "-count=1", "-timeout=20m", "-json"])
        self.assertEqual(V.SELECTED_SECONDS, 1200)

    def test_exact_registered_file_marker_top_namespace_package_kind_tuple(self):
        for kind in V.PRODUCERS:
            row = event(kind); filename, _, top = V.PRODUCERS[kind]; other = next(k for k in V.PRODUCERS if k != kind)
            bad = [{**row, "Test": top + "Future"}, {**row, "Package": "copypaste.hk/platform/internal/jobqueue"},
                {**row, "Package": V.PACKAGE_FULL["internal/finance"]}, {**row, "Test": V.PRODUCERS[other][2]},
                {**row, "Test": top.replace("180", "179")}, {**row, "Package": "copypaste.hk/platformx/internal/httpapi"},
                {**row, "Output": row["Output"].replace(filename, "optimization181_future_test.go")},
                {**row, "Output": row["Output"].replace(":123:", ":0:")}, {**row, "Output": row["Output"].replace(marker(kind), marker(other))},
                {**row, "Output": marker(kind) + json.dumps(metric(kind))}, {**row, "Action": "pass"},
                {**row, "Output": row["Output"].replace(json.dumps(metric(kind)), json.dumps(metric(other)))},
                {**row, "Output": "prefix " + row["Output"]}, {**row, "Output": row["Output"].replace(kind, "unknown_kind")}]
            for value in bad:
                with self.subTest(kind=kind, value=value), self.assertRaises(V.ValidationError): V.parse_go_outcomes(log([value] + events()))
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes("MEASUREMENT179 {}\n" + log())

    def test_nonempty_finance_projection_and_both_http_tops_no_skip_package_only(self):
        for rows in ([], events()[-2:], [r for r in events() if r.get("Test") == "TestReportExportProjectionMetadata" or r.get("Test") is None],
                     [r for r in events() if r.get("Test") != "TestReportExportProjectionMetadata"]):
            with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log(rows))
        for action in ("skip", "fail"):
            rows = events(); rows[2]["Action"] = action; parsed = V.parse_go_outcomes(log(rows))
            self.assertEqual(parsed["counts"][action], 1)
            with self.assertRaises(V.ValidationError): V.require_test_passes(parsed)
            rows[-1]["Action"] = action
            with self.assertRaises(V.ValidationError): V.require_test_passes(V.parse_go_outcomes(log(rows)))
        for kind in V.PRODUCERS:
            rows = [r for r in events() if r != event(kind)]
            with self.assertRaises(V.ValidationError): V.require_measurements(V.parse_go_outcomes(log(rows)))

    def test_schema_exact_keys_safe_json_bool_nan_duplicate_int_bounds_and_log_bounds(self):
        for text in ('MEASUREMENT180 {"kind":"report_export_states","kind":"report_export_list"}', 'MEASUREMENT179 {"kind":NaN}',
                     "MEASUREMENT180 " + "x" * 8193, "MEASUREMENT181 {}"):
            with self.assertRaises(V.ValidationError): V.parse_measurement(text)
        for kind in V.PRODUCERS:
            self.assertEqual(V.parse_measurement(marker(kind) + json.dumps(metric(kind))), metric(kind))
            bools, integers, enums, _ = V.SCHEMAS[kind]
            cases = [(k, x) for k in integers for x in (True, -1, 2**63, 1.5)] + [(k, x) for k in bools for x in (1, "true", None)] + [(k, "unknown") for k in enums]
            cases += [("id", "private"), ("sql", "SELECT secret"), ("url", "http://private"), ("payload", "private")]
            for key, bad in cases:
                with self.subTest(kind=kind, key=key, bad=bad), self.assertRaises(V.ValidationError):
                    V.parse_measurement(marker(kind) + json.dumps({**metric(kind), key: bad}))
            value = metric(kind); value.pop(next(iter(bools)))
            with self.assertRaises(V.ValidationError): V.parse_measurement(marker(kind) + json.dumps(value))
        for key in V.SCHEMAS["report_export_states"][0]:
            with self.assertRaises(V.ValidationError): V.parse_measurement(marker("report_export_states") + json.dumps({**metric("report_export_states"), key: False}))
        for key, bad in (("page_size", 21), ("repeat", 4), ("seed_exports", 100), ("rows", 0), ("detail_oracle_equal", False)):
            with self.assertRaises(V.ValidationError): V.parse_measurement(marker("report_export_list") + json.dumps({**metric("report_export_list"), key: bad}))
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes("x" * (V.MAX_LINE + 1))
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log() + json.dumps(events()[-1]) + "\n")
        for bad in ({**events()[2], "Elapsed": float("inf")}, {**events()[2], "Action": "unknown"}):
            with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log([bad] + events()))

    def test_partial_rows_and_metrics_retained_with_fixed_failure_class(self):
        target = V.empty_outcomes()
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log(events()[:-2]) + '{"bad":true}\n', target)
        self.assertEqual((len(target["measurements"]), target["counts"]["pass"]), (2, 3))
        self.assertEqual(str(V.ValidationError("private-secret")), "runtime")

    def test_180_freeze_rejects_179_source_wrong_sha_self_extra_missing_and_modified_backend(self):
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve(); source, freeze, binding = source_fixture(root)
        self.assertEqual(V.load_freeze(source, freeze, V.sha(freeze), source / V.SELF), binding)
        for key, bad in (("increment", 179), ("code_wave_complete", False), ("tests_executed", True), ("passed", False), ("source_sha256", "A" * 64)):
            original = freeze.read_bytes(); data = json.loads(original); data[key] = bad; freeze.write_text(json.dumps(data))
            with self.assertRaises(V.ValidationError): V.load_freeze(source, freeze, V.sha(freeze), source / V.SELF)
            freeze.write_bytes(original)
        with self.assertRaises(V.ValidationError): V.load_freeze(source, freeze, "f" * 64, source / V.SELF)
        extra = source / "app/backend/unpinned.go"; extra.write_bytes(b"extra")
        with self.assertRaises(V.ValidationError): V.verify_sources(source, binding, source / V.SELF)
        extra.unlink(); (source / "app/backend/other/file.go").unlink()
        with self.assertRaises(V.ValidationError): V.verify_sources(source, binding, source / V.SELF)
        (source / "app/backend/other/file.go").write_bytes(b"modified")
        with self.assertRaises(V.ValidationError): V.verify_sources(source, binding, source / V.SELF)
        with self.assertRaises(V.ValidationError): V.verify_sources(source, binding, Path(__file__))

    def test_clean_env_offline_cache_new_password_stdin_not_global_observability(self):
        with patch.dict(V.os.environ, {"PGHOST": "private", "CP_DATABASE_URL": "secret", "CP_OBSERVABILITY_ENABLED": "true", "GOFLAGS": "injection", "HTTP_PROXY": "private", "LD_PRELOAD": "private"}):
            env = V.clean_environment(Path("/owned"), Path("/go/bin/go"), Path("/modules"), Path("/cache"))
        for key in ("PGHOST", "CP_DATABASE_URL", "CP_OBSERVABILITY_ENABLED", "HTTP_PROXY", "LD_PRELOAD"): self.assertNotIn(key, env)
        self.assertEqual((env["GOPROXY"], env["GOSUMDB"], env["GOTOOLCHAIN"], env["GOFLAGS"]), ("off", "off", "local", "-mod=readonly"))
        self.assertEqual(env["PATH"], str(Path("/go/bin")) + ":/usr/bin:/bin")
        command = V.pg_start_command(Path("/pg/pg_ctl"), Path("/owned/data"), Path("/owned/log"), 25432)
        self.assertIn("max_connections=80 -c shared_buffers=128MB", command[-1])
        self.assertIn("fsync=on -c full_page_writes=on -c synchronous_commit=on", command[-1])
        for port in (5432, 18432, 0, True):
            with self.assertRaises(V.ValidationError): V.pg_environment(env, port, "a" * 64)
        urls = V.test_environment(env, 25432, "a" * 64, "b" * 64)
        self.assertTrue(urls["CP_DATABASE_URL"].endswith("@127.0.0.1:25432/postgres?sslmode=disable")); self.assertEqual(urls["CP_ENV"], "test")
        self.assertNotIn("connect_timeout", urls["CP_TEST_ADMIN_URL"])

    def test_work_absence_source_separation_and_exclusive_public_result(self):
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve(); source = root / "source"; source.mkdir(); work = root / "new"
        with patch.object(V.os, "geteuid", create=True, return_value=root.stat().st_uid):
            V.validate_work(work, source)
            with self.assertRaises(V.ValidationError): V.validate_work(source / "new", source)
            work.mkdir()
            with self.assertRaises(V.ValidationError): V.validate_work(work, source)
        output = root / "publicresult.json"; V.write_once(output, {"passed": False})
        with self.assertRaises(V.ValidationError): V.write_once(output, {"passed": True})
        self.assertFalse(json.loads(output.read_text())["passed"])

    def test_pid_absence_not_unknown_uid_exe_cmdline_or_hash(self):
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve(); postgres = root / "postgres"; postgres.write_bytes(b"tool")
        owner = {"data": str(root / "postgres-data"), "port": 25432, "uid": root.stat().st_uid, "operation": "mock", "tool_hashes": {"postgres": V.sha(postgres)}}
        record = root / "owner.json"; V.write_once(record, owner)
        self.assertIsNone(V.owned_pid(record, owner, postgres, root / "proc"))
        data = Path(owner["data"]); data.mkdir(); (data / "postmaster.pid").write_text("12345\n" + str(data) + "\n0\n25432\n\n127.0.0.1\n")
        with self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")
        process = root / "proc/12345"; process.mkdir(parents=True)
        (process / "cmdline").write_bytes(os.fsencode(postgres) + b"\0-D\0" + os.fsencode(data) + b"\0")
        with patch.object(V.os, "readlink", return_value=str(postgres)):
            self.assertEqual(V.owned_pid(record, owner, postgres, root / "proc"), 12345)
            (process / "cmdline").write_bytes(b"unowned\0")
            with self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")
            changed = {**owner, "uid": owner["uid"] + 1}; record.write_text(json.dumps(changed))
            with self.assertRaises(V.ValidationError): V.owned_pid(record, changed, postgres, root / "proc")
        record.write_text(json.dumps(owner))
        with patch.object(V.os, "readlink", return_value=str(root / "unowned")), self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")
        postgres.write_bytes(b"changed")
        with self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")

    def test_tool_before_after_and_password_log_redaction(self):
        class FakeProcess:
            returncode = 0
            def __init__(self, command, **kwargs): self.stream = kwargs["stdout"]
            def communicate(self, **kwargs): self.stream.write(b"secret-password"); self.stream.flush()
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve(); (root / "work/private").mkdir(parents=True)
        tool = root / "go"; tool.write_bytes(b"tool"); pins = {"go": V.sha(tool)}
        run = V.Runner(root, root / "work", {"go": tool}, pins, {}, {}, {}, tool); run.secrets = ["secret-password"]
        with patch.object(V.subprocess, "Popen", FakeProcess): row, text = run.command("mock", [str(tool)])
        self.assertEqual(text, "[redacted]"); self.assertTrue(V.HEX.fullmatch(row["private_log_sha256"]))
        class MutatingProcess(FakeProcess):
            def communicate(self, **kwargs): super().communicate(**kwargs); tool.write_bytes(b"changed")
        with patch.object(V.subprocess, "Popen", MutatingProcess): row, _ = run.command("mutated", [str(tool)])
        self.assertEqual(row["failure_class"], "tool_binding")
        tool.write_bytes(b"changed")
        with patch.object(V.subprocess, "Popen") as popen, self.assertRaises(V.ValidationError): run.command("refused", [str(tool)])
        popen.assert_not_called(); self.assertEqual(V.redact(b"URL secret-password", ["URL", "secret-password"]), b"[redacted] [redacted]")

    def test_normal_eleven_byte_sentinel_not_business_restore(self):
        self.assertEqual(V.parse_sentinel(V.PAYLOAD + "|1")["payload_bytes"], 11)
        for bad in ("", V.PAYLOAD + "|2", V.PAYLOAD.replace("180", "179") + "|1"):
            with self.assertRaises(V.ValidationError): V.parse_sentinel(bad)

    def test_failed_tests_retain_metrics_and_still_normal_probe_cleanup_finally(self):
        created = []
        class FakeRunner(V.Runner):
            def __init__(self, *args): super().__init__(*args); self.actions = []; created.append(self)
            def command(self, name, command, env=None, stdin=None, timeout=90):
                self.actions.append(name); row = {"status": "pass", "check": name, "wall_seconds": 0.01, "private_log_sha256": "a" * 64}; text = ""
                if name == "go-version": text = "go version go1.27.3 linux/amd64"
                if name == "postgres-version": text = "postgres (PostgreSQL) 18.6"
                if name == "initdb": assert "--pwfile=/dev/stdin" in command and stdin and stdin.decode().strip() not in " ".join(command)
                if name == "selected-tests":
                    rows = events(); rows[2]["Action"] = "fail"; text = log(rows); row.update(status="fail", failure_class="command_failed")
                    assert timeout == 1200 and "CP_OBSERVABILITY_ENABLED" not in env
                self.checks.append(row); return row, text
            def source_check(self): self.actions.append("source-check")
            def start(self, name): self.actions.append(name); return 0.01
            def stop(self, name): self.actions.append(name); return {"pid_absent": True, "cluster_preserved": True}
            def snapshot(self, name, env): self.actions.append(name); return {"synthetic": True}
            def sql(self, name, sql, env): self.actions.append(name); return V.PAYLOAD + "|1" if name in ("sentinel-before", "sentinel-after") else ""
        root = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve(); paths = {k: root / k for k in ("go", "postgres", "initdb", "pg_ctl", "psql")}
        for name in ("source", "modules", "cache"): (root / name).mkdir()
        args = SimpleNamespace(attempt="mock-only", source_root=str(root / "source"), freeze_json=str(root / "freeze"), expected_sha="a" * 64,
            new_work_dir=str(root / "work"), go_bin=str(paths["go"]), pg_prefix=str(root / "pg"), module_cache=str(root / "modules"), build_cache=str(root / "cache"))
        for target, field, kwargs in ((V.sys, "platform", {"new": "linux"}), (V.os, "geteuid", {"create": True, "return_value": 1000}),
            (V.os, "umask", {}), (V, "validate_work", {}), (V, "load_freeze", {"return_value": {V.SELF: "b" * 64}}), (V, "select_tools", {"return_value": (paths, {}, None)}),
            (V, "verify_tools", {}), (V, "random_port", {"return_value": 25432}), (V, "Runner", {"new": FakeRunner}), (V.subprocess, "Popen", {"side_effect": AssertionError("native forbidden")})):
            self.stack.enter_context(patch.object(target, field, **kwargs))
        result, digest = V.perform(args)
        self.assertFalse(result["passed"]); self.assertEqual(result["tests"]["counts"]["fail"], 1); self.assertEqual(sum(result["measurement_kind_counts"].values()), 2)
        self.assertTrue(result["sentinel"]["before_after_equal"] and result["cleanup"]["pid_absent"]); self.assertTrue(V.HEX.fullmatch(digest))
        self.assertIn("pg-restart-stop", created[0].actions); self.assertEqual(created[0].actions.count("pg-final-stop"), 1); self.assertEqual(created[0].actions.count("selected-tests"), 1)

if __name__ == "__main__":
    unittest.main()
