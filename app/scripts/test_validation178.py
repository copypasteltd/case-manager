"""Pure stdlib178 contracts. No real subprocess, PG, network, build, service or vault."""
from contextlib import ExitStack
import importlib.util
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("validation178_contract", Path(__file__).with_name("validation178.py"))
V = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(V)


def metric(kind):
    bools, integers, enums, hashes = V.SCHEMAS[kind]
    value = {"kind": kind, **{k: True for k in bools}, **{k: 1 for k in integers},
             **{k: sorted(allowed)[0] for k, allowed in enums.items()}, **{k: "a" * 64 for k in hashes}}
    if kind == "pool_boundary":
        value.update(max_conns=10, min_conns=1, statement_timeout_ms=15000, idle_timeout_ms=15000)
    if kind == "export_database_isolation":
        value.update(database_count=2, service_instances=2, cross_pool_mix=False)
    return value


def event(kind):
    filename, package, top = V.PRODUCERS[kind]
    return {"Action": "output", "Package": V.PACKAGE_PREFIX + package, "Test": top,
            "Output": "    " + filename + ":123: MEASUREMENT178 " + json.dumps(metric(kind)) + "\n"}


def events():
    rows = [event(kind) for kind in V.PRODUCERS]
    rows += [{"Action": "pass", "Package": V.PACKAGE_PREFIX + p, "Test": top, "Elapsed": 0.01} for _, p, top in V.PRODUCERS.values()]
    rows += [{"Action": "pass", "Package": V.PACKAGE_PREFIX + p, "Elapsed": 0.02} for p in V.PACKAGES]
    return rows


def log(rows=None):
    return "\n".join(json.dumps(row) for row in (events() if rows is None else rows)) + "\n"


def source_fixture(root):
    source = root / "source"
    names = {V.SELF, "app/scripts/test_validation178.py", "app/backend/go.mod", "app/backend/go.sum", "app/backend/other/file.go"}
    names.update("app/backend/internal/" + p + "/" + f for f, p, _ in V.PRODUCERS.values())
    for name in names:
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
    binding = {name: V.sha(source / name) for name in names}
    freeze = root / "freeze.json"
    freeze.write_text(json.dumps({"increment": 178, "passed": True, "code_wave_complete": True, "tests_executed": False,
        "source_file_sha256": binding, "source_sha256": V.binding_digest(binding)}))
    return source, freeze, binding


