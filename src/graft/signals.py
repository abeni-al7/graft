"""The checks run on every version a lockfile change introduces.

Each check compares the new version with the version it replaces, using registry metadata and
OSV advisories. Levels, lowest to highest: good, note, review, block. A single signal never
blocks on its own except a malicious or critical advisory, or a version npm has removed; the
combinations that preceded real account takeovers do (see COMBINATIONS).
"""

from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any

from .diff import Change

FRESH_VERSION = timedelta(hours=72)
NEW_PACKAGE = timedelta(days=30)
LEVELS = ("good", "note", "review", "block")
# The fixed order of the sticker cells in every report.
CELLS = ("advisory", "script", "publisher", "provenance", "age", "origin")


@dataclass(slots=True)
class Signal:
    cell: str  # which of CELLS it belongs to, or "other"
    level: str
    title: str
    detail: str = ""

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


@dataclass(slots=True)
class Checked:
    """Everything the review knows about one change."""

    change: Change
    level: str = "good"
    signals: list[Signal] = field(default_factory=list)
    # Signal combinations that escalated the level to block, in plain words.
    reasons: list[str] = field(default_factory=list)
    blocking: set[str] = field(default_factory=set)  # cells that formed those combinations
    cells: dict[str, str] = field(default_factory=dict)  # cell -> fired, clear, unchecked
    facts: dict[str, Any] = field(default_factory=dict)
    advisories: list[dict[str, Any]] = field(default_factory=list)
    fixed_advisories: list[dict[str, Any]] = field(default_factory=list)
    still_affected: set[str] = field(default_factory=set)


def check(
    change: Change,
    summary: dict[str, Any] | None,
    advisories_after: list[dict[str, Any]],
    advisories_before: list[dict[str, Any]],
    now: datetime,
    registry_error: str | None = None,
) -> Checked:
    result = Checked(change=change, cells=dict.fromkeys(CELLS, "unchecked"))
    if change.after is None:
        return _removed(result, advisories_before)

    result.advisories = advisories_after
    after_ids = {a["id"] for a in advisories_after}
    result.fixed_advisories = [a for a in advisories_before if a["id"] not in after_ids]
    result.still_affected = after_ids & {a["id"] for a in advisories_before}
    _advisory_signals(result)

    if change.source != "registry":
        result.signals.append(
            Signal(
                "origin",
                "review",
                f"Installed from {_source_words(change.source)}",
                "Graft only checks packages from the public npm registry, so this one wasn't "
                "checked. A git or file dependency can change without its version changing.",
            )
        )
        result.cells["origin"] = "fired"
        return _finish(result)

    if not change.integrity:
        result.signals.append(
            Signal(
                "origin",
                "review",
                "No integrity hash in the lockfile",
                "npm can't verify the download matches what was published.",
            )
        )
    if registry_error:
        result.signals.append(Signal("origin", "review", "Registry check failed", registry_error))
        result.cells["origin"] = "fired"
        return _finish(result)
    if summary is None or summary.get("missing"):
        result.signals.append(
            Signal(
                "origin",
                "review",
                "Not on the public registry",
                "The registry has no package with this name. If it's a private package, the "
                "lockfile should point at your private registry.",
            )
        )
        result.cells["origin"] = "fired"
        return _finish(result)

    current = summary["versions"].get(change.after)
    previous = summary["versions"].get(change.compared_with) if change.compared_with else None
    result.facts = {
        "after": current,
        "before": previous,
        "maintainers": summary.get("maintainers", []),
        "created": summary.get("created"),
        "latest": summary.get("latest"),
    }
    if current is None:
        result.signals.append(
            Signal(
                "origin",
                "block",
                "This version is no longer on the registry",
                "npm removes versions found to be malicious. Find out why it was removed before "
                "installing it.",
            )
        )
        result.cells["origin"] = "fired"
        return _finish(result)

    _script_signal(result, current, previous)
    _publisher_signals(result, current, previous, summary)
    _age_signals(result, current, summary, now)
    if current.get("deprecated"):
        result.signals.append(Signal("other", "note", "Deprecated", current["deprecated"]))
    for cell in CELLS:
        if result.cells[cell] == "unchecked":
            fired = any(s.cell == cell and s.level in ("review", "block") for s in result.signals)
            result.cells[cell] = "fired" if fired else "clear"
    return _finish(result)


def _removed(result: Checked, advisories_before: list[dict[str, Any]]) -> Checked:
    result.fixed_advisories = advisories_before
    if advisories_before:
        result.signals.append(
            Signal(
                "advisory",
                "good",
                _plural(len(advisories_before), "advisory", "advisories") + " gone",
                ", ".join(a["id"] for a in advisories_before),
            )
        )
    return _finish(result)


