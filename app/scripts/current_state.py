"""Offline, receipt-bound current-state projections; never execute tests or deploy.

Plans are declarations, not implementation or acceptance evidence. All source
hashes cover exact on-disk bytes. Snapshot-plan drift is reported, not promoted
into evidence and not allowed to hide independently pinned result receipts.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
STATE_PATH = "docs/delivery/current-state.json"
PROJECTION_PATH = "docs/delivery/06-optimization-progress-171.md"
MARKER = "<!-- current-state-projection:v1 source=docs/delivery/current-state.json -->"
LAYERS = ("code", "local-test", "deployed", "config", "accepted")
EXCLUDED_IDS = ("GAP-14", "GAP-17", "GAP-21", "GAP-22", "GAP-27")
REGISTERED_IDS = tuple(f"GAP-{index:02d}" for index in range(1, 29))
ACTIVE_IDS = tuple(value for value in REGISTERED_IDS if value not in EXCLUDED_IDS)
OPT_IDS = tuple(f"OPT-{index:02d}" for index in range(1, 35))
STATES = {"pending", "open", "partial", "recorded", "not_assessed", "blocked", "disabled", "awaiting_input", "deferred", "failed"}
POSITIVE = {"recorded", "partial"}
EVIDENCE_ROLES = {"deployment", "verification", "checks", "source-freeze", "future-result"}
SOURCE_ROLES = EVIDENCE_ROLES | {"scope", "backlog", "plan"}
HASH = re.compile(r"[0-9a-f]{64}\Z")
MAX_BYTES = 4 * 1024 * 1024


class StateError(ValueError):
    """A claimed fact or controlled write lacks exact, comparable authority."""


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def canonical(value: Any) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _pairs(pairs: list[tuple[str, Any]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise StateError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def decode(raw: bytes) -> Any:
    if len(raw) > MAX_BYTES:
        raise StateError("JSON source exceeds the bounded input allowance")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=_pairs,
                          parse_constant=lambda value: (_ for _ in ()).throw(StateError("Non-finite JSON number")))
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise StateError("Invalid UTF-8 JSON source") from exc


def controlled_path(root: Path, name: str) -> Path:
    """Reject traversal, alternate data streams, links and private input trees."""
    if not isinstance(name, str) or not name or "\\" in name or ":" in name or "\x00" in name:
        raise StateError("Source must be a repository-relative POSIX path")
    parts = name.split("/")
    if any(part in {"", ".", ".."} for part in parts) or PurePosixPath(name).is_absolute():
        raise StateError("Source traversal is not allowed")
    if not name.startswith(("docs/delivery/", "docs/development/", "docs/quality/evidence/")):
        raise StateError("Only declared public documentation/evidence inputs are readable")
    if any(part.startswith(".") or re.search(r"secret|credential|vault", part, re.I) for part in parts):
        raise StateError("Private input paths are not readable")
    base = root.resolve()
    path = base
    for part in parts:
        path = path / part
        if path.is_symlink():
            raise StateError("Symbolic-link input/output is not allowed")
    if not path.resolve().is_relative_to(base):
        raise StateError("Resolved path escapes the repository")
    return path


def read_json(root: Path, name: str) -> tuple[Any, str]:
    if not name.endswith(".json"):
        raise StateError("Evidence inputs must be JSON")
    path = controlled_path(root, name)
    if not path.is_file():
        raise StateError("Missing declared source: " + name)
    if path.stat().st_size > MAX_BYTES:
        raise StateError("JSON source exceeds the bounded input allowance")
    raw = path.read_bytes()
    return decode(raw), sha256(raw)


def pointer(value: Any, location: str) -> Any:
    """Resolve an exact RFC 6901 pointer, including escaped keys and null."""
    if not isinstance(location, str) or (location and not location.startswith("/")):
        raise StateError("An exact JSON pointer is required")
    current = value
    if not location:
        return current
    for encoded in location[1:].split("/"):
        if re.search(r"~(?![01])", encoded):
            raise StateError("Malformed JSON pointer escape")
        token = encoded.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict) and token in current:
            current = current[token]
        elif isinstance(current, list) and re.fullmatch(r"0|[1-9][0-9]*", token) and int(token) < len(current):
            current = current[int(token)]
        else:
            raise StateError("JSON pointer is unresolved: " + location)
    return current


def exact(left: Any, right: Any) -> bool:
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(exact(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(exact(a, b) for a, b in zip(left, right))
    return left == right


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise StateError(message)


def _ids(rows: list[dict], expected: tuple[str, ...], label: str) -> None:
    _require(isinstance(rows, list) and all(isinstance(row, dict) for row in rows), label + " must be rows")
    _require([row.get("id") for row in rows] == list(expected), label + " must preserve every original ID and order")


def validate_state(state: dict, root: Path = ROOT) -> dict:
    """Validate declarations, immutable refs, source hashes and explicit facts.

    Future inputs are never auto-adopted: an existing but unpinned result stays
    pending. A mutable plan snapshot may drift and produces a warning; facts
    may not cite it. Only an explicit state edit refreshes that as-of snapshot.
    """
    _require(isinstance(state, dict) and state.get("format") == 1 and type(state.get("increment")) is int and state["increment"] in {171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185},
             "Unsupported current-state format/increment")
    increment = state["increment"]
    scope_state = state.get("scope", {})
    for key, expected in (("registered_ids", REGISTERED_IDS), ("active_ids", ACTIVE_IDS), ("excluded_ids", EXCLUDED_IDS)):
        _require(scope_state.get(key) == list(expected), "Preserve 23 active/5 excluded scope IDs: " + key)
    _require(scope_state.get("required_clients") == ["Web", "WeChat", "Douyin", "Android"], "Preserve all four required clients")
    _require(scope_state.get("formal_acceptance_state") == "open", "Formal acceptance remains open")
    _require(state.get("delivery_phase") in {"in_progress", "source_complete", "verified_partial"}, "Unknown delivery phase")

    sources = state.get("sources")
    _require(isinstance(sources, list), "Declare all sources explicitly")
    definitions, documents, observed, warnings = {}, {}, {}, []
    source_paths = set()
    for source in sources:
        _require(isinstance(source, dict), "Malformed source declaration")
        identity, path = source.get("id"), source.get("path")
        _require(isinstance(identity, str) and re.fullmatch(r"[a-z0-9][a-z0-9-]*", identity) is not None,
                 "Source ID must be a stable nonempty identifier")
        _require(identity not in definitions and path not in source_paths, "Duplicate source ID/path")
        _require(source.get("role") in SOURCE_ROLES, "Unknown source authority role")
        retention = source.get("retention")
        _require(retention in {"immutable", "snapshot", "future"}, "Unknown source retention")
        if retention == "snapshot":
            _require(source["role"] == "plan", "Only a declared plan can be a mutable snapshot")
        expected = source.get("sha256")
        _require((retention == "future" and expected is None) or isinstance(expected, str) and HASH.fullmatch(expected) is not None,
                 "Source requires an exact SHA-256, or an unpinned future declaration")
        target = controlled_path(root, path)
        _require(path.endswith(".json") and path != STATE_PATH, "A source must be JSON and cannot reference current-state itself")
        definitions[identity] = source
        source_paths.add(path)
        projections = source.get("expected_projections", [])
        _require(isinstance(projections, list), "Expected projections must be explicit rows")
        if not target.is_file():
            _require(retention == "future" and expected is None, "Missing pinned source: " + path)
            observed[identity] = {"state": "pending", "actual_sha256": None, "as_of_sha256": expected}
            continue
        document, digest = read_json(root, path)
        observed[identity] = {"state": "verified", "actual_sha256": digest, "as_of_sha256": expected}
        if retention == "future" and expected is None:
            observed[identity]["state"] = "available_unpinned"
            warnings.append(identity + ": available but not adopted; explicitly pin hash/projections before use")
            continue
        if digest != expected:
            if retention == "snapshot":
                observed[identity]["state"] = "snapshot_drift"
                warnings.append(identity + ": mutable plan changed; refresh its as-of hash explicitly; no facts promoted")
                continue
            raise StateError("Immutable source SHA-256 mismatch: " + path)
        documents[identity] = document
        for projection in projections:
            _require(isinstance(projection, dict) and "pointer" in projection and "equals" in projection,
                     "Expected projection requires pointer and equals")
            _require(exact(pointer(document, projection["pointer"]), projection["equals"]),
                     "Source projection differs from actual: " + identity + projection["pointer"])

    def assertion(ref: dict, *, fact: bool = True) -> Any:
        _require(isinstance(ref, dict) and all(key in ref for key in ("source", "pointer", "equals")),
                 "Evidence ref requires source/pointer/equals")
        identity = ref["source"]
        _require(identity in definitions, "Unknown evidence source")
        definition = definitions[identity]
        _require(identity in documents, "Evidence source is missing, unpinned or drifted: " + identity)
        if fact:
            _require(definition["retention"] != "snapshot" and definition["role"] != "plan",
                     "A plan declaration is not actual implementation or result evidence")
        actual = pointer(documents[identity], ref["pointer"])
        _require(exact(actual, ref["equals"]), "Evidence projection differs from actual: " + identity + ref["pointer"])
        return actual

    for source in sources:
        for link in source.get("source_links", []):
            _require(source["id"] in documents, "A hash-bound source link needs a pinned source")
            other = link.get("source")
            _require(other in documents, "Source hash link refers to unavailable evidence")
            left = pointer(documents[source["id"]], link["pointer"])
            right = (observed[other]["actual_sha256"] if link.get("source_file_sha256") is True
                     else pointer(documents[other], link["source_pointer"]))
            _require(isinstance(left, str) and HASH.fullmatch(left) is not None and exact(left, right),
                     "Receipt/source hash binding mismatch")

    if increment >= 178:
        target = state.get("current_target")
        fields = ("release_id", "manifest_sha256", "configuration_id", "configuration_sha256",
                  "artifact_source_sha256", "observer_source_sha256")
        _require(isinstance(target, dict) and target.get("evidence") == "reused"
                 and target.get("formal_acceptance") is False, "Current target requires an explicit receipt-bound retained observation")
        refs = target.get("refs")
        _require(isinstance(refs, dict) and set(refs) == set(fields), "Current target fields need exact receipt refs")
        source_id = target.get("source")
        _require(source_id in documents and definitions[source_id]["role"] in EVIDENCE_ROLES
                 and definitions[source_id]["retention"] == "immutable", "Current target requires pinned immutable deployment evidence")
        for key in fields:
            ref = refs[key]
            _require(isinstance(ref, dict) and ref.get("source") == source_id
                     and exact(ref.get("equals"), target.get(key)) and exact(assertion(ref), target[key]),
                     "Current target identity differs from deployment receipt: " + key)
            _require(isinstance(target[key], str), "Current target identity must be text")
            if key.endswith("sha256"):
                _require(HASH.fullmatch(target[key]) is not None, "Current target digest is not SHA-256")
        _require(re.fullmatch(r"r-[a-f0-9]{24}", target["release_id"]) is not None
                 and target["release_id"] == "r-" + target["manifest_sha256"][:24]
                 and re.fullmatch(r"[a-z][a-z0-9-]{2,63}", target["configuration_id"]) is not None,
                 "Current target release/configuration shape differs")
        for key in ("deployed_ref", "verified_ref"):
            ref = target.get(key)
            _require(isinstance(ref, dict) and ref.get("source") == source_id
                     and ref.get("pointer", "").split("/")[-1] == key.removesuffix("_ref")
                     and ref.get("equals") is True and assertion(ref) is True,
                     "Current target has no affirmative deployed/verified receipt")
        _require(any(link.get("pointer") == refs["artifact_source_sha256"].get("pointer")
                     and definitions[link["source"]]["role"] == "source-freeze"
                     for link in definitions[source_id].get("source_links", []))
                 and any(link.get("pointer") == refs["observer_source_sha256"].get("pointer")
                         and definitions[link["source"]]["role"] == "source-freeze"
                         for link in definitions[source_id].get("source_links", [])),
                 "Current target artifact and observer sources need separate exact freeze links")

    for source in sources:
        binding = source.get("digest_binding")
        if binding is None or source["id"] not in documents:
            continue
        _require(binding.get("algorithm") == "path-nul-sha256-nul", "Unsupported source digest binding")
        files = pointer(documents[source["id"]], binding["files_pointer"])
        expected = pointer(documents[source["id"]], binding["digest_pointer"])
        _require(isinstance(files, dict) and bool(files), "A source digest needs an exact file/hash inventory")
        digest = hashlib.sha256()
        for name, file_hash in sorted(files.items()):
            _require(isinstance(name, str) and "\x00" not in name and isinstance(file_hash, str)
                     and HASH.fullmatch(file_hash) is not None, "Invalid source file/hash inventory")
            digest.update(name.encode("utf-8") + b"\0" + file_hash.encode("ascii") + b"\0")
        _require(digest.hexdigest() == expected, "Source inventory digest mismatch")

    plan_id = state.get("plan_source")
    _require(plan_id in definitions and definitions[plan_id]["role"] == "plan", "Declare the current as-of plan source")
    if plan_id in documents:
        _require(documents[plan_id].get("increment") == increment, "Plan increment differs")
        _ids(documents[plan_id].get("packages", []), ACTIVE_IDS, "Plan formal packages")
        _ids(documents[plan_id].get("optimization_dispositions", []), OPT_IDS, "Plan optimization dispositions")

    scope_id = scope_state.get("source")
    _require(scope_id in documents and definitions[scope_id]["role"] == "scope", "Pinned original scope source is required")
    original_scope = documents[scope_id]
    _ids(original_scope.get("items", []), REGISTERED_IDS, "Original register")
    for status, expected in (("active", ACTIVE_IDS), ("excluded", EXCLUDED_IDS)):
        _require([row["id"] for row in original_scope["items"] if row.get("status") == status] == list(expected),
                 "Original scope classification differs")
    _require(original_scope.get("required_clients") == scope_state["required_clients"], "Client scope differs")
    backlog_id = state.get("backlog_source")
    _require(backlog_id in documents and definitions[backlog_id]["role"] == "backlog", "Pinned original backlog is required")
    backlog = documents[backlog_id]
    _ids(backlog.get("items", []), OPT_IDS, "Original optimization backlog")
    _require(backlog.get("excluded_gap_ids") == list(EXCLUDED_IDS), "Backlog exclusions differ")

    def layer(value: dict, name: str, *, optimization: bool = False) -> None:
        _require(isinstance(value, dict) and value.get("state") in STATES, "Unknown layer state: " + name)
        evidence = value.get("evidence")
        _require(evidence in {"fresh", "reused", "deferred"}, "Layer must distinguish fresh/reused/deferred")
        refs = value.get("refs", [])
        _require(isinstance(refs, list), "Layer refs must be explicit rows")
        if value["state"] in POSITIVE:
            _require(evidence != "deferred" and bool(refs), "Positive layer requires actual pinned evidence")
        if value["state"] == "pending":
            _require(evidence == "deferred", "Pending work is not fresh/reused execution")
        if evidence == "deferred":
            _require(bool(value.get("note")), "Deferred work requires a concrete reason")
        for ref in refs:
            assertion(ref)
        binding = value.get("source_hash_ref")
        if binding is not None:
            _require(isinstance(assertion(binding), str) and HASH.fullmatch(binding["equals"]) is not None,
                     "Source hash evidence must be an exact SHA-256")
            authority = definitions[binding["source"]]
            own_binding = authority.get("digest_binding", {})
            _require((authority["role"] == "source-freeze" and own_binding.get("digest_pointer") == binding["pointer"])
                     or any(link.get("pointer") == binding["pointer"] and not link.get("source_file_sha256")
                            for link in authority.get("source_links", [])),
                     "Source hash must bind a verified source inventory, not an unrelated digest")
        if value["state"] in POSITIVE and (optimization or evidence == "fresh"):
            _require(binding is not None, "Implementation/local results require a source-hash binding")
            _require(any(definitions[ref["source"]]["role"] in EVIDENCE_ROLES for ref in refs),
                     "A title, plan or source scope is not implementation evidence")
        if evidence == "fresh":
            _require(all(definitions[ref["source"]].get("increment") == increment for ref in refs),
                     "Historical evidence cannot be relabelled fresh")
        if name == "accepted":
            _require(value["state"] in {"open", "pending", "awaiting_input", "deferred"},
                     "This scoped projection cannot close formal acceptance")

    baseline = state.get("baseline_layers", {})
    _require(set(baseline) == set(LAYERS), "Baseline must expose all five independent layers")
    for name in LAYERS:
        layer(baseline[name], name)
    facts = state.get("baseline_facts", [])
    _require(isinstance(facts, list) and len({row.get("key") for row in facts}) == len(facts), "Duplicate/malformed baseline facts")
    for fact in facts:
        _require(fact.get("layer") in LAYERS and fact.get("evidence") == "reused", "Baseline facts retain their original execution boundary")
        assertion(fact["ref"])

    packages = state.get("packages", [])
    _ids(packages, ACTIVE_IDS, "Formal packages")
    for row in packages:
        item = next(item for item in original_scope["items"] if item["id"] == row["id"])
        _require(row.get("name") == item["name"] and row.get("priority") == item["priority"], "Formal name/priority drift")
        _require(row.get("formal_state") == "open", "All23 formal packages remain open")
        _require(set(row.get("layers", {})) == set(LAYERS), "Every GAP requires all five layers")
        _require(bool(row.get("remaining")) and isinstance(row.get("company_inputs"), list), "A GAP must retain next work/company input")
        for name in LAYERS:
            layer(row["layers"][name], name)

    optimizations = state.get("optimizations", [])
    _ids(optimizations, OPT_IDS, "Current optimization progress")
    for row, original in zip(optimizations, backlog["items"]):
        for key in ("title", "gaps", "priority", "dependencies"):
            _require(row.get(key) == original.get(key), "Original optimization mapping drift: " + row["id"] + "/" + key)
        _require(set(row.get("layers", {})) == set(LAYERS), "Every optimization requires all five layers")
        _require(row.get("initial_status") == "pending", "171 starts pending, not an invented result")
        _require(row.get("status") in {"pending", "partial", "blocked", "deferred", "failed"}, "No aggregate done/accepted optimization status")
        _require(isinstance(row.get("this_round"), dict) and isinstance(row.get("company_inputs"), list)
                 and bool(row.get("next_work")) and isinstance(row.get("measurement"), dict),
                 "Every optimization needs work/next/input/measurement fields")
        _require(row["measurement"].get("status") in {"not_measured", "pending", "recorded"}, "Unknown measurement state")
        for ref in row["this_round"].get("evidence_refs", []):
            assertion(ref)
        _require(not row["this_round"].get("implemented_scope") or (bool(row["this_round"].get("evidence_refs"))
                 and row["layers"]["code"].get("state") in POSITIVE
                 and any(definitions[ref["source"]]["role"] in EVIDENCE_ROLES for ref in row["this_round"]["evidence_refs"])),
                 "Implemented scope cannot be copied from a plan title")
        if row["status"] == "pending":
            _require(not row["this_round"].get("implemented_scope")
                     and all(row["layers"][name].get("state") not in POSITIVE for name in LAYERS),
                     "Pending optimization cannot claim completed layers")
        for measurement in row["measurement"].get("observations", []):
            assertion(measurement["ref"])
        _require(row["measurement"]["status"] != "recorded" or bool(row["measurement"].get("observations")),
                 "Measured results need exact observation refs")
        for name in LAYERS:
            layer(row["layers"][name], name, optimization=True)

    return {"valid": True, "counts": {"registered": 28, "active": 23, "excluded": 5, "optimizations": 34,
            "formal_open": 23}, "sources": observed, "warnings": warnings,
            "execution": "offline source/ref validation only; no test/build/deploy/acceptance executed"}


def _cell(value: Any) -> str:
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return str(value).replace("\r", " ").replace("\n", " ").replace("|", "&#124;").replace("<", "&lt;").replace(">", "&gt;")


def _link(path: str) -> str:
    relative = os.path.relpath(path, Path(PROJECTION_PATH).parent).replace("\\", "/")
    return "[" + Path(path).name + "](<" + relative + ">)"


def render_markdown(state: dict, report: dict) -> str:
    """Render only validated stored facts; mutable plans never supply results."""
    definitions = {source["id"]: source for source in state["sources"]}
    lines = [MARKER, "# " + str(state["increment"]) + "优化进度与当前状态 / Optimization progress and current state", "",
             "> **状态：" + state["delivery_phase"] + "。计划不是实现，本机通过不是目标启用，目标启用不是正式验收。**",
             "> Source-only/current projection: no automatic promotion from declared plans or a passing aggregate receipt.", "",
             "单一结构化来源：" + _link(STATE_PATH) + "。23个正式包保持open；5项excluded原样保留，34项171初始status均为pending。", "",
             "## 1. 分层事实与历史基线 / Layered facts and retained baseline", "",
             "下表各层按自身精确回执标注fresh/reused；原169历史事实在单独表中保留，不代表当前部署身份。", "",
             "| 层 / Layer | 状态 / State | 证据 / Evidence | 解释 / Boundary |",
             "| --- | --- | --- | --- |"]
    for name in LAYERS:
        item = state["baseline_layers"][name]
        lines.append("| " + " | ".join(_cell(value) for value in (name, item["state"], item["evidence"], item["note"])) + " |")
    target = state.get("current_target")
    if state["increment"] >= 178 and target:
        lines += ["", "### 当前已部署目标 / Current verified deployment", "",
                  "仅采用明确pin的部署与独立核验回执；这是retained观察，不表示本次重新部署。", "",
                  "| 当前字段 / Current field | 精确回执值 / Receipt-bound value |", "| --- | --- |"]
        for key in ("release_id", "manifest_sha256", "configuration_id", "configuration_sha256",
                    "artifact_source_sha256", "observer_source_sha256"):
            lines.append("| " + _cell(key) + " | " + _cell(target[key]) + " |")
        lines += ["", "部署来源：" + _link(definitions[target["source"]]["path"])
                  + "；artifact与observer来源分开，未推得formal/business acceptance。"]
    lines += ["", "### 原169历史事实 / Historical169 facts, not the current target", "",
              "以下baseline facts保持原回执，不用旧release/config覆盖上方当前目标。", "",
              "| 事实 / Fact | 精确历史回执值 / Exact historical value |", "| --- | --- |"]
    for fact in state["baseline_facts"]:
        lines.append("| " + _cell(fact["key"]) + " | " + _cell(fact["ref"]["equals"]) + " |")
    lines += ["", "active/ready只说明已有回执时点；不证明worker持续消费、后续可用性或完整业务签署。八Skill仍draft；249不启broker；未配置cloud/model/TG保持停用；Android延期。", "",
              "## 2. 34项逐项进度 / All optimization items", "",
              "本轮列是声明的待做范围；只有带immutable receipt和source-hash的后续实际记录才能改变结果。测量列是待验证契约，不是已经达到的指标。", "",
              "| ID / 状态 | 优化项 | 本轮所做（声明/实证分开） | 后续 | 公司输入 | 测量 |",
              "| --- | --- | --- | --- | --- | --- |"]
    for row in state["optimizations"]:
        work = row["this_round"]
        planned = ", ".join(work["planned_task_ids"]) or row["plan_disposition"]
        actual = "; ".join(work["implemented_scope"]) or "无本项实际完成回执"
        measurement = row["measurement"]["status"] + ": " + row["measurement"]["required_check"]
        values = (row["id"] + " / " + row["status"], row["title"], "计划: " + planned + "；实证: " + actual,
                  row["next_work"], "; ".join(row["company_inputs"]) or "无新增公司输入；仍需独立正式验收", measurement)
        lines.append("| " + " | ".join(_cell(value) for value in values) + " |")
    lines += ["", "## 3. 23GAP分层 / Formal packages stay open", "",
              "不把子项源码或普通Worker/PG已启用误成整包完成；not_assessed表示尚未在此表逐包聚合覆盖，不能从总通过数推断。", "",
              "| GAP / 名称 | code | local-test | deployed | config | accepted | 仍待完成 |",
              "| --- | --- | --- | --- | --- | --- | --- |"]
    for row in state["packages"]:
        values = [row["id"] + " " + row["name"]]
        values += [row["layers"][name]["state"] + "/" + row["layers"][name]["evidence"] for name in LAYERS]
        values += [row["remaining"]]
        lines.append("| " + " | ".join(_cell(value) for value in values) + " |")
    lines += ["", "excluded（不是通过）: " + ", ".join(state["scope"]["excluded_ids"]) + ".", "",
              "## 4. Immutable refs、as-of与未来结果 / Provenance", "",
              "| Source | 保留策略 | SHA-256（精确bytes） | 本次读取状态 |",
              "| --- | --- | --- | --- |"]
    for source in state["sources"]:
        obs = report["sources"][source["id"]]
        lines.append("| " + _link(source["path"]) + " | " + _cell(source["retention"]) + " | "
                     + _cell(source["sha256"] or "pending / 未pin") + " | " + _cell(obs["state"]) + " |")
    lines += ["", "可变当前计划只保留as-of hash；漂移显示warning并要求显式刷新，不阻断独立结果引用。future文件不存在或未pin时保持pending，不猜测未来receipt schema。", "",
              "169历史文档中的ACL暂停、未部署、旧HTTPS设计是各自as-of记录；当前部署/配置层只采用真实HTTP回执，不更改任何旧receipt。", ""]
    if report["warnings"]:
        lines += ["### 读取提示 / Warnings", ""] + ["- " + _cell(value) for value in report["warnings"]] + [""]
    lines += ["## 5. 受控CLI / Controlled projection", "",
              "仅验证离线JSON/哈希，不运行tests/build/network；render默认只给计划，显式apply还须相同plan hash。唯一可写目标是本页。", "",
              "```text", "python app/scripts/current_state.py validate", "python app/scripts/current_state.py plan",
              "python app/scripts/current_state.py render", "python app/scripts/current_state.py render --apply --expect-plan-sha256 <plan-sha256>", "```", "",
              "不会写README、CHANGELOG、root AGENTS、169历史文档或原receipt；不自动启用服务、不自动重试写业务、不把计划名当实现。", ""]
    return "\n".join(lines)


def plan_projection(state: dict, report: dict, root: Path = ROOT, *, state_sha256: str) -> tuple[dict, str]:
    content = render_markdown(state, report)
    path = controlled_path(root, PROJECTION_PATH)
    _require(not path.exists() or path.is_file(), "Projection destination must be a regular file")
    before = path.read_bytes() if path.exists() else None
    if before is not None:
        _require(before.decode("utf-8").splitlines()[:1] == [MARKER], "Refuse to replace an unowned documentation file")
    after = content.encode("utf-8")
    plan = {"format": 1, "state_path": STATE_PATH, "state_sha256": state_sha256,
            "source_observations": report["sources"], "warnings": report["warnings"],
            "targets": [{"path": PROJECTION_PATH, "expected_sha256": sha256(before) if before is not None else None,
                         "proposed_sha256": sha256(after), "operation": "unchanged" if before == after else "create" if before is None else "update"}],
            "writes_applied": False}
    plan["plan_sha256"] = sha256(canonical(plan))
    return plan, content


def apply_projection(plan: dict, content: str, expected_plan_sha256: str, root: Path = ROOT) -> dict:
    _require(expected_plan_sha256 == plan.get("plan_sha256"), "Projection plan changed; inspect a fresh plan")
    unsigned = {key: value for key, value in plan.items() if key != "plan_sha256"}
    _require(sha256(canonical(unsigned)) == expected_plan_sha256, "Projection plan integrity mismatch")
    _require(plan.get("state_path") == STATE_PATH and len(plan.get("targets", [])) == 1,
             "Projection plan must contain the one controlled target")
    target = plan["targets"][0]
    _require(target.get("path") == PROJECTION_PATH, "Only the owned current projection can be written")
    _require(content.startswith(MARKER + "\n") and sha256(content.encode("utf-8")) == target["proposed_sha256"],
             "Projection content differs from approved plan")
    state, digest = read_json(root, STATE_PATH)
    _require(digest == plan["state_sha256"], "Current-state changed after projection planning")
    report = validate_state(state, root)
    _require(report["sources"] == plan["source_observations"], "Evidence changed after projection planning")
    _require(render_markdown(state, report) == content, "Projection must be regenerated from the validated current state")
    path = controlled_path(root, PROJECTION_PATH)
    before = sha256(path.read_bytes()) if path.is_file() else None
    _require(before == target["expected_sha256"], "Projection destination changed after planning")
    if target["operation"] == "unchanged":
        return {"writes_applied": False, "path": PROJECTION_PATH, "sha256": target["proposed_sha256"], "state": "unchanged"}
    _require(path.parent.is_dir(), "Controlled delivery directory must already exist")
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".current-state-", suffix=".tmp", delete=False) as handle:
            temporary = Path(handle.name)
            handle.write(content.encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())
        # Recheck the controlled destination immediately before the atomic replace.
        controlled_path(root, PROJECTION_PATH)
        _require((sha256(path.read_bytes()) if path.is_file() else None) == target["expected_sha256"],
                 "Projection destination changed during apply")
        os.replace(temporary, path)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return {"writes_applied": True, "path": PROJECTION_PATH, "sha256": target["proposed_sha256"], "state": "rendered"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("validate", "plan", "render"))
    parser.add_argument("--apply", action="store_true", help="Only render may apply its approved plan")
    parser.add_argument("--expect-plan-sha256")
    args = parser.parse_args(argv)
    try:
        _require(args.command == "render" or not args.apply and args.expect_plan_sha256 is None,
                 "Only render accepts apply/expected-plan flags")
        _require(not args.apply or bool(args.expect_plan_sha256), "Explicit apply requires the reviewed plan SHA-256")
        state, digest = read_json(ROOT, STATE_PATH)
        report = validate_state(state, ROOT)
        if args.command == "validate":
            result = report
        else:
            plan, content = plan_projection(state, report, ROOT, state_sha256=digest)
            result = apply_projection(plan, content, args.expect_plan_sha256, ROOT) if args.apply else plan
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (StateError, OSError, KeyError, TypeError, AttributeError) as exc:
        print(json.dumps({"valid": False, "error": str(exc), "writes_applied": False}, ensure_ascii=False), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
