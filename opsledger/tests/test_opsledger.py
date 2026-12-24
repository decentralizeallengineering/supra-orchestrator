"""The old command still works, on the old files, and says what replaced it."""
import opsledger


def test_old_command_still_works(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("OPSLEDGER_DIR", raising=False)
    monkeypatch.setenv("SUPRA_HOME", str(tmp_path / "elsewhere"))
    (tmp_path / "plan.txt").write_text("- Send the report\n- Archive old folders\n")
    for argv in (["op", "new", "move", "plan.txt"], ["ask", "add", "move", "General", "Add an export"], ["ask", "list"],
                 ["status", "A1", "DONE", "--evidence", "abc123"], ["--dir", "ops", "score"], ["intake", "plan.txt"]):
        assert opsledger.main(argv) == 0, argv
    out = capsys.readouterr()
    assert "Overall: **33.3%**" in out.out and (tmp_path / "ops" / "ledger.json").exists()
    assert "supra order" in out.err
