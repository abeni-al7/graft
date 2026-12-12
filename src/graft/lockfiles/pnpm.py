"""pnpm-lock.yaml, lockfile versions 6 and 9."""

import yaml

from ..model import Lockfile, Package, PackageKey, classify_source

try:  # the C loader is ten times faster on large lockfiles
    from yaml import CSafeLoader as _Loader
except ImportError:  # pragma: no cover
    from yaml import SafeLoader as _Loader  # type: ignore[assignment]

_ROOT_FIELDS = (("dependencies", False), ("optionalDependencies", False), ("devDependencies", True))
_DEP_FIELDS = ("dependencies", "optionalDependencies")


def parse(text: str) -> Lockfile:
    from . import LockfileError

    data = yaml.load(text, Loader=_Loader)
    if not isinstance(data, dict):
        raise LockfileError("This pnpm-lock.yaml is empty or not a YAML mapping.")
    version = str(data.get("lockfileVersion", ""))
    major = version.split(".")[0]
    if major not in ("6", "9"):
        raise LockfileError(
            f"This pnpm-lock.yaml uses lockfile version {version or 'unknown'}. "
            "Graft reads versions 6 and 9 (pnpm 8 to 10)."
        )
    lock = Lockfile(format=f"pnpm (lockfile v{version})")
    packages: dict = data.get("packages") or {}
    # Version 9 moved the dependency lists from 'packages' into 'snapshots'.
    snapshots: dict = data.get("snapshots") or packages

    for raw_key, entry in packages.items():
        key = _key(raw_key)
        if key is None:
            continue
        resolution = (entry or {}).get("resolution") or {}
        lock.add(
            Package(
                key=key,
                resolved=resolution.get("tarball"),
                integrity=resolution.get("integrity"),
                dev=bool((entry or {}).get("dev")),
                source=_source(resolution),
            )
        )

    for raw_key, entry in snapshots.items():
        parent = _key(raw_key)
        if parent is None or parent not in lock.packages:
            continue
        for field in _DEP_FIELDS:
            for name, ref in ((entry or {}).get(field) or {}).items():
                child = _ref(name, str(ref))
                if child in lock.packages:
                    lock.link(parent, child)

    for importer in (data.get("importers") or {".": data}).values():
        for field, dev in _ROOT_FIELDS:
            for name, spec in ((importer or {}).get(field) or {}).items():
                ref = spec.get("version") if isinstance(spec, dict) else spec
                child = _ref(name, str(ref))
                if child in lock.packages:
                    lock.roots.add(child)
                    if dev and not _listed_as_prod(importer, name):
                        lock.packages[child].dev = True
    return lock


def _listed_as_prod(importer: dict, name: str) -> bool:
    return any(name in (importer.get(field) or {}) for field in _DEP_FIELDS)


def _key(raw: str) -> PackageKey | None:
    """'/@scope/name@1.2.3(peer@1.0.0)' or '@scope/name@1.2.3' -> PackageKey."""
    text = raw.lstrip("/").split("(", 1)[0]
    at = text.rfind("@")
    if at <= 0:
        return None
    return PackageKey(text[:at], text[at + 1 :])


def _ref(name: str, ref: str) -> PackageKey | None:
    """A dependency reference: '1.2.3(peer)', an alias 'real-name@1.2.3', or 'link:../x'."""
    ref = ref.split("(", 1)[0]
    if ref.startswith(("link:", "file:", "workspace:")):
        return None
    if ref.startswith("/"):  # version 6 sometimes writes the full key
        return _key(ref)
    at = ref.rfind("@")
    if at > 0:
        return PackageKey(ref[:at], ref[at + 1 :])
    return PackageKey(name, ref)


def _source(resolution: dict) -> str:
    if resolution.get("type") == "git" or "repo" in resolution:
        return "git"
    if "directory" in resolution:
        return "file"
    if "tarball" in resolution:
        return classify_source(resolution["tarball"])
    return "registry"
