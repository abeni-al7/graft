"""Read npm, pnpm and Yarn classic lockfiles into one Lockfile shape."""

import json

from ..model import Lockfile
from . import npm, pnpm, yarn

MAX_BYTES = 25 * 1024 * 1024


class LockfileError(ValueError):
    """The text isn't a lockfile Graft can read. The message is safe to show to users."""


def parse(text: str, filename: str = "") -> Lockfile:
    if len(text.encode()) > MAX_BYTES:
        raise LockfileError("The lockfile is larger than 25 MB.")
    kind = detect(text, filename)
    try:
        if kind == "npm":
            lock = npm.parse(json.loads(text))
        elif kind == "pnpm":
            lock = pnpm.parse(text)
        else:
            lock = yarn.parse(text)
    except LockfileError:
        raise
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise LockfileError(f"This doesn't look like a valid {kind} lockfile ({exc}).") from exc
    mark_dev_only(lock)
    return lock


def detect(text: str, filename: str = "") -> str:
    name = filename.rsplit("/", 1)[-1]
    head = text.lstrip()[:400]
    if name in ("package-lock.json", "npm-shrinkwrap.json") or head.startswith("{"):
        return "npm"
    if name == "pnpm-lock.yaml" or head.startswith("lockfileVersion:"):
        return "pnpm"
    if "__metadata:" in head:
        raise LockfileError(
            "This is a Yarn 2+ (Berry) lockfile. Graft reads Yarn classic (v1) lockfiles only."
        )
    if name == "yarn.lock" or "yarn lockfile v1" in head:
        return "yarn"
    raise LockfileError(
        "Graft couldn't tell what kind of lockfile this is. It reads package-lock.json, "
        "pnpm-lock.yaml and Yarn classic yarn.lock."
    )


def mark_dev_only(lock: Lockfile) -> None:
    """Recompute dev flags from the graph when the format recorded which roots are dev-only."""
    prod_roots = {key for key in lock.roots if not lock.packages[key].dev}
    if not prod_roots or len(prod_roots) == len(lock.roots):
        return
    reachable: set = set()
    stack = list(prod_roots)
    while stack:
        key = stack.pop()
        if key in reachable:
            continue
        reachable.add(key)
        stack.extend(lock.edges.get(key, ()))
    for key, package in lock.packages.items():
        package.dev = key not in reachable


__all__ = ["LockfileError", "detect", "parse"]
