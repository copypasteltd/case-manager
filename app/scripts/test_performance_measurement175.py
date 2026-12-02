"""Pure stdlib contracts for performance_measurement175; no native calls, DB, build or network."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("performance_measurement175_contract", HERE / "performance_measurement175.py")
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


def go_fixture():
    output = "\n".join("MEASUREMENT175 " + json.dumps(value, sort_keys=True, separators=(",", ":")) for value in (metric_file(), metric_scheduler(), metric_csv()))
    rows = []
    for package, name in (("httpapi", "TestOptimization175"), ("finance", "TestFinancialReportsAndExports"), ("jobqueue", "TestDurableJobLeases")):
        full = "copypaste.hk/platform/internal/" + package
        rows.append({"Action": "output", "Package": full, "Test": name, "Output": output if package == "httpapi" else ""})
        rows.append({"Action": "pass", "Package": full, "Test": name, "Elapsed": 0.125})
        rows.append({"Action": "pass", "Package": full, "Elapsed": 0.25})
    return "\n".join(json.dumps(row) for row in rows) + "\n"


class MeasurementSchemaTests(unittest.TestCase):
    def test_all_declared_measurement_kinds_are_bounded(self):
        for value in (metric_file(), metric_scheduler(), metric_csv()):
            self.assertEqual(PERF.parse_measurement("MEASUREMENT175 " + json.dumps(value)), value)

    def test_file_scenario_and_scheduler_singleton_are_exact(self):
        value = metric_file()
        value["scenario"] = "other"
        with self.assertRaises(PERF.MeasurementError) as caught:
            PERF.parse_measurement("MEASUREMENT175 " + json.dumps(value))
        self.assertEqual(caught.exception.code, "measurement_schema")
        value = metric_scheduler()
        value["multi_org_supported"] = True
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_measurement("MEASUREMENT175 " + json.dumps(value))

    def test_duplicate_keys_and_deep_or_large_nodes_fail_closed(self):
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_measurement("MEASUREMENT175 {\"kind\":\"file_projection\",\"kind\":\"file_projection\"}")
        value = metric_file()
        value["scenario"] = "x" * 81
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_measurement("MEASUREMENT175 " + json.dumps(value))

    def test_go_parser_reports_real_actions_and_measurements(self):
        result = PERF.parse_go_outcomes(go_fixture())
        self.assertEqual(result["counts"]["pass"], 3)
        self.assertEqual(result["counts"]["skip"], 0)
        self.assertEqual(len(result["measurements"]), 3)
        self.assertEqual(set(result["packages"]), set(PERF.PACKAGES))

    def test_actual_go_source_prefixes_preserve_measurements_and_reject_untrusted_producers(self):
        for package, name, filename, value in (
            ("httpapi", "TestOptimization175FileProjectionBaseline", "optimization175_files_measurement_test.go", metric_file()),
            ("httpapi", "TestOptimization175SubscriptionSchedulerBaseline/skew_1500", "optimization175_scheduler_measurement_test.go", metric_scheduler()),
            ("finance", "TestOptimization175CSVMeasurement/1MiB", "optimization175_export_measurement_test.go", metric_csv()),
        ):
            event = {"Action":"output", "Package":"copypaste.hk/platform/internal/"+package, "Test":name, "Output":"    "+filename+":190: MEASUREMENT175 "+json.dumps(value)+"\n"}
            result = PERF.parse_go_outcomes(json.dumps(event)+"\n"+go_fixture())
            self.assertEqual(result["measurements"][0], value)
            for bad in ({**event,"Package":"copypaste.hk/platform/internal/jobqueue"}, {**event,"Test":"TestOther"}, {**event,"Output":event["Output"].replace(filename,"arbitrary.go")}, {**event,"Output":event["Output"].replace(":190:",":0:")}):
                with self.assertRaises(PERF.MeasurementError):
                    PERF.parse_go_outcomes(json.dumps(bad)+"\n"+go_fixture())

    def test_go_parser_rejects_empty_or_unknown_package_and_skip_is_not_pass(self):
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_go_outcomes("")
        event = {"Action": "skip", "Package": "copypaste.hk/platform/internal/httpapi", "Test": "TestOptimization175", "Elapsed": 0.1}
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_go_outcomes(json.dumps(event))


class BenchmarkTests(unittest.TestCase):
    def test_full_rebuild_and_chunk_download_rows_parse_with_safe_units(self):
        text = (
            "BenchmarkOptimization175CSVRebuild/1MiB/Full-8 1 123 ns/op 1048576 B/op 9 allocs/op 1 rendercalls/op 0 chunks/op 1048576 fullprocessedbytes/op\n"
            "BenchmarkOptimization175CSVDownload/8MiB/Chunk128KiB-8 1 456 ns/op 8388608 B/op 19 allocs/op 64 chunks/op 8388608 fullprocessedbytes/op\n"
        )
        rows = PERF.parse_benchmarks(text)
        self.assertEqual([row["name"] for row in rows], ["BenchmarkOptimization175CSVRebuild/1MiB/Full", "BenchmarkOptimization175CSVDownload/8MiB/Chunk128KiB"])
        self.assertEqual(rows[0]["metrics"]["rendercalls/op"], 1.0)

    def test_benchmark_unknown_units_and_missing_standard_metrics_fail(self):
        bad = "BenchmarkOptimization175CSVRebuild/1MiB/Render-8 1 1 ns/op 2 B/op 3 allocs/op 4 secret/op\n"
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_benchmarks(bad)
        bad = "BenchmarkOptimization175CSVRebuild/1MiB/Render-8 1 1 ns/op 2 B/op\n"
        with self.assertRaises(PERF.MeasurementError):
            PERF.parse_benchmarks(bad)


class IsolationContractTests(unittest.TestCase):
    def test_clean_environment_does_not_copy_parent_and_has_explicit_offline_go(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary) / "work"
            work.mkdir()
            go = Path(temporary) / "go"
            modules, cache = Path(temporary) / "modules", Path(temporary) / "cache"
            modules.mkdir(); cache.mkdir()
            env = PERF.clean_environment(work, go, modules, cache, "/explicit/pg/lib")
        self.assertEqual(env["GOPROXY"], "off")
        self.assertEqual(env["GOSUMDB"], "off")
        self.assertEqual(env["GOTELEMETRY"], "off")
        self.assertEqual(env["GOTOOLCHAIN"], "local")
        self.assertEqual(env["GOENV"], "off")
        self.assertEqual(env["GOWORK"], "off")
        self.assertNotIn("PGHOST", env)
        self.assertNotIn("CP_ENV", env)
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


if __name__ == "__main__":
    unittest.main()
