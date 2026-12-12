from graft.versions import Version, newer


def test_semver_precedence():
    ordered = [
        "1.0.0-alpha",
        "1.0.0-alpha.1",
        "1.0.0-beta",
        "1.0.0-beta.2",
        "1.0.0-beta.11",
        "1.0.0-rc.1",
        "1.0.0",
        "1.0.1",
        "1.10.0",
        "2.0.0",
        "not-a-version",
    ]
    assert sorted(reversed(ordered), key=Version) == ordered


def test_newer():
    assert newer("4.21.2", "4.17.1")
    assert not newer("1.0.0-rc.1", "1.0.0")
