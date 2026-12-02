"""Pinned public JSON history; read-only, stdlib-only, no discovery or promotion.

CLI: python -B app/scripts/evidence_history.py --root REPO --request
     docs/quality/evidence/history-request.json --format json|markdown
Request: {"format":1,"sources":[{"path":"docs/quality/evidence/receipt.json",
  "sha256":"<expected lowercase SHA256>","facts":[{"kind":"schema",
  "label":"rc.9","pointer":"/schema","equals":129}]}]}

Only explicitly declared public documents in PUBLIC_PREFIXES are admissible.
`equals` is optional; when supplied it must match the typed JSON value exactly.
Kinds are declaration scopes, not inferred execution or acceptance. Tag-object
availability must be a fact in a declared document, never a Git lookup. Missing
local files are unavailable_local, not evidence about remote existence. Future
attempt manifests are ordinary explicit JSON sources; no producer is imported.
"""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

KINDS = ("freeze", "packagingincrement", "businessincrement", "schema", "APK",
         "failure", "fresh", "reused", "deferred")
PUBLIC_PREFIXES = ("docs/quality/evidence/", "docs/development/", "docs/delivery/",
                   "docs/releases/", "app/scripts/fixtures/evidence-history/")
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 16 * 1024 * 1024
MAX_OUTPUT = 8 * 1024 * 1024
MAX_SOURCES, MAX_FACTS, MAX_DEPTH, MAX_NODES = 64, 1024, 48, 100000
WINDOWS = sys.platform == "win32"
SHA = re.compile(r"[0-9a-f]{64}\Z")
PRIVATE = re.compile(r"(?:^|[-_.])(private(?:credentials?)?|credentials?|secrets?|localtools?|local|tools)(?:[-_.]|$)", re.I)


class HistoryError(ValueError):
    """A fixed code only: never include a path, input value or raw exception."""


def require(condition, code):
    if not condition:
        raise HistoryError(code)


def encoded(value):
    text = json.dumps(value, ensure_ascii=True, allow_nan=False, sort_keys=True, separators=(",", ":"))
    return text.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")


def parse_json(raw):
    require(len(raw) <= MAX_FILE, "file_too_large")

    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate_key")
            result[key] = value
        return result

    def constant(_):
        raise HistoryError("invalid_json")

    try:
        value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=pairs, parse_constant=constant)
        pending, count = [(value, 0)], 0
        while pending:
            node, depth = pending.pop()
            count += 1
            require(depth <= MAX_DEPTH and count <= MAX_NODES, "json_bounds")
            if isinstance(node, dict):
                pending.extend((child, depth + 1) for child in node.values())
            elif isinstance(node, list):
                pending.extend((child, depth + 1) for child in node)
            elif isinstance(node, float):
                require(math.isfinite(node), "invalid_json")
        return value
    except (UnicodeError, ValueError, RecursionError) as error:
        if isinstance(error, HistoryError):
            raise
        raise HistoryError("invalid_json") from None


def public_path(name):
    require(isinstance(name, str) and len(name) <= 512, "invalid_path")
    parts = name.split("/")
    require(name.startswith(PUBLIC_PREFIXES) and name.endswith(".json"), "path_not_public")
    for part in parts:
        require(bool(re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", part)) and
                part not in (".", "..") and not part.endswith(".") and len(part) <= 160, "invalid_path")
        require(not PRIVATE.search(part) and part.lower() not in ("node_modules", "__pycache__"), "path_not_public")
        require(not re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", part.split(".")[0], re.I), "invalid_path")
    return parts


def ordinary(info):
    require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, "st_file_attributes", 0) & 0x400), "link_refused")


def checked_file(root, name):
    parts = public_path(name)
    for parent in reversed((root, *root.parents)):
        info = parent.lstat()
        ordinary(info)
        require(stat.S_ISDIR(info.st_mode), "invalid_root")
    target = root
    for index, part in enumerate(parts):
        target = target / part
        info = target.lstat()
        ordinary(info)
        require(stat.S_ISREG(info.st_mode) if index == len(parts) - 1 else stat.S_ISDIR(info.st_mode), "not_regular")
    return target, info


