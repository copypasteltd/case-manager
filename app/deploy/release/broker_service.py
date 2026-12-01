"""Root-only broker launch from exact managed release/configuration targets.

The Go broker keeps its no-symlink trust checks. Only the two coordinator-owned
pointers are interpreted here, before passing their checked literal targets to
the binary; neither a caller-supplied path nor an environment override is used.
"""
import argparse
import os
from pathlib import Path
import stat
import sys

sys.dont_write_bytecode = True


def trusted_source(path):
    """Check helper imports before adding the installed tool directory to sys.path."""
    for part in [*reversed(path.parents), path]:
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
            raise ValueError("Untrusted installed release tool.")
    if not path.is_file():
        raise ValueError("Installed release tool must be regular.")


def managed_broker_command(coordinator, action):
    from bundle import require
    from controller import configuration_id, release_id

    require(action in ("check", "serve"), "Unsupported broker action.")
    p = coordinator.p
    for base in (p.root, p.config_root, p.state):
        coordinator.check_path(base)
    # Validate each pointer inode itself without following arbitrary symlink
    # chains. The one allowed link must name one immediate managed target.
    selected = {}
    for pointer, base, key, validate in ((p.root / "current", p.root / "releases", "release_id", release_id),
                                        (p.config_root / "active", p.config_root / "configurations", "configuration_id", configuration_id)):
        coordinator.check_path(base)
        info = pointer.lstat()
        require(stat.S_ISLNK(info.st_mode) and (not coordinator.strict or info.st_uid == 0), "Managed root pointer required.")
        target = Path(os.readlink(pointer))
        require(target.is_absolute() and target.parent == base and str(target) == str(base / validate(target.name)),
                "Managed pointer target is outside the release catalog.")
        coordinator.check_path(target, key == "configuration_id")
        selected[key] = target.name
    pending_path, current_path = p.state / "pending.json", p.state / "current.json"
    if pending_path.exists():
        pending = coordinator.pending()
        records = coordinator.recovery_records(pending)
    else:
        coordinator.check_path(current_path, True)
        records = [coordinator.current()]
    matches = [record for record in records if record is not None
               and all(record.get(key) == value for key, value in selected.items())]
    require(matches and all(record == matches[0] for record in matches), "Pointers do not match one recorded broker deployment.")
    record = matches[0]
    # Recheck immutable bytes and the complete private configuration, without
    # executing Nginx or the broker (the selected action runs only once below).
    root, manifest = coordinator.staged(record["release_id"], record["manifest_sha256"])
    config, _ = coordinator.configuration(record["configuration_id"])
    require({"release_id": record["release_id"], "manifest_sha256": record["manifest_sha256"],
             **config, "schema": manifest["schema"]} == record and "agent-native" in record["units"],
            "Recorded broker artifact or configuration changed.")
    return coordinator.broker_command(root, record["configuration_id"], action)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("check", "serve"))
    args = parser.parse_args()
    if sys.platform != "linux" or os.geteuid() != 0:
        raise ValueError("Native Linux root is required.")
    directory = Path(__file__).absolute().parent
    trusted_source(directory / "catalog.py")
    sys.path.insert(0, str(directory))
    from catalog import RELEASE_TOOLS
    for name in RELEASE_TOOLS:
        trusted_source(directory / name)
    from controller import Coordinator
    command = managed_broker_command(Coordinator(), args.action)
    # No inherited loaders, Python paths, providers, DB credentials or proxies.
    environment = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent", "LANG": "C.UTF-8"}
    os.execve(command[0], command, environment)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        print("Controlled broker launch refused; inspect the private managed deployment.", file=sys.stderr)
        raise SystemExit(1)
