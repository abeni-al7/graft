"""What a lockfile change adds, removes, upgrades and downgrades."""

from collections import deque
from dataclasses import dataclass, field

from .model import Lockfile, PackageKey
from .versions import Version


@dataclass(slots=True)
class Change:
    kind: str  # added, upgraded, downgraded, removed
    name: str
    before: str | None  # the version this one replaces, for upgrades and downgrades
    after: str | None  # None for removals
    # The base version the new one is compared with: the version it replaces, or for a new
    # copy of a package that was already installed, the newest base version of that package.
    compared_with: str | None = None
    dev: bool = False
    source: str = "registry"
    integrity: bool = True
    path: list[str] = field(default_factory=list)  # names from a direct dependency down

    @property
    def introduced(self) -> PackageKey | None:
        return PackageKey(self.name, self.after) if self.after else None


def compare(base: Lockfile | None, head: Lockfile) -> list[Change]:
    """Changes from base to head. With no base, every package in head counts as added."""
    base_versions = _by_name(base) if base else {}
    head_versions = _by_name(head)
    parents = _shortest_parents(head)
    changes: list[Change] = []

    for name in sorted(base_versions.keys() | head_versions.keys()):
        before = base_versions.get(name, set())
        after = head_versions.get(name, set())
        removed = sorted(before - after, key=Version)
        added = sorted(after - before, key=Version)
        for new, old in _pair(added, removed):
            if new is None:
                changes.append(Change("removed", name, old, None, dev=_dev(base, name, old)))
                continue
            package = head.packages[PackageKey(name, new)]
            if old is not None:
                kind = "upgraded" if Version(new) > Version(old) else "downgraded"
                compared = old
            else:
                kind = "added"
                compared = max(before, key=Version) if before else None
            changes.append(
                Change(
                    kind,
                    name,
                    old,
                    new,
                    compared_with=compared,
                    dev=package.dev,
                    source=package.source,
                    integrity=bool(package.integrity) or package.source != "registry",
                    path=_path(parents, package.key),
                )
            )
    return changes


def _by_name(lock: Lockfile) -> dict[str, set[str]]:
    result: dict[str, set[str]] = {}
    for key in lock.packages:
        result.setdefault(key.name, set()).add(key.version)
    return result


def _dev(lock: Lockfile | None, name: str, version: str) -> bool:
    package = lock.packages.get(PackageKey(name, version)) if lock else None
    return bool(package and package.dev)


def _pair(added: list[str], removed: list[str]) -> list[tuple[str | None, str | None]]:
    """Match each new version with the removed version it most likely replaced.

    Same major version first, then the closest remaining one. Unmatched new versions are
    additions; unmatched old versions are removals.
    """
    pairs: list[tuple[str | None, str | None]] = []
    left = list(removed)
    for new in reversed(added):  # newest first, so it gets first pick of the old versions
        if not left:
            pairs.append((new, None))
            continue
        new_v = Version(new)
        same_major = [old for old in left if Version(old).major == new_v.major]
        pool = same_major or left
        old = min(
            pool,
            key=lambda o: (
                abs(Version(o).major - new_v.major) * 10**6
                + abs(Version(o).release[1] - new_v.release[1])
            ),
        )
        left.remove(old)
        pairs.append((new, old))
    pairs.extend((None, old) for old in left)
    return pairs


def _shortest_parents(lock: Lockfile) -> dict[PackageKey, PackageKey | None]:
    """Breadth-first from the direct dependencies, so each package keeps its shortest path."""
    parents: dict[PackageKey, PackageKey | None] = {root: None for root in lock.roots}
    queue = deque(sorted(lock.roots, key=str))
    while queue:
        key = queue.popleft()
        for child in sorted(lock.edges.get(key, ()), key=str):
            if child not in parents:
                parents[child] = key
                queue.append(child)
    return parents


def _path(parents: dict[PackageKey, PackageKey | None], key: PackageKey) -> list[str]:
    if key not in parents:
        return []
    chain: list[str] = []
    current: PackageKey | None = key
    while current is not None:
        chain.append(current.name)
        current = parents[current]
    return chain[::-1]
