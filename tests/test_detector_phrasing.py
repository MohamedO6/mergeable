"""Regression tests from real-world use (23 PRs, 2026-12-22): four
detectors rejected honest phrasing. Each fix widens acceptance of
equivalent wording while genuinely missing disclosure / evidence /
tests / template answers must still fail."""
import unittest

import pullflight


def disclosure(text):
    return pullflight.check_description(text)[2]["status"]


def evidence(text):
    return pullflight.check_description(text)[1]["status"]


class TestDisclosurePhrasing(unittest.TestCase):
    def test_equivalent_phrasings_pass(self):
        for text in [
            "Prepared with AI assistance; I reviewed every line.",
            "This change was prepared with AI assistance.",
            "Written with the help of AI, then edited by hand.",
            "AI assistance was used for the first draft.",
            "Assisted by AI (Claude) for the test cases.",
            "I used Claude to draft this and verified it myself.",
            "No AI assistance was used.",
            "AI-assisted change, human-reviewed.",
        ]:
            self.assertEqual(disclosure(text), "pass", text)

    def test_ai_as_subject_is_not_disclosure(self):
        for text in [
            "Fixes the AI model loading bug.",
            "This works without AI features enabled.",
            "Improves AI inference speed by 2x.",
            "A security disclosure was filed.",
            "",
        ]:
            self.assertEqual(disclosure(text), "fail", text)


class TestBeforeAfterEvidence(unittest.TestCase):
    BODY = ("## Summary\nThe parser dropped empty fields and returned "
            "wrong rows for real inputs.\n\n")

    def test_before_after_headings_pass(self):
        text = (self.BODY + "## Before\n`parse('a,,b')` returned two rows.\n\n"
                "## After\n`parse('a,,b')` returns three rows.\n\n"
                "AI-assisted.")
        self.assertEqual(evidence(text), "pass")

    def test_before_after_labels_pass(self):
        text = (self.BODY + "Before: `f(0)` raised ValueError on valid input.\n"
                "After: `f(0)` returns 0.0 as documented.\n\nAI-assisted.")
        self.assertEqual(evidence(text), "pass")

    def test_bold_before_after_pass(self):
        text = (self.BODY + "**Before**\nCrash on empty input every time.\n\n"
                "**After**\nEmpty input returns an empty result.\n\nAI-assisted.")
        self.assertEqual(evidence(text), "pass")

    def test_one_side_only_warns(self):
        text = self.BODY + "## Before\nIt crashed.\n\nAI-assisted."
        self.assertEqual(evidence(text), "warn")

    def test_prose_before_after_is_not_evidence(self):
        text = (self.BODY + "After merging this, CI should be green. "
                "Before that, please take a look when you can.\n\nAI-assisted.")
        self.assertNotEqual(evidence(text), "pass")


class TestInlineTests(unittest.TestCase):
    def test_doctest_in_source_file_passes(self):
        check = pullflight.check_tests(
            ["patsy/contrast.py"], tests_changed=None,
            test_contents={"patsy/contrast.py":
                           "    >>> contrast(1, 2)\n    -1\n"},
        )
        self.assertEqual(check["status"], "pass")
        self.assertIn("inline", check["detail"])

    def test_test_function_beside_code_passes(self):
        check = pullflight.check_tests(
            ["src/calc.py"], tests_changed=None,
            test_contents={"src/calc.py":
                           "def test_add():\n    assert add(1, 2) == 3\n"},
        )
        self.assertEqual(check["status"], "pass")

    def test_rust_inline_test_passes(self):
        check = pullflight.check_tests(
            ["src/lib.rs"], tests_changed=None,
            test_contents={"src/lib.rs":
                           "#[test]\nfn adds() { assert_eq!(add(1, 2), 3); }\n"},
        )
        self.assertEqual(check["status"], "pass")

    def test_bare_assert_in_production_code_earns_nothing(self):
        check = pullflight.check_tests(
            ["src/calc.py"], tests_changed=None,
            test_contents={"src/calc.py": "def add(a, b):\n    assert a > 0\n    return a + b\n"},
        )
        self.assertEqual(check["status"], "fail")

    def test_trivial_inline_test_earns_nothing(self):
        check = pullflight.check_tests(
            ["src/calc.py"], tests_changed=None,
            test_contents={"src/calc.py": "def test_add():\n    assert True\n"},
        )
        self.assertEqual(check["status"], "fail")

    def test_doctest_without_expected_output_earns_nothing(self):
        check = pullflight.check_tests(
            ["src/calc.py"], tests_changed=None,
            test_contents={"src/calc.py": "    >>> add(1, 2)\n"},
        )
        self.assertEqual(check["status"], "fail")

    def test_no_tests_still_fails(self):
        check = pullflight.check_tests(["src/calc.py"], tests_changed=None)
        self.assertEqual(check["status"], "fail")

    def test_diff_extraction_keeps_inline_and_drops_plain_source(self):
        diff = (
            "diff --git a/src/calc.py b/src/calc.py\n--- a/src/calc.py\n"
            "+++ b/src/calc.py\n@@ -1 +1,3 @@\n+def test_add():\n"
            "+    assert add(1, 2) == 3\n"
            "diff --git a/src/other.py b/src/other.py\n--- a/src/other.py\n"
            "+++ b/src/other.py\n@@ -1 +1,2 @@\n+assert ready\n"
        )
        contents = pullflight.extract_test_contents_from_diff(diff)
        self.assertIn("src/calc.py", contents)
        self.assertNotIn("src/other.py", contents)


TEMPLATE = """
## Summary

## Checklist
- [ ] Tests added or updated
- [ ] Documentation updated
"""


class TestTemplateNA(unittest.TestCase):
    def test_declared_na_checkbox_is_covered(self):
        description = (
            "## Summary\nFix.\n\n## Checklist\n"
            "- [x] Tests added or updated\n"
            "- [ ] Documentation updated — N/A, no user-facing change\n"
        )
        check = pullflight.check_template_compliance(description, TEMPLATE)
        self.assertEqual(check["status"], "pass")
        self.assertEqual(check["points"], 10)

    def test_not_applicable_wording_is_covered(self):
        description = (
            "## Summary\nFix.\n\n## Checklist\n"
            "- [ ] Tests added or updated (not applicable: docs only)\n"
            "- [x] Documentation updated\n"
        )
        check = pullflight.check_template_compliance(description, TEMPLATE)
        self.assertEqual(check["status"], "pass")

    def test_unchecked_without_na_still_missing(self):
        description = (
            "## Summary\nFix.\n\n## Checklist\n"
            "- [ ] Tests added or updated\n"
            "- [x] Documentation updated\n"
        )
        check = pullflight.check_template_compliance(description, TEMPLATE)
        self.assertEqual(check["status"], "warn")
        self.assertIn("unchecked", check["detail"])

    def test_na_elsewhere_does_not_cover_checkbox(self):
        description = (
            "## Summary\nFix. Migration notes: N/A.\n\n## Checklist\n"
            "- [ ] Tests added or updated\n"
            "- [x] Documentation updated\n"
        )
        check = pullflight.check_template_compliance(description, TEMPLATE)
        self.assertEqual(check["status"], "warn")


if __name__ == "__main__":
    unittest.main()
