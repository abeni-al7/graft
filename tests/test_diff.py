from graft.diff import _pair, compare
from graft.lockfiles import parse


def test_compare_lists_upgrades_additions_and_removals(fixture_text):
    base = parse(fixture_text("npm-base.json"))
    head = parse(fixture_text("npm-head.json"))
    changes = {(c.kind, c.name): c for c in compare(base, head)}
    assert set(changes) == {
        ("upgraded", "router"),
        ("added", "color-fmt"),
        ("added", "internal-ui"),
        ("removed", "left-pad"),
    }
    router = changes[("upgraded", "router")]
    assert (router.before, router.after, router.compared_with) == ("1.0.0", "1.1.0", "1.0.0")
    color = changes[("added", "color-fmt")]
    assert color.path == ["router", "color-fmt"]
    assert changes[("added", "internal-ui")].source == "git"


def test_audit_counts_everything_as_added(fixture_text):
    changes = compare(None, parse(fixture_text("npm-base.json")))
    assert {c.kind for c in changes} == {"added"}
    assert len(changes) == 7


def test_new_copy_of_installed_package_is_compared_with_newest_base_version():
    pairs = _pair(["3.0.0"], [])
    assert pairs == [("3.0.0", None)]


def test_pairing_prefers_same_major():
    assert sorted(_pair(["1.2.0", "2.1.0"], ["1.1.0", "2.0.0"])) == [
        ("1.2.0", "1.1.0"),
        ("2.1.0", "2.0.0"),
    ]
