"""Run a whole review: parse, compare, look up, check, and summarise."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

from . import lockfiles
from .diff import Change, compare
from .model import Lockfile, PackageKey
from .osv import Osv, OsvError
from .registry import Registry, RegistryError
from .signals import CELLS, LEVELS, Checked, check

REPORT_VERSION = 1


class TooLarge(Exception):
    """The review is bigger than the caller allows. The message is safe to show to users."""


Progress = Callable[[str, int, int], Awaitable[None] | None]


async def review(
    head_text: str,
    registry: Registry,
    osv: Osv,
    base_text: str | None = None,
    head_name: str = "",
    base_name: str = "",
    now: datetime | None = None,
    progress: Progress | None = None,
    max_lookups: int | None = None,
) -> dict[str, Any]:
    """Review head against base (or audit head alone).

    Raises LockfileError on input Graft can't read, and TooLarge when the review would need
    more than max_lookups registry lookups.
    """
    now = now or datetime.now(UTC)
    # Parsing a large lockfile takes a while; keep it off the event loop.
    head = await asyncio.to_thread(lockfiles.parse, head_text, head_name)
    base = await asyncio.to_thread(lockfiles.parse, base_text, base_name) if base_text else None
    changes = compare(base, head)
    introduced = [c for c in changes if c.after is not None]
    errors: list[str] = []

    async def report_progress(phase: str, done: int, total: int) -> None:
        if progress:
            result = progress(phase, done, total)
            if asyncio.iscoroutine(result):
                await result

    # Registry: every package with a new version, looked up once by name.
    needs: dict[str, set[str]] = {}
    for change in introduced:
        if change.source == "registry":
            wanted = needs.setdefault(change.name, set())
            wanted.update(v for v in (change.after, change.compared_with) if v)
    if max_lookups is not None and len(needs) > max_lookups:
        raise TooLarge(
            f"This review needs {len(needs)} registry lookups; the hosted version stops at "
            f"{max_lookups}. Run the graft CLI for a review this size."
        )
    summaries: dict[str, dict | None] = {}
    failures: dict[str, str] = {}
    done = 0
    await report_progress("registry", 0, len(needs))

    async def fetch(name: str) -> None:
        nonlocal done
        try:
            summaries[name] = await registry.summary(name, needs[name])
        except RegistryError as exc:
            failures[name] = str(exc)
        done += 1
        await report_progress("registry", done, len(needs))

    await asyncio.gather(*(fetch(name) for name in sorted(needs)))

    # Advisories: the new versions and the versions they replace.
    await report_progress("advisories", 0, 1)
    keys = {c.introduced for c in introduced if c.source == "registry"}
    keys |= {PackageKey(c.name, c.before) for c in changes if c.before}
    try:
        advisories = await osv.advisories(sorted(keys, key=str))
    except OsvError as exc:
        errors.append(f"{exc} Known advisories weren't checked.")
        advisories = {}
    await report_progress("advisories", 1, 1)

    checked = [
        check(
            change,
            summaries.get(change.name),
            advisories.get(change.introduced, []) if change.after else [],
            advisories.get(PackageKey(change.name, change.before), []) if change.before else [],
            now,
            failures.get(change.name),
        )
        for change in changes
    ]
    return build_report(base, head, checked, errors, now)


def build_report(
    base: Lockfile | None,
    head: Lockfile,
    checked: list[Checked],
    errors: list[str],
    now: datetime,
) -> dict[str, Any]:
    ordered = sorted(
        checked,
        key=lambda c: (-LEVELS.index(c.level), _kind_order(c.change), c.change.name),
    )
    counts = {kind: 0 for kind in ("added", "upgraded", "downgraded", "removed")}
    for item in checked:
        counts[item.change.kind] += 1
    levels = {level: sum(1 for c in checked if c.level == level) for level in LEVELS}
    verdict = "block" if levels["block"] else "review" if levels["review"] or errors else "routine"
    return {
        "version": REPORT_VERSION,
        "generated_at": now.isoformat(timespec="seconds"),
        "mode": "diff" if base else "audit",
        "base": _describe(base),
        "head": _describe(head),
        "verdict": verdict,
        "headline": headline(verdict, levels, counts, base is None),
        "counts": counts,
        "levels": levels,
        "cells": list(CELLS),
        "changes": [_change_dict(c) for c in ordered],
        "notes": head.notes + (base.notes if base else []),
        "errors": errors,
    }


def headline(verdict: str, levels: dict[str, int], counts: dict[str, int], audit: bool) -> str:
    if verdict == "block":
        n = levels["block"]
        pronoun = "it" if n == 1 else "them"
        return f"{_n(n, 'version')} should be held back until someone has checked {pronoun}."
    if verdict == "review":
        n = levels["review"]
        if n == 0:
            return "Some checks couldn't run, so this needs a look."
        return f"{_n(n, 'version')} {'needs' if n == 1 else 'need'} a look before merging."
    if audit:
        return "Nothing stands out in this lockfile."
    changed = sum(counts.values())
    return f"A routine change: nothing stands out in {_n(changed, 'changed package')}."


def _n(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def _kind_order(change: Change) -> int:
    return ("added", "upgraded", "downgraded", "removed").index(change.kind)


def _describe(lock: Lockfile | None) -> dict[str, Any] | None:
    if lock is None:
        return None
    return {"format": lock.format, "packages": len(lock.packages), "direct": len(lock.roots)}


def _change_dict(item: Checked) -> dict[str, Any]:
    c = item.change
    return {
        "kind": c.kind,
        "name": c.name,
        "before": c.before,
        "after": c.after,
        "compared_with": c.compared_with,
        "dev": c.dev,
        "source": c.source,
        "path": c.path,
        "level": item.level,
        "reasons": item.reasons,
        "blocking": sorted(item.blocking),
        "signals": [s.to_dict() for s in item.signals],
        "cells": item.cells,
        "facts": item.facts,
        "advisories": item.advisories,
        "fixed_advisories": item.fixed_advisories,
    }
