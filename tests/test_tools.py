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

    @patch("preflight.web.get")
    def test_web_deleted_test(self, fetch):
        fetch.side_effect = [dict(changed_files=1, additions=0, deletions=3,
                                  body="## Summary\nFix. No AI was used."),
                             [dict(filename="test_calc.py", patch="-assert calc() == 1")]]
        report = web.analyze("https://github.com/owner/repo/pull/123")
        self.assertEqual(report["decision"], "BLOCKED")
