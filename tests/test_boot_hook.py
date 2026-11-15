import os
import subprocess
import sys
import time
from pathlib import Path

HOOK = str(Path(__file__).resolve().parent.parent / "hooks" / "boot_hook.py")


def run(tmp, args=(), tok=None, stdin='{"source": "startup"}'):
    env = dict(os.environ, SUPRA_BOOT_TOKEN_FILE=str(tmp / "tok"), SUPRA_BOOT_LOG=str(tmp / "log"), SUPRA_BOOT_PAGE="ops/BOOT.md")
    env.pop("SUPRA_BOOT_TOKEN", None)
    if tok:
        env["SUPRA_BOOT_TOKEN"] = tok
    return subprocess.run([sys.executable, HOOK, *args], input=stdin, capture_output=True, text=True, env=env)


def test_fire_once_then_consumed(tmp_path):
    tok = run(tmp_path, ["arm", "fresh"]).stdout.strip()
    r = run(tmp_path, tok=tok)
    assert r.returncode == 2 and "Read ops/BOOT.md" in r.stderr and "[machine: boot]" in r.stderr
    assert (tmp_path / "tok.used").exists()
    assert run(tmp_path, tok=tok).returncode == 0          # consumed: a worker with the same variable never fires


def test_wrong_token_no_token_and_stale_do_not_fire(tmp_path):
    tok = run(tmp_path, ["arm", "drill"]).stdout.strip()
    assert run(tmp_path, tok="other").returncode == 0
    assert run(tmp_path).returncode == 0                   # no variable: a normal session
    old = time.time() - 700
    os.utime(tmp_path / "tok", (old, old))
    assert run(tmp_path, tok=tok).returncode == 0
    assert "stale" in (tmp_path / "log").read_text()


def test_drill_text_and_bad_input(tmp_path):
    tok = run(tmp_path, ["arm", "drill"]).stdout.strip()
    r = run(tmp_path, tok=tok, stdin="not json")
    assert r.returncode == 2 and "BOOTED" in r.stderr
