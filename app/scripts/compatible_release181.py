"""Explicit 181 compatibility assembly: reuse exact 180 outputs and four current177 units.

Never compiles, installs helpers, changes the normal producer, or rewrites an
input archive. All input pins and the complete source wave must already exist.
The current177 manifest is authoritative for its original172 unit bytes; no172
package root or current generator supplies those four units.
"""
import argparse
from pathlib import Path
import re
import stat
import sys

import build_production_release as production
from bundle import ReleaseError, canonical, digest, file_sha, inventory, read_json, require, verify_tree, write_archive
from component_receipts import (COMPONENTS, RECEIPT, checked_sources, current_bindings,
                                load_reusable, no_links, seal_components, sealed_receipt)

ROOT, APP = production.ROOT, production.APP
PRIOR_MANIFEST = "4160aff2d7c48168c64d0cc3c429755feb23d41580ff10b8fbc3abd2a02af3a5"
LEGACY_MANIFEST = "cd0058a1f2acbd84cfb6e0ca03da98f88ec6e7b229299fbd452380e80e27a8aa"
SELECTED_UNITS = tuple("systemd/copypaste-release-" + name + ".service" for name in
                       ("api", "notification", "subscription", "report-export"))
ADDED_SOURCES = ("app/scripts/compatible_release181.py", "app/scripts/test_compatible_release181.py",
                 "app/scripts/owned_deploy181.py", "app/scripts/test_owned_deploy181.py",
                 "app/scripts/verify_owned_deploy181.py", "app/scripts/test_verify_owned_deploy181.py",
                 "docs/development/181-batch-code-plan.json")
COMPATIBILITY = "metadata/unit-compatibility181.json"
HELPER_POLICY = {"installed_helpers": "preserved-not-installed", "packaged_release_tools": "exact180-unchanged",
                 "legacy_release_tools": "not-selected", "ordinary_unit_generator": "unchanged"}


def real_path(path):
    path = no_links(path)
    for candidate in (path, *path.parents):
        if candidate.exists():
            require(not getattr(candidate.lstat(), "st_file_attributes", 0) & 0x400,
                    "Reparse or linked assembly path refused.")
    return path.resolve()


def regular(path, limit=128 << 20):
    path = real_path(path)
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and info.st_size <= limit,
            "Assembly input is missing, linked, special or oversized.")
    return path


def pinned_json(path, expected=None):
    raw = regular(path, 16 << 20).read_bytes()
    if expected is not None:
        require(isinstance(expected, str) and re.fullmatch(r"[a-f0-9]{64}", expected)
                and digest(raw) == expected, "Explicit assembly input digest differs.")
    value = read_json(raw)
    require(canonical(value) == raw, "Assembly input must use canonical JSON.")
    return value


def package_snapshot(package, manifest_sha):
    package = real_path(package)
    regular(package / "release.json", 8 << 20)
    manifest = verify_tree(package, manifest_sha)
    physical = []
    for path in sorted(package.rglob("*")):
        real_path(path)
        if path.is_dir():
            continue
        regular(path)
        require(path.suffix.lower() not in {".key", ".pem", ".pfx", ".jks", ".keystore"}
                and path.name not in {"id_rsa", "id_ed25519", "credentials.json"}, "Private assembly member refused.")
        info = path.stat()
        physical.append((path.relative_to(package).as_posix(), info.st_mode, info.st_size, info.st_mtime_ns))
    return manifest, physical


def selected_sources(prior_sources):
    require(production.inputs() == prior_sources, "Production sources differ from the exact 180 build.")
    rows = list(prior_sources)
    for name in ADDED_SOURCES:
        path = regular(ROOT / name)
        rows.append({"path": name, "bytes": path.stat().st_size, "sha256": file_sha(path)})
    return checked_sources(sorted(rows, key=lambda row: row["path"]))


