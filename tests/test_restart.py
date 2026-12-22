"""Tests for restart/, on a private tmux server. Run: python3 -m unittest discover -s tests"""
import glob
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent / "restart"


@unittest.skipUnless(shutil.which("tmux"), "needs tmux")
class Restart(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.env = {k: v for k, v in os.environ.items() if k not in ("TMUX", "TMUX_PANE")}
        self.env.update(RESUME_DIR=self.d, TMUX_TMPDIR=self.d, RESUME_NET="", RESUME_READY="SESSION-UP", RESUME_WAIT="4",
                        RESUME_PARK=self.d + "/scratch", RESTART_RUN="echo", RESTART_SETTLE="0")

    def tearDown(self):
        subprocess.run(["tmux", "kill-server"], env=self.env, capture_output=True)
        shutil.rmtree(self.d)

    def run_it(self, script, *a):
        return subprocess.run(["bash", str(ROOT / script), *a], env=self.env, capture_output=True, text=True, timeout=40)

    def listed(self, cmd):
        Path(self.d, "list.tsv").write_text("one\t%s\t%s\n" % (self.d, cmd))

    def log(self):
        return Path(self.d, "log").read_text()

    def test_starts_the_list_once_and_retires_it(self):
        self.listed("echo 'SESSION-UP'")
        self.assertEqual(self.run_it("sessions-resume.sh").returncode, 0)
        self.assertIn("one is up", self.log())
        self.assertFalse(os.path.exists(self.d + "/list.tsv"))
        self.assertEqual(len(glob.glob(self.d + "/done-*.tsv")), 1)
        before = self.log()
        self.run_it("sessions-resume.sh")
        self.assertEqual(self.log(), before)

    def test_a_session_that_does_not_come_up_is_reported(self):
        self.listed("echo broken-start")
        self.assertEqual(self.run_it("sessions-resume.sh").returncode, 1)
        self.assertIn("one NOT up", self.log())
        self.assertIn("broken-start", self.log())

    def test_answers_the_trust_question(self):
        self.listed("printf 'Do you trust this folder?\\n❯ 1. Yes\\n'; read x; clear; echo SESSION-UP")
        self.assertEqual(self.run_it("sessions-resume.sh").returncode, 0, self.log())

    def test_scratch_folder_survives(self):
        self.listed("echo SESSION-UP")
        os.mkdir(self.d + "/scratch")
        Path(self.d, "scratch", "f").write_text("x")
        self.assertIn("systemctl reboot", self.run_it("planned-restart.sh").stdout)
        self.assertFalse(os.path.exists(self.d + "/scratch"))
        self.run_it("sessions-resume.sh")
        self.assertTrue(os.path.exists(self.d + "/scratch/f"))

    def test_no_power_off_without_a_wake_alarm(self):
        self.env["RESTART_RUN"] = "false"
        r = self.run_it("planned-restart.sh", "240")
        self.assertEqual(r.returncode, 1)
        self.assertIn("not powering off", r.stderr)
        self.env["RESTART_RUN"] = "echo"
        self.assertIn("systemctl poweroff", self.run_it("planned-restart.sh", "240").stdout)


if __name__ == "__main__":
    unittest.main()
