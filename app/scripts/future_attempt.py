"""Explicit, local-only future source attempts; increment 174 still uses its ZIP producer.

Seal requires --future-opt-in, increment >=175, an explicit complete source-files list
(or the pinned plan's top-level source_files), and pinned plan/runner in that list.
Native source/store/target roots are never serialized. Only relative source paths,
sizes and hashes enter the strict manifest. No scanning, inheritance, GC or execution.
Store and restore destinations must be exclusively owned, outside any checkout;
this is not a sandbox against an administrator concurrently replacing directories.
Failed attempts retain their claim/objects/pending bytes; use a new attempt, not repair.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys
import unicodedata

FORMAT = "future-attempt-v1"
STORE_MARKER = b'{"format":"future-attempt-store-v1"}\n'
MAX_FILES, MAX_FILE_BYTES, MAX_TOTAL_BYTES = 10000, 64 * 1024**2, 1024**3
MAX_MANIFEST_BYTES = 16 * 1024**2
CHECKOUT = Path(__file__).absolute().parents[2]
WINDOWS = os.name == "nt"
PRIVATE = {".git", ".local", ".tools", "node_modules", ".venv", "venv",
           "__pycache__", ".ssh", ".aws", ".azure", ".gnupg", "credentials",
           "credential", "secrets", "targetprivate", "target-private"}
RESERVED = re.compile(r"(?:con|prn|aux|nul|clock\$|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)", re.I)


def _require(ok, message):
    if not ok:
        raise ValueError(message)


def _key(value):
    return unicodedata.normalize("NFKC", value).casefold()


def _part(value, private=False):
    _require(isinstance(value, str) and 0 < len(value.encode("utf-8")) <= 240, "invalid path component")
    _require(value not in {".", ".."} and value[-1] not in " ."
             and not any(c in '\\/:*?"<>|' or unicodedata.category(c).startswith("C") for c in value)
             and unicodedata.normalize("NFC", value) == value and not RESERVED.match(_key(value)),
             "unsafe or reserved path component")
    if private:
        lower = _key(value)
        _require(lower not in PRIVATE and not lower.startswith(".env")
                 and not re.match(r"(?:credentials?|secrets?|target[-_]?private)(?:[._-]|$)", lower)
                 and not lower.startswith(("id_rsa", "id_ed25519"))
                 and not lower.endswith((".pem", ".key", ".p12", ".pfx", ".kdbx")), "private source path refused")


def _relative(value):
    _require(isinstance(value, str) and 0 < len(value.encode("utf-8")) <= 1024, "invalid relative path")
    for part in value.split("/"):
        _part(part, private=True)
    return value


def _names(values):
    _require(type(values) is list and 0 < len(values) <= MAX_FILES, "empty or excessive source file list")
    names = [_relative(n) for n in values]
    _require(len(set(names)) == len(names), "duplicate source path")
    aliases, files = {}, set(names)
    for name in names:
        parts = name.split("/")
        for length in range(1, len(parts) + 1):
            prefix = "/".join(parts[:length])
            key = _key(prefix)
            _require(key not in aliases or aliases[key] == prefix, "case or Unicode path alias")
            _require(length == len(parts) or prefix not in files, "file/directory path conflict")
            aliases[key] = prefix
    return sorted(names)


def _native(value):
    raw = os.fspath(value)
    _require(not raw.startswith(("\\\\", "//")), "UNC root refused")
    original = Path(raw)
    _require(".." not in original.parts and (not original.drive or original.is_absolute()), "ambiguous native root")
    path = original.absolute()
    _require(not path.drive or re.fullmatch(r"[A-Za-z]:", path.drive), "unsafe native drive")
    for part in path.parts[1:]:
        _part(part, private=True)
    return path


def _guard(path, missing=False):
    """Check every ancestor without resolve(): reject links, reparse points and aliases."""
    current = Path(path.anchor)
    for index, part in enumerate(path.parts[1:]):
        _part(part)
        matches = [p.name for p in current.iterdir() if _key(p.name) == _key(part)]
        _require(not matches or matches == [part], "filesystem path alias")
        current /= part
        try:
            info = current.lstat()
        except FileNotFoundError:
            if missing and index == len(path.parts) - 2:
                return None
            raise
        _require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, "st_file_attributes", 0) & 0x400),
                 "symlink or junction refused")
        if current != path:
            _require(stat.S_ISDIR(info.st_mode), "non-directory ancestor")
    return path.lstat()


def _stamp(info):
    fields = info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns
    return fields + ((getattr(info, "st_birthtime_ns", None),) if WINDOWS else ())


def _same_file(left, right):
    if not WINDOWS:
        return _stamp(left) == _stamp(right)
    # Windows path ctime is creation; handle ctime is change. Keep each API
    # stable across its own before/after reads; bind the APIs by common fields.
    _require(getattr(left, "st_birthtime_ns", None) is not None
             and getattr(right, "st_birthtime_ns", None) is not None, "Windows birthtime unavailable")
    return _stamp(left)[:4] + (left.st_birthtime_ns,) == _stamp(right)[:4] + (right.st_birthtime_ns,)


def _read(path, bound=MAX_FILE_BYTES):
    before = _guard(path)
    _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_size <= bound,
             "non-regular, linked or oversized file")
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0))
    with os.fdopen(descriptor, "rb") as handle:
        opened = os.fstat(handle.fileno())
        _require(stat.S_ISREG(opened.st_mode) and opened.st_nlink == 1
                 and _same_file(opened, before), "file changed before read")
        data = handle.read(bound + 1)
        _require(len(data) <= bound and _stamp(os.fstat(handle.fileno())) == _stamp(opened), "file changed during read")
    _require(_stamp(_guard(path)) == _stamp(before), "file changed after read")
    return data, _stamp(before)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _hash(value):
    _require(isinstance(value, str) and re.fullmatch("[0-9a-f]{64}", value), "SHA256 must be fixed lowercase hex")
    return value


def _identity(increment, attempt):
    _require(type(increment) is int and 175 <= increment <= 999999999, "future increments >=175 only")
    _require(isinstance(attempt, str) and re.fullmatch("[a-z0-9][a-z0-9-]{0,47}", attempt), "invalid or empty attempt")
    return f"{increment}-{attempt}"


def _canonical(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")


def _json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            _require(key not in result, "duplicate JSON key")
            result[key] = value
        return result

    def noninteger(_):
        raise ValueError("non-integer/nonfinite JSON number refused")

    return json.loads(data.decode("utf-8"), object_pairs_hook=pairs, parse_constant=noninteger, parse_float=noninteger)


def source_digest(rows):
    """Existing wave algorithm: sorted UTF8(path)+NUL+ASCII(sha256)+NUL."""
    digest = hashlib.sha256()
    for row in sorted(rows, key=lambda r: r["path"]):
        digest.update(row["path"].encode("utf-8") + b"\0" + row["sha256"].encode("ascii") + b"\0")
    return digest.hexdigest()


def _collect(root, names):
    rows, stamps, total = [], [], 0
    _require(stat.S_ISDIR(_guard(root).st_mode), "source root must be a directory")
    for name in names:
        data, stamp = _read(root.joinpath(*name.split("/")), MAX_FILE_BYTES)
        total += len(data)
        _require(total <= MAX_TOTAL_BYTES, "total source byte bound exceeded")
        rows.append({"path": name, "bytes": len(data), "sha256": _sha(data)})
        stamps.append(stamp)
    return rows, stamps


def _outside_checkout(path):
    _require(path != Path(path.anchor) and path != Path.home().absolute(), "dangerous root refused")
    for parent in (path, *path.parents):
        _require(parent != CHECKOUT and not os.path.lexists(parent / ".git"), "destination inside existing checkout refused")


def _write_new(path, data):
    _guard(path, missing=True)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0)
                         | getattr(os, "O_NOFOLLOW", 0), 0o600)
    with os.fdopen(descriptor, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _sync_directory(path):
    if os.name != "nt":  # Windows stdlib cannot open directories for fsync.
        descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
        try:
            os.fsync(descriptor)
        finally:
            os.close(descriptor)


def _store(value, create=False):
    path = _native(value)
    _outside_checkout(path)
    if create and not os.path.lexists(path):
        _guard(path.parent)
        path.mkdir(mode=0o700)
    _require(stat.S_ISDIR(_guard(path).st_mode), "store must be a directory")
    entries = {p.name for p in path.iterdir()}
    _require(entries <= {"store.json", "objects", "manifests"}, "store must be exclusively dedicated")
    if "store.json" not in entries:
        _require(create and not entries, "unrecognized store refused")
        _write_new(path / "store.json", STORE_MARKER)
    _require(_read(path / "store.json", len(STORE_MARKER))[0] == STORE_MARKER, "invalid store marker")
    for name in ("objects", "manifests"):
        directory = path / name
        if create and not os.path.lexists(directory):
            directory.mkdir(mode=0o700)
        _require(stat.S_ISDIR(_guard(directory).st_mode), "invalid store directory")
    return path


def _objects(store, rows):
    for row in rows:
        data, _ = _read(store / "objects" / row["sha256"], MAX_FILE_BYTES)
        _require(len(data) == row["bytes"] and _sha(data) == row["sha256"], "object missing or tampered")


def _publish(path, data, before_commit):
    """Fsynced pending bytes, then atomic no-replace hard-link publication."""
    pending = path.with_suffix(".pending")
    _write_new(pending, data)
    _require(_read(pending, MAX_MANIFEST_BYTES)[0] == data, "pending manifest drift")
    before_commit()  # Re-read the complete source after pending bytes are durable.
    identity = _stamp(pending.lstat())[:2]
    try:
        _guard(path, missing=True)
        os.link(pending, path)  # Both paths were guarded; portable no-replace commit.
        pending.unlink()
        _sync_directory(path.parent)
    except BaseException:
        if os.path.lexists(path) and _stamp(path.lstat())[:2] == identity:
            path.unlink()  # Only undo our own just-published link, never older evidence.
        raise


def seal(source_root, store, increment, attempt, source_files=None, *, plan, plan_sha256, runner, runner_sha256, future_opt_in=False):
    """Seal only the explicit full allowlist; missing source_files uses pinned plan.source_files."""
    _require(future_opt_in is True, "explicit future opt-in required; 174 ZIP producer unchanged")
    identity = _identity(increment, attempt)
    root = _native(source_root)
    pins = {"plan": {"path": _relative(plan), "sha256": _hash(plan_sha256)},
            "runner": {"path": _relative(runner), "sha256": _hash(runner_sha256)}}
    plan_data = None
    for kind, pin in pins.items():
        data, _ = _read(root.joinpath(*pin["path"].split("/")), MAX_FILE_BYTES)
        _require(_sha(data) == pin["sha256"], kind + " pin mismatch")
        if kind == "plan":
            plan_data = data
    if source_files is None:
        declared = _json(plan_data)
        _require(type(declared) is dict and "source_files" in declared, "pinned plan needs explicit source_files")
        source_files = declared["source_files"]
    names = _names(source_files)
    _require(all(p["path"] in names for p in pins.values()), "complete allowlist must include plan and runner")
    rows, stamps = _collect(root, names)
    by_path = {row["path"]: row for row in rows}
    _require(all(by_path[p["path"]]["sha256"] == p["sha256"] for p in pins.values()), "pin drift")
    destination = _native(store)
    _require(root != destination and root not in destination.parents and destination not in root.parents, "store/source overlap refused")
    destination = _store(destination, create=True)
    _write_new(destination / "manifests" / (identity + ".claim"), b"claimed; never reuse an attempt\n")
    for row, stamp in zip(rows, stamps):
        data, now = _read(root.joinpath(*row["path"].split("/")), MAX_FILE_BYTES)
        _require(now == stamp and len(data) == row["bytes"] and _sha(data) == row["sha256"], "source drift")
        object_path = destination / "objects" / row["sha256"]
        if not os.path.lexists(object_path):
            _write_new(object_path, data)
        _objects(destination, [row])  # Existing objects are never trusted or overwritten.
    _require(_collect(root, names) == (rows, stamps), "source drift before manifest publication")
    _objects(destination, rows)
    _sync_directory(destination / "objects")
    _sync_directory(destination)
    manifest = {"format": FORMAT, "increment": increment, "attempt": attempt, **pins,
                "source_files": rows, "source_sha256": source_digest(rows)}
    data = _canonical(manifest)
    _require(len(data) <= MAX_MANIFEST_BYTES, "manifest byte bound exceeded")
    receipt = {"status": "sealed", "manifest_sha256": _sha(data), "source_sha256": manifest["source_sha256"],
               "increment": increment, "attempt": attempt, "files": len(rows)}
    _publish(destination / "manifests" / (identity + ".json"), data,
             lambda: _require(_collect(root, names) == (rows, stamps), "source drift at commit"))
    return receipt


def verify(store, increment, attempt, manifest_sha256):
    """Read-only, pinned canonical manifest and all raw-byte objects; never network/exec."""
    identity = _identity(increment, attempt)
    _hash(manifest_sha256)
    destination = _store(store)
    data, _ = _read(destination / "manifests" / (identity + ".json"), MAX_MANIFEST_BYTES)
    _require(_sha(data) == manifest_sha256, "manifest SHA256 mismatch")
    manifest = _json(data)
    fields = {"format", "increment", "attempt", "plan", "runner", "source_files", "source_sha256"}
    _require(type(manifest) is dict and set(manifest) == fields and _canonical(manifest) == data, "noncanonical or unknown manifest fields")
    _require(manifest["format"] == FORMAT and type(manifest["increment"]) is int
             and manifest["increment"] == increment and manifest["attempt"] == attempt, "manifest identity mismatch")
    rows = manifest["source_files"]
    _require(type(rows) is list and 0 < len(rows) <= MAX_FILES, "empty or excessive manifest")
    total = 0
    for row in rows:
        _require(type(row) is dict and set(row) == {"path", "bytes", "sha256"}, "invalid source entry")
        _relative(row["path"])
        _hash(row["sha256"])
        _require(type(row["bytes"]) is int and 0 <= row["bytes"] <= MAX_FILE_BYTES, "invalid source byte bound")
        total += row["bytes"]
    _require(total <= MAX_TOTAL_BYTES and [r["path"] for r in rows] == _names([r["path"] for r in rows]), "unsorted or over-bound manifest")
    by_path = {r["path"]: r for r in rows}
    for kind in ("plan", "runner"):
        pin = manifest[kind]
        _require(type(pin) is dict and set(pin) == {"path", "sha256"}, "invalid manifest pin")
        _relative(pin["path"])
        _hash(pin["sha256"])
        _require(pin["path"] in by_path and by_path[pin["path"]]["sha256"] == pin["sha256"], "unbound manifest pin")
    _require(_hash(manifest["source_sha256"]) == source_digest(rows), "full source digest mismatch")
    _objects(destination, rows)
    return manifest


class RestoreError(RuntimeError):
    """A newly created destination was retained after a failed/interrupted restore."""


def restore(store, increment, attempt, manifest_sha256, target):
    manifest = verify(store, increment, attempt, manifest_sha256)  # All objects before mkdir.
    destination, output = _store(store), _native(target)
    _outside_checkout(output)
    _require(output != destination and output not in destination.parents and destination not in output.parents, "restore/store overlap refused")
    _guard(output, missing=True)
    _require(not os.path.lexists(output), "restore target must not exist")
    output.mkdir(mode=0o700)
    try:
        for row in manifest["source_files"]:
            data, _ = _read(destination / "objects" / row["sha256"], MAX_FILE_BYTES)
            _require(len(data) == row["bytes"] and _sha(data) == row["sha256"], "object drift during restore")
            path = output.joinpath(*row["path"].split("/"))
            for directory in reversed(path.parents):
                if output in directory.parents and not os.path.lexists(directory):
                    directory.mkdir(mode=0o700)
            _write_new(path, data)
            _require(_read(path, MAX_FILE_BYTES)[0] == data, "restored file mismatch")
        rows, _ = _collect(output, [r["path"] for r in manifest["source_files"]])
        _require(rows == manifest["source_files"] and source_digest(rows) == manifest["source_sha256"], "restored full digest mismatch")
    except BaseException as error:
        raise RestoreError("restore_failed_partial: new target retained; do not overwrite or execute it") from error
    return {"status": "restored", "manifest_sha256": manifest_sha256, "source_sha256": manifest["source_sha256"], "files": len(rows)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for command in ("seal", "verify", "restore"):
        sub = commands.add_parser(command)
        sub.add_argument("--store", required=True, help="dedicated checkout-external native directory")
        sub.add_argument("--increment", required=True, type=int)
        sub.add_argument("--attempt", required=True)
        if command == "seal":
            sub.add_argument("--future-opt-in", action="store_true")
            sub.add_argument("--source-root", required=True)
            sub.add_argument("--source-files", nargs="+", help="complete POSIX relative allowlist; otherwise pinned plan.source_files")
            for pin in ("plan", "runner"):
                sub.add_argument("--" + pin, required=True, help="POSIX relative source file")
                sub.add_argument("--" + pin + "-sha256", required=True)
        else:
            sub.add_argument("--manifest-sha256", required=True)
        if command == "restore":
            sub.add_argument("--target", required=True, help="nonexistent synthetic directory outside checkouts")
    args = vars(parser.parse_args(argv))
    command = args.pop("command")
    try:
        if command == "seal":
            result = seal(**args)
        elif command == "restore":
            result = restore(**args)
        else:
            manifest = verify(**args)
            result = {"status": "verified", "manifest_sha256": args["manifest_sha256"],
                      "source_sha256": manifest["source_sha256"], "files": len(manifest["source_files"])}
        print(json.dumps(result, sort_keys=True, ensure_ascii=False))
        return 0
    except (OSError, ValueError, RecursionError, RestoreError) as error:
        print(json.dumps({"status": "failed_partial" if isinstance(error, RestoreError) else "refused",
                          "reason": "retained_new_target" if isinstance(error, RestoreError) else "invalid_or_changed_local_input"}), file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('{"status":"interrupted","success":false}', file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
