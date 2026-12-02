"""Pure, closed four-build experiment collector. No report path is ever opened.

Callers provide actual build reports, separate component receipts and two plans.
This checks recorded content, not authenticity, Linux execution or deployment.
The native experiment driver owns isolated fixture provenance.
"""
import math
import re

from component_receipts import (COMPONENTS, belongs, checked_sources, current_bindings,
                                canonical, digest, safe_name, _checked_bindings183)
from bundle import ReleaseError

_REUSED = tuple(name for name in COMPONENTS if name != "web")
_FIXTURE = "app/web/src/App.tsx"
_RECEIPT_FIELDS = {"format", "kind", "source", "source_sha256", "package_manifest_sha256", "components"}
_PLAN_FIELDS = {"format", "kind", "prior_receipt_sha256", "prior_manifest_sha256", "current_source_sha256",
                "current_bindings_sha256", "tool_versions_sha256", "components", "compiler_count", "plan_sha256"}
_TOOL_KEYS = {"go", "node", "npm", "typescript", "vite", "python", "zlib", "go_binary_sha256",
              "go_compile_sha256", "go_link_sha256", "node_binary_sha256", "npm_cli_sha256",
              "typescript_sha256", "vite_sha256"}
_ERROR = "Invalid component experiment183 evidence."


def _need(condition):
    if not condition:
        raise ValueError(_ERROR)


def _json(value, depth=0, budget=None):
    """Bound pure JSON before hashing. Never admit arbitrary custom objects."""
    budget = [1000000] if budget is None else budget
    budget[0] -= 1
    _need(budget[0] >= 0 and depth <= 24)
    if value is None or type(value) is bool:
        return
    if type(value) is int:
        _need(-(1 << 63) <= value < (1 << 63))
        return
    if type(value) is float:
        _need(math.isfinite(value))
        return
    if type(value) is str:
        _need(len(value) <= 4096)
        return
    _need(type(value) in (dict, list) and len(value) <= 20000)
    if type(value) is dict:
        for key, item in value.items():
            _need(type(key) is str and len(key) <= 128)
            _json(item, depth + 1, budget)
    else:
        for item in value:
            _json(item, depth + 1, budget)


def _sha(value):
    _need(type(value) is str and re.fullmatch(r"[a-f0-9]{64}", value) is not None)
    return value


def _integer(value, minimum=0, maximum=20000):
    _need(type(value) is int and minimum <= value <= maximum)
    return value


def _reference(value):
    # Labels only: never resolve, stat, scan or open these paths.
    _need(type(value) is str and 0 < len(value) <= 512 and value.isascii()
          and all(re.fullmatch(r"[A-Za-z0-9_@.+-]+", part) and part not in {".", ".."}
                  for part in value.split("/")))
    return value


def _sources(value):
    _need(type(value) is list)
    checked_sources(value)
    return value


def _tools(value):
    _need(type(value) is dict and set(value) == _TOOL_KEYS)
    for key, item in value.items():
        _need(type(item) is str and 0 < len(item) <= 512)
        if key.endswith("_sha256"):
            _sha(item)
    return value


def _outputs(value, component):
    _need(type(value) is list and 0 < len(value) <= 20000)
    paths, total = [], 0
    for row in value:
        _need(type(row) is dict and set(row) == {"path", "bytes", "sha256", "mode"})
        name = safe_name(_reference(row["path"]))
        _need(belongs(component, name))
        total += _integer(row["bytes"], 0, 128 << 20)
        _sha(row["sha256"])
        _need(type(row["mode"]) is int and row["mode"] == (365 if name.startswith("bin/") else 292))
        paths.append(name)
    required = {"bin/" + component} if component in COMPONENTS[:3] else (
        {"web/index.html", "metadata/static-assets.json"} if component == "web" else
        {"runtime/app/agent-runtime/dist/worker.js", "metadata/runtime.json"})
    _need(paths == sorted(set(paths)) and required <= set(paths) and total <= 1024 << 20)


