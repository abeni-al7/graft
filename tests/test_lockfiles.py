import pytest

from graft.lockfiles import LockfileError, detect, parse
from graft.model import PackageKey as K


def test_npm_resolves_nested_copies_and_workspaces(fixture_text):
    lock = parse(fixture_text("npm-base.json"), "package-lock.json")
    assert lock.format == "npm (lockfile v3)"
    assert K("router", "1.0.0") in lock.roots and K("router", "2.0.0") in lock.roots
    # Node's lookup: the workspace's own router gets its own path-util, the root one the hoisted.
    assert lock.edges[K("router", "2.0.0")] == {K("path-util", "2.0.0")}
    assert lock.edges[K("router", "1.0.0")] == {K("path-util", "1.0.0")}
    assert lock.packages[K("string-helper", "1.0.0")].dev
    assert not lock.packages[K("path-util", "1.0.0")].dev
    assert all(key.name != "admin" for key in lock.packages)


def test_npm_lockfile_v1_is_refused_with_advice():
    with pytest.raises(LockfileError, match="npm 7"):
        parse('{"lockfileVersion": 1, "dependencies": {}}', "package-lock.json")


def test_pnpm_v9_with_peers_alias_and_link(fixture_text):
    lock = parse(fixture_text("pnpm-v9.yaml"), "pnpm-lock.yaml")
    assert K("react-dom", "18.2.0") in lock.roots
    assert K("string-wrap", "1.0.0") in lock.roots  # alias resolves to the real name
    assert lock.edges[K("react-dom", "18.2.0")] == {K("react", "18.2.0"), K("@scope/util", "2.0.0")}
    assert lock.packages[K("vitest", "1.0.0")].dev
    assert lock.packages[K("vitest", "1.0.0")].source == "other registry"
    # @scope/util is reachable from a production dependency, so it isn't dev-only.
    assert not lock.packages[K("@scope/util", "2.0.0")].dev


def test_pnpm_v6(fixture_text):
    lock = parse(fixture_text("pnpm-v6.yaml"))
    assert lock.roots == {K("chalk", "5.3.0")}
    assert lock.edges[K("chalk", "5.3.0")] == {K("ansi-styles", "6.2.1")}


def test_yarn_classic(fixture_text):
    lock = parse(fixture_text("yarn.lock"), "yarn.lock")
    assert lock.packages[K("@babel/code-frame", "7.12.13")].source == "registry"
    assert K("strip-ansi", "6.0.1") in lock.packages  # alias uses the real name
    assert lock.edges[K("@babel/highlight", "7.13.10")] == {K("js-tokens", "4.0.0")}
    # yarn.lock has no list of direct dependencies; packages without parents stand in.
    assert lock.roots == {K("@babel/code-frame", "7.12.13"), K("strip-ansi", "6.0.1")}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("__metadata:\n  version: 6\n", "Berry"),
        ("hello world", "couldn't tell"),
        ('{"lockfileVersion": 3}', "no 'packages'"),
        ("lockfileVersion: '5.4'\n", "versions 6 and 9"),
        ("{ not json", "valid npm"),
    ],
)
def test_unreadable_input_names_the_problem(text, message):
    with pytest.raises(LockfileError, match=message):
        parse(text)


def test_detect_by_filename_beats_content():
    assert detect("", "pnpm-lock.yaml") == "pnpm"
