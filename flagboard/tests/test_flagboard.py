import pytest

import flagboard


@pytest.fixture
def flag(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("FLAG_BOARD", str(tmp_path / "b" / "flags.tsv"))

    def run(*a):
        rc = flagboard.main(list(a))
        return rc, capsys.readouterr().out.strip()
    return run


def test_raise_list_close(flag):
    _, fid = flag("two tools\tdo one job", "--fix", "delete one", "--urgent", "--tag", "bloat")
    assert "two tools do one job  | fix: delete one" in flag("list", "--urgent", "--tag", "bloat")[1]
    assert flag("list", "--tag", "other")[1] == ""
    assert flag("close", fid, "deleted the older one")[0] == 0
    assert flag("list")[1] == ""
    assert "closed: deleted the older one" in flag("list", "--all")[1]
    assert flag("close", fid, "again")[0] == 1


def test_harvest_skips_a_reworded_repeat_until_the_flag_is_closed(flag, tmp_path):
    one, two, other = (tmp_path / n for n in ("job-r1.txt", "job-r2.txt", "else-r1.txt"))
    one.write_text("Done.\n- FLAG: the counter only counts memory tools, not work tools\nno FLAG: here in a sentence\n")
    two.write_text("FLAG: the counter ignores work tools, only memory tools count\nFLAG URGENT: the prompt packs six unrelated files\n")
    other.write_text("FLAG: the counter only counts memory tools, not work tools\n")
    assert flag("harvest", str(one))[1] == "harvested 1, repeats skipped 0"
    assert flag("harvest", str(two))[1] == "harvested 1, repeats skipped 1"
    assert flag("harvest", str(other))[1] == "harvested 1, repeats skipped 0"
    flag("close", flag("list")[1].splitlines()[-1].split()[0], "fixed")
    assert flag("harvest", str(two))[1] == "harvested 1, repeats skipped 1"


def test_merge_adds_only_what_is_missing(flag, tmp_path, monkeypatch):
    flag("first point here")
    copy = tmp_path / "copy.tsv"
    copy.write_text((tmp_path / "b" / "flags.tsv").read_text())
    monkeypatch.setenv("FLAG_BOARD", str(tmp_path / "new.tsv"))
    assert flag("merge", str(copy))[1] == "merged 1"
    assert flag("merge", str(copy))[1] == "merged 0"
