import unittest
from subprocess import CompletedProcess

import pullflight as m
from preflight import rules


class Decisions(unittest.TestCase):
    def test_required_checks_override_percentage(self):
        settings = rules.config(None, profile="strict")
        settings.update(minimum=0, max_files=1, max_lines=2)
        paths = ["calc.py", "test_calc.py"]
        text = "## Summary\nUpdated math. <!-- Fixes #123 -->"
        result = m.score_change(paths, 4, 0, True, text, {"test_calc.py": "assert f()"},
                                "## Risk\n- [ ] Compatibility tested")
        report = rules.decide(result, paths, 4, text, settings, False)
        self.assertEqual(report["decision"], "BLOCKED")
        self.assertEqual(len(report["blockers"]), 6)
        self.assertIn("Link an issue.", report["blockers"])

    def test_docs_skip_evidence_and_tests_only(self):
        settings = rules.config(None, profile="strict")
        settings["minimum"] = 0
        files = ["guide.md"]
        text = "Fixes #123. No AI was used."
        result = m.score_change(files, 1, 0, description=text)
        self.assertEqual(rules.decide(result, files, 1, text, settings, True)["decision"], "PASS")

    def test_invalid_settings(self):
        with self.assertRaises(ValueError):
            rules.config(None, profile="invalid")
        with self.assertRaises(ValueError):
            rules.decide(m.score_change(), [], 0, "", dict(rules.config(None), minimum=101), False)

    def test_gh_failure_does_not_print_diagnostic_contents(self):
        def fake(cmd, **kwargs):
            return CompletedProcess(cmd, 1, "", "auth failed: private diagnostic")
        with self.assertRaisesRegex(ValueError, "gh auth login") as error:
            m.fetch_pr("org/project#1", runner=fake)
        self.assertNotIn("private diagnostic", str(error.exception))

    def test_only_diff_headers_select_test_files(self):
        diff = ("diff --git a/app.txt b/app.txt\n--- a/app.txt\n+++ b/app.txt\n"
                "@@ -0,0 +1,2 @@\n+++ b/test_calc.py\n+assert calc()\n")
        self.assertEqual(m.extract_test_contents_from_diff(diff), {})

    def test_no_deletion_warning_for_literal_hunk_lines(self):
        diff = ("diff --git a/note.md b/note.md\n--- a/note.md\n+++ b/note.md\n"
                "@@ -1 +1 @@\n--- a/test_calc.py\n+++ /dev/null\n")
        self.assertEqual(m.extract_deleted_test_files(diff), [])
