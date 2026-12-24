"""Many sessions write at the same moment: nothing is lost."""
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
N = 40


@pytest.mark.parametrize("args,name,per_row", [
    (["order", "new", "ask number {}"], "ORDERS.md", "ask number"),
    (["state", "add", "step {} RESULT: DONE - ok"], "STATE.md", "RESULT:"),
    (["facts", "add", "fact {}"], "FACTS.md", "fact "),
    (["job", "add", "j{}", "w", "r.md", "work"], "jobs.tsv", "running"),
    (["order", "ask", "add", "O1", "W", "{0}{0}{0}{0}", "--force"], "ops/ledger.md", "| OPEN |"),
])
def test_forty_writers_keep_forty_rows(tmp_path, args, name, per_row):
    env = dict(os.environ, SUPRA_HOME=str(tmp_path), PYTHONPATH=str(ROOT))
    if name.startswith("ops"):
        (tmp_path / "empty.txt").write_text("")
        for a in (["order", "new", "x"], ["order", "split", "O1", str(tmp_path / "empty.txt")]):
            subprocess.run([sys.executable, "-m", "supra", *a], env=env, check=True)
    ps = [subprocess.Popen([sys.executable, "-m", "supra", *[a.format(i) for a in args]], env=env, stdout=subprocess.DEVNULL)
          for i in range(N)]
    assert [p.wait(timeout=60) for p in ps] == [0] * N
    rows = [ln for ln in (tmp_path / name).read_text().splitlines() if per_row in ln]
    assert len(rows) == len({r.split("|")[1] if "|" in r else r for r in rows}) == N