class ParserContracts(unittest.TestCase):
    def test_actual_three_tlog_prefixes_three_tops_two_packages_and_no_hard_metric_count(self):
        parsed = V.parse_go_outcomes(log())
        self.assertEqual(parsed["counts"], {"pass": 3, "fail": 0, "skip": 0})
        self.assertEqual(V.require_measurements(parsed), {k: 1 for k in V.PRODUCERS})
        V.require_test_passes(parsed)
        for row in parsed["measurements"]:
            self.assertEqual((row["source_producer"]["producer_increment"], row["source_producer"]["execution_increment"]), (178, 178))
        rows = events(); rows.insert(0, event("export_stream"))
        rows[0]["Test"] += "/private-synthetic-case"
        self.assertEqual(V.require_measurements(V.parse_go_outcomes(log(rows)))["export_stream"], 2)
        command = V.selected_command(Path("/explicit/go"))
        self.assertEqual(command, [str(Path("/explicit/go")), "test", "./internal/httpapi", "./internal/platform", "-run", "^TestOptimization178", "-p=1", "-count=1", "-timeout=15m", "-json"])
        self.assertEqual(V.SELECTED_SECONDS, 1000)

    def test_strict_file_test_package_marker_kind_and_bare_prose_rejected(self):
        original = event("export_stream")
        bad = [{**original, "Test": "TestOptimization178Wrong"}, {**original, "Package": V.PACKAGE_PREFIX + "finance"},
               {**original, "Test": V.PRODUCERS["export_database_isolation"][2]},
               {**original, "Output": original["Output"].replace("optimization178_export_stream_test.go", "wrong_test.go")},
               {**original, "Output": original["Output"].replace("MEASUREMENT178", "MEASUREMENT176")},
               {**original, "Output": "MEASUREMENT178 " + json.dumps(metric("export_stream"))},
               {**original, "Output": original["Output"].replace(":123:", ":0:")},
               {**original, "Output": original["Output"].replace(json.dumps(metric("export_stream")), json.dumps(metric("pool_boundary")))}]
        for row in bad:
            with self.subTest(row=row), self.assertRaises(V.ValidationError):
                V.parse_go_outcomes(log([row] + events()))
        with self.assertRaises(V.ValidationError):
            V.parse_go_outcomes("MEASUREMENT178 {}\n" + log())

    def test_missing_empty_skip_fail_and_package_only_never_pass(self):
        for rows in ([], events()[-2:], [r for r in events() if r.get("Test") != V.PRODUCERS["pool_boundary"][2]]):
            with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log(rows))
        for action in ("skip", "fail"):
            rows = events(); rows[3]["Action"] = action
            parsed = V.parse_go_outcomes(log(rows))
            self.assertEqual(parsed["counts"][action], 1)
            with self.assertRaises(V.ValidationError): V.require_test_passes(parsed)
            rows[-1]["Action"] = action
            with self.assertRaises(V.ValidationError): V.require_test_passes(V.parse_go_outcomes(log(rows)))
        parsed = V.parse_go_outcomes(log(events()[1:]))
        with self.assertRaises(V.ValidationError): V.require_measurements(parsed)

    def test_duplicate_keys_oversized_enums_int_bool_and_sha_fail_closed(self):
        for text in ('MEASUREMENT178 {"kind":"export_stream","kind":"pool_boundary"}', 'MEASUREMENT178 {"kind":NaN}',
                     "MEASUREMENT178 " + "x" * 8193, "MEASUREMENT177 {}"):
            with self.assertRaises(V.ValidationError): V.parse_measurement(text)
        for kind in V.PRODUCERS:
            self.assertEqual(V.parse_measurement("MEASUREMENT178 " + json.dumps(metric(kind))), metric(kind))
            bools, integers, enums, hashes = V.SCHEMAS[kind]
            cases = [(k, x) for k in integers for x in (True, -1, 2**63, 1.5)]
            cases += [(k, 1) for k in bools] + [(k, "unknown") for k in enums]
            cases += [(k, x) for k in hashes for x in ("A" * 64, "a" * 63, "http://private", 1)]
            cases += [("raw_id", "private"), ("url", "http://private"), ("sql", "SELECT secret"), ("password", "private")]
            for key, bad in cases:
                with self.subTest(kind=kind, key=key, bad=bad), self.assertRaises(V.ValidationError):
                    V.parse_measurement("MEASUREMENT178 " + json.dumps({**metric(kind), key: bad}))
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes("x" * (V.MAX_LINE + 1))
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log() + json.dumps(events()[-1]) + "\n")

    def test_failed_or_truncated_parse_preserves_accepted_rows_metrics_and_counts(self):
        target = V.empty_outcomes()
        with self.assertRaises(V.ValidationError): V.parse_go_outcomes(log(events()[:-2]) + '{"bad":true}\n', target)
        self.assertEqual(len(target["measurements"]), 3)
        self.assertEqual(target["counts"]["pass"], 3)