def identity(info):
    """Full same-API stamp: path and handle retain their own exact ctime."""
    stamp = info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns
    if WINDOWS:
        birth = getattr(info, "st_birthtime_ns", None)
        require(type(birth) is int, "identity_unavailable")
        stamp += (birth,)
    return stamp


def cross_identity(info):
    # Windows lstat ctime is creation; fstat ctime is change. Do not compare them.
    stamp = identity(info)
    return stamp[:4] + stamp[5:] if WINDOWS else stamp


def read_bytes(root, name, optional=False):
    """Bounded read, rejecting every existing symlink/reparse ancestor and leaf."""
    located = False
    try:
        target, before = checked_file(root, name)
        located = True
        require(before.st_size <= MAX_FILE, "file_too_large")
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
        fd = os.open(target, flags)
        try:
            opened = os.fstat(fd)
            require(stat.S_ISREG(opened.st_mode) and cross_identity(opened) == cross_identity(before), "source_changed")
            chunks, size = [], 0
            while True:
                block = os.read(fd, min(65536, MAX_FILE + 1 - size))
                if not block:
                    break
                chunks.append(block)
                size += len(block)
                require(size <= MAX_FILE, "file_too_large")
            require(identity(os.fstat(fd)) == identity(opened), "source_changed")
            require(identity(checked_file(root, name)[1]) == identity(before), "source_changed")
            return b"".join(chunks)
        finally:
            os.close(fd)
    except FileNotFoundError:
        require(not located, "source_changed")
        if optional:
            return None
        raise HistoryError("request_unavailable_local") from None
    except OSError:
        raise HistoryError("local_read_refused") from None


def pointer_tokens(pointer):
    require(isinstance(pointer, str) and len(pointer) <= 1024 and
            (not pointer or pointer.startswith("/")) and not re.search(r"~(?:[^01]|$)", pointer), "invalid_pointer")
    tokens = [part.replace("~1", "/").replace("~0", "~") for part in pointer.split("/")[1:]]
    require(len(tokens) <= MAX_DEPTH, "invalid_pointer")
    return tokens


def pointed(document, pointer):
    value = document
    for token in pointer_tokens(pointer):
        if isinstance(value, dict):
            require(token in value, "pointer_mismatch")
            value = value[token]
        elif isinstance(value, list):
            require(bool(re.fullmatch(r"0|[1-9][0-9]*", token)) and len(token) <= 10 and int(token) < len(value), "pointer_mismatch")
            value = value[int(token)]
        else:
            raise HistoryError("pointer_mismatch")
    return value


def declarations(request):
    require(isinstance(request, dict) and set(request) == {"format", "sources"} and
            type(request["format"]) is int and request["format"] == 1, "invalid_request")
    sources = request["sources"]
    require(isinstance(sources, list) and 0 < len(sources) <= MAX_SOURCES, "source_bounds")
    count = 0
    for source in sources:
        require(isinstance(source, dict) and set(source) == {"path", "sha256", "facts"}, "invalid_source")
        public_path(source["path"])
        require(isinstance(source["sha256"], str) and bool(SHA.fullmatch(source["sha256"])), "invalid_sha256")
        facts = source["facts"]
        require(isinstance(facts, list) and 0 < len(facts) <= MAX_FACTS, "fact_bounds")
        count += len(facts)
        require(count <= MAX_FACTS, "fact_bounds")
        for fact in facts:
            require(isinstance(fact, dict) and {"kind", "label", "pointer"} <= set(fact) <=
                    {"kind", "label", "pointer", "equals"}, "invalid_fact")
            require(fact["kind"] in KINDS and isinstance(fact["label"], str) and 0 < len(fact["label"]) <= 200, "invalid_fact")
            pointer_tokens(fact["pointer"])
    return sources


