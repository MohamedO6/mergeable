import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from preflight import commands, web


class Tools(unittest.TestCase):
    def test_installer_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(commands.install(tmp))
            self.assertTrue((target / "references/evidence.md").is_file())
            with self.assertRaises(ValueError):
                commands.install(tmp)

    def test_policy_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "CONTRIBUTING.md").write_text("\nDisclose AI use.")
            report = commands.policy(tmp)
            self.assertEqual(report["AI"], ["CONTRIBUTING.md:2 Disclose AI use."])
            self.assertEqual(report["tests"], ["Unknown"])

    def test_only_github_urls(self):
        with self.assertRaises(ValueError):
            web.analyze("https://example.com/owner/repo/pull/123")

    def test_doctor_reports_required_tools(self):
        report = commands.doctor(".")
        names = {c["name"]: c["status"] for c in report["checks"]}
        self.assertEqual(names["python"], "pass")
        self.assertEqual(names["git"], "pass")
        self.assertTrue(report["ok"])

    def test_issue_report_signals_and_blockers(self):
        def fetch(path):
            return dict(state="open", html_url="https://example.invalid/1",
                        title="Crash", assignees=[], comments=2,
                        labels=[{"name": "good first issue"}],
                        body="Steps to reproduce: run the loader on an "
                             "empty config file from a fresh checkout. "
                             "Expected the documented defaults, actual a "
                             "traceback error before any output appears.")
        report = commands.issue_report("owner/repo", 1, fetch=fetch)
        self.assertTrue(report["ready"])
        self.assertTrue(report["signals"]["new_contributor_label"])

        def fetch_closed(path):
            return dict(state="closed", assignees=[{"login": "x"}],
                        labels=[], body="broken", comments=0)
        report = commands.issue_report("owner/repo", 2, fetch=fetch_closed)
        self.assertFalse(report["ready"])
        self.assertGreaterEqual(len(report["blockers"]), 3)

    @patch("preflight.web.get")
    def test_web_deleted_test(self, fetch):
        fetch.side_effect = [dict(changed_files=1, additions=0, deletions=3,
                                  body="## Summary\nFix. No AI was used."),
                             [dict(filename="test_calc.py", patch="-assert calc() == 1")]]
        report = web.analyze("https://github.com/owner/repo/pull/123")
        self.assertEqual(report["decision"], "BLOCKED")
