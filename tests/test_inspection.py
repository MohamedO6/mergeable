import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pullflight
import mergeable
from preflight import commands, web


class Inspection(unittest.TestCase):
    def test_legacy_module_alias(self):
        self.assertIs(mergeable, pullflight)

    @patch("preflight.commands.shutil.which", return_value="/tools/git")
    @patch("preflight.commands.subprocess.run")
    def test_failed_version_probe_is_not_success(self, run, which):
        for response in (subprocess.CompletedProcess([], 1, "", "diagnostic"),
                         subprocess.CompletedProcess([], 0, "", "")):
            run.return_value = response
            self.assertIsNone(commands._tool_version("git"))
        run.side_effect = subprocess.TimeoutExpired("git", 10)
        self.assertIsNone(commands._tool_version("git"))

    @patch("preflight.commands._tool_version", return_value="1.0")
    @patch("preflight.commands.subprocess.run")
    def test_doctor_local_and_invalid_config(self, run, version):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / ".pullflight.toml").write_text("minimum=101\n")
            report = commands.doctor(tmp)
            self.assertFalse(report["ok"])
            self.assertFalse(any("auth" in call.args[0] for call in run.call_args_list))

    def test_invalid_repository_stops_before_network(self):
        for repo in ("org/..", "org/.", "org/sub/path", "-option/name"):
            with self.subTest(repo=repo), self.assertRaises(ValueError):
                commands.issue_report(repo, 1, fetch=lambda _: self.fail("unexpected fetch"))

    @patch("preflight.web.urlopen")
    def test_single_public_get_and_invisible_issue_template(self, opener):
        body = "<!-- expected error " + "word " * 25 + "-->"
        opener.return_value.__enter__.return_value.read.return_value = json.dumps(
            dict(state="open", body=body, labels=[], title="Check me")).encode()
        result = commands.issue_report("org/project", 12)
        opener.assert_called_once_with("https://api.github.com/repos/org/project/issues/12", timeout=15)
        self.assertFalse(result["ready"])
        self.assertEqual(result["signals"]["body_words"], 0)

    def test_reject_invalid_pr_refs(self):
        for ref in ("org/..#12", "org/repo/path#12", "https://github.com/o/r/pull/42oops", "0"):
            with self.subTest(ref=ref), self.assertRaises(ValueError):
                pullflight.parse_pr_ref(ref)

    def test_policy_rejects_external_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            (root.parent / "policy.md").write_text("outside")
            self.assertIsNone(commands.git.read(root, "../policy.md"))