def load_inputs(prior, build_sha, legacy, legacy_sha):
    prior, legacy = real_path(prior), real_path(legacy)
    require(prior.is_dir() and legacy.is_dir() and prior != legacy, "Explicit independent input directories required.")
    require(isinstance(build_sha, str) and re.fullmatch(r"[a-f0-9]{64}", build_sha),
            "An explicit prior build JSON digest is required.")
    build = pinned_json(prior / "build.json", build_sha)
    require(isinstance(build, dict) and build.get("passed") is True and build.get("profile") == "linux-amd64"
            and build.get("manifest_sha256") == PRIOR_MANIFEST and build.get("migrations") == 137
            and build.get("all_skills_remain_draft") is True,
            "Only the exact successful 180 Linux package may be assembled.")
    require(legacy_sha == LEGACY_MANIFEST, "Only the exact selected 177 legacy manifest is allowed.")
    source = checked_sources(build.get("source_files"))
    require(pinned_json(prior / "source-before.json") == source, "Prior source-before inventory differs.")
    manifest, physical = package_snapshot(prior / "package", PRIOR_MANIFEST)
    require(isinstance(build.get("component_receipt_sha256"), str), "Pinned component receipt hash required.")
    old = pinned_json(prior / RECEIPT, build["component_receipt_sha256"])
    require(isinstance(old, dict) and isinstance(old.get("components"), list)
            and [row.get("component") for row in old["components"] if isinstance(row, dict)] == list(COMPONENTS),
            "Exactly five prior components in the fixed order are required.")
    runtime = old["components"][-1]
    bindings = current_bindings(source, build.get("tool_versions", {}), build["profile"],
                                runtime.get("skill_inputs"), runtime.get("runtime_dependencies"))
    receipt = load_reusable(prior, build["component_receipt_sha256"], bindings)
    require(receipt["source"] == source and manifest["source"] == build.get("source")
            and build.get("files") == len(manifest["files"])
            and build.get("bytes") == sum(row["bytes"] for row in manifest["files"]), "Prior build identities disagree.")
    legacy_manifest, legacy_physical = package_snapshot(legacy, legacy_sha)
    require(legacy_manifest["schema"] == manifest["schema"], "Legacy schema differs from the selected 180 schema.")
    legacy_rows = {row["path"]: row for row in legacy_manifest["files"]}
    prior_rows = {row["path"]: row for row in manifest["files"]}
    require(all(name in prior_rows and name in legacy_rows and legacy_rows[name]["mode"] == 0o444
                for name in SELECTED_UNITS), "All four exact legacy unit files are required.")
    source_now = selected_sources(source)
    plan = read_json(regular(ROOT / "docs/development/181-batch-code-plan.json").read_bytes())
    require(isinstance(plan, dict) and plan.get("increment") == 181 and plan.get("schema_target") == 137
            and isinstance(plan.get("base_commit"), str) and re.fullmatch(r"[a-f0-9]{40}", plan["base_commit"]),
            "A complete explicit 181 plan base commit is required.")
    require(current_bindings(source_now, build["tool_versions"], build["profile"],
                             runtime.get("skill_inputs"), runtime.get("runtime_dependencies")) == bindings,
            "Compatibility sources must not alter component input bindings.")
    return {"build": build, "receipt": receipt, "bindings": bindings, "manifest": manifest,
            "physical": physical, "legacy_manifest": legacy_manifest, "legacy_physical": legacy_physical,
            "units": [legacy_rows[name] for name in SELECTED_UNITS], "source": source_now,
            "assembly_base_commit": plan["base_commit"]}


def write_new(path, raw):
    real_path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(raw)


def copy_verified(source, target, row):
    source = regular(source)
    require(source.stat().st_size == row["bytes"] and file_sha(source) == row["sha256"],
            "Assembly input changed before copy.")
    write_new(target, source.read_bytes())
    require(target.stat().st_size == row["bytes"] and file_sha(target) == row["sha256"]
            and file_sha(source) == row["sha256"], "Assembly bytes changed during copy.")


