import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from supra.cli import main


def test_init_copies_boot_and_brief_kit(tmp_path):
    assert main(["init", str(tmp_path / "f")]) == 0
    for name in ("BOOT.md", "BRIEF.md", "COMMON.md", "LEDGER.md"):
        assert (tmp_path / "f" / name).is_file()


def test_init_says_what_replaced_asks_md(tmp_path, capsys):
    (tmp_path / "ASKS.md").write_text("mine")
    assert main(["init", str(tmp_path)]) == 0
    assert "ASKS.md is no longer used: ORDERS.md" in capsys.readouterr().out
    assert (tmp_path / "ASKS.md").read_text() == "mine"


def test_waiter_command_in_boot_page_ends_on_a_wake_line(tmp_path):
    boot = (Path(__file__).resolve().parent.parent / "supra" / "templates" / "BOOT.md").read_text()
    cmd = re.search(r"`(f=\"\$SUPRA_HOME/wake.log\".*?)`\n", boot).group(1)
    cmd = cmd.replace("sleep 10", "sleep 0.2").replace("sleep 20", "sleep 0")
    env = dict(os.environ, SUPRA_HOME=str(tmp_path), SUPRA_NOW="2026-03-01 09:00", PYTHONPATH=str(Path(__file__).resolve().parent.parent))
    w = subprocess.Popen(["bash", "-c", cmd], stdout=subprocess.PIPE, text=True, env=env)
    time.sleep(1)                                   # the waiter must read the line count first
    subprocess.run([sys.executable, "-m", "supra", "wake", "digest", "2 changes"], env=env, check=True, capture_output=True)
    out, _ = w.communicate(timeout=20)
    assert "wake.log new lines:" in out and "09:00 digest 2 changes" in out
