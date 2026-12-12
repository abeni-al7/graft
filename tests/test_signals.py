"""Checks against synthetic registry data.

The hijack case is modelled on the 2025 npm account takeovers (the nx and Shai-Hulud
releases): the real versions were removed from the registry, so they can't be replayed live.
"""

from datetime import UTC, datetime

from graft.diff import Change
from graft.signals import check

NOW = datetime(2026, 3, 1, 12, tzinfo=UTC)


def version(time, publisher="maintainer", trusted=False, provenance=False, scripts=None):
    return {
        "time": time,
        "publisher": publisher,
        "trusted": trusted,
        "provenance": provenance,
        "scripts": scripts or {},
        "deprecated": None,
        "repository": None,
        "dependencies": 1,
    }


def summary(versions, created="2019-01-01T00:00:00Z"):
    return {
        "name": "color-fmt",
        "missing": False,
        "created": created,
        "modified": None,
        "latest": None,
        "maintainers": ["maintainer"],
        "versions": versions,
    }


def upgrade(before="1.4.2", after="1.4.3"):
    return Change("upgraded", "color-fmt", before, after, compared_with=before)


def cells_fired(result):
    return {cell for cell, state in result.cells.items() if state == "fired"}


def test_hijacked_release_is_blocked_with_every_signal_named():
    data = summary(
        {
            "1.0.0": version("2024-05-01T00:00:00Z", publisher="maintainer"),
            "1.4.2": version(
                "2026-01-10T00:00:00Z", publisher="GitHub Actions", trusted=True, provenance=True
            ),
            "1.4.3": version(
                "2026-03-01T07:00:00Z",
                publisher="maintainer",
                scripts={"postinstall": "node bundle.js"},
            ),
        }
    )
    result = check(upgrade(), data, [], [], NOW)
    assert result.level == "block"
    assert cells_fired(result) == {"script", "provenance", "age"}
    titles = [s.title for s in result.signals]
    assert "Provenance dropped" in titles
    assert "New install script" in titles
    assert "Published 5 hours ago" in titles
    assert result.reasons == [
        "Provenance dropped and a new install script",
        "A version only hours old that runs a new install script",
    ]
    assert result.blocking == {"script", "provenance", "age"}


def test_routine_patch_is_quiet():
    data = summary(
        {
            "2.0.0": version("2025-06-01T00:00:00Z", provenance=True),
            "2.0.1": version("2025-09-01T00:00:00Z", provenance=True),
        }
    )
    result = check(upgrade("2.0.0", "2.0.1"), data, [], [], NOW)
    assert result.level == "good"
    assert set(result.cells.values()) == {"clear"}


def test_known_publisher_is_a_note_and_new_one_needs_a_look():
    versions = {
        "1.0.0": version("2024-01-01T00:00:00Z", publisher="alice"),
        "1.1.0": version("2024-06-01T00:00:00Z", publisher="bob"),
        "1.2.0": version("2025-01-01T00:00:00Z", publisher="alice"),
        "1.3.0": version("2025-06-01T00:00:00Z", publisher="mallory"),
    }
    seen = check(upgrade("1.1.0", "1.2.0"), summary(versions), [], [], NOW)
    assert [(s.level, s.title) for s in seen.signals] == [
        ("note", "Different publisher, seen before")
    ]
    first = check(upgrade("1.2.0", "1.3.0"), summary(versions), [], [], NOW)
    assert first.level == "review"
    assert first.signals[0].title == "First release by this publisher"


def test_install_script_unchanged_is_only_a_note():
    scripts = {"postinstall": "node install.js"}
    data = summary(
        {
            "0.19.0": version("2024-01-01T00:00:00Z", scripts=scripts),
            "0.25.0": version("2025-01-01T00:00:00Z", scripts=scripts),
        }
    )
    result = check(upgrade("0.19.0", "0.25.0"), data, [], [], NOW)
    assert result.level == "note"


def test_removed_version_blocks():
    data = summary({"1.4.2": version("2025-01-01T00:00:00Z")})
    result = check(upgrade(), data, [], [], NOW)
    assert result.level == "block"
    assert result.signals[0].title == "This version is no longer on the registry"


def advisory(id_, severity, fixed=("2.0.0",)):
    return {
        "id": id_,
        "aliases": [],
        "summary": "Prototype pollution",
        "severity": severity,
        "published": None,
        "fixed": list(fixed),
        "url": "",
    }


def test_advisories_new_still_present_and_fixed():
    data = summary(
        {"1.4.2": version("2025-01-01T00:00:00Z"), "1.4.3": version("2025-02-01T00:00:00Z")}
    )
    old = advisory("GHSA-old", "HIGH")
    still = advisory("GHSA-still", "HIGH")
    new = advisory("GHSA-new", "MODERATE")
    result = check(upgrade(), data, [still, new], [old, still], NOW)
    titles = {s.title: s.level for s in result.signals}
    assert titles == {
        "Still affected: GHSA-still": "note",
        "Moderate advisory: GHSA-new": "review",
        "Fixes 1 advisory": "good",
    }
    assert [a["id"] for a in result.fixed_advisories] == ["GHSA-old"]


def test_malicious_report_blocks():
    data = summary(
        {"1.4.2": version("2025-01-01T00:00:00Z"), "1.4.3": version("2025-02-01T00:00:00Z")}
    )
    result = check(upgrade(), data, [advisory("MAL-2025-1", "MALICIOUS", ())], [], NOW)
    assert result.level == "block"
    assert result.signals[0].detail.endswith("No fix yet.")


def test_git_dependency_is_not_looked_up():
    change = Change("added", "internal-ui", None, "3.0.0", source="git")
    result = check(change, None, [], [], NOW)
    assert result.cells["origin"] == "fired"
    assert result.signals[0].title == "Installed from a git repository"


def test_new_package_name():
    change = Change("added", "color-fmt", None, "0.1.0")
    data = summary({"0.1.0": version("2026-02-20T00:00:00Z")}, created="2026-02-20T00:00:00Z")
    result = check(change, data, [], [], NOW)
    assert "Package created 9 days ago" in [s.title for s in result.signals]
