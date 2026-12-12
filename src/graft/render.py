"""Plain text for terminals and Markdown for pull request comments."""

from typing import Any

VERDICT_WORDS = {"block": "Block", "review": "Needs a look", "routine": "Routine"}
LEVEL_MARKS = {"block": "✖", "review": "▲", "note": "·", "good": "✓"}


def text(report: dict[str, Any], show_all: bool = False) -> str:
    lines = [f"{VERDICT_WORDS[report['verdict']]}: {report['headline']}", _counts(report), ""]
    for change in _shown(report, show_all):
        mark = LEVEL_MARKS[change["level"]]
        lines.append(f"{mark} {_title(change)}{_dev(change)}")
        if len(change["path"]) > 1:
            lines.append(f"    via {' > '.join(change['path'][:-1])}")
        if change["reasons"]:
            lines.append(f"    {hijack_line(change['reasons'])}")
        for signal in change["signals"]:
            if signal["level"] in ("review", "block") or show_all:
                lines.append(f"    {LEVEL_MARKS[signal['level']]} {signal['title']}")
                if signal["detail"]:
                    lines.append(f"      {signal['detail']}")
        lines.append("")
    hidden = len(report["changes"]) - len(_shown(report, show_all))
    if hidden:
        lines.append(f"{hidden} other changes look routine (--all lists them).")
    lines.extend(f"Note: {n}" for n in report["notes"])
    lines.extend(f"Error: {e}" for e in report["errors"])
    return "\n".join(lines).rstrip() + "\n"


def markdown(report: dict[str, Any]) -> str:
    out = [
        f"### Graft: {VERDICT_WORDS[report['verdict']].lower()}",
        "",
        report["headline"] + " " + _counts(report),
        "",
    ]
    flagged = _shown(report, False)
    if flagged:
        out += ["| | Package | Change | Why it's here | What to check |", "|---|---|---|---|---|"]
        for change in flagged:
            checks = [s["title"] for s in change["signals"] if s["level"] in ("review", "block")]
            if change["reasons"]:
                checks.insert(0, f"**{hijack_line(change['reasons'])}**")
            via = " > ".join(f"`{p}`" for p in change["path"][:-1]) or "direct dependency"
            out.append(
                f"| {LEVEL_MARKS[change['level']]} | `{change['name']}` | {_versions(change)} "
                f"| {via} | {'<br>'.join(_escape(c) for c in checks)} |"
            )
        out.append("")
    if report["errors"]:
        out += [f"> {e}" for e in report["errors"]] + [""]
    out.append("<sub>Checked against the npm registry and OSV by Graft.</sub>")
    return "\n".join(out) + "\n"


def hijack_line(reasons: list[str]) -> str:
    joined = "; ".join(r[0].lower() + r[1:] for r in reasons)
    return f"Matches the pattern of a hijacked release: {joined}."


def _shown(report: dict[str, Any], show_all: bool) -> list[dict[str, Any]]:
    if show_all:
        return report["changes"]
    return [c for c in report["changes"] if c["level"] in ("review", "block")]


def _counts(report: dict[str, Any]) -> str:
    c = report["counts"]
    if report["mode"] == "audit":
        return f"{c['added']} packages checked."
    parts = [f"{c[k]} {k}" for k in ("added", "upgraded", "downgraded", "removed") if c[k]]
    return (", ".join(parts) or "no package changes") + "."


def _title(change: dict[str, Any]) -> str:
    return f"{change['name']} {_versions(change)}"


def _versions(change: dict[str, Any]) -> str:
    if change["kind"] in ("upgraded", "downgraded"):
        return f"{change['before']} → {change['after']}"
    if change["kind"] == "removed":
        return f"{change['before']} removed"
    return f"{change['after']} (new)"


def _dev(change: dict[str, Any]) -> str:
    return " [dev]" if change["dev"] else ""


def _escape(value: str) -> str:
    return value.replace("|", "\\|")
