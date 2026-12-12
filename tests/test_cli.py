from graft import cli


def test_bad_file_exits_2(tmp_path, capsys):
    bad = tmp_path / "package-lock.json"
    bad.write_text('{"lockfileVersion": 1}')
    assert cli.main(["audit", str(bad), "--no-cache"]) == 2
    assert "npm 7" in capsys.readouterr().err


def test_missing_file_exits_2(tmp_path, capsys):
    assert cli.main(["audit", str(tmp_path / "nope.json")]) == 2
    assert "No such file" in capsys.readouterr().err