def _receipt(report, value):
    _need(type(value) is dict and set(value) == _RECEIPT_FIELDS)
    _need(type(value["format"]) is int and value["format"] == 1
          and value["kind"] == "source-bound-sealed-component-assembly")
    _sources(value["source"])
    _need(value["source"] == report["source_files"])
    _need(_sha(value["source_sha256"]) == digest(canonical(value["source"])) == report["source"]["inputs_sha256"])
    _need(_sha(value["package_manifest_sha256"]) == report["manifest_sha256"])
    rows = value["components"]
    _need(type(rows) is list and len(rows) == 5
          and [row.get("component") for row in rows if type(row) is dict] == list(COMPONENTS))
    runtime = rows[-1]
    _need(type(runtime.get("skill_inputs")) is dict and runtime["skill_inputs"] == {"approved": [], "trust_policy_sha256": None})
    dependencies = runtime.get("runtime_dependencies")
    _need(type(dependencies) is dict and set(dependencies) == {"packages", "files"})
    _need(type(dependencies["packages"]) is list and type(dependencies["files"]) is list
          and len(dependencies["packages"]) <= 10000 and len(dependencies["files"]) <= 10000)
    bindings = current_bindings(value["source"], report["tool_versions"], report["profile"],
                                runtime["skill_inputs"], dependencies)
    _checked_bindings183(bindings, value["source"], report["tool_versions"])
    all_paths = []
    for row, expected in zip(rows, bindings):
        _need(set(row) == {*expected, "outputs"})
        _need({key: item for key, item in row.items() if key != "outputs"} == expected)
        own = {key: item for key, item in row.items() if key not in {"key", "outputs"}}
        _need(row["key"] == "cp-component-v1-" + digest(canonical(own)))
        _outputs(row["outputs"], row["component"])
        all_paths.extend(item["path"] for item in row["outputs"])
    _need(len(all_paths) <= report["files"] and len(all_paths) == len(set(all_paths)))
    raw = canonical(value)
    _need(len(raw) <= 16 << 20 and digest(raw) == report["component_receipt_sha256"])
    return bindings


def _command(row, component):
    _need(type(row) is dict and set(row) == {"command", "elapsed_seconds", "exit_code", "raw_log_sha256"})
    _need(type(row["exit_code"]) is int and row["exit_code"] == 0)
    _need(type(row["elapsed_seconds"]) in (int, float) and math.isfinite(row["elapsed_seconds"])
          and 0 <= row["elapsed_seconds"] <= 86400)
    _sha(row["raw_log_sha256"])
    args = row["command"]
    _need(type(args) is list and all(type(item) is str and 0 < len(item) <= 4096 for item in args))
    if component in COMPONENTS[:3]:
        _need(len(args) == 8 and args[0].replace("\\", "/").split("/")[-1] in {"go", "go.exe"}
              and args[1:6] == ["build", "-trimpath", "-buildvcs=false", "-mod=readonly", "-o"]
              and args[6].replace("\\", "/").endswith("/package/bin/" + component)
              and args[7] == "./cmd/" + component)
    else:
        _need(len(args) == 3 and args[0].replace("\\", "/").split("/")[-1] in {"npm", "npm.cmd"}
              and args[1:] == ["run", "build:" + component])


def _report(report, receipt, fresh):
    _need(type(report) is dict)
    _need(report["passed"] is True and report["profile"] == "linux-amd64")
    _need(report["all_skills_remain_draft"] is True)
    for name in ("linux_executed", "systemd_executed", "deployed", "production_ready"):
        _need(report[name] is False)
    _need(_integer(report["migrations"]) == 137)
    _integer(report["files"], 1)
    _integer(report["bytes"], 1, 1024 << 20)
    manifest = _sha(report["manifest_sha256"])
    _sha(report["archive_sha256"])
    _sha(report["source_archive_sha256"])
    _sha(report["component_receipt_sha256"])
    _need(report["release_id"] == "r-" + manifest[:24])
    for name in ("archive", "component_receipt", "private_source_archive"):
        _reference(report[name])
    source = report["source"]
    _need(type(source) is dict and set(source) == {"base_commit", "inputs_sha256", "working_tree_dirty"})
    _need(type(source["base_commit"]) is str and re.fullmatch(r"[a-f0-9]{40}", source["base_commit"]) is not None
          and type(source["working_tree_dirty"]) is bool)
    _sources(report["source_files"])
    _need(_sha(source["inputs_sha256"]) == digest(canonical(report["source_files"])))
    _tools(report["tool_versions"])
    bindings = _receipt(report, receipt)
    builds = report["component_builds"]
    _need(type(builds) is list and len(builds) == 5)
    for name, row, binding in zip(COMPONENTS, builds, bindings):
        _need(type(row) is dict and set(row) == {"component", "key", "status", "compiled_this_attempt"})
        _need(row["component"] == name and row["key"] == binding["key"])
        _need(row["status"] == ("fresh" if name in fresh else "reused")
              and type(row["compiled_this_attempt"]) is bool and row["compiled_this_attempt"] == (name in fresh))
    commands = report["commands"]
    _need(type(commands) is list and len(commands) == len(fresh))
    for row, name in zip(commands, (name for name in COMPONENTS if name in fresh)):
        _command(row, name)
    _need(("matching_plan" in report) == (len(fresh) != 5))
    return bindings


def _reuse(report, baseline, expected):
    value = report["reuse"]
    if not expected:
        _need(value is None)
        return
    _need(type(value) is dict and set(value) == {"receipt_sha256", "package_manifest_sha256", "checksums_verified"})
    _need(value["receipt_sha256"] == baseline["component_receipt_sha256"]
          and value["package_manifest_sha256"] == baseline["manifest_sha256"] and value["checksums_verified"] is True)