class SourceAndIsolationContracts(unittest.TestCase):
    def test_178_freeze_self_and_full_backend_extra_missing_or_modified_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(); source, freeze, binding = source_fixture(root)
            self.assertEqual(V.load_freeze(source, freeze, V.sha(freeze), source / V.SELF), binding)
            for key, bad in (("increment", 176), ("code_wave_complete", False), ("tests_executed", True), ("passed", False)):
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

    def test_clean_env_explicit_offline_cache_ports_defaults_and_new_password_urls(self):
        with patch.dict(V.os.environ, {"PGHOST": "private", "CP_DATABASE_URL": "secret", "GOFLAGS": "injection", "HTTP_PROXY": "private", "LD_PRELOAD": "private"}):
            env = V.clean_environment(Path("/owned"), Path("/go/bin/go"), Path("/modules"), Path("/cache"))
        for key in ("PGHOST", "CP_DATABASE_URL", "HTTP_PROXY", "LD_PRELOAD"): self.assertNotIn(key, env)
        self.assertEqual((env["GOPROXY"], env["GOSUMDB"], env["GOTOOLCHAIN"], env["GOFLAGS"]), ("off", "off", "local", "-mod=readonly"))
        self.assertEqual(env["PATH"], str(Path("/go/bin")) + ":/usr/bin:/bin")
        command = V.pg_start_command(Path("/pg/pg_ctl"), Path("/owned/data"), Path("/owned/log"), 25432)
        self.assertIn("max_connections=80 -c shared_buffers=128MB", command[-1])
        self.assertIn("fsync=on -c full_page_writes=on -c synchronous_commit=on", command[-1])
        for port in (5432, 18432, 0, True):
            with self.assertRaises(V.ValidationError): V.pg_environment(env, port, "a" * 64)
        urls = V.test_environment(env, 25432, "a" * 64, "b" * 64)
        self.assertTrue(urls["CP_DATABASE_URL"].endswith("@127.0.0.1:25432/postgres?sslmode=disable"))
        self.assertNotIn("connect_timeout", urls["CP_TEST_ADMIN_URL"])
        self.assertEqual(urls["CP_ENV"], "test")

    def test_fresh_work_absence_source_separation_and_exclusive_public_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(); source = root / "source"; source.mkdir(); work = root / "new"
            with patch.object(V.os, "geteuid", create=True, return_value=root.stat().st_uid):
                V.validate_work(work, source)
                with self.assertRaises(V.ValidationError): V.validate_work(source / "new", source)
                work.mkdir()
                with self.assertRaises(V.ValidationError): V.validate_work(work, source)
            output = root / "publicresult.json"; V.write_once(output, {"passed": False})
            with self.assertRaises(V.ValidationError): V.write_once(output, {"passed": True})
            self.assertFalse(json.loads(output.read_text())["passed"])

    def test_pid_absence_not_unverifiable_uid_exe_hash_or_cmdline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(); postgres = root / "postgres"; postgres.write_bytes(b"tool")
            owner = {"data": str(root / "postgres-data"), "port": 25432, "uid": root.stat().st_uid, "operation": "mock", "tool_hashes": {"postgres": V.sha(postgres)}}
            record = root / "owner.json"; V.write_once(record, owner)
            self.assertIsNone(V.owned_pid(record, owner, postgres, root / "proc"))
            data = Path(owner["data"]); data.mkdir(); (data / "postmaster.pid").write_text("12345\n" + str(data) + "\n0\n25432\n\n127.0.0.1\n")
            with self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")
            process = root / "proc/12345"; process.mkdir(parents=True)
            (process / "cmdline").write_bytes(os.fsencode(postgres) + b"\0-D\0" + os.fsencode(data) + b"\0")
            with patch.object(V.os, "readlink", return_value=str(postgres)):
                self.assertEqual(V.owned_pid(record, owner, postgres, root / "proc"), 12345)
                changed = {**owner, "uid": owner["uid"] + 1}; record.write_text(json.dumps(changed))
                with self.assertRaises(V.ValidationError): V.owned_pid(record, changed, postgres, root / "proc")
            record.write_text(json.dumps(owner))
            with patch.object(V.os, "readlink", return_value=str(root / "unowned")):
                with self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")
            postgres.write_bytes(b"changed")
            with self.assertRaises(V.ValidationError): V.owned_pid(record, owner, postgres, root / "proc")

    def test_tool_before_after_binding_and_secret_log_redaction(self):
        class FakeProcess:
            returncode = 0
            def __init__(self, command, **kwargs): self.stream = kwargs["stdout"]
            def communicate(self, **kwargs): self.stream.write(b"secret-password"); self.stream.flush()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve(); (root / "work/private").mkdir(parents=True)
            tool = root / "go"; tool.write_bytes(b"tool"); pins = {"go": V.sha(tool)}
            run = V.Runner(root, root / "work", {"go": tool}, pins, {}, {}, {}, tool); run.secrets = ["secret-password"]
            with patch.object(V.subprocess, "Popen", FakeProcess): row, text = run.command("mock", [str(tool)])
            self.assertEqual(text, "[redacted]"); self.assertTrue(V.HEX.fullmatch(row["private_log_sha256"]))
            tool.write_bytes(b"changed")
            with patch.object(V.subprocess, "Popen") as popen, self.assertRaises(V.ValidationError): run.command("refused", [str(tool)])
            popen.assert_not_called()
            self.assertEqual(V.redact(b"URL secret-password", ["URL", "secret-password"]), b"[redacted] [redacted]")

    def test_normal_sentinel_exact_eleven_bytes_not_business_proof(self):
        self.assertEqual(V.parse_sentinel(V.PAYLOAD + "|1")["payload_bytes"], 11)
        for bad in ("", V.PAYLOAD + "|2", V.PAYLOAD.replace("178", "176") + "|1"):
            with self.assertRaises(V.ValidationError): V.parse_sentinel(bad)


