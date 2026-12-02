"""Source-pinned stdlib179 validation; fresh owned non-root native Linux/PG18.6 only.

Provenance: safe ownership/environment/PG helpers copied from validation178.py (itself176);
no historical module is imported or executed. Caller extracts whole-wave sealed source
and supplies every tool/cache/freeze/work path explicitly. Never adopt a cluster, change
existing modes, deploy177, retry unknown effects, or run historical business/bench suites.
Normal restart proves an eleven-byte synthetic commit/rollback sentinel only, not business
recovery, production tuning, CPU/p95 improvements, disaster recovery or formal acceptance.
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
import subprocess
import sys
import time
from urllib.parse import quote

SELF, INCREMENT = "app/scripts/validation179.py", 179
PACKAGE_FULL = {"internal/jobqueue": "copypaste.hk/platform/internal/jobqueue",
    "internal/httpapi": "copypaste.hk/platform/internal/httpapi", "cmd/platform": "copypaste.hk/platform/cmd/platform"}
PACKAGES = tuple(PACKAGE_FULL)
SELECTOR, SELECTED_SECONDS = "^Test(ConsumerObserver|Optimization179|NotificationObservation)", 1200
PRODUCERS = {
    "consumer_observation": ("consumer_observer_integration_test.go", "internal/jobqueue", "TestOptimization179ConsumerObservation"),
    "report_export_list": ("optimization179_export_list_test.go", "internal/httpapi", "TestOptimization179ReportExportListBaseline"),
}
HEX = re.compile(r"[a-f0-9]{64}\Z")
SAFE_ID = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}\Z")
PAYLOAD = "000102037f80feff179c04"
MAX_LOG, MAX_LINE, MAX_INT = 64 << 20, 65536, 2**63 - 1
COUNTERS = ("numbackends", "xact_commit", "xact_rollback", "blks_read", "blks_hit", "tup_returned", "tup_fetched", "tup_inserted", "tup_updated", "tup_deleted", "deadlocks", "temp_files", "temp_bytes")
CLASSES = {"arguments", "platform", "path", "work_exists", "source_binding", "tool_binding", "command_failed", "command_timeout", "command_unknown", "log_bounds", "go_events", "measurement_schema", "measurement_missing", "cluster_unavailable", "destination", "settings", "sentinel", "cleanup_refused", "exclusive_output", "runtime"}
# Exact fields/enums locked directly with both179 Go producer owners before sealing.
SCHEMAS = {
    "consumer_observation": ({"readonly"}, {"read_count", "log_count"},
        {"case": {"C179-01"}, "scenario": {"linked_states", "no_history", "disabled"}}, set()),
    "report_export_list": ({"has_next", "seed_oracle_equal", "detail_oracle_equal", "complete_inventory_equal"},
        set("page_size repeat wall_ns sql_client_observed rows seed_exports seed_jobs seed_snapshots seed_source_records seed_snapshot_references".split()),
        {"scenario": {"ready"}, "page": {"first", "next"}}, set()),
}



class ValidationError(ValueError):
    def __init__(self, code):
        self.code = code if code in CLASSES else "runtime"
        super().__init__(self.code)


def require(value, code):
    if not value:
        raise ValidationError(code)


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
        return json.loads(text, object_pairs_hook=unique_object,
            parse_constant=lambda _: (_ for _ in ()).throw(ValidationError(code)))
    except (ValueError, UnicodeError, RecursionError):
        raise ValidationError(code) from None


def absolute(value):
    require(isinstance(value, str) and 0 < len(value) <= 4096 and not any(ord(c) < 32 or ord(c) == 127 for c in value), "path")
    path = Path(value)
    require(path.is_absolute() and ".." not in path.parts and str(path) == value and path.resolve() == path, "path")
    return path


def overlaps(left, right):
    return left == right or left.is_relative_to(right) or right.is_relative_to(left)


def validate_work(work, source, repository=None):
    require(work.parent.is_dir() and not os.path.lexists(work), "work_exists")
    require(work.parent.stat().st_uid == os.geteuid(), "path")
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
        raise ValidationError("exclusive_output") from None


def binding_digest(binding):
    digest = hashlib.sha256()
    for name, value in sorted(binding.items()):
        digest.update(name.encode("utf-8") + b"\0" + value.encode("ascii") + b"\0")
    return digest.hexdigest()


def verify_sources(source, binding, runner):
    require(isinstance(binding, dict) and 5 <= len(binding) <= 10000, "source_binding")
    for name, expected in binding.items():
        require(isinstance(name, str) and isinstance(expected, str) and HEX.fullmatch(expected), "source_binding")
        relative = PurePosixPath(name)
        require(name and not relative.is_absolute() and relative.as_posix() == name and ".." not in relative.parts and "\\" not in name, "source_binding")
        path = source / name
        require(path.is_file() and path.resolve() == path and sha(path) == expected, "source_binding")
    observed = set()
    for parent, directories, files in os.walk(source / "app/backend", followlinks=False):
        require(not any((Path(parent) / name).is_symlink() for name in directories), "source_binding")
        observed.update((Path(parent) / name).relative_to(source).as_posix() for name in files)
    require(observed == {name for name in binding if name.startswith("app/backend/")}, "source_binding")
    require(SELF in binding and sha(runner) == binding[SELF], "source_binding")


def load_freeze(source, freeze, expected, runner):
    require(isinstance(expected, str) and HEX.fullmatch(expected) and freeze.is_file() and freeze.stat().st_size <= 8 << 20 and sha(freeze) == expected, "source_binding")
    value = decode_json(freeze.read_bytes(), "source_binding")
    require(isinstance(value, dict) and type(value.get("increment")) is int and value["increment"] == INCREMENT
            and value.get("passed") is True and value.get("code_wave_complete") is True and value.get("tests_executed") is False, "source_binding")
    binding = value.get("source_file_sha256")
    verify_sources(source, binding, runner)
    required = {SELF, "app/scripts/test_validation179.py", "app/backend/go.mod", "app/backend/go.sum"}
    required.update("app/backend/" + package + "/" + filename for filename, package, _ in PRODUCERS.values())
    require(required <= binding.keys() and value.get("source_sha256") == binding_digest(binding), "source_binding")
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
    require(set(paths) == set(pins) and all(path.is_file() and path.resolve() == path and sha(path) == pins[name] for name, path in paths.items()), "tool_binding")


def clean_environment(work, go, module_cache, build_cache, lib=None):
    # Never inherit PG*, CP*, GO*, proxy, Python, credentials or user dotfiles.
    result = {"PATH": str(go.parent) + ":/usr/bin:/bin", "HOME": str(work / "home"), "TMPDIR": str(work / "tmp"),
        "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "GOROOT": str(go.parent.parent), "GOPATH": str(work / "home/go"),
        "GOMODCACHE": str(module_cache), "GOCACHE": str(build_cache), "GOPROXY": "off", "GOSUMDB": "off", "GOTELEMETRY": "off",
        "GOTOOLCHAIN": "local", "GOENV": "off", "GOWORK": "off", "GOFLAGS": "-mod=readonly", "CGO_ENABLED": "0"}
    if lib is not None:
        result["LD_LIBRARY_PATH"] = lib
    return result


def pg_environment(base, port, password):
    require(type(port) is int and 1024 < port <= 65535 and port not in (5432, 18432)
            and isinstance(password, str) and HEX.fullmatch(password), "destination")
    return {**base, "PGHOST": "127.0.0.1", "PGPORT": str(port), "PGUSER": "postgres", "PGDATABASE": "postgres",
            "PGPASSWORD": password, "PGSSLMODE": "disable", "PGCONNECT_TIMEOUT": "5", "PGAPPNAME": "validation179"}


def test_environment(base, port, admin_password, app_password):
    pg_environment(base, port, admin_password)
    require(isinstance(app_password, str) and HEX.fullmatch(app_password), "destination")
    tail = f"@127.0.0.1:{port}/postgres?sslmode=disable"
    return {**base, "CP_ENV": "test", "CP_TEST_ADMIN_URL": "postgresql://postgres:" + quote(admin_password) + tail,
            "CP_DATABASE_URL": "postgresql://copypaste_app:" + quote(app_password) + tail}


def random_port():
    for _ in range(16):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        if port not in (5432, 18432) and 1024 < port <= 65535:
            return port
    raise ValidationError("destination")


def pg_start_command(pg_ctl, data, log, port):
    require(type(port) is int and 1024 < port <= 65535 and port not in (5432, 18432), "destination")
    options = f"-h 127.0.0.1 -p {port} -k '' -c ssl=off -c fsync=on -c full_page_writes=on -c synchronous_commit=on -c max_connections=80 -c shared_buffers=128MB"
    return [str(pg_ctl), "start", "-D", str(data), "-w", "-t", "60", "-l", str(log), "-o", options]


def owned_pid(owner_path, owner, postgres, proc_root=Path("/proc")):
    try:
        require(owner_path.is_file() and not owner_path.is_symlink() and owner_path.stat().st_size <= 16384
                and decode_json(owner_path.read_bytes()) == owner and owner_path.parent.stat().st_uid == owner["uid"], "cleanup_refused")
        data = Path(owner["data"])
        require(data == owner_path.parent / "postgres-data" and data.resolve() == data
                and (not data.exists() or data.stat().st_uid == owner["uid"]) and sha(postgres) == owner["tool_hashes"]["postgres"], "cleanup_refused")
        pidfile = data / "postmaster.pid"
        if not os.path.lexists(pidfile):
            return None  # Never confuse this with an existing but unverifiable PID.
        require(pidfile.is_file() and not pidfile.is_symlink() and pidfile.stat().st_size <= 4096, "cleanup_refused")
        lines = pidfile.read_text(encoding="ascii").splitlines()
        require(len(lines) >= 6 and lines[0].isdigit() and 1 < int(lines[0]) <= 2**31 - 1 and lines[1] == str(data)
                and lines[3] == str(owner["port"]) and lines[5] == "127.0.0.1", "cleanup_refused")
        process = proc_root / lines[0]
        require(process.stat().st_uid == owner["uid"] and os.readlink(process / "exe") == str(postgres), "cleanup_refused")
        command = (process / "cmdline").read_bytes().split(b"\0")
        require(command[0] == os.fsencode(postgres) and b"-D" in command and command[command.index(b"-D") + 1] == os.fsencode(data), "cleanup_refused")
        return int(lines[0])
    except (OSError, ValueError, KeyError, TypeError, UnicodeError, IndexError):
        raise ValidationError("cleanup_refused") from None


def parse_measurement(text):
    require(isinstance(text, str) and len(text) <= 8192 and text.startswith("MEASUREMENT179 "), "measurement_schema")
    value = decode_json(text[len("MEASUREMENT179 "):])
    require(isinstance(value, dict) and type(value.get("kind")) is str and value["kind"] in SCHEMAS, "measurement_schema")
    kind = value["kind"]
    bools, integers, enums, hashes = SCHEMAS[kind]
    require(set(value) == {"kind"} | bools | integers | set(enums) | hashes, "measurement_schema")
    require(all(type(value[k]) is bool for k in bools)
            and all(type(value[k]) is int and 0 <= value[k] <= MAX_INT for k in integers)
            and all(type(value[k]) is str and value[k] in allowed for k, allowed in enums.items())
            and all(type(value[k]) is str and HEX.fullmatch(value[k]) for k in hashes), "measurement_schema")
    if kind == "consumer_observation":
        expected = 0 if value["scenario"] == "disabled" else 1
        require(value["read_count"] == value["log_count"] == expected and value["readonly"] is True, "measurement_schema")
    if kind == "report_export_list":
        require(value["page_size"] in (20, 100) and 1 <= value["repeat"] <= 3 and 0 < value["rows"] <= value["page_size"]
                and all(value[k] == 101 for k in ("seed_exports", "seed_jobs", "seed_snapshots", "seed_snapshot_references"))
                and value["seed_source_records"] == 1 and all(value[k] is True for k in ("seed_oracle_equal", "detail_oracle_equal", "complete_inventory_equal")), "measurement_schema")
    return value


def empty_outcomes():
    return {"rows": [], "packages": {}, "counts": {a: 0 for a in ("pass", "fail", "skip")}, "measurements": []}


def selection_contract(selection="all"):
    require(selection in {"all", "report-list"}, "arguments")
    if selection == "report-list":
        return ("internal/httpapi",), ("report_export_list",), "^TestOptimization179ReportExportListBaseline$"
    return PACKAGES, tuple(PRODUCERS), SELECTOR


def parse_go_outcomes(text, result=None, selection="all"):
    packages, kinds, selector = selection_contract(selection)
    result = empty_outcomes() if result is None else result
    terminals = set()
    try:
        require(len(text.encode()) <= MAX_LOG, "log_bounds")
        for line in text.splitlines():
            require(len(line) <= MAX_LINE, "log_bounds")
            if not line.startswith("{"):
                require("MEASUREMENT" not in line, "go_events")
                continue
            event = decode_json(line, "go_events")
            require(isinstance(event, dict), "go_events")
            full, name, output, action = event.get("Package"), event.get("Test"), event.get("Output", ""), event.get("Action")
            require(isinstance(full, str) and full in {PACKAGE_FULL[p] for p in packages} and isinstance(output, str)
                    and len(output) <= MAX_LINE and type(action) is str and action in {"start", "run", "pause", "cont", "output", "pass", "fail", "skip"}, "go_events")
            package = next(p for p, expected in PACKAGE_FULL.items() if full == expected)
            if name is not None:
                require(isinstance(name, str) and len(name) <= 512 and re.match(selector, name.split("/")[0]) is not None, "go_events")
            for printed in output.splitlines():
                if "MEASUREMENT" not in printed:
                    continue
                match = re.fullmatch(r"\s*([a-z0-9_]+_test\.go):[1-9][0-9]{0,6}: (MEASUREMENT179 .+)", printed)
                require(action == "output" and match is not None and name is not None, "go_events")
                value = parse_measurement(match[2])
                require(value["kind"] in kinds and (match[1], package, name.split("/")[0]) == PRODUCERS[value["kind"]], "go_events")
                require(len(result["measurements"]) < 2048, "log_bounds")
                result["measurements"].append({**value, "source_producer": {"filename": match[1], "package": package,
                    "test": name.split("/")[0], "measurement_prefix": "MEASUREMENT179", "producer_increment": 179, "execution_increment": 179}})
            if action not in ("pass", "fail", "skip"):
                continue
            elapsed = event.get("Elapsed", 0)
            require(type(elapsed) in (int, float) and math.isfinite(elapsed) and 0 <= elapsed <= 10000, "go_events")
            if name is None:
                require(package not in result["packages"], "go_events")
                result["packages"][package] = action
                continue
            require((package, name) not in terminals and len(result["rows"]) < 4096, "go_events")
            terminals.add((package, name))
            row = {"package": package, "test": name.split("/")[0], "action": action, "elapsed_seconds": elapsed}
            if "/" in name:
                row["subtest_sha256"] = hashlib.sha256(name.encode()).hexdigest()
            result["rows"].append(row)
        require(result["rows"] and set(result["packages"]) == set(packages)
                and {row["package"] for row in result["rows"]} == set(packages)
                and {(PRODUCERS[k][1], PRODUCERS[k][2]) for k in kinds} <= terminals, "go_events")
        return result
    finally:
        result["counts"] = {a: sum(r["action"] == a for r in result["rows"]) for a in ("pass", "fail", "skip")}


def require_measurements(result, selection="all"):
    _, kinds, _ = selection_contract(selection)
    counts = {kind: 0 for kind in kinds}
    for value in result["measurements"]:
        require(value["kind"] in counts, "measurement_schema")
        counts[value["kind"]] += 1
    require(all(counts.values()), "measurement_missing")
    return counts


def require_test_passes(result, selection="all"):
    packages, _, _ = selection_contract(selection)
    require(result["rows"] and set(result["packages"]) == set(packages)
            and {row["package"] for row in result["rows"]} == set(packages) and all(row["action"] == "pass" for row in result["rows"])
            and all(action == "pass" for action in result["packages"].values()), "go_events")


def selected_command(go, selection="all"):
    packages, _, selector = selection_contract(selection)
    return [str(go), "test", *["./" + p for p in packages], "-run", selector, "-p=1", "-count=1", "-timeout=20m", "-json"]


def parse_sentinel(text):
    require(text.strip() == PAYLOAD + "|1", "sentinel")
    return {"row_count": 1, "payload_bytes": 11, "payload_sha256": hashlib.sha256(bytes.fromhex(PAYLOAD)).hexdigest(), "rolled_back_absent": True}


def parse_snapshot(text, owner):
    value = decode_json(text, "settings")
    require(isinstance(value, dict) and value.get("data") == owner["data"] and value.get("port") == owner["port"]
            and value.get("user") == value.get("database") == "postgres", "destination")
    expected = {"fsync": "on", "full_page_writes": "on", "synchronous_commit": "on", "ssl": "off", "max_connections": 80,
        "shared_buffers": "128MB", "listen_addresses": "127.0.0.1", "server_version_num": 180006, "app_restricted": True}
    require(all(type(value.get(k)) is type(v) and value[k] == v for k, v in expected.items()), "settings")
    counts = value.get("stats")
    require(isinstance(counts, dict) and set(counts) == set(COUNTERS)
            and all(type(n) is int and 0 <= n <= MAX_INT for n in counts.values()), "settings")
    return {**expected, "destination_verified": True, "pg_stat_database": counts}


def redact(raw, values):
    for value in sorted(set(values), key=len, reverse=True):
        if value:
            raw = raw.replace(value.encode(), b"[redacted]")
    return raw


class Runner:
    def __init__(self, source, work, paths, pins, base, owner, binding, runner):
        self.source, self.work, self.paths, self.pins, self.base = source, work, paths, pins, base
        self.owner, self.binding, self.runner = owner, binding, runner
        self.checks, self.secrets, self.sequence, self.last_pid, self.uncertain = [], [], 0, None, False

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
                if code is None:
                    self.uncertain, failure = True, "command_unknown"
            except (OSError, subprocess.SubprocessError):
                failure = "command_failed"
        raw = capture.read_bytes() if capture.stat().st_size <= MAX_LOG else b"[log size exceeded]\n"
        if capture.stat().st_size > MAX_LOG:
            failure = "log_bounds"
        raw = redact(raw, self.secrets)
        with log.open("xb") as stream:
            stream.write(raw)
        capture.unlink()  # Only our just-created private capture; never delete cluster/source.
        try:
            verify_tools(self.paths, self.pins)
        except ValidationError:
            failure = "tool_binding"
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
        pairs = [f"'{key}',current_setting('{key}')" for key in "fsync full_page_writes synchronous_commit ssl shared_buffers listen_addresses".split()]
        pairs += [f"'{key}',current_setting('{key}')::int" for key in ("port", "max_connections", "server_version_num")]
        counts = ",".join(f"'{key}',coalesce(sum({key}),0)::bigint" for key in COUNTERS)
        query = "SELECT json_build_object('data',current_setting('data_directory'),'user',current_user,'database',current_database()," + ",".join(pairs)
        query += ",'app_restricted',(SELECT NOT (rolsuper OR rolcreatedb OR rolcreaterole OR rolbypassrls) FROM pg_roles WHERE rolname='copypaste_app'),'stats',(SELECT json_build_object(" + counts + ") FROM pg_stat_database));\n"
        return parse_snapshot(self.sql(name, query, env), self.owner)

    def start(self, name):
        row, _ = self.command(name, pg_start_command(self.paths["pg_ctl"], Path(self.owner["data"]), self.work / "private/postgres.log", self.owner["port"]), timeout=75)
        require(row["status"] == "pass", row.get("failure_class", "command_failed"))
        self.last_pid = owned_pid(self.work / "owner.json", self.owner, self.paths["postgres"])
        require(self.last_pid is not None, "cleanup_refused")
        return row["wall_seconds"]

    def stop(self, name):
        verify_tools(self.paths, self.pins)
        pid = owned_pid(self.work / "owner.json", self.owner, self.paths["postgres"])
        if pid is not None:
            self.last_pid = pid
            row, _ = self.command(name, [str(self.paths["pg_ctl"]), "stop", "-D", self.owner["data"], "-m", "fast", "-w", "-t", "60"], timeout=75)
            require(row["status"] == "pass", row.get("failure_class", "command_failed"))
        require(not os.path.lexists(Path(self.owner["data"]) / "postmaster.pid")
                and (self.last_pid is None or not os.path.lexists(Path("/proc") / str(self.last_pid))), "cleanup_refused")
        self.last_pid = None
        return {"status": "pass", "own_process_stopped": pid is not None, "pid_absent": True, "cluster_preserved": True}

    def source_check(self):
        verify_sources(self.source, self.binding, self.runner)


def perform(args):
    require(sys.platform == "linux" and os.geteuid() != 0, "platform")
    require(isinstance(args.attempt, str) and SAFE_ID.fullmatch(args.attempt), "arguments")
    selection = getattr(args, "selection", "all")
    selection_contract(selection)
    source, freeze, work, go, prefix, modules, cache = [absolute(v) for v in (args.source_root, args.freeze_json, args.new_work_dir, args.go_bin, args.pg_prefix, args.module_cache, args.build_cache)]
    runner = Path(__file__).resolve()
    repository = next((p for p in runner.parents if (p / "AGENTS.md").is_file() and (p / "app/backend/go.mod").is_file()), None)
    validate_work(work, source, repository)
    require(source.is_dir() and modules.is_dir() and cache.is_dir() and not overlaps(modules, source) and not overlaps(cache, source)
            and not any(overlaps(work, p) for p in (go, prefix, modules, cache, freeze)), "path")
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
    pg = pg_environment(base, owner["port"], admin_password)
    tests_env = test_environment(base, owner["port"], admin_password, app_password)
    run.secrets = [admin_password, app_password, tests_env["CP_DATABASE_URL"], tests_env["CP_TEST_ADMIN_URL"]]
    result = {"increment": 179, "execution_increment": 179, "attempt": args.attempt, "source_sha256": binding_digest(binding),
        "freeze_json_sha256": args.expected_sha, "source_file_count": len(binding), "runner_sha256": sha(runner), "tool_hashes": pins,
        "source_unchanged": False, "tools_unchanged": False, "tests": empty_outcomes(), "measurement_kind_counts": {}, "settings": {},
        "sentinel": {}, "restart": {}, "scope": "synthetic_loopback_only_normal_sentinel_restart_not_business_recovery_or_tuning",
        "production177_untouched": True, "default_global_observability": False, "formal_acceptance": False, "selection": selection}
    ready = False
    try:
        try:
            for tool, pattern in (("go", r"go version go1\.27\.3 linux/(?:amd64|arm64)"), ("postgres", r"postgres \(PostgreSQL\) 18\.6")):
                row, text = run.command(tool + "-version", [str(paths[tool]), "version" if tool == "go" else "--version"], timeout=15)
                require(row["status"] == "pass" and re.fullmatch(pattern, text.strip()), "tool_binding")
            row, _ = run.command("initdb", [str(paths["initdb"]), "-D", owner["data"], "-U", "postgres", "--auth-local=scram-sha-256", "--auth-host=scram-sha-256", "--pwfile=/dev/stdin", "--encoding=UTF8", "--locale=C"], stdin=(admin_password + "\n").encode(), timeout=180)
            require(row["status"] == "pass", row.get("failure_class", "command_failed"))
            run.start("pg-start")
            run.sql("app-role", "CREATE ROLE copypaste_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOBYPASSRLS PASSWORD '" + app_password + "';\n", pg)
            result["settings"]["initial"] = run.snapshot("settings-initial", pg)
            ready = True
        except Exception as exc:
            run.failed("cluster-setup", getattr(exc, "code", "runtime"))
        try:
            run.source_check()
            require(ready and not run.uncertain, "cluster_unavailable")
            row, text = run.command("selected-tests", selected_command(go, selection), tests_env, timeout=SELECTED_SECONDS)
            parse_go_outcomes(text, result["tests"], selection)
            require_measurements(result["tests"], selection)
            require_test_passes(result["tests"], selection)
            require(row["status"] == "pass", row.get("failure_class", "command_failed"))
        except Exception as exc:
            run.failed("selected-tests-collection", getattr(exc, "code", "runtime"))
        result["measurement_kind_counts"] = {k: sum(m["kind"] == k for m in result["tests"]["measurements"]) for k in PRODUCERS}
        if ready and not run.uncertain:
            try:
                run.sql("sentinel-write", "CREATE TABLE validation179_durability(slot integer PRIMARY KEY,payload bytea NOT NULL); BEGIN; INSERT INTO validation179_durability VALUES(1,decode('" + PAYLOAD + "','hex')); COMMIT; BEGIN; INSERT INTO validation179_durability VALUES(2,decode('ffffffff','hex')); ROLLBACK;\n", pg)
                query = "SELECT encode(payload,'hex') || '|' || (SELECT count(*)::text FROM validation179_durability) FROM validation179_durability ORDER BY slot;\n"
                before = parse_sentinel(run.sql("sentinel-before", query, pg))
                result["settings"]["pre_restart"] = run.snapshot("settings-pre-restart", pg)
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
            run.failed("normal-restart", "command_unknown" if run.uncertain else "cluster_unavailable")
    finally:
        try:
            result["cleanup"] = run.stop("pg-final-stop")
        except Exception:
            result["cleanup"] = {"status": "fail", "failure_class": "cleanup_refused", "pid_absent": False, "cluster_preserved": True}
            run.failed("cleanup", "cleanup_refused")
        for name, check in (("source_unchanged", run.source_check), ("tools_unchanged", lambda: verify_tools(paths, pins))):
            try:
                check()
                result[name] = True
            except Exception as exc:
                run.failed("final-" + name, getattr(exc, "code", "runtime"))
        result["checks"] = run.checks
        result["failures"] = [{"check": row["check"], "class": row["failure_class"]} for row in run.checks if row["status"] == "fail"]
        result["passed"] = not result["failures"] and result["source_unchanged"] and result["tools_unchanged"] and result["cleanup"]["pid_absent"]
        write_once(work / "publicresult.json", result)
    return result, sha(work / "publicresult.json")


class QuietParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValidationError("arguments")


def main(argv=None):
    try:
        parser = QuietParser(description=__doc__, allow_abbrev=False)
        for key in ("source-root", "freeze-json", "expected-sha", "new-work-dir", "go-bin", "pg-prefix", "module-cache", "build-cache", "attempt"):
            parser.add_argument("--" + key, required=True)
        parser.add_argument("--selection", choices=("all", "report-list"), default="all")
        result, digest = perform(parser.parse_args(argv))
        summary = {key: result[key] for key in ("passed", "attempt", "source_sha256", "runner_sha256", "freeze_json_sha256", "source_unchanged", "tools_unchanged", "measurement_kind_counts", "settings", "sentinel", "restart", "cleanup", "failures")}
        summary.update({"counts": result["tests"]["counts"], "measurement_count": len(result["tests"]["measurements"]), "publicresult_sha256": digest})
        print(json.dumps(summary, sort_keys=True, separators=(",", ":")))
        return 0 if result["passed"] else 1
    except Exception as exc:
        code = getattr(exc, "code", "runtime")
        print(json.dumps({"passed": False, "failure_class": code if code in CLASSES else "runtime"}, separators=(",", ":")))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
