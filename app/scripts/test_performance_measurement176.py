"""Pure stdlib contracts for performance_measurement176; no native calls, DB, build or network."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("performance_measurement176_contract", HERE / "performance_measurement176.py")
PERF = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(PERF)


def digest_bytes(value):
    return hashlib.sha256(value).hexdigest()


def metric_file():
    return {
        "kind": "file_projection", "scenario": "company_active", "scope_class": "company", "state": "active",
        "page_size": 20, "page": "first", "repeat": 1, "wall_ns": 11, "sql_client_observed": 2,
        "rows": 3, "oracle_equal": True, "has_next": False,
    }


def metric_scheduler():
    return {
        "kind": "subscription_scheduler", "scenario": "skew_1500", "subscriptions": 1500, "org_count": 1,
        "multi_org_supported": False, "multi_org_measurement": "not_applicable_schema_singleton", "call": 1,
        "wall_ns": 21, "sql_client_observed": 3, "enqueued": 1497, "limit_reached": True,
        "org_job_counts": [1497], "unserved": 3, "timezones": list(PERF.TIMEZONES),
        "timezone_subscriptions": [500, 500, 500], "timezone_job_counts": [499, 499, 499],
        "timezone_unserved": [1, 1, 1], "duplicate_jobs": 0, "local_dates_stable": True,
        "continuous_new_load": False,
    }


def metric_csv():
    return {
        "measurement": "finance_csv", "target_bytes": 1 << 20, "actual_encoded_bytes": 1048576,
        "snapshot_json_bytes": 1049000, "source_rows": 9, "snapshot_sha256": "a" * 64, "csv_sha256": "b" * 64,
        "chunk_bytes": 65536, "chunk_count": 16, "last_chunk_bytes": 65536,
        "render_calls_per_download": 1, "full_processed_bytes_per_download": 1048576,
    }


def metric_csv_cache():
    return {
        "measurement": "finance_csv_cache", "mode": "cold", "operation": "chunk64",
        "target_bytes": 1 << 20, "actual_encoded_bytes": 1048576, "snapshot_json_bytes": 1049000,
        "source_rows": 9, "snapshot_sha256": "a" * 64, "csv_sha256": "b" * 64,
        "chunk_bytes": 65536, "chunk_count": 16, "last_chunk_bytes": 65536,
        "render_calls_per_op": 1, "chunks_per_op": 16, "full_processed_bytes_per_op": 1048576,
        "cache_hits": 15, "cache_misses": 1, "resident_bytes": 1048576, "inflight_bytes": 0, "actual_render_calls": 1,
    }


def event_output(filename, value, *, package=None, name=None, marker=None):
    identity = PERF.PRODUCERS[filename]
    return {"Action": "output", "Package": PERF.PACKAGE_PREFIX + (package or identity[0]),
            "Test": name or identity[1], "Output": "    " + filename + ":190: "
            + (marker or "MEASUREMENT" + str(identity[2])) + " " + json.dumps(value) + "\n"}


def go_events():
    metrics = {"file_projection": metric_file, "subscription_scheduler": metric_scheduler,
               "finance_csv": metric_csv, "finance_csv_cache": metric_csv_cache}
    rows = [event_output(filename, metrics[identity[3]]()) for filename, identity in PERF.PRODUCERS.items()]
    names = {"httpapi": "TestOptimization176FileProjection", "finance": "TestFinancialReportsAndExports",
             "files": "TestFileProjectionFailClosed", "jobqueue": "TestDurableJobLeases"}
    for package in PERF.PACKAGES:
        full = PERF.PACKAGE_PREFIX + package
        rows.append({"Action": "pass", "Package": full, "Test": names[package], "Elapsed": 0.125})
        rows.append({"Action": "pass", "Package": full, "Elapsed": 0.25})
    return rows


def go_fixture(rows=None):
    return "\n".join(json.dumps(row) for row in (go_events() if rows is None else rows)) + "\n"


def benchmark_fixture():
    return "\n".join(f"BenchmarkOptimization176CSV/{size}MiB/{state}/{mode}-8 1 123 ns/op 456 B/op 9 allocs/op 1 rendercalls/op 0 chunks/op 1048576 fullprocessedbytes/op"
                     for size in (1, 8, 16) for state in ("Cold", "Warm")
                     for mode in ("Full", "Chunk64KiB", "Chunk512KiB")) + "\n"


def source_fixture(root):
    source = root / "source"
    names = {PERF.SELF, "app/scripts/test_performance_measurement176.py", "app/backend/go.mod", "app/backend/go.sum",
             "app/backend/internal/files/file_projection.go", "app/backend/internal/files/file_projection_test.go",
             "app/backend/internal/finance/report_content_cache.go", "app/backend/internal/finance/report_content_cache_test.go",
             "app/backend/internal/finance/subscription_projection_test.go",
             "app/backend/internal/httpapi/optimization176_export_integration_test.go"}
    names.update("app/backend/internal/" + identity[0] + "/" + filename for filename, identity in PERF.PRODUCERS.items())
    for name in names:
        path = source / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(name.encode())
    binding = {name: PERF.sha(source / name) for name in names}
    freeze = root / "freeze.json"
    freeze.write_text(json.dumps({"increment": 176, "passed": True, "code_wave_complete": True,
        "tests_executed": False, "source_file_sha256": binding, "source_sha256": PERF.binding_digest(binding)}))
    return source, freeze, binding


class MeasurementSchemaTests(unittest.TestCase):
    def test_exact_175_and_176_payloads_are_preserved(self):
        for filename, producer in PERF.PRODUCERS.items():
            value = {"file_projection": metric_file, "subscription_scheduler": metric_scheduler,
                     "finance_csv": metric_csv, "finance_csv_cache": metric_csv_cache}[producer[3]]()
            with self.subTest(filename=filename):
                self.assertEqual(PERF.parse_measurement("MEASUREMENT" + str(producer[2]) + " " + json.dumps(value)), value)

    def test_safe_exact_schema_rejects_url_raw_ids_extra_fields_and_bad_types(self):
        for field, value in (("url", "https://secret.invalid"), ("raw_id", "raw-business-id"),
                             ("source_producer", {}), ("wall_ns", True), ("rows", -1),
                             ("page_size", 0), ("oracle_equal", 1), ("scenario", "x" * 81)):
            payload = metric_file()
            payload[field] = value
            with self.subTest(field=field), self.assertRaises(PERF.MeasurementError):
                PERF.parse_measurement("MEASUREMENT176 " + json.dumps(payload))
        for text in ('MEASUREMENT176 {"kind":"file_projection","kind":"file_projection"}',
                     'MEASUREMENT176 {"kind":NaN}', 'MEASUREMENT177 {}', 'MEASUREMENT176: {}'):
            with self.subTest(text=text), self.assertRaises(PERF.MeasurementError):
                PERF.parse_measurement(text)

    def test_176_empty_file_scenario_is_exact_and_never_admitted_as_175(self):
        value = {**metric_file(), "scenario": "empty", "rows": 0, "sql_client_observed": 1}
        self.assertEqual(PERF.parse_measurement("MEASUREMENT176 " + json.dumps(value)), value)
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_measurement("MEASUREMENT175 " + json.dumps(value))
        for field, bad in (("scope_class", "same_project"), ("state", "trashed"), ("page", "next"),
                           ("rows", 1), ("has_next", True), ("sql_client_observed", 2)):
            with self.subTest(field=field), self.assertRaises(PERF.MeasurementError):
                PERF.parse_measurement("MEASUREMENT176 " + json.dumps({**value, field: bad}))

    def test_csv_cache_schema_has_only_agreed_fields_and_exact_modes(self):
        for mode in ("cold", "warm"):
            for operation, chunk_bytes in (("full", 0), ("chunk64", 65536), ("chunk512", 524288)):
                value = {**metric_csv_cache(), "mode": mode, "operation": operation, "chunk_bytes": chunk_bytes}
                self.assertEqual(PERF.parse_measurement("MEASUREMENT176 " + json.dumps(value)), value)
        for field, bad in (("mode", "hot"), ("operation", "chunk128"), ("chunk_bytes", 131072),
                           ("target_bytes", 2 << 20), ("snapshot_sha256", "raw-id"), ("csv_sha256", 1),
                           ("render_calls_per_op", 1.0), ("cache_hits", True), ("inflight_bytes", -1),
                           ("owner", "raw-business-id")):
            with self.subTest(field=field), self.assertRaises(PERF.MeasurementError):
                PERF.parse_measurement("MEASUREMENT176 " + json.dumps({**metric_csv_cache(), field: bad}))
        value = metric_csv_cache()
        del value["actual_render_calls"]
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_measurement("MEASUREMENT176 " + json.dumps(value))

    def test_tree_and_scheduler_singleton_limits_fail_closed(self):
        for value in ({"a": {"a": {"a": {"a": {"a": {"a": {"a": 1}}}}}}}, {"a": [0] * 17}, {"a": None}):
            with self.assertRaises(PERF.MeasurementError):
                PERF.guard_tree(value)
        for field, value in (("multi_org_supported", True), ("org_count", 3),
                             ("timezones", ["UTC"]), ("duplicate_jobs", 1), ("continuous_new_load", True)):
            payload = metric_scheduler()
            payload[field] = value
            with self.subTest(field=field), self.assertRaises(PERF.MeasurementError):
                PERF.parse_measurement("MEASUREMENT176 " + json.dumps(payload))

    def test_four_packages_have_real_tests_and_each_declared_kind_is_nonzero(self):
        result = PERF.parse_go_outcomes(go_fixture())
        self.assertEqual(result["counts"], {"pass": 4, "fail": 0, "skip": 0})
        self.assertEqual(set(result["packages"]), set(PERF.PACKAGES))
        counts = PERF.require_measurements(result)
        self.assertEqual(len(counts), 6)
        self.assertTrue(all(counts.values()))
        PERF.require_test_passes(result)
        for metric in result["measurements"]:
            producer = metric["source_producer"]
            self.assertEqual(producer["execution_increment"], 176)
            self.assertIn(producer["producer_increment"], (175, 176))
            self.assertEqual(producer["measurement_prefix"], "MEASUREMENT" + str(producer["producer_increment"]))
        # Extra repeats are permitted; no fixed 70-row historical total is imposed.
        repeated = PERF.parse_go_outcomes(go_fixture() + go_fixture(go_events()[:1]))
        self.assertEqual(sum(PERF.require_measurements(repeated).values()), 7)

    def test_all_known_actual_go_prefixes_bind_filename_test_package_marker_and_kind(self):
        for event in go_events()[:len(PERF.PRODUCERS)]:
            subtest = {**event, "Test": event["Test"] + "/synthetic-matrix"}
            self.assertTrue(PERF.parse_go_outcomes(go_fixture([subtest] + go_events()))["measurements"])
            result = PERF.parse_go_outcomes(go_fixture([event] + go_events()))
            self.assertEqual(result["measurements"][0]["source_producer"]["test"], event["Test"])
            filename = event["Output"].strip().split(":")[0]
            other_package = "files" if event["Package"].endswith("httpapi") else "httpapi"
            invalid = [
                {**event, "Package": PERF.PACKAGE_PREFIX + other_package},
                {**event, "Package": event["Package"].removeprefix(PERF.PACKAGE_PREFIX)},
                {**event, "Test": "TestOptimization176Unknown"},
                {**event, "Test": event["Test"] + "UntrustedSuffix"},
                {**event, "Output": event["Output"].replace(filename, "arbitrary_test.go")},
                {**event, "Output": event["Output"].replace(":190:", ":0:")},
                {**event, "Output": "untrusted " + event["Output"].strip()},
                {**event, "Output": event["Output"].split(":190: ")[1]},
                {**event, "Output": event["Output"].replace("MEASUREMENT175 ", "MEASUREMENT176 ")
                    if "MEASUREMENT175 " in event["Output"] else event["Output"].replace("MEASUREMENT176 ", "MEASUREMENT175 ")},
            ]
            for bad in invalid:
                with self.subTest(event=filename, bad=bad), self.assertRaises(PERF.MeasurementError):
                    PERF.parse_go_outcomes(go_fixture([bad] + go_events()))

    def test_each_package_rejects_empty_and_skip_or_fail_never_passes(self):
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_go_outcomes("")
        for package in PERF.PACKAGES:
            rows = [row for row in go_events() if not (row.get("Test") and row["Action"] == "pass"
                                                     and row["Package"] == PERF.PACKAGE_PREFIX + package)]
            with self.subTest(package=package), self.assertRaises(PERF.MeasurementError):
                PERF.parse_go_outcomes(go_fixture(rows))
            unknown = {"Action": "pass", "Package": PERF.PACKAGE_PREFIX + package, "Test": "TestUnknownProducer"}
            with self.subTest(package=package, action="unknown"), self.assertRaises(PERF.MeasurementError):
                PERF.parse_go_outcomes(go_fixture([unknown] + go_events()))
            for action in ("skip", "fail"):
                rows = go_events()
                row = next(row for row in rows if row.get("Test") and row["Action"] == "pass"
                           and row["Package"] == PERF.PACKAGE_PREFIX + package)
                row["Action"] = action
                result = PERF.parse_go_outcomes(go_fixture(rows))
                self.assertGreater(result["counts"][action], 0)
                with self.assertRaises(PERF.MeasurementError):
                    PERF.require_test_passes(result)
        rows = go_events() + [{"Action": "pass", "Package": PERF.PACKAGE_PREFIX + "unknown"}]
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_go_outcomes(go_fixture(rows))

    def test_missing_each_declared_kind_is_rejected_without_erasing_other_rows(self):
        for excluded in PERF.PRODUCERS:
            rows = [row for row in go_events() if excluded not in row.get("Output", "")]
            result = PERF.parse_go_outcomes(go_fixture(rows))
            self.assertEqual(result["counts"]["pass"], 4)
            with self.subTest(excluded=excluded), self.assertRaises(PERF.MeasurementError):
                PERF.require_measurements(result)

    def test_subtest_names_are_hashed_and_unknown_raw_names_are_not_public(self):
        rows = go_events()
        row = next(row for row in rows if row.get("Test") and row["Action"] == "pass")
        row["Test"] += "/synthetic-private-id"
        result = PERF.parse_go_outcomes(go_fixture(rows))
        self.assertNotIn("synthetic-private-id", json.dumps(result))
        self.assertIn("subtest_sha256", result["rows"][0])
        for bad in ({"Action": "pass", "Package": PERF.PACKAGE_PREFIX + "files", "Test": "TestUnselected"},
                    {"Action": "pass", "Package": PERF.PACKAGE_PREFIX + "files", "Test": "TestFileProjection", "Elapsed": True}):
            with self.assertRaises(PERF.MeasurementError):
                PERF.parse_go_outcomes(go_fixture([bad] + go_events()))


class BenchmarkTests(unittest.TestCase):
    def test_exact_cold_warm_full_chunk_matrix_has_all_six_units(self):
        rows = PERF.parse_benchmarks(benchmark_fixture())
        self.assertEqual(len(rows), 18)
        for row in rows:
            self.assertEqual(set(row["metrics"]), PERF.BENCHMARK_UNITS)
            self.assertEqual(row["iterations"], 1)
            self.assertEqual(row["execution_increment"], 176)

    def test_benchmark_unknown_missing_duplicate_nonfinite_or_wrong_iteration_fails(self):
        text = benchmark_fixture()
        for bad in (text.replace("9 allocs/op", "9 secret/op", 1), text.replace(" 9 allocs/op", "", 1),
                    text.replace("9 allocs/op", "9 B/op", 1), text.replace("123 ns/op", "NaN ns/op", 1),
                    text.replace("123 ns/op", "1e999 ns/op", 1), text.replace("-8 1 ", "-8 2 ", 1),
                    text.replace("0 chunks/op", "0 MB/s", 1), text + text.splitlines()[0] + "\n"):
            with self.assertRaises(PERF.MeasurementError):
                PERF.parse_benchmarks(bad)

    def test_historical_unknown_size_phase_mode_and_empty_rows_fail(self):
        for bad in ("", benchmark_fixture().replace("176CSV", "175CSV"),
                    benchmark_fixture().replace("1MiB", "2MiB"), benchmark_fixture().replace("Cold", "Unknown"),
                    benchmark_fixture().replace("Chunk64KiB", "Chunk128KiB"),
                    "\n".join(benchmark_fixture().splitlines()[1:])):
            with self.assertRaises(PERF.MeasurementError):
                PERF.parse_benchmarks(bad)

    def test_commands_are_only_four_selected_packages_and_176_finance_bench(self):
        selected = PERF.selected_command(Path("/tools/go"))
        self.assertEqual([part for part in selected if part.startswith("./internal/")],
                         ["./internal/" + package for package in PERF.PACKAGES])
        self.assertEqual(selected[selected.index("-run") + 1], PERF.SELECTOR)
        bench = PERF.benchmark_command(Path("/tools/go"))
        self.assertEqual(bench[2], "./internal/finance")
        self.assertEqual(bench[bench.index("-run") + 1], "^$")
        self.assertEqual(bench[bench.index("-bench") + 1], "^BenchmarkOptimization176CSV$")
        self.assertIn("-benchtime=1x", bench)
        self.assertIn("-benchmem", bench)
        self.assertNotIn("175", " ".join(bench))
        self.assertEqual((PERF.SELECTED_SECONDS, PERF.BENCHMARK_SECONDS), (1200, 600))


class IsolationContractTests(unittest.TestCase):
    def test_clean_environment_does_not_copy_parent_and_has_explicit_offline_go(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary) / "work"
            work.mkdir()
            go = Path(temporary) / "go"
            modules, cache = Path(temporary) / "modules", Path(temporary) / "cache"
            modules.mkdir(); cache.mkdir()
            with patch.dict(PERF.os.environ, {"PGHOST": "unowned", "CP_DATABASE_URL": "secret", "GOFLAGS": "injected",
                                             "HTTP_PROXY": "unowned", "LD_PRELOAD": "unowned", "PYTHONPATH": "unowned"}):
                env = PERF.clean_environment(work, go, modules, cache, "/explicit/pg/lib")
        self.assertEqual(env["GOPROXY"], "off")
        self.assertEqual(env["GOSUMDB"], "off")
        self.assertEqual(env["GOTELEMETRY"], "off")
        self.assertEqual(env["GOTOOLCHAIN"], "local")
        self.assertEqual(env["GOENV"], "off")
        self.assertEqual(env["GOWORK"], "off")
        self.assertNotIn("PGHOST", env)
        self.assertNotIn("CP_ENV", env)
        for key in ("HTTP_PROXY", "LD_PRELOAD", "PYTHONPATH", "CP_DATABASE_URL"):
            self.assertNotIn(key, env)
        self.assertEqual(env["GOFLAGS"], "-mod=readonly")
        self.assertEqual(env["GOMODCACHE"], str(modules))
        self.assertEqual(env["GOCACHE"], str(cache))
        self.assertEqual(env["LD_LIBRARY_PATH"], "/explicit/pg/lib")

    def test_ports_and_pg_command_pin_loopback_no_tls_and_defaults(self):
        command = PERF.pg_start_command(Path("/pg/bin/pg_ctl"), Path("/tmp/pgdata"), Path("/tmp/log"), 25432)
        self.assertIn("-h 127.0.0.1 -p 25432 -k '' -c ssl=off -c fsync=on -c full_page_writes=on -c synchronous_commit=on -c max_connections=80 -c shared_buffers=128MB", command)
        for port in (5432, 18432):
            with self.assertRaises(PERF.MeasurementError):
                PERF.pg_start_command(Path("/pg/bin/pg_ctl"), Path("/tmp/pgdata"), Path("/tmp/log"), port)

    def test_owner_record_and_output_are_exclusive(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "result.json"
            PERF.write_once(path, {"safe": True})
            self.assertEqual(json.loads(path.read_text()), {"safe": True})
            with self.assertRaises(PERF.MeasurementError) as caught:
                PERF.write_once(path, {"safe": False})
            self.assertEqual(caught.exception.code, "exclusive_output")

    def test_cleanup_refuses_unverifiable_owner_or_pid(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            owner = {"operation": "attempt", "data": str(root / "data"), "port": 25432, "uid": 1000,
                     "tool_hashes": {"postgres": "a" * 64}}
            owner_path = root / "owner.json"
            owner_path.write_text(json.dumps(owner))
            # Exact owner and no pidfile means no process to signal, not an error.
            self.assertIsNone(PERF.owned_pid(owner_path, owner, root / "postgres", root / "proc"))
            owner_path.write_text(json.dumps({**owner, "operation":"unowned"}))
            with self.assertRaises(PERF.MeasurementError) as caught:
                PERF.owned_pid(owner_path, owner, root / "postgres", root / "proc")
            self.assertEqual(caught.exception.code, "cleanup_refused")
            owner_path.write_text(json.dumps(owner))
            data = root / "data"; data.mkdir()
            (data / "postmaster.pid").write_text("not-a-proven-owned-PID\n")
            with self.assertRaises(PERF.MeasurementError) as caught:
                PERF.owned_pid(owner_path, owner, root / "postgres", root / "proc")
            self.assertEqual(caught.exception.code, "cleanup_refused")

    def test_command_log_is_private_and_redacts_synthetic_secret(self):
        class FakeProcess:
            returncode = 0
            def __init__(self, stdout):
                self.stdout = stdout
            def communicate(self, input=None, timeout=None):
                self.stdout.write(b"synthetic-secret")
                self.stdout.flush()

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            work = root / "work"; (work / "private").mkdir(parents=True)
            tool = root / "tool"; tool.write_bytes(b"tool"); tool.chmod(0o700)
            paths = {"go": tool, "postgres": tool, "initdb": tool, "pg_ctl": tool, "psql": tool}
            pins = {name: PERF.sha(tool) for name in paths}
            runner = PERF.Runner(root, work, paths, pins, {"PATH": "/usr/bin"},
                                 {"data": str(root / "data"), "port": 25432}, {}, tool)
            runner.secrets = ["synthetic-secret"]
            with patch.object(PERF.subprocess, "Popen", side_effect=lambda command, **kwargs: FakeProcess(kwargs["stdout"])):
                row, _ = runner.command("redaction", [str(tool)], timeout=1)
            self.assertEqual(row["status"], "pass")
            log = next((work / "private").glob("*.log"))
            self.assertNotIn("synthetic-secret", log.read_text())
            self.assertIn("[redacted]", log.read_text())


class SourceBindingTests(unittest.TestCase):
    def test_inc176_full_backend_tree_and_runner_are_frozen(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, freeze, binding = source_fixture(Path(temporary))
            observed = PERF.load_freeze(source, freeze, PERF.sha(freeze), source / PERF.SELF)
            self.assertEqual(observed, binding)
            self.assertEqual(PERF.SELF, "app/scripts/performance_measurement176.py")
            unexpected = source / "app/backend/unexpected.go"
            unexpected.write_text("unexpected")
            with self.assertRaises(PERF.MeasurementError) as caught:
                PERF.load_freeze(source, freeze, PERF.sha(freeze), source / PERF.SELF)
            self.assertEqual(caught.exception.code, "source_binding")

    def test_old_increment_wrong_digest_flags_source_and_runner_mutations_fail(self):
        with tempfile.TemporaryDirectory() as temporary:
            source, freeze, binding = source_fixture(Path(temporary))
            original = json.loads(freeze.read_text())
            for field, value in (("increment", 175), ("passed", False), ("code_wave_complete", False),
                                 ("tests_executed", True), ("source_sha256", "0" * 64)):
                freeze.write_text(json.dumps({**original, field: value}))
                with self.subTest(field=field), self.assertRaises(PERF.MeasurementError):
                    PERF.load_freeze(source, freeze, PERF.sha(freeze), source / PERF.SELF)
            freeze.write_text(json.dumps(original))
            with self.assertRaises(PERF.MeasurementError):
                PERF.load_freeze(source, freeze, "0" * 64, source / PERF.SELF)
            other_runner = Path(temporary) / "runner.py"
            other_runner.write_text("unexpected")
            with self.assertRaises(PERF.MeasurementError):
                PERF.verify_sources(source, binding, other_runner)
            (source / "app/backend/go.mod").write_text("changed")
            with self.assertRaises(PERF.MeasurementError):
                PERF.verify_sources(source, binding, source / PERF.SELF)

    def test_source_paths_and_work_are_exact_absent_and_outside_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            source = root / "source"; source.mkdir()
            repo = root / "repository"; repo.mkdir()
            PERF.validate_work(root / "new-work", source, repo)
            for bad in (source / "new", repo / "new", source, root):
                with self.subTest(work=bad), self.assertRaises(PERF.MeasurementError):
                    PERF.validate_work(bad, source, repo)
            PERF.absolute(str(root))
            with self.assertRaises(PERF.MeasurementError):
                PERF.absolute("relative/work")
            with self.assertRaises(PERF.MeasurementError):
                PERF.absolute(str(root / ".." / "elsewhere"))
            with self.assertRaises(PERF.MeasurementError):
                PERF.verify_sources(source, {"../escape.go": "a" * 64}, source / "runner")

    def test_tool_bytes_are_pinned_before_each_command_and_never_started_if_changed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            tool = root / "tool"; tool.write_bytes(b"tool")
            pins, paths = {"go": PERF.sha(tool)}, {"go": tool}
            PERF.verify_tools(paths, pins)
            tool.write_bytes(b"changed")
            with self.assertRaises(PERF.MeasurementError):
                PERF.verify_tools(paths, pins)
            runner = PERF.Runner(root, root / "work", paths, pins, {}, {}, {}, tool)
            with patch.object(PERF.subprocess, "Popen") as popen, self.assertRaises(PERF.MeasurementError):
                runner.command("unexpected", [str(tool)])
            popen.assert_not_called()


class OwnershipAndSentinelTests(unittest.TestCase):
    def test_no_pid_cleanup_is_safe_without_a_process_command(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            work = root / "work"; work.mkdir()
            tool = root / "postgres"; tool.write_bytes(b"tool")
            paths = {"postgres": tool}
            pins = {"postgres": PERF.sha(tool)}
            owner = {"data": str(work / "data"), "operation": "test", "uid": 1000,
                     "port": 25432, "tool_hashes": pins}
            PERF.write_once(work / "owner.json", owner)
            runner = PERF.Runner(root, work, paths, pins, {}, owner, {}, tool)
            with patch.object(runner, "command") as command:
                result = runner.stop("stop")
            command.assert_not_called()
            self.assertTrue(result["pid_absent"])
            self.assertFalse(result["own_process_stopped"])
            self.assertTrue(result["cluster_preserved"])

    def test_present_pid_with_missing_process_wrong_uid_or_exe_is_unverifiable(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            data = root / "data"; data.mkdir()
            postgres = root / "postgres"; postgres.write_bytes(b"postgres")
            uid = data.stat().st_uid
            owner = {"data": str(data), "port": 25432, "uid": uid, "operation": "test",
                     "tool_hashes": {"postgres": PERF.sha(postgres)}}
            owner_path = root / "owner.json"; PERF.write_once(owner_path, owner)
            (data / "postmaster.pid").write_text("12345\n" + str(data) + "\n0\n25432\n\n127.0.0.1\n")
            proc = root / "proc"
            with self.assertRaises(PERF.MeasurementError) as caught:
                PERF.owned_pid(owner_path, owner, postgres, proc)
            self.assertEqual(caught.exception.code, "cleanup_refused")
            (proc / "12345").mkdir(parents=True)
            with patch.object(PERF.os, "readlink", return_value=str(postgres)):
                self.assertEqual(PERF.owned_pid(owner_path, owner, postgres, proc), 12345)
                changed = {**owner, "uid": uid + 1}
                owner_path.write_text(json.dumps(changed))
                with self.assertRaises(PERF.MeasurementError):
                    PERF.owned_pid(owner_path, changed, postgres, proc)
            owner_path.write_text(json.dumps(owner))
            with patch.object(PERF.os, "readlink", return_value=str(root / "unowned")):
                with self.assertRaises(PERF.MeasurementError):
                    PERF.owned_pid(owner_path, owner, postgres, proc)
            postgres.write_bytes(b"changed")
            with patch.object(PERF.os, "readlink", return_value=str(postgres)):
                with self.assertRaises(PERF.MeasurementError):
                    PERF.owned_pid(owner_path, owner, postgres, proc)

    def test_sentinel_is_exact_eleven_bytes_with_rollback_absence_only(self):
        result = PERF.parse_sentinel(PERF.PAYLOAD + "|1\n")
        self.assertEqual(result["payload_bytes"], 11)
        self.assertTrue(result["rolled_back_absent"])
        self.assertNotIn("business_job_persistence", result)
        for text in (PERF.PAYLOAD + "|2", "000102037f80feff175c04|1", ""):
            with self.assertRaises(PERF.MeasurementError):
                PERF.parse_sentinel(text)

    def test_pg_snapshot_exact_version_durability_and_app_restrictions(self):
        owner = {"data": "synthetic-data", "port": 25432}
        value = {"data": owner["data"], "port": owner["port"], "user": "postgres", "database": "postgres",
                 "fsync": "on", "full_page_writes": "on", "synchronous_commit": "on", "ssl": "off",
                 "max_connections": 80, "shared_buffers": "128MB", "listen_addresses": "127.0.0.1",
                 "server_version_num": 180006, "app_restricted": True, "stats": {key: 0 for key in PERF.COUNTERS}}
        self.assertTrue(PERF.parse_snapshot(json.dumps(value), owner)["destination_verified"])
        for field, bad in (("port", 18432), ("data", "unowned"), ("server_version_num", 180005),
                           ("fsync", "off"), ("full_page_writes", "off"), ("synchronous_commit", "off"),
                           ("max_connections", 100), ("shared_buffers", "256MB"), ("ssl", "on"), ("app_restricted", False)):
            with self.subTest(field=field), self.assertRaises(PERF.MeasurementError):
                PERF.parse_snapshot(json.dumps({**value, field: bad}), owner)

    def test_random_port_and_password_urls_never_adopt_default_destination(self):
        class FakeSocket:
            def __enter__(self): return self
            def __exit__(self, *args): return None
            def bind(self, target): self.target = target
            def getsockname(self): return ("127.0.0.1", 25432)
        with patch.object(PERF.socket, "socket", return_value=FakeSocket()):
            self.assertEqual(PERF.random_port(), 25432)
        env = PERF.test_environment({}, 25432, "a" * 64, "b" * 64)
        self.assertEqual(env["CP_ENV"], "test")
        self.assertIn("@127.0.0.1:25432/postgres?sslmode=disable", env["CP_DATABASE_URL"])
        for port in (5432, 18432, 0):
            with self.assertRaises(PERF.MeasurementError):
                PERF.pg_environment({}, port, "a" * 64)


class FailureCollectionTests(unittest.TestCase):
    def test_failed_selected_tests_still_collect_benchmark_restart_and_cleanup(self):
        created = []
        class FakeRunner(PERF.Runner):
            def __init__(self, *args):
                super().__init__(*args)
                self.actions = []
                created.append(self)
            def command(self, name, command, env=None, stdin=None, timeout=90):
                self.actions.append(name)
                row = {"status": "pass", "check": name, "wall_seconds": 0.01}
                text = ""
                if name == "go-version": text = "go version go1.27.3 linux/amd64"
                if name == "postgres-version": text = "postgres (PostgreSQL) 18.6"
                if name == "selected-tests":
                    rows = go_events()
                    next(row for row in rows if row.get("Test") and row["Action"] == "pass")["Action"] = "fail"
                    text = go_fixture(rows)
                    row.update(status="fail", failure_class="command_failed")
                if name == "csv-benchmark": text = benchmark_fixture()
                self.checks.append(row)
                return row, text
            def source_check(self): self.actions.append("source-check")
            def start(self, name): self.actions.append(name); return 0.01
            def stop(self, name):
                self.actions.append(name)
                return {"status": "pass", "own_process_stopped": True, "pid_absent": True, "cluster_preserved": True}
            def snapshot(self, name, env): self.actions.append(name); return {"synthetic": True}
            def sql(self, name, sql, env):
                self.actions.append(name)
                return PERF.PAYLOAD + "|1" if name in ("sentinel-before", "sentinel-after") else ""
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary).resolve()
            paths = {name: root / name for name in ("go", "postgres", "initdb", "pg_ctl", "psql")}
            args = SimpleNamespace(attempt="mock-only", source_root=str(root / "source"), freeze_json=str(root / "freeze"),
                new_work_dir=str(root / "work"), go_bin=str(paths["go"]), pg_prefix=str(root / "pg"),
                module_cache=str(root / "modules"), build_cache=str(root / "cache"), expected_sha="a" * 64)
            for name in ("source", "modules", "cache"): (root / name).mkdir()
            with patch.object(PERF.sys, "platform", "linux"), patch.object(PERF.os, "geteuid", create=True, return_value=1000), \
                 patch.object(PERF.os, "umask"), patch.object(PERF, "load_freeze", return_value={PERF.SELF: "b" * 64}), \
                 patch.object(PERF, "select_tools", return_value=(paths, {}, None)), patch.object(PERF, "verify_tools"), \
                 patch.object(PERF, "random_port", return_value=25432), patch.object(PERF, "Runner", FakeRunner), \
                 patch.object(PERF.subprocess, "Popen", side_effect=AssertionError("native subprocess forbidden")):
                result, digest = PERF.perform(args)
            self.assertFalse(result["passed"])
            self.assertEqual(result["tests"]["counts"]["fail"], 1)
            self.assertEqual(len(result["benchmarks"]), 18)
            self.assertTrue(result["sentinel"]["before_after_equal"])
            self.assertTrue(result["cleanup"]["pid_absent"])
            self.assertTrue(PERF.HEX.fullmatch(digest))
            self.assertIn("csv-benchmark", created[0].actions)
            self.assertIn("pg-restart-stop", created[0].actions)
            self.assertEqual(created[0].actions.count("pg-final-stop"), 1)
            self.assertIn("requires_separate_exact_175", result["baseline_comparison"])


if __name__ == "__main__":
    unittest.main()
