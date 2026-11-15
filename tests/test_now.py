import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from supra.cli import main


def make_ws(tmp_path, monkeypatch):
    monkeypatch.setenv("SUPRA_HOME", str(tmp_path))
    monkeypatch.setenv("SUPRA_NOW", "2026-03-01 09:00")
    return tmp_path


ws = pytest.fixture(make_ws)


def test_page_shows_last_verdict_line_of_the_result_file(ws, capsys):
    (ws / "r1.md").write_text("table\nVERDICT: PARTIAL first\nmore\n**VERDICT: DONE 3 tests**\n")
    assert main(["job", "add", "j1", "worker-a", "r1.md", "build", "the", "thing"]) == 0
    assert main(["job", "add", "j2", "worker-b", "missing.md", "other"]) == 0
    assert main(["now", "--stdout"]) == 0
    out = capsys.readouterr().out
    assert "## Jobs open: 2" in out
    assert "| j1 | running (file says ended) | worker-a | build the thing | VERDICT: DONE 3 tests |" in out
    assert "no file" in out


def test_changes_are_logged_and_since_prints_them_once(ws, capsys, monkeypatch):
    main(["job", "add", "j1", "w", "r1.md", "x"])
    main(["now"])                                    # first run: baseline, no changes
    assert not (ws / "now-changes.tsv").exists()
    (ws / "r1.md").write_text("VERDICT: DONE ok\n")
    main(["job", "set", "j1", "done"])
    monkeypatch.setenv("SUPRA_NOW", "2026-03-01 09:05")
    main(["now"])
    log = (ws / "now-changes.tsv").read_text()
    assert "job.j1\trunning / no file\tdone / VERDICT: DONE ok" in log
    page = (ws / "NOW.md").read_text()
    assert "## Jobs open: 0" in page and "job.j1" in page
    capsys.readouterr()
    sf = str(ws / "hook.json")
    main(["now", "--since", sf])
    assert "[NOW changes since your last turn: 1" in capsys.readouterr().out
    main(["now", "--since", sf])
    assert capsys.readouterr().out == ""            # nothing new the second time


def test_now_d_section_and_dead_source(ws, capsys):
    d = ws / "now.d"
    d.mkdir()
    ok = d / "disk"
    ok.write_text("#!/bin/sh\necho free 40G\n")
    ok.chmod(0o755)
    bad = d / "broken"
    bad.write_text("#!/nonexistent/interp\n")
    bad.chmod(0o755)
    main(["now", "--stdout"])
    out = capsys.readouterr().out
    assert "## disk\n- free 40G" in out
    assert "Source errors: broken" in out


def test_wake_appends_one_line(ws):
    main(["wake", "digest", "2", "changes;", "NOW.md"])
    main(["wake", "hq", "inbox"])
    assert (ws / "wake.log").read_text().splitlines() == ["09:00 digest 2 changes; NOW.md", "09:00 hq inbox"]


def test_job_add_twice_and_set_unknown_fail(ws):
    assert main(["job", "add", "j1", "w", "r.md", "x"]) == 0
    assert main(["job", "add", "j1", "w", "r.md", "x"]) == 1
    assert main(["job", "set", "nope", "done"]) == 1

