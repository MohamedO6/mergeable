import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from preflight.verify import verify


class Replay(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.git("init")
        for x in (1, 2):
            (self.root / "calc.py").write_text(f"x={x}\n")
            if x == 2:
                (self.root / "test_calc.py").write_text("import calc\nassert calc.x == 2\n")
            self.git("add", ".")
            self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                     "-c", "commit.gpgsign=false", "commit", "-m", "fixture")

    def git(self, *args):
        subprocess.check_output(["git", "-C", str(self.root), *args])

    def test_snapshots(self):
        def runner(cmd, **kwargs):
            path = Path(cmd[cmd.index("--mount")+1].split("src=")[1].split(",dst=")[0])
            self.assertIn("--network=none", cmd)
            self.assertTrue((path / "test_calc.py").exists())
            old = (path / "calc.py").read_text() == "x=1\n"
            return subprocess.CompletedProcess(cmd, int(old), b"", b"")
        report = verify(self.root, "HEAD~1", "python", ["python", "test_calc.py"], runner)
        self.assertTrue(report["fail_to_pass"])

    @unittest.skipUnless(os.getenv("MERGEABLE_TEST_DOCKER"), "Requires Docker")
    def test_container(self):
        report = verify(self.root, "HEAD~1", "python:3.11-slim", ["python", "test_calc.py"])
        self.assertTrue(report["fail_to_pass"])
        self.assertIn("AssertionError", report["before"]["output"])
