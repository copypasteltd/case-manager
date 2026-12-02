"""Source-pinned, stdlib-only 176 native comparison; never reads development identities.

The caller verifies/extracts the ZIP. This runner independently verifies the freeze
JSON and every source file, including this runner, before executing selected code.
Only a fresh non-root Linux work directory is owned; no adoption, reset or removal.
Normal restart proves this synthetic sentinel only, not business-job persistence,
crash recovery, disaster recovery or formal acceptance.
175 producers still execute current 176 application code; exact historical 175
execution comparisons require their separate pinned receipt and original logs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import signal
import socket
import stat
import subprocess
import sys
import time
from urllib.parse import quote

SELF = "app/scripts/performance_measurement176.py"
INCREMENT = 176
PACKAGE_PREFIX = "copypaste.hk/platform/internal/"
SELECTED_SECONDS = 1200
BENCHMARK_SECONDS = 600
# File, test, package, marker and kind are one sealed producer identity.
PRODUCERS = {
    "optimization175_files_measurement_test.go": ("httpapi", "TestOptimization175FileProjectionBaseline", 175, "file_projection"),
    "optimization175_scheduler_measurement_test.go": ("httpapi", "TestOptimization175SubscriptionSchedulerBaseline", 175, "subscription_scheduler"),
    "optimization175_export_measurement_test.go": ("finance", "TestOptimization175CSVMeasurement", 175, "finance_csv"),
    "optimization176_files_projection_test.go": ("httpapi", "TestOptimization176FileProjection", 176, "file_projection"),
    "optimization176_scheduler_test.go": ("httpapi", "TestOptimization176SubscriptionSchedulerProjection", 176, "subscription_scheduler"),
    "optimization176_export_test.go": ("finance", "TestOptimization176CSVCacheMeasurement", 176, "finance_csv_cache"),
}
REQUIRED_MEASUREMENTS = {
    ("MEASUREMENT175", "file_projection"), ("MEASUREMENT175", "subscription_scheduler"), ("MEASUREMENT175", "finance_csv"),
    ("MEASUREMENT176", "file_projection"), ("MEASUREMENT176", "subscription_scheduler"), ("MEASUREMENT176", "finance_csv_cache"),
}
BENCHMARK_UNITS = {"ns/op", "B/op", "allocs/op", "rendercalls/op", "chunks/op", "fullprocessedbytes/op"}
HEX = re.compile(r"[a-f0-9]{64}\Z")
SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}\Z")
SELECTOR = "Test(Optimization17[56]|FinancialReportKindsLifecycleAndAuthority|FinancialReportsAndExports|SubscriptionJobLeases|DurableJobLeases|ConsumerLag|ReportContent|FileProjection|SubscriptionProjection)"
PACKAGES = ("httpapi", "finance", "files", "jobqueue")
TIMEZONES = ["Asia/Hong_Kong", "America/Los_Angeles", "Pacific/Kiritimati"]
PAYLOAD = "000102037f80feff176c04"
COUNTERS = ("numbackends", "xact_commit", "xact_rollback", "blks_read", "blks_hit", "tup_returned", "tup_fetched", "tup_inserted", "tup_updated", "tup_deleted", "deadlocks", "temp_files", "temp_bytes")
CLASSES = {"arguments", "platform", "path", "work_exists", "source_binding", "tool_binding", "command_failed", "command_timeout", "log_bounds", "go_events", "measurement_schema", "measurement_missing", "benchmark_schema", "cluster_unavailable", "destination", "settings", "sentinel", "cleanup_refused", "exclusive_output", "runtime"}


class MeasurementError(ValueError):
    def __init__(self, code):
        self.code = code if code in CLASSES else "runtime"
        super().__init__(self.code)


def require(value, code):
    if not value:
        raise MeasurementError(code)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "measurement_schema")
        result[key] = value
    return result


def decode_json(text, code="measurement_schema"):
    try:
        return json.loads(text, object_pairs_hook=unique_object, parse_constant=lambda _: (_ for _ in ()).throw(MeasurementError(code)))
    except (ValueError, UnicodeError, RecursionError):
        raise MeasurementError(code) from None


def absolute(value):
    require(isinstance(value, str) and 0 < len(value) <= 4096 and not any(ord(c) < 32 or ord(c) == 127 for c in value), "path")
    path = Path(value)
    require(path.is_absolute() and ".." not in path.parts and str(path) == value and path.resolve() == path, "path")
    return path


def overlaps(left, right):
    return left == right or left.is_relative_to(right) or right.is_relative_to(left)


def validate_work(work, source, repository=None):
    require(work.parent.is_dir() and not os.path.lexists(work), "work_exists")
    forbidden = (Path("/var"), Path("/opt"), Path("/prod"), Path("/production"))
    require(work != Path("/") and not any(work == p or work.is_relative_to(p) for p in forbidden), "path")
    require(not overlaps(work, source) and (repository is None or not overlaps(work, repository)), "path")


def write_once(path, value):
    data = (json.dumps(value, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n").encode()
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except FileExistsError:
        raise MeasurementError("exclusive_output") from None


def binding_digest(binding):
    digest = hashlib.sha256()
    for name, value in sorted(binding.items()):
        digest.update(name.encode("utf-8") + b"\0" + value.encode("ascii") + b"\0")
    return digest.hexdigest()


def verify_sources(source, binding, runner):
    for name, expected in binding.items():
        require(isinstance(name, str), "source_binding")
        relative = PurePosixPath(name)
        require(not relative.is_absolute() and relative.as_posix() == name and ".." not in relative.parts
                and "\\" not in name and isinstance(expected, str) and HEX.fullmatch(expected), "source_binding")
        path = source / name
        require(path.is_file() and path.resolve() == path and sha(path) == expected, "source_binding")
    backend = source / "app/backend"
    observed = set()
    for parent, directories, files in os.walk(backend, followlinks=False):
        require(not any((Path(parent) / name).is_symlink() for name in directories), "source_binding")
        observed.update((Path(parent) / name).relative_to(source).as_posix() for name in files)
    require(observed == {name for name in binding if name.startswith("app/backend/")}, "source_binding")
    require(SELF in binding and sha(runner) == binding[SELF], "source_binding")


def load_freeze(source, freeze, expected, runner):
    require(HEX.fullmatch(expected) and freeze.is_file() and freeze.stat().st_size <= 8 << 20 and sha(freeze) == expected, "source_binding")
    value = decode_json(freeze.read_bytes(), "source_binding")
    require(isinstance(value, dict) and value.get("increment") == 176 and value.get("passed") is True
            and value.get("code_wave_complete") is True and value.get("tests_executed") is False, "source_binding")
    binding = value.get("source_file_sha256")
    require(isinstance(binding, dict) and 5 <= len(binding) <= 10000 and value.get("source_sha256") == binding_digest(binding), "source_binding")
    required = {SELF, "app/scripts/test_performance_measurement176.py", "app/backend/go.mod", "app/backend/go.sum",
                "app/backend/internal/files/file_projection.go", "app/backend/internal/files/file_projection_test.go",
                "app/backend/internal/finance/report_content_cache.go", "app/backend/internal/finance/report_content_cache_test.go",
                "app/backend/internal/finance/subscription_projection_test.go",
                "app/backend/internal/httpapi/optimization176_export_integration_test.go"}
    required.update("app/backend/internal/" + identity[0] + "/" + filename for filename, identity in PRODUCERS.items())
    require(required <= binding.keys(), "source_binding")
    verify_sources(source, binding, runner)
    return binding


def select_tools(go, prefix):
    paths = {"go": go, **{name: prefix / "bin" / name for name in ("postgres", "initdb", "pg_ctl", "psql")}}
    require(go.name == "go" and prefix.is_dir(), "tool_binding")
    for path in paths.values():
        require(path.resolve() == path and path.is_file() and os.access(path, os.X_OK), "tool_binding")
    lib = prefix / "lib"
    require(not lib.exists() or (lib.is_dir() and lib.resolve() == lib), "tool_binding")
    return paths, {name: sha(path) for name, path in paths.items()}, str(lib) if lib.exists() else None


def verify_tools(paths, pins):
    require(all(path.is_file() and path.resolve() == path and sha(path) == pins[name] for name, path in paths.items()), "tool_binding")


def clean_environment(work, go, module_cache, build_cache, lib=None):
    # Deliberately do not start with os.environ: PG*, CP*, GO*, proxy, loader,
    # credential, Python and user dotfile injection are not inherited.
    result = {"PATH": str(go.parent) + ":/usr/bin:/bin", "HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
              "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "GOROOT": str(go.parent.parent), "GOPATH": str(work / "home/go"),
              "GOMODCACHE": str(module_cache), "GOCACHE": str(build_cache), "GOPROXY": "off", "GOSUMDB": "off",
              "GOTELEMETRY": "off", "GOTOOLCHAIN": "local", "GOENV": "off", "GOWORK": "off", "GOFLAGS": "-mod=readonly", "CGO_ENABLED": "0"}
    if lib is not None:
        result["LD_LIBRARY_PATH"] = lib
    return result


def pg_environment(base, port, password):
    require(type(port) is int and 1024 < port <= 65535 and port not in (5432, 18432) and HEX.fullmatch(password), "destination")
    return {**base, "PGHOST": "127.0.0.1", "PGPORT": str(port), "PGUSER": "postgres", "PGDATABASE": "postgres",
            "PGPASSWORD": password, "PGSSLMODE": "disable", "PGCONNECT_TIMEOUT": "5", "PGAPPNAME": "measurement176"}


def test_environment(base, port, admin_password, app_password):
    pg_environment(base, port, admin_password)
    require(HEX.fullmatch(app_password), "destination")
    tail = f"@127.0.0.1:{port}/postgres?sslmode=disable&connect_timeout=5"
    return {**base, "CP_ENV": "test", "CP_TEST_ADMIN_URL": "postgresql://postgres:" + quote(admin_password) + tail,
            "CP_DATABASE_URL": "postgresql://copypaste_app:" + quote(app_password) + tail}


def random_port():
    for _ in range(16):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        if port not in (5432, 18432) and 1024 < port <= 65535:
            return port
    raise MeasurementError("destination")


def pg_start_command(pg_ctl, data, log, port):
    require(1024 < port <= 65535 and port not in (5432, 18432), "destination")
    options = f"-h 127.0.0.1 -p {port} -k '' -c ssl=off -c fsync=on -c full_page_writes=on -c synchronous_commit=on -c max_connections=80 -c shared_buffers=128MB"
    return [str(pg_ctl), "start", "-D", str(data), "-w", "-t", "60", "-l", str(log), "-o", options]


def owned_pid(owner_path, owner, postgres, proc_root=Path("/proc")):
    try:
        return _owned_pid(owner_path, owner, postgres, proc_root)
    except (OSError, ValueError, KeyError, TypeError, UnicodeError):
        raise MeasurementError("cleanup_refused") from None


def _owned_pid(owner_path, owner, postgres, proc_root):
    require(owner_path.is_file() and not owner_path.is_symlink() and decode_json(owner_path.read_bytes()) == owner, "cleanup_refused")
    data = Path(owner["data"])
    pidfile = data / "postmaster.pid"
    if not os.path.lexists(pidfile):
        return None
    require(pidfile.is_file() and not pidfile.is_symlink() and pidfile.stat().st_size <= 4096, "cleanup_refused")
    lines = pidfile.read_text(encoding="ascii").splitlines()
    require(len(lines) >= 6 and lines[0].isdigit() and int(lines[0]) > 1 and lines[1] == str(data)
            and lines[3] == str(owner["port"]) and lines[5] == "127.0.0.1", "cleanup_refused")
    process = proc_root / lines[0]
    require(process.stat().st_uid == owner["uid"] and os.readlink(process / "exe") == str(postgres), "cleanup_refused")
    require(data.resolve() == data and data.stat().st_uid == owner["uid"] and sha(postgres) == owner["tool_hashes"]["postgres"], "cleanup_refused")
    return int(lines[0])


def guard_tree(value, depth=0, budget=None):
    budget = [0] if budget is None else budget
    budget[0] += 1
    require(depth <= 5 and budget[0] <= 128, "measurement_schema")
    if isinstance(value, dict):
        require(len(value) <= 32 and all(isinstance(k, str) and re.fullmatch(r"[a-z][a-z0-9_]{0,63}", k) for k in value), "measurement_schema")
        for item in value.values():
            guard_tree(item, depth + 1, budget)
    elif isinstance(value, list):
        require(len(value) <= 16, "measurement_schema")
        for item in value:
            guard_tree(item, depth + 1, budget)
    elif type(value) is str:
        require(len(value) <= 80 and re.fullmatch(r"[A-Za-z0-9_/-]+", value), "measurement_schema")
    else:
        require(type(value) is bool or (type(value) is int and 0 <= value <= 2**63 - 1), "measurement_schema")


def parse_measurement(text):
    try:
        return _parse_measurement(text)
    except (ValueError, TypeError, KeyError, OverflowError):
        raise MeasurementError("measurement_schema") from None


def _parse_measurement(text):
    marker = re.match(r"MEASUREMENT(175|176) ", text)
    require(marker is not None, "measurement_schema")
    value = decode_json(text[marker.end():])
    guard_tree(value)
    require(isinstance(value, dict), "measurement_schema")
    kind = value.get("kind", value.get("measurement"))
    if kind == "file_projection":
        expected = {"kind", "scenario", "scope_class", "state", "page_size", "page", "repeat", "wall_ns", "sql_client_observed", "rows", "oracle_equal", "has_next"}
        require(set(value) == expected and value["scenario"] in ({"company_active", "project_active", "projects_active", "project_trashed", "project_viewer", "project_archived"}
                    | ({"empty"} if marker[1] == "176" else set()))
                and value["scope_class"] in ("company", "same_project", "multi_project") and value["state"] in ("active", "trashed")
                and value["page_size"] in (20, 100) and value["page"] in ("first", "next") and value["repeat"] in (1, 2, 3), "measurement_schema")
        if value["scenario"] == "empty":
            require(value["scope_class"] == "company" and value["state"] == "active" and value["page"] == "first"
                    and value["rows"] == 0 and value["has_next"] is False and value["sql_client_observed"] == 1, "measurement_schema")
        bools, strings, lists = {"oracle_equal", "has_next"}, {"kind", "scenario", "scope_class", "state", "page"}, set()
    elif kind == "subscription_scheduler":
        expected = {"kind", "scenario", "subscriptions", "org_count", "multi_org_supported", "multi_org_measurement", "call", "wall_ns", "sql_client_observed", "enqueued", "limit_reached", "org_job_counts", "unserved", "timezones", "timezone_subscriptions", "timezone_job_counts", "timezone_unserved", "duplicate_jobs", "local_dates_stable", "continuous_new_load"}
        require(set(value) == expected and value["scenario"] in ("even_999", "even_1000", "even_1001", "skew_1500")
                and value["org_count"] == 1 and value["multi_org_supported"] is False
                and value["multi_org_measurement"] == "not_applicable_schema_singleton" and value["timezones"] == TIMEZONES
                and value["call"] in (1, 2, 3) and value["duplicate_jobs"] == 0
                and value["local_dates_stable"] is True and value["continuous_new_load"] is False
                and len(value["org_job_counts"]) == 1, "measurement_schema")
        bools = {"multi_org_supported", "limit_reached", "local_dates_stable", "continuous_new_load"}
        strings = {"kind", "scenario", "multi_org_measurement"}
        lists = {"org_job_counts", "timezone_subscriptions", "timezone_job_counts", "timezone_unserved", "timezones"}
        require(all(isinstance(value[k], list) and len(value[k]) == 3 for k in lists - {"org_job_counts"}), "measurement_schema")
        require(all(type(n) is int for k in lists - {"timezones"} for n in value[k]), "measurement_schema")
    elif kind == "finance_csv":
        expected = {"measurement", "target_bytes", "actual_encoded_bytes", "snapshot_json_bytes", "source_rows", "snapshot_sha256", "csv_sha256", "chunk_bytes", "chunk_count", "last_chunk_bytes", "render_calls_per_download", "full_processed_bytes_per_download"}
        require(set(value) == expected and value["measurement"] == "finance_csv"
                and all(isinstance(value[k], str) and HEX.fullmatch(value[k]) for k in ("snapshot_sha256", "csv_sha256"))
                and value["target_bytes"] in (1 << 20, 8 << 20, 16 << 20) and value["chunk_bytes"] in (64 << 10, 128 << 10, 512 << 10), "measurement_schema")
        bools, strings, lists = set(), {"measurement", "snapshot_sha256", "csv_sha256"}, set()
    elif kind == "finance_csv_cache":
        expected = {"measurement", "mode", "operation", "target_bytes", "actual_encoded_bytes", "snapshot_json_bytes", "source_rows",
                    "snapshot_sha256", "csv_sha256", "chunk_bytes", "chunk_count", "last_chunk_bytes", "render_calls_per_op",
                    "chunks_per_op", "full_processed_bytes_per_op", "cache_hits", "cache_misses", "resident_bytes", "inflight_bytes", "actual_render_calls"}
        require(set(value) == expected and value["measurement"] == "finance_csv_cache"
                and value["mode"] in ("cold", "warm") and value["operation"] in ("full", "chunk64", "chunk512")
                and value["target_bytes"] in (1 << 20, 8 << 20, 16 << 20)
                and all(isinstance(value[k], str) and HEX.fullmatch(value[k]) for k in ("snapshot_sha256", "csv_sha256")), "measurement_schema")
        require(value["chunk_bytes"] == {"full": 0, "chunk64": 64 << 10, "chunk512": 512 << 10}[value["operation"]], "measurement_schema")
        bools, strings, lists = set(), {"measurement", "mode", "operation", "snapshot_sha256", "csv_sha256"}, set()
    else:
        raise MeasurementError("measurement_schema")
    require(all(type(value[k]) is bool for k in bools) and all(type(value[k]) is str for k in strings)
            and all(type(value[k]) is int for k in expected - bools - strings - lists), "measurement_schema")
    return value


def parse_go_outcomes(text, packages=PACKAGES):
    require(len(text.encode()) <= 64 << 20, "log_bounds")
    rows, metrics, terminals, package_rows = [], [], set(), {}
    for line in text.splitlines():
        require(len(line) <= 65536, "log_bounds")
        if not line.startswith("{"):
            continue
        event = decode_json(line, "go_events")
        require(isinstance(event, dict), "go_events")
        full_package = event.get("Package", "")
        require(isinstance(full_package, str) and full_package.startswith(PACKAGE_PREFIX), "go_events")
        package = full_package[len(PACKAGE_PREFIX):]
        require(package in packages, "go_events")
        output, name = event.get("Output", ""), event.get("Test")
        require(isinstance(output, str) and len(output) <= 65536, "go_events")
        for printed in output.splitlines():
            stripped = printed.lstrip()
            if "MEASUREMENT" not in stripped:
                continue
            # An unprefixed marker or arbitrary prose must never impersonate T.Log.
            prefixed = re.fullmatch(r"([a-z0-9_]+_test\.go):[1-9][0-9]{0,6}: (MEASUREMENT(175|176) .+)", stripped)
            require(prefixed is not None and prefixed[1] in PRODUCERS and isinstance(name, str), "go_events")
            producer = PRODUCERS[prefixed[1]]
            require((package, name.split("/")[0], int(prefixed[3])) == producer[:3], "go_events")
            value = parse_measurement(prefixed[2])
            require(value.get("kind", value.get("measurement")) == producer[3], "go_events")
            require(len(metrics) < 2048, "log_bounds")
            metrics.append({**value, "source_producer": {"filename": prefixed[1], "package": package,
                "test": producer[1], "measurement_prefix": "MEASUREMENT" + prefixed[3],
                "producer_increment": producer[2], "execution_increment": INCREMENT}})
        action = event.get("Action")
        if action not in ("pass", "fail", "skip"):
            continue
        elapsed = event.get("Elapsed", 0)
        require(type(elapsed) in (int, float) and math.isfinite(elapsed) and 0 <= elapsed <= 10000, "go_events")
        if name is None:
            require(package not in package_rows, "go_events")
            package_rows[package] = action
            continue
        require(isinstance(name, str) and len(name) <= 512 and re.fullmatch(r"Test[A-Za-z0-9_]{1,120}", name.split("/")[0])
                and re.match(SELECTOR, name.split("/")[0]) is not None
                and (package, name) not in terminals and len(rows) < 4096, "go_events")
        terminals.add((package, name))
        row = {"package": package, "test": name.split("/")[0], "action": action, "elapsed_seconds": elapsed}
        if "/" in name:
            row["subtest_sha256"] = hashlib.sha256(name.encode()).hexdigest()
        rows.append(row)
    require(rows and set(package_rows) == set(packages) and all(any(row["package"] == p for row in rows) for p in packages), "go_events")
    return {"rows": rows, "packages": package_rows, "counts": {a: sum(r["action"] == a for r in rows) for a in ("pass", "fail", "skip")}, "measurements": metrics}


def require_measurements(result):
    counts = {marker + ":" + kind: 0 for marker, kind in REQUIRED_MEASUREMENTS}
    for value in result["measurements"]:
        key = value["source_producer"]["measurement_prefix"] + ":" + value.get("kind", value.get("measurement"))
        require(key in counts, "measurement_schema")
        counts[key] += 1
    require(all(counts.values()), "measurement_missing")
    return counts


def require_test_passes(result):
    require(all(row["action"] == "pass" for row in result["rows"])
            and all(action == "pass" for action in result["packages"].values()), "go_events")


def selected_command(go):
    return [str(go), "test", *["./internal/" + p for p in PACKAGES], "-run", SELECTOR,
            "-p=1", "-count=1", "-timeout=20m", "-json"]


def benchmark_command(go):
    # Run only 176 cold/warm measurements; the expensive original 175 benchmarks stay historical.
    return [str(go), "test", "./internal/finance", "-run", "^$", "-bench", "^BenchmarkOptimization176CSV$",
            "-benchtime=1x", "-benchmem", "-count=1", "-timeout=10m"]


def parse_benchmarks(text):
    require(len(text.encode()) <= 64 << 20, "log_bounds")
    rows = []
    pattern = r"(BenchmarkOptimization176CSV/(?:1|8|16)MiB/(?:Cold|Warm)/(?:Full|Chunk(?:64|512)KiB))(?:-[1-9][0-9]*)?\s+([0-9]+)\s+(.+)"
    for line in text.splitlines():
        require(len(line) <= 65536, "log_bounds")
        if not line.startswith("Benchmark"):
            continue
        match = re.fullmatch(pattern, line.strip())
        require(match is not None and len(rows) < 64, "benchmark_schema")
        fields = match[3].split()
        require(len(fields) == 2 * len(BENCHMARK_UNITS), "benchmark_schema")
        numbers = {}
        for index in range(0, len(fields), 2):
            number, unit = fields[index:index + 2]
            require(unit in BENCHMARK_UNITS and unit not in numbers
                    and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?", number), "benchmark_schema")
            actual = float(number)
            require(math.isfinite(actual) and 0 <= actual <= 2**63 - 1, "benchmark_schema")
            numbers[unit] = actual
        require(set(numbers) == BENCHMARK_UNITS and int(match[2]) == 1, "benchmark_schema")
        rows.append({"name": match[1], "iterations": 1, "metrics": numbers, "execution_increment": INCREMENT})
    required = {f"BenchmarkOptimization176CSV/{size}MiB/{state}/{mode}" for size in (1, 8, 16)
                for state in ("Cold", "Warm") for mode in ("Full", "Chunk64KiB", "Chunk512KiB")}
    require({row["name"] for row in rows} == required and len(rows) == len(required), "benchmark_schema")
    return rows


def parse_sentinel(text):
    require(text.strip() == PAYLOAD + "|1", "sentinel")
    return {"row_count": 1, "payload_bytes": len(bytes.fromhex(PAYLOAD)), "payload_sha256": hashlib.sha256(bytes.fromhex(PAYLOAD)).hexdigest(), "rolled_back_absent": True}


def parse_snapshot(text, owner):
    value = decode_json(text, "settings")
    require(isinstance(value, dict) and value.get("data") == owner["data"] and value.get("port") == owner["port"]
            and value.get("user") == "postgres" and value.get("database") == "postgres", "destination")
    expected = {"fsync": "on", "full_page_writes": "on", "synchronous_commit": "on", "ssl": "off", "max_connections": 80,
                "shared_buffers": "128MB", "listen_addresses": "127.0.0.1", "server_version_num": 180006, "app_restricted": True}
    require(all(value.get(k) == v for k, v in expected.items()), "settings")
    counts = value.get("stats")
    require(isinstance(counts, dict) and set(counts) == set(COUNTERS) and all(type(n) is int and 0 <= n <= 2**63 - 1 for n in counts.values()), "settings")
    return {**expected, "destination_verified": True, "pg_stat_database": counts}


class Runner:
    def __init__(self, source, work, paths, pins, base, owner, binding, runner):
        self.source, self.work, self.paths, self.pins, self.base = source, work, paths, pins, base
        self.owner, self.binding, self.runner = owner, binding, runner
        self.checks, self.secrets, self.sequence = [], [], 0

    def failed(self, name, code):
        self.checks.append({"check": name, "status": "fail", "failure_class": code if code in CLASSES else "runtime"})

    def command(self, name, command, env=None, stdin=None, timeout=90):
        verify_tools(self.paths, self.pins)
        self.sequence += 1
        capture = self.work / "private" / f"{self.sequence:02d}-{name}.capture"
        log = capture.with_suffix(".log")
        started, code, failure = time.monotonic(), None, None
        with capture.open("xb") as stream:
            try:
                child = subprocess.Popen(command, cwd=self.source / "app/backend", env=self.base if env is None else env,
                                         stdin=subprocess.PIPE if stdin is not None else subprocess.DEVNULL, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
                try:
                    child.communicate(input=stdin, timeout=timeout)
                except subprocess.TimeoutExpired:
                    failure = "command_timeout"
                    for sig in (signal.SIGTERM, signal.SIGKILL):
                        try:
                            os.killpg(child.pid, sig)
                        except ProcessLookupError:
                            pass
                        try:
                            child.communicate(timeout=5)
                            break
                        except subprocess.TimeoutExpired:
                            pass
                code = child.returncode
            except (OSError, subprocess.SubprocessError):
                failure = "command_failed"
        raw = capture.read_bytes() if capture.stat().st_size <= 64 << 20 else b"[log size exceeded]\n"
        if capture.stat().st_size > 64 << 20:
            failure = "log_bounds"
        for secret in self.secrets:
            raw = raw.replace(secret.encode(), b"[redacted]")
        with log.open("xb") as stream:
            stream.write(raw)
        capture.unlink()  # Only our just-created capture; cluster/logs/owner remain.
        row = {"check": name, "status": "pass" if code == 0 and failure is None else "fail", "exit_code": code,
               "wall_seconds": round(time.monotonic() - started, 6), "private_log_sha256": sha(log)}
        if row["status"] == "fail":
            row["failure_class"] = failure or "command_failed"
        self.checks.append(row)
        return row, raw.decode("utf-8", errors="replace")

    def sql(self, name, sql, env):
        row, text = self.command(name, [str(self.paths["psql"]), "-X", "-w", "-qAt", "--set=ON_ERROR_STOP=1"], env, sql.encode(), timeout=30)
        require(row["status"] == "pass", row.get("failure_class", "command_failed"))
        return text

    def snapshot(self, name, env):
        settings = "fsync full_page_writes synchronous_commit ssl shared_buffers listen_addresses".split()
        pairs = [f"'{key}',current_setting('{key}')" for key in settings]
        pairs += [f"'{key}',current_setting('{key}')::int" for key in ("port", "max_connections", "server_version_num")]
        counts = ",".join(f"'{key}',coalesce(sum({key}),0)::bigint" for key in COUNTERS)
        query = "SELECT json_build_object('data',current_setting('data_directory'),'user',current_user,'database',current_database()," + ",".join(pairs)
        query += ",'app_restricted',(SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls) FROM pg_roles WHERE rolname='copypaste_app'),'stats',(SELECT json_build_object(" + counts + " ) FROM pg_stat_database));\n"
        return parse_snapshot(self.sql(name, query, env), self.owner)

    def start(self, name):
        row, _ = self.command(name, pg_start_command(self.paths["pg_ctl"], Path(self.owner["data"]), self.work / "private/postgres.log", self.owner["port"]), timeout=75)
        require(row["status"] == "pass", row.get("failure_class", "command_failed"))
        require(owned_pid(self.work / "owner.json", self.owner, self.paths["postgres"]) is not None, "cleanup_refused")
        return row["wall_seconds"]

    def stop(self, name):
        verify_tools(self.paths, self.pins)
        pid = owned_pid(self.work / "owner.json", self.owner, self.paths["postgres"])
        if pid is not None:
            row, _ = self.command(name, [str(self.paths["pg_ctl"]), "stop", "-D", self.owner["data"], "-m", "fast", "-w", "-t", "60"], timeout=75)
            require(row["status"] == "pass", row.get("failure_class", "command_failed"))
        require(not os.path.lexists(Path(self.owner["data"]) / "postmaster.pid"), "cleanup_refused")
        return {"status": "pass", "own_process_stopped": pid is not None, "pid_absent": True, "cluster_preserved": True}

    def source_check(self):
        verify_sources(self.source, self.binding, self.runner)


def perform(args):
    require(sys.platform == "linux" and os.geteuid() != 0, "platform")
    require(SAFE_ID.fullmatch(args.attempt), "arguments")
    source, freeze, work, go, prefix, modules, cache = [absolute(v) for v in (args.source_root, args.freeze_json, args.new_work_dir, args.go_bin, args.pg_prefix, args.module_cache, args.build_cache)]
    runner = Path(__file__).resolve()
    repository = next((p for p in runner.parents if (p / "AGENTS.md").is_file() and (p / "app/backend/go.mod").is_file()), None)
    validate_work(work, source, repository)
    require(source.is_dir() and modules.is_dir() and cache.is_dir() and not overlaps(modules, source) and not overlaps(cache, source), "path")
    binding = load_freeze(source, freeze, args.expected_sha, runner)
    paths, pins, lib = select_tools(go, prefix)
    os.umask(0o077)
    work.mkdir(mode=0o700)
    for name in ("private", "home", "tmp"):
        (work / name).mkdir(mode=0o700)
    owner = {"operation": args.attempt, "data": str(work / "postgres-data"), "port": random_port(), "uid": os.geteuid(), "tool_hashes": pins}
    write_once(work / "owner.json", owner)
    base = clean_environment(work, go, modules, cache, lib)
    run = Runner(source, work, paths, pins, base, owner, binding, runner)
    admin_password, app_password = secrets.token_hex(32), secrets.token_hex(32)
    run.secrets = [admin_password, app_password]
    pg = pg_environment(base, owner["port"], admin_password)
    tests_env = test_environment(base, owner["port"], admin_password, app_password)
    result = {"increment": 176, "attempt": args.attempt, "source_sha256": binding_digest(binding), "freeze_json_sha256": args.expected_sha,
              "source_file_count": len(binding), "runner_sha256": sha(runner), "tool_hashes": pins, "source_unchanged": False,
              "tests": {}, "measurement_kind_counts": {}, "benchmarks": [], "settings": {}, "sentinel": {}, "restart": {},
              "execution_increment": INCREMENT, "legacy_producers_execute_current_source": True,
              "baseline_comparison": "requires_separate_exact_175_execution_receipt_and_original_logs",
              "scope": "synthetic_sentinel_normal_restart_only_not_business_job_persistence_or_crash_disaster_recovery", "formal_acceptance": False}
    ready = False
    try:
        try:
            for tool, pattern in (("go", r"go version go1\.27\.3 linux/(?:amd64|arm64)"), ("postgres", r"postgres \(PostgreSQL\) 18\.6")):
                row, text = run.command(tool + "-version", [str(paths[tool]), "version" if tool == "go" else "--version"], timeout=15)
                require(row["status"] == "pass" and re.fullmatch(pattern, text.strip()), "tool_binding")
            pwfile = work / "private/init-password"
            fd = os.open(pwfile, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "wb") as stream:
                stream.write((admin_password + "\n").encode())
            try:
                row, _ = run.command("initdb", [str(paths["initdb"]), "-D", owner["data"], "-U", "postgres", "--auth-local=scram-sha-256", "--auth-host=scram-sha-256", "--pwfile=" + str(pwfile), "--encoding=UTF8", "--locale=C"], timeout=180)
                require(row["status"] == "pass", row.get("failure_class", "command_failed"))
            finally:
                pwfile.unlink()
            run.start("pg-start")
            run.sql("app-role", "CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD '" + app_password + "';\n", pg)
            result["settings"]["initial"] = run.snapshot("settings-initial", pg)
            ready = True
        except Exception as exc:
            run.failed("cluster-setup", getattr(exc, "code", "runtime"))
        for name, command, env, seconds in (
            ("selected-tests", selected_command(go), tests_env, SELECTED_SECONDS),
            ("csv-benchmark", benchmark_command(go), base, BENCHMARK_SECONDS)):
            try:
                run.source_check()
                require(ready or name == "csv-benchmark", "cluster_unavailable")
                row, text = run.command(name, command, env, timeout=seconds)
                if name == "selected-tests":
                    result["tests"] = parse_go_outcomes(text)
                    result["measurement_kind_counts"] = require_measurements(result["tests"])
                    require_test_passes(result["tests"])
                else:
                    result["benchmarks"] = parse_benchmarks(text)
                require(row["status"] == "pass", row.get("failure_class", "command_failed"))
            except Exception as exc:
                run.failed(name + "-collection", getattr(exc, "code", "runtime"))
        if ready:
            try:
                run.sql("sentinel-write", "CREATE TABLE measurement176_durability(slot integer PRIMARY KEY,payload bytea NOT NULL); BEGIN; INSERT INTO measurement176_durability VALUES(1,decode('" + PAYLOAD + "','hex')); COMMIT; BEGIN; INSERT INTO measurement176_durability VALUES(2,decode('ffffffff','hex')); ROLLBACK;\n", pg)
                query = "SELECT encode(payload,'hex') || '|' || (SELECT count(*)::text FROM measurement176_durability) FROM measurement176_durability ORDER BY slot;\n"
                before = parse_sentinel(run.sql("sentinel-before", query, pg))
                result["settings"]["pre_restart"] = run.snapshot("settings-pre-restart", pg)
                # Every psql command has exited and Go children have completed; no
                # persistent application/driver connections cross this restart.
                started = time.monotonic()
                run.stop("pg-restart-stop")
                result["restart"]["stop_seconds"] = round(time.monotonic() - started, 6)
                result["restart"]["start_seconds"] = run.start("pg-restart-start")
                started = time.monotonic()
                after = parse_sentinel(run.sql("sentinel-after", query, pg))
                result["restart"]["reconnect_seconds"] = round(time.monotonic() - started, 6)
                require(before == after, "sentinel")
                result["sentinel"] = {**after, "before_after_equal": True, "normal_commit_byte_persistence": True}
                result["settings"]["post_restart"] = run.snapshot("settings-post-restart", pg)
            except Exception as exc:
                run.failed("normal-restart", getattr(exc, "code", "runtime"))
        else:
            run.failed("normal-restart", "cluster_unavailable")
    finally:
        try:
            result["cleanup"] = run.stop("pg-final-stop")
        except Exception:
            result["cleanup"] = {"status": "fail", "failure_class": "cleanup_refused", "pid_absent": False, "cluster_preserved": True}
            run.failed("cleanup", "cleanup_refused")
        try:
            run.source_check()
            verify_tools(paths, pins)
            result["source_unchanged"] = True
        except Exception as exc:
            run.failed("final-binding", getattr(exc, "code", "runtime"))
        result["checks"] = run.checks
        result["failures"] = [{"check": row["check"], "class": row["failure_class"]} for row in run.checks if row["status"] == "fail"]
        result["passed"] = not result["failures"] and result["source_unchanged"] and result["cleanup"]["pid_absent"]
        write_once(work / "result.json", result)
    return result, sha(work / "result.json")


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise MeasurementError("arguments")


def main(argv=None):
    try:
        parser = QuietParser(description=__doc__)
        for key in ("source-root", "freeze-json", "expected-sha", "new-work-dir", "go-bin", "pg-prefix", "module-cache", "build-cache", "attempt"):
            parser.add_argument("--" + key, required=True)
        result, digest = perform(parser.parse_args(argv))
        summary = {key: result[key] for key in ("passed", "attempt", "source_sha256", "source_unchanged", "measurement_kind_counts", "baseline_comparison", "settings", "sentinel", "restart", "cleanup", "failures")}
        summary.update({"tests": result["tests"].get("counts", {}), "measurement_count": len(result["tests"].get("measurements", [])), "benchmark_count": len(result["benchmarks"]), "result_sha256": digest})
        print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
        return 0 if result["passed"] else 1
    except Exception as exc:
        print(json.dumps({"passed": False, "failure_class": getattr(exc, "code", "runtime") if getattr(exc, "code", "runtime") in CLASSES else "runtime"}, separators=(",", ":")))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