class FailureLifecycleContract(unittest.TestCase):
    def test_failed_selected_tests_retain_rows_metrics_hash_and_still_restart_cleanup(self):
        created = []
        class FakeRunner(V.Runner):
            def __init__(self, *args): super().__init__(*args); self.actions = []; created.append(self)
            def command(self, name, command, env=None, stdin=None, timeout=90):
                self.actions.append(name); row = {"status": "pass", "check": name, "wall_seconds": 0.01, "private_log_sha256": "a" * 64}; text = ""
                if name == "go-version": text = "go version go1.27.3 linux/amd64"
                if name == "postgres-version": text = "postgres (PostgreSQL) 18.6"
                if name == "initdb":
                    assert "--pwfile=/dev/stdin" in command and stdin and stdin.decode().strip() not in " ".join(command)
                if name == "selected-tests":
                    rows = events(); rows[3]["Action"] = "fail"; text = log(rows); row.update(status="fail", failure_class="command_failed")
                self.checks.append(row); return row, text
            def source_check(self): self.actions.append("source-check")
            def start(self, name): self.actions.append(name); return 0.01
            def stop(self, name): self.actions.append(name); return {"pid_absent": True, "cluster_preserved": True}
            def snapshot(self, name, env): self.actions.append(name); return {"synthetic": True}
            def sql(self, name, sql, env): self.actions.append(name); return V.PAYLOAD + "|1" if name.startswith("sentinel-") and name != "sentinel-write" else ""
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp).resolve(); paths = {k: root / k for k in ("go", "postgres", "initdb", "pg_ctl", "psql")}
            for name in ("source", "modules", "cache"): (root / name).mkdir()
            args = SimpleNamespace(attempt="mock-only", source_root=str(root / "source"), freeze_json=str(root / "freeze"), expected_sha="a" * 64,
                new_work_dir=str(root / "work"), go_bin=str(paths["go"]), pg_prefix=str(root / "pg"), module_cache=str(root / "modules"), build_cache=str(root / "cache"))
            for target, field, kwargs in ((V.sys, "platform", {"new": "linux"}), (V.os, "geteuid", {"create": True, "return_value": 1000}),
                    (V.os, "umask", {}), (V, "validate_work", {}), (V, "load_freeze", {"return_value": {V.SELF: "b" * 64}}),
                    (V, "select_tools", {"return_value": (paths, {}, None)}), (V, "verify_tools", {}), (V, "random_port", {"return_value": 25432}),
                    (V, "Runner", {"new": FakeRunner}), (V.subprocess, "Popen", {"side_effect": AssertionError("native execution forbidden")})):
                stack.enter_context(patch.object(target, field, **kwargs))
            result, digest = V.perform(args)
            self.assertFalse(result["passed"]); self.assertEqual(result["tests"]["counts"]["fail"], 1)
            self.assertEqual(sum(result["measurement_kind_counts"].values()), 3)
            self.assertTrue(result["sentinel"]["before_after_equal"] and result["cleanup"]["pid_absent"])
            self.assertTrue(V.HEX.fullmatch(digest)); self.assertTrue((root / "work/publicresult.json").is_file())
            self.assertIn("pg-restart-stop", created[0].actions); self.assertEqual(created[0].actions.count("pg-final-stop"), 1)
            self.assertEqual(created[0].actions.count("selected-tests"), 1)


if __name__ == "__main__":
    unittest.main()
