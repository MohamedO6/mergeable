import base64
import re
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from unittest.mock import patch

from preflight import commands, web


class Tools(unittest.TestCase):
    def test_installer_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(commands.install(tmp))
            self.assertTrue((target / "references/evidence.md").is_file())
            with self.assertRaises(ValueError):
                commands.install(tmp)

    def test_installed_skill_is_self_contained(self):
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(commands.install(tmp))
            text = (target / "SKILL.md").read_text(encoding="utf-8")
            linked = set(re.findall(r"`((?:references|templates)/[^`]+)`", text))
            self.assertIn("templates/pr-description.md", linked)
            for name in linked:
                self.assertTrue((target / name).is_file(), name)

    def public_policy(self, repos, repo="acme/app", error=404):
        """Run a public lookup against {repo: {path: text}}."""
        def get(path):
            name, kind, ref = re.fullmatch(r"([^/]+/[^/]+)/git/(trees|blobs)/(.+)", path).groups()
            if name not in repos:
                raise HTTPError(path, error, "error", {}, None)
            if kind == "trees":
                return dict(tree=[dict(path=p, sha=p, type="blob") for p in repos[name]])
            return dict(content=base64.b64encode(repos[name][ref].encode()).decode())
        with patch("preflight.web.get", side_effect=get):
            return commands.policy(".", repo)

    def test_policy_inherits_owner_defaults(self):
        org = {"CONTRIBUTING.md": "Disclose AI use.", "AI_POLICY.md": "No AI."}
        report = self.public_policy({"acme/app": {"README.md": ""}, "acme/.github": org})
        # AI_POLICY.md is not a file GitHub inherits.
        self.assertEqual(report["AI"], ["acme/.github:CONTRIBUTING.md:1 Disclose AI use."])

    def test_policy_lists_project_then_owner(self):
        # Flask's layout: a docs stub, a lowercase template, rules in pallets/.github.
        report = self.public_policy({
            "acme/app": {"docs/contributing.rst": "See the AI guide.",
                         ".github/pull_request_template.md": "Used AI?",
                         ".github/PULL_REQUEST_TEMPLATE/bug.md": "AI again?",
                         "src/contributing.md": "AI in the wrong folder"},
            "acme/.github": {"CONTRIBUTING.md": "AI PRs are closed."}})
        self.assertEqual(report["AI"], [
            ".github/PULL_REQUEST_TEMPLATE/bug.md:1 AI again?",
            ".github/pull_request_template.md:1 Used AI?",
            "docs/contributing.rst:1 See the AI guide.",
            "acme/.github:CONTRIBUTING.md:1 AI PRs are closed."])

    def test_local_policy_finds_any_case_and_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / ".github" / "PULL_REQUEST_TEMPLATE"
            folder.mkdir(parents=True)
            (folder / "bug.md").write_text("Used AI?")
            (Path(tmp) / "contributing.rst").write_text("Disclose AI use.")
            self.assertEqual(commands.policy(tmp)["AI"], [
                "contributing.rst:1 Disclose AI use.",
                ".github/PULL_REQUEST_TEMPLATE/bug.md:1 Used AI?"])

    def test_policy_without_owner_defaults(self):
        self.assertEqual(self.public_policy({"acme/app": {}})["AI"], ["Unknown"])
        with self.assertRaises(HTTPError):  # a rate limit is not "no policy"
            self.public_policy({"acme/app": {}}, error=403)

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
