"""Yarn classic (v1) yarn.lock.

The format doesn't record the project's direct dependencies, so packages that nothing else in
the lockfile depends on are treated as direct dependencies.
"""

from ..model import Lockfile, Package, PackageKey, classify_source


def parse(text: str) -> Lockfile:
    lock = Lockfile(format="yarn classic (v1)")
    by_spec: dict[str, PackageKey] = {}
    pending: list[tuple[PackageKey, list[str]]] = []

    for specs, fields, deps in _blocks(text):
        version = fields.get("version")
        if not version or not specs:
            continue
        name = _real_name(specs[0])
        resolved = fields.get("resolved")
        package = lock.add(
            Package(
                key=PackageKey(name, version),
                resolved=resolved,
                integrity=fields.get("integrity"),
                source=classify_source(resolved),
            )
        )
        for spec in specs:
            by_spec[spec] = package.key
        pending.append((package.key, deps))

    has_parent: set[PackageKey] = set()
    for parent, deps in pending:
        for spec in deps:
            child = by_spec.get(spec)
            if child is not None:
                lock.link(parent, child)
                if child != parent:
                    has_parent.add(child)
    lock.roots = {key for key in lock.packages if key not in has_parent}
    lock.notes.append(
        "yarn.lock doesn't list your direct dependencies; packages nothing else depends on "
        "are treated as direct."
    )
    return lock


def _blocks(text: str):
    """Yield (specs, fields, dependency specs) for every entry in the file."""
    specs: list[str] = []
    fields: dict[str, str] = {}
    deps: list[str] = []
    in_deps = False
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        line = raw.strip()
        if indent == 0:
            if specs:
                yield specs, fields, deps
            specs = [_unquote(part) for part in line.rstrip(":").split(", ")]
            fields, deps, in_deps = {}, [], False
        elif indent == 2:
            in_deps = line in ("dependencies:", "optionalDependencies:")
            if not line.endswith(":"):
                key, _, value = line.partition(" ")
                fields[key] = _unquote(value)
        elif indent >= 4 and in_deps:
            dep, _, spec_range = line.partition(" ")
            deps.append(f"{_unquote(dep)}@{_unquote(spec_range)}")
    if specs:
        yield specs, fields, deps


def _unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def _real_name(spec: str) -> str:
    """'name@^1', '@scope/name@^1', or an alias 'alias@npm:real@^1' -> the registry name."""
    at = spec.find("@", 1)
    name, version_range = spec[:at], spec[at + 1 :]
    if version_range.startswith("npm:"):
        target = version_range[4:]
        target_at = target.find("@", 1)
        return target[:target_at] if target_at > 0 else target
    return name