def build_history(root, request_path):
    """No scanning, subprocesses, network, writes, precedence or inferred facts."""
    root_text = os.fspath(root)
    require(isinstance(root_text, str) and not root_text.startswith(("//", "\\\\")) and "\0" not in root_text and
            ".." not in Path(root_text).parts, "invalid_root")
    root = Path(os.path.abspath(root_text))
    raw = read_bytes(root, request_path)
    sources = declarations(parse_json(raw))
    snapshots, total = {request_path: raw}, len(raw)
    facts = {kind: [] for kind in KINDS}
    for source in sources:
        path, expected = source["path"], source["sha256"]
        if path not in snapshots:
            snapshots[path] = read_bytes(root, path, optional=True)
            total += len(snapshots[path]) if snapshots[path] is not None else 0
            require(total <= MAX_TOTAL, "total_bytes_exceeded")
        data = snapshots[path]
        actual = hashlib.sha256(data).hexdigest() if data is not None else None
        require(data is None or actual == expected, "sha256_mismatch")
        document = parse_json(data) if data is not None else None
        for declaration in source["facts"]:
            kind, pointer = declaration["kind"], declaration["pointer"]
            row = {"kind": kind, "label": declaration["label"], "source_file": path,
                   "source_sha256": actual, "expected_sha256": expected, "json_pointer": pointer,
                   "status": "recorded" if data is not None else "unavailable_local"}
            if data is not None:
                value = pointed(document, pointer)
                require(len(encoded(value)) <= 65536, "fact_value_too_large")
                require("equals" not in declaration or encoded(value) == encoded(declaration["equals"]), "value_mismatch")
                row["value"] = value
            facts[kind].append(row)
    conflicts = []
    for kind, rows in facts.items():
        labels = {}
        for row in rows:
            if row["status"] == "recorded":
                labels.setdefault(row["label"], set()).add(encoded(row["value"]))
        conflicts.extend({"kind": kind, "label": label} for label, values in labels.items() if len(values) > 1)
    # Verify the same bytes again before publishing anything, including absence.
    for path, before in snapshots.items():
        require(read_bytes(root, path, optional=True) == before, "source_changed")
    result = {"format": 1, "read_only": True, "promotion": "none", "remote_availability": "not_assessed",
              "request_file": request_path, "request_sha256": hashlib.sha256(raw).hexdigest(),
              "input_bytes_unchanged": True, "facts": facts, "conflicts": conflicts}
    require(len(encoded(result)) <= MAX_OUTPUT, "output_too_large")
    return result


def markdown(result):
    def cell(value):
        # Encode punctuation too: neither HTML nor Markdown directives/links execute.
        return "".join(char if char.isalnum() else "&#%d;" % ord(char) for char in encoded(value))

    lines = ["# Explicit evidence history", "", "Read-only; no current-state promotion; remote availability not assessed.",
             "", "Request: " + cell(result["request_file"]), "SHA256: " + result["request_sha256"]]
    for kind, rows in result["facts"].items():
        lines += ["", "## " + kind, "", "| Label | Status | Value | Source file | File SHA256 | Expected SHA256 | JSON pointer |",
                  "| --- | --- | --- | --- | --- | --- | --- |"]
        for row in rows:
            values = [row["label"], row["status"], row.get("value", "unavailable_local (no value inferred)"),
                      row["source_file"], row["source_sha256"], row["expected_sha256"], row["json_pointer"]]
            lines.append("| " + " | ".join(cell(value) for value in values) + " |")
    lines += ["", "## Parallel conflicts (no winner)", cell(result["conflicts"])]
    output = "\n".join(lines) + "\n"
    require(len(output) <= MAX_OUTPUT, "output_too_large")
    return output


class Parser(argparse.ArgumentParser):
    def error(self, _message):
        raise HistoryError("invalid_arguments")


def main(argv=None):
    try:
        parser = Parser(description=__doc__, allow_abbrev=False)
        parser.add_argument("--root", required=True)
        parser.add_argument("--request", required=True)
        parser.add_argument("--format", choices=("json", "markdown"), default="json")
        args = parser.parse_args(argv)
        result = build_history(args.root, args.request)
        output = encoded(result) + "\n" if args.format == "json" else markdown(result)
        sys.stdout.write(output)
        return 0
    except HistoryError as error:
        sys.stderr.write(encoded({"status": "rejected", "error": str(error)}) + "\n")
    except (OSError, ValueError, TypeError, RecursionError, OverflowError):
        sys.stderr.write('{"error":"invalid_local_input","status":"rejected"}\n')
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
