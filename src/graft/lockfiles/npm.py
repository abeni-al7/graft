"""package-lock.json and npm-shrinkwrap.json, lockfile versions 2 and 3."""

from typing import Any

from ..model import Lockfile, Package, PackageKey, classify_source

_DEP_FIELDS = ("dependencies", "optionalDependencies", "peerDependencies")
_ROOT_FIELDS = ("dependencies", "optionalDependencies", "devDependencies")


def parse(data: dict[str, Any]) -> Lockfile:
    from . import LockfileError

    version = data.get("lockfileVersion")
    if version == 1:
        raise LockfileError(
            "This package-lock.json uses lockfile version 1 (npm 6). Run npm install with "
            "npm 7 or later to upgrade it, then try again."
        )
    entries: dict[str, dict] = data.get("packages") or {}
    if version not in (2, 3) or not entries:
        raise LockfileError("This package-lock.json has no 'packages' section (version 2 or 3).")

    lock = Lockfile(format=f"npm (lockfile v{version})")
    by_path: dict[str, PackageKey] = {}
    for path, entry in entries.items():
        if not path.startswith("node_modules/") and "/node_modules/" not in path:
            continue  # the root project and workspace folders
        if entry.get("link") or entry.get("extraneous"):
            continue
        name = entry.get("name") or path.rsplit("node_modules/", 1)[1]
        version_text = entry.get("version")
        if not version_text:
            lock.notes.append(f"{path} has no version and was skipped.")
            continue
        resolved = entry.get("resolved")
        package = lock.add(
            Package(
                key=PackageKey(name, version_text),
                resolved=resolved,
                integrity=entry.get("integrity"),
                dev=bool(entry.get("dev") or entry.get("devOptional")),
                source=classify_source(resolved),
            )
        )
        by_path[path] = package.key

    for path, key in by_path.items():
        entry = entries[path]
        for field in _DEP_FIELDS:
            for dep in entry.get(field) or {}:
                target = _resolve(entries, path, dep)
                if target in by_path:
                    lock.link(key, by_path[target])

    # Direct dependencies of the root project and of every workspace.
    for path, entry in entries.items():
        if path.startswith("node_modules/") or "/node_modules/" in path:
            continue
        for field in _ROOT_FIELDS:
            for dep in entry.get(field) or {}:
                target = _resolve(entries, path, dep)
                if target in by_path:
                    lock.roots.add(by_path[target])
    return lock


def _resolve(entries: dict[str, dict], from_path: str, name: str) -> str | None:
    """Node's lookup: the nearest node_modules/<name> walking up from from_path."""
    current = from_path
    while True:
        candidate = f"{current}/node_modules/{name}" if current else f"node_modules/{name}"
        if candidate in entries:
            entry = entries[candidate]
            # A link points at a workspace folder, which isn't a package version.
            return None if entry.get("link") else candidate
        if not current:
            return None
        cut = current.rfind("/node_modules/")
        current = current[:cut] if cut > 0 else ""