def assemble(prior_build, prior_build_sha256, legacy_package, legacy_manifest_sha256, output):
    prior, legacy, output = real_path(prior_build), real_path(legacy_package), real_path(output)
    local = real_path(APP / ".local")
    require(not output.exists() and local.resolve() in output.resolve().parents
            and not any(parent == output or parent in output.parents or output in parent.parents for parent in (prior, legacy)),
            "Use a new independent output directory inside app/.local.")
    before = load_inputs(prior, prior_build_sha256, legacy, legacy_manifest_sha256)
    source, manifest, bindings = before["source"], before["manifest"], before["bindings"]
    output.mkdir(parents=True, mode=0o700)
    package = output / "package"
    package.mkdir()
    unit_rows = {row["path"]: row for row in before["units"]}
    for row in manifest["files"]:
        name = row["path"]
        if name == "metadata/source-inputs.json":
            continue
        selected = unit_rows.get(name, row)
        base = legacy if name in unit_rows else prior / "package"
        copy_verified(base / name, package / name, selected)
    write_new(package / "metadata/source-inputs.json", canonical(source))
    policy = {"format": 1, "kind": "exact177-unit-compatibility181", "legacy_manifest_sha256": legacy_manifest_sha256,
              "legacy_release_id": "r-" + legacy_manifest_sha256[:24], "selected_units": before["units"],
              "prior_manifest_sha256": PRIOR_MANIFEST, "helper_policy": HELPER_POLICY,
              "assembler_source_sha256": next(row["sha256"] for row in source if row["path"] == ADDED_SOURCES[0]),
              "compatibility_sources": [row for row in source if row["path"] in ADDED_SOURCES],
              "production_application_outputs": "exact180-unchanged", "compiled_this_attempt": False}
    write_new(package / COMPATIBILITY, canonical(policy))
    require(seal_components(package, bindings) == before["receipt"]["components"], "Reused component outputs differ.")
    expected = {row["path"]: row for row in manifest["files"]}
    actual = {row["path"]: row for row in inventory(package)}
    changed = {name for name in expected if expected[name] != actual.get(name)}
    require(changed <= {*SELECTED_UNITS, "metadata/source-inputs.json"}
            and set(actual) - set(expected) == {COMPATIBILITY}, "Unapproved package difference refused.")
    new_manifest = {**manifest, "source": {**manifest["source"], "base_commit": before["assembly_base_commit"],
                                          "inputs_sha256": digest(canonical(source)),
                                          "working_tree_dirty": True}, "files": inventory(package)}
    write_new(package / "release.json", canonical(new_manifest))
    write_new(output / "source-before.json", canonical(source))
    require(load_inputs(prior, prior_build_sha256, legacy, legacy_manifest_sha256) == before,
            "Assembly inputs changed during copy; retain this failed attempt.")
    archive = output / "copypaste-linux-amd64.tar.gz"
    sealed = write_archive(package, archive)
    require(sealed["manifest_sha256"] != PRIOR_MANIFEST, "Compatibility assembly must create a new release identity.")
    receipt = sealed_receipt(package, source, bindings, sealed["manifest_sha256"])
    write_new(output / RECEIPT, canonical(receipt))
    load_reusable(output, file_sha(output / RECEIPT), bindings)
    require(load_inputs(prior, prior_build_sha256, legacy, legacy_manifest_sha256) == before,
            "Assembly inputs changed before final sealing; retain this failed attempt.")
    report = {"passed": True, "kind": "compatible-release181-assembly", **sealed,
              "archive": archive.relative_to(ROOT).as_posix(), "source": new_manifest["source"], "source_files": source,
              "files": len(new_manifest["files"]), "bytes": sum(row["bytes"] for row in new_manifest["files"]),
              "migrations": len(new_manifest["schema"]), "commands": [], "compiled_this_attempt": False,
              "profile": before["build"]["profile"], "tool_versions": before["build"]["tool_versions"],
              "tool_versions_provenance": "retained180-not-executed-this-attempt",
              "source_layers": {"prior_build_base_commit": manifest["source"]["base_commit"],
                                "prior_component_source_sha256": before["receipt"]["source_sha256"],
                                "assembly_base_commit": before["assembly_base_commit"]},
              "component_receipt": (output / RECEIPT).relative_to(ROOT).as_posix(),
              "component_receipt_sha256": file_sha(output / RECEIPT), "all_skills_remain_draft": True,
              "component_builds": [{"component": row["component"], "key": row["key"], "status": "reused",
                                    "compiled_this_attempt": False, "outputs_sha256": digest(canonical(row["outputs"])),
                                    "inputs_sha256": digest(canonical(row["inputs"])),
                                    "tool_versions_sha256": digest(canonical(row["tool_versions"]))}
                                   for row in receipt["components"]],
              "reuse": {"prior_build_sha256": prior_build_sha256, "receipt_sha256": before["build"]["component_receipt_sha256"],
                        "package_manifest_sha256": PRIOR_MANIFEST, "checksums_verified": True,
                        "source_before_and_after_equal": True}, "compatibility": policy,
              "linux_executed": False, "systemd_executed": False, "deployed": False, "production_ready": False}
    write_new(output / "assembly.json", canonical(report))
    write_new(output / "build.json", canonical(report))
    write_new(output / "manifest.sha256", (sealed["manifest_sha256"] + "\n").encode("ascii"))
    return report


class Once(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest, None) is not None:
            parser.error("Each explicit input option may be supplied only once.")
        setattr(namespace, self.dest, values)


def parser():
    value = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ("prior-build", "prior-build-sha256", "legacy-package", "legacy-manifest-sha256", "output"):
        value.add_argument("--" + name, required=True, action=Once,
                           type=Path if name in {"prior-build", "legacy-package", "output"} else str)
    return value


def main(argv=None):
    args = parser().parse_args(argv)
    report = assemble(args.prior_build, args.prior_build_sha256, args.legacy_package,
                      args.legacy_manifest_sha256, args.output)
    print(canonical({key: report[key] for key in ("passed", "release_id", "manifest_sha256", "files",
                                                "migrations", "compiled_this_attempt", "production_ready")}).decode(), end="")


if __name__ == "__main__":
    try:
        main()
    except (ReleaseError, OSError, ValueError, TypeError, KeyError):
        print("Compatibility assembly refused; retain any private attempt directory.", file=sys.stderr)
        raise SystemExit(1)