def _advisory_signals(result: Checked) -> None:
    """Advisories the new version brings in count by severity. One the replaced version already
    had isn't new: the change doesn't make it worse, it just doesn't go far enough."""
    for advisory in result.advisories:
        severity = advisory["severity"]
        fixed = advisory["fixed"]
        detail = _sentence(advisory["summary"]) + (
            f" Fixed in {', '.join(fixed)}." if fixed else " No fix yet."
        )
        if advisory["id"] in result.still_affected:
            result.signals.append(
                Signal(
                    "advisory",
                    "note",
                    f"Still affected: {advisory['id']}",
                    f"{result.change.compared_with} had this advisory too. {detail}",
                )
            )
            continue
        if severity == "MALICIOUS":
            level, title = "block", "Reported as malicious"
        elif severity == "CRITICAL":
            level, title = "block", "Critical advisory"
        elif severity in ("HIGH", "MODERATE"):
            level, title = "review", f"{severity.capitalize()} advisory"
        else:
            level, title = "note", "Low advisory" if severity == "LOW" else "Advisory (unrated)"
        result.signals.append(Signal("advisory", level, f"{title}: {advisory['id']}", detail))
    if result.fixed_advisories:
        ids = ", ".join(a["id"] for a in result.fixed_advisories)
        result.signals.append(
            Signal(
                "advisory",
                "good",
                "Fixes " + _plural(len(result.fixed_advisories), "advisory", "advisories"),
                ids,
            )
        )


def _script_signal(result: Checked, current: dict, previous: dict | None) -> None:
    scripts = current.get("scripts") or {}
    if not scripts:
        return
    shown = "; ".join(f"{k}: {v}" for k, v in scripts.items())
    old = (previous or {}).get("scripts") or {}
    if previous is not None and old == scripts:
        result.signals.append(Signal("script", "note", "Install script, unchanged", shown))
    elif previous is not None and old:
        result.signals.append(Signal("script", "review", "Install script changed", shown))
    elif previous is not None:
        result.signals.append(
            Signal(
                "script",
                "review",
                "New install script",
                f"Runs when installed: {shown}. {result.change.compared_with} had none.",
            )
        )
    else:
        result.signals.append(Signal("script", "review", "Runs a script when installed", shown))


def _publisher_signals(
    result: Checked, current: dict, previous: dict | None, summary: dict
) -> None:
    if previous is None:
        if current.get("trusted") or current.get("provenance"):
            result.signals.append(Signal("provenance", "good", "Published with provenance"))
        return
    had_trust = previous.get("trusted") or previous.get("provenance")
    has_trust = current.get("trusted") or current.get("provenance")
    if had_trust and not has_trust:
        result.signals.append(
            Signal(
                "provenance",
                "review",
                "Provenance dropped",
                f"{result.change.compared_with} was built and published by CI with a signed record "
                f"of its source; {result.change.after} was published from an account without one.",
            )
        )
    elif has_trust and not had_trust:
        result.signals.append(Signal("provenance", "good", "Now published with provenance"))

    before, after = previous.get("publisher"), current.get("publisher")
    if not (before and after) or before == after or current.get("trusted"):
        return
    earlier = _earlier_publishers(summary, current)
    if after in earlier:
        result.signals.append(
            Signal(
                "publisher",
                "note",
                "Different publisher, seen before",
                f"Published by {after}, who has published earlier versions; "
                f"{result.change.compared_with} was published by {before}.",
            )
        )
    else:
        result.signals.append(
            Signal(
                "publisher",
                "review",
                "First release by this publisher",
                f"Published by {after}, who had never published this package before; "
                f"{result.change.compared_with} was published by {before}.",
            )
        )


def _earlier_publishers(summary: dict, current: dict) -> set[str]:
    cutoff = current.get("time") or ""
    return {
        info["publisher"]
        for info in summary["versions"].values()
        if info is not current and info.get("publisher") and (info.get("time") or "") < cutoff
    }


def _age_signals(result: Checked, current: dict, summary: dict, now: datetime) -> None:
    published = _parse_time(current.get("time"))
    created = _parse_time(summary.get("created"))
    if created and now - created < NEW_PACKAGE:
        result.signals.append(
            Signal(
                "age",
                "review",
                f"Package created {_ago(now - created)} ago",
                "A brand new package name. Check it isn't a lookalike of the one you meant.",
            )
        )
        if published and published - created < timedelta(hours=1):
            return  # its first version: the creation date already says how old it is
    if published and now - published < FRESH_VERSION:
        result.signals.append(
            Signal(
                "age",
                "review",
                f"Published {_ago(now - published)} ago",
                "Most hijacked versions are found and removed within a few days of release.",
            )
        )


# Pairs of review-level cells that together preceded real account takeovers.
COMBINATIONS = (
    ({"publisher", "provenance"}, "A different publisher and no provenance"),
    ({"publisher", "script"}, "A different publisher and a new install script"),
    ({"provenance", "script"}, "Provenance dropped and a new install script"),
    ({"age", "script"}, "A version only hours old that runs a new install script"),
)


def _finish(result: Checked) -> Checked:
    level = max((s.level for s in result.signals), key=LEVELS.index, default="good")
    fired = {s.cell for s in result.signals if s.level == "review"}
    for cells, reason in COMBINATIONS:
        if cells <= fired:
            result.reasons.append(reason)
            result.blocking |= cells
            level = "block"
    result.level = level
    return result


def _sentence(text: str) -> str:
    text = text.strip()
    return text if not text or text[-1] in ".!?" else text + "."


def _source_words(source: str) -> str:
    return {
        "git": "a git repository",
        "file": "a local folder",
        "other registry": "another registry",
    }.get(source, "somewhere other than the npm registry")


def _parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
    except ValueError:
        return None


def _ago(delta: timedelta) -> str:
    hours = int(delta.total_seconds() // 3600)
    if hours < 1:
        return "less than an hour"
    if hours < 48:
        return _plural(hours, "hour", "hours")
    return _plural(delta.days, "day", "days")


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"