def _plan(value, report, prior, bindings, prior_bindings, fresh):
    _need(type(value) is dict and set(value) == _PLAN_FIELDS)
    _need(type(value["format"]) is int and value["format"] == 1 and value["kind"] == "matching-component-plan183")
    _need(value["prior_receipt_sha256"] == prior["component_receipt_sha256"]
          and value["prior_manifest_sha256"] == prior["manifest_sha256"])
    _need(value["current_source_sha256"] == report["source"]["inputs_sha256"]
          and value["current_bindings_sha256"] == digest(canonical(bindings))
          and value["tool_versions_sha256"] == digest(canonical(report["tool_versions"])))
    _need(_integer(value["compiler_count"], 0, 5) == len(fresh))
    rows = value["components"]
    _need(type(rows) is list and len(rows) == 5)
    for name, row, binding, old in zip(COMPONENTS, rows, bindings, prior_bindings):
        _need(type(row) is dict and set(row) == {"component", "current_key", "prior_key", "disposition", "reason", "outputs"})
        _need(row == {"component": name, "current_key": binding["key"], "prior_key": old["key"],
                      "disposition": "fresh" if name in fresh else "reuse",
                      "reason": "binding-changed" if name in fresh else "exact-binding",
                      "outputs": [] if name in fresh else old["outputs"]})
    _need(_sha(value["plan_sha256"]) == digest(canonical({key: item for key, item in value.items() if key != "plan_sha256"})))
    _need(report["matching_plan"] == value)


def validate_component_experiment(*, baseline, unchanged, candidate_mixed, candidate_fresh,
                                  plan_unchanged, plan_candidate, baseline_components,
                                  unchanged_components, mixed_components, fresh_components) -> dict:
    """Validate supplied JSON only; reject unsupported evidence with fixed ValueError.

    Only the driver's one existing App.tsx synthetic comment changes. Recipe, tools,
    all other source rows and all five mixed-vs-fresh output oracles must agree.
    This is not independent file inspection or a production performance claim.
    """
    try:
        reports = (baseline, unchanged, candidate_mixed, candidate_fresh)
        receipts = (baseline_components, unchanged_components, mixed_components, fresh_components)
        for value in (*reports, *receipts, plan_unchanged, plan_candidate):
            _json(value)
        bindings = [_report(report, receipt, fresh) for report, receipt, fresh in
                    zip(reports, receipts, (COMPONENTS, (), ("web",), COMPONENTS))]
        for report, reused in zip(reports, (False, True, True, False)):
            _reuse(report, baseline, reused)
        _need(all(report["tool_versions"] == baseline["tool_versions"] for report in reports))
        _need(unchanged["source"] == baseline["source"] and unchanged_components == baseline_components)
        _need(candidate_mixed["source"] == candidate_fresh["source"] and mixed_components == fresh_components)
        _need(all(report["source"]["base_commit"] == baseline["source"]["base_commit"] for report in reports))
        original, candidate = baseline["source_files"], candidate_mixed["source_files"]
        _need([row["path"] for row in original] == [row["path"] for row in candidate])
        changed = [left["path"] for left, right in zip(original, candidate) if left != right]
        _need(changed == [_FIXTURE])
        old_rows = baseline_components["components"]
        new_rows = mixed_components["components"]
        for name, old, new in zip(COMPONENTS, old_rows, new_rows):
            _need((old["key"] != new["key"]) == (name == "web"))
            if name != "web":
                _need(old == new)
        for first, second in ((baseline, unchanged), (candidate_mixed, candidate_fresh)):
            _need(all(first[name] == second[name] for name in ("release_id", "manifest_sha256", "archive_sha256", "files", "bytes")))
        _plan(plan_unchanged, unchanged, baseline, bindings[1], old_rows, ())
        _plan(plan_candidate, candidate_mixed, baseline, bindings[2], old_rows, ("web",))
        references = {name: {key: report[key] for key in ("release_id", "manifest_sha256", "archive", "archive_sha256",
                                                        "component_receipt", "component_receipt_sha256", "source_archive_sha256")}
                      for name, report in zip(("baseline", "unchanged", "candidate_mixed", "candidate_fresh"), reports)}
        return {"format": 1, "kind": "component-experiment183", "recorded": True,
                "baseline_compiler_commands": 5, "unchanged_compiler_commands": 0,
                "candidate_compiler_commands": 1, "fresh_candidate_compiler_commands": 5,
                "candidate_reused_components": list(_REUSED), "fresh_components": ["web"],
                "exact_candidate_manifest_equal": True, "exact_candidate_archive_equal": True,
                "all_five_component_outputs_equal": True, "same_recipe_and_tools": True,
                "whole_application_source_unchanged": False, "candidate_is_fixture_only": True,
                "latency_CPU_p95_claim": False, "production_touched": False,
                "changed_fixture_sources": changed, "builds": references,
                "plan_unchanged_sha256": plan_unchanged["plan_sha256"], "plan_candidate_sha256": plan_candidate["plan_sha256"]}
    except (ReleaseError, KeyError, ValueError, TypeError, UnicodeError, OverflowError, RecursionError):
        raise ValueError(_ERROR) from None
