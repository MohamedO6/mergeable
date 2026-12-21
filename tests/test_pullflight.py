"""Tests for the pullflight scoring logic.

Run from the repository root:
    python3 -m unittest discover -s tests -v
"""

import base64
import contextlib
import io
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pullflight


GOOD_DESCRIPTION = """
## Summary
Fixes a crash on empty input by returning the documented defaults.

## Reproduction
On main, before this change, the call raised IndexError.

## Evidence
The new test fails on the base commit and passes with this change
(fail-to-pass). Full suite green.

## AI disclosure
AI-assisted: an agent helped draft this; I reviewed and tested it.
"""

SLOP_DESCRIPTION = "Fixed a bug and improved code quality. Please merge."


def check_by_name(result, name):
    for check in result["checks"]:
        if check["name"] == name:
            return check
    raise AssertionError(f"no check named {name}")


class TestScoring(unittest.TestCase):
    def test_good_pr_scores_high(self):
        result = pullflight.score_change(
            files=["src/config.py", "tests/test_config.py"],
            additions=18,
            deletions=4,
            description=GOOD_DESCRIPTION,
        )
        self.assertEqual(result["score"], 100)
        self.assertIn("ready for a maintainer", result["verdict"])

    def test_slop_pr_scores_low(self):
        result = pullflight.score_change(
            files=[
                "src/a.py", "src/b.py", "src/c.py", "src/d.py",
                "package-lock.json", "dist/bundle.min.js",
                "README.md", ".github/workflows/ci.yml",
            ],
            additions=2400,
            deletions=1800,
            description=SLOP_DESCRIPTION,
        )
        self.assertLess(result["score"], 30)
        self.assertIn("not ready", result["verdict"])

    def test_max_score_is_100(self):
        result = pullflight.score_change()
        self.assertEqual(result["max_score"], 100)
        self.assertEqual(
            sum(c["max_points"] for c in result["checks"]), 100
        )

    def test_unknown_inputs_warn_instead_of_passing(self):
        result = pullflight.score_change()
        for name in ("diff_size", "file_scope", "unrelated_files",
                     "tests_changed"):
            self.assertEqual(check_by_name(result, name)["status"], "warn")

    def test_diff_size_thresholds(self):
        small = pullflight.check_diff_size(40, 10)
        medium = pullflight.check_diff_size(200, 50)
        huge = pullflight.check_diff_size(2000, 1000)
        self.assertEqual(small["status"], "pass")
        self.assertEqual(medium["status"], "warn")
        self.assertEqual(huge["status"], "fail")

    def test_generated_files_fail(self):
        check = pullflight.check_unrelated_files(
            ["src/a.py", "package-lock.json", "dist/app.min.js"]
        )
        self.assertEqual(check["status"], "fail")
        self.assertIn("package-lock.json", check["detail"])

    def test_single_lockfile_warns(self):
        check = pullflight.check_unrelated_files(["src/a.py", "yarn.lock"])
        self.assertEqual(check["status"], "warn")

    def test_ci_file_warns(self):
        check = pullflight.check_unrelated_files(
            ["src/a.py", ".github/workflows/ci.yml"]
        )
        self.assertEqual(check["status"], "warn")

    def test_tests_inferred_from_files(self):
        check = pullflight.check_tests(
            ["src/a.py", "tests/test_a.py"], tests_changed=None
        )
        self.assertEqual(check["status"], "pass")

    def test_no_tests_for_code_change_fails(self):
        check = pullflight.check_tests(["src/a.py"], tests_changed=None)
        self.assertEqual(check["status"], "fail")

    def test_docs_only_change_warns_not_fails(self):
        check = pullflight.check_tests(
            ["README.md", "docs/guide.md"], tests_changed=None
        )
        self.assertEqual(check["status"], "warn")

    def test_explicit_tests_flag_wins(self):
        check = pullflight.check_tests(["src/a.py"], tests_changed=True)
        self.assertEqual(check["status"], "pass")

    def test_description_checks(self):
        summary, evidence, disclosure = pullflight.check_description(
            GOOD_DESCRIPTION
        )
        self.assertEqual(summary["status"], "pass")
        self.assertEqual(evidence["status"], "pass")
        self.assertEqual(disclosure["status"], "pass")

    def test_empty_description_fails_all(self):
        for check in pullflight.check_description(""):
            self.assertEqual(check["status"], "fail")
            self.assertEqual(check["points"], 0)

    def test_no_ai_statement_counts_as_disclosure(self):
        _, _, disclosure = pullflight.check_description(
            "## Summary\nSmall fix.\n\nNo AI was used for this change."
        )
        self.assertEqual(disclosure["status"], "pass")

    def test_verdict_bands(self):
        self.assertIn("ready for a maintainer", pullflight.verdict_for(90))
        self.assertIn("nearly", pullflight.verdict_for(75))
        self.assertIn("needs work", pullflight.verdict_for(60))
        self.assertIn("not ready", pullflight.verdict_for(10))


class TestCli(unittest.TestCase):
    def test_main_exit_code_below_min_score(self):
        with contextlib.redirect_stdout(io.StringIO()):
            code = pullflight.main([
                "--files", "src/a.py",
                "--additions", "5000", "--deletions", "5000",
            ])
        self.assertEqual(code, 1)

    def test_main_missing_description_file_is_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            code = pullflight.main(["--description", "/nonexistent/pr.md"])
        self.assertEqual(code, 2)


class TestTestFileDetection(unittest.TestCase):
    def test_recognises_test_files_across_languages(self):
        for path in (
            "tests/test_config.py", "test_config.py", "config_test.py",
            "conftest.py", "pkg/config_test.go", "src/config.test.ts",
            "src/config.spec.js", "src/__tests__/config.ts",
            "src/test/java/TestConfig.java", "src/ConfigTest.java",
            "spec/config_spec.rb", "config_test.rb", "tests/ConfigTests.cs",
            "src/config_test.cpp", "e2e/login.spec.ts",
        ):
            self.assertTrue(pullflight.is_test_file(path), path)

    def test_does_not_flag_ordinary_files(self):
        for path in (
            "src/config.py", "src/latest.py", "src/attest.py",
            "src/contest.py", "README.md", "src/testing_utils.py",
        ):
            self.assertFalse(pullflight.is_test_file(path), path)


class TestAssertionQuality(unittest.TestCase):
    def test_python_real_assertions(self):
        result = pullflight.analyze_test_content(
            "tests/test_a.py",
            "def test_a():\n    assert load('') == defaults\n",
        )
        self.assertEqual(result["status"], "real")
        self.assertEqual(result["real"], 1)

    def test_python_trivial_assertions(self):
        for source in (
            "def test_a():\n    assert True\n",
            "def test_a():\n    assert 1\n",
            "def test_a():\n    x = 2\n    assert x == x\n",
        ):
            result = pullflight.analyze_test_content("tests/test_a.py", source)
            self.assertEqual(result["status"], "trivial", source)

    def test_python_empty_test_file(self):
        result = pullflight.analyze_test_content(
            "tests/test_a.py", "def test_a():\n    pass\n"
        )
        self.assertEqual(result["status"], "empty")

    def test_python_unittest_and_pytest_idioms(self):
        source = (
            "import pytest\n"
            "class T:\n"
            "    def test_a(self):\n"
            "        self.assertEqual(load(''), defaults)\n"
            "        with pytest.raises(ValueError):\n"
            "            load(None)\n"
        )
        result = pullflight.analyze_test_content("tests/test_a.py", source)
        self.assertEqual(result["status"], "real")
        self.assertGreaterEqual(result["real"], 2)

    def test_python_unparseable_snippet_falls_back_to_patterns(self):
        # Added lines from a diff may not parse as a whole file.
        result = pullflight.analyze_test_content(
            "tests/test_a.py", "    assert load('') == defaults\n"
        )
        self.assertEqual(result["status"], "real")

    def test_other_languages(self):
        cases = [
            ("src/a.test.ts", "expect(load('')).toEqual(defaults)", "real"),
            ("src/a.test.ts", "expect(true).toBe(true)", "trivial"),
            ("pkg/a_test.go", "t.Fatalf(\"got %v\", got)", "real"),
            ("src/ATest.java", "assertEquals(defaults, load(\"\"));", "real"),
            ("src/ATest.java", "assertTrue(true);", "trivial"),
            ("src/a_test.rs", "assert_eq!(load(\"\"), defaults);", "real"),
            ("spec/a_spec.rb", "expect(load('')).to eq(defaults)", "real"),
            ("src/a.test.js", "// TODO: write tests", "empty"),
        ]
        for path, source, expected in cases:
            result = pullflight.analyze_test_content(path, source)
            self.assertEqual(result["status"], expected, (path, source))

    def test_trivial_tests_fail_the_tests_check(self):
        check = pullflight.check_tests(
            ["src/a.py", "tests/test_a.py"], tests_changed=None,
            test_contents={"tests/test_a.py": "def test_a():\n    assert True\n"},
        )
        self.assertEqual(check["status"], "fail")
        self.assertEqual(check["points"], 0)
        self.assertIn("no real assertions", check["detail"])

    def test_mixed_test_files_warn(self):
        check = pullflight.check_tests(
            ["src/a.py", "tests/test_a.py", "tests/test_b.py"],
            tests_changed=None,
            test_contents={
                "tests/test_a.py": "def test_a():\n    assert f() == 1\n",
                "tests/test_b.py": "def test_b():\n    pass\n",
            },
        )
        self.assertEqual(check["status"], "warn")
        self.assertIn("tests/test_b.py", check["detail"])

    def test_real_tests_pass_with_count(self):
        check = pullflight.check_tests(
            ["src/a.py", "tests/test_a.py"], tests_changed=None,
            test_contents={
                "tests/test_a.py": "def test_a():\n    assert f() == 1\n"
            },
        )
        self.assertEqual(check["status"], "pass")
        self.assertIn("real assertions", check["detail"])

    def test_trivial_test_drops_otherwise_good_score(self):
        result = pullflight.score_change(
            files=["src/config.py", "tests/test_config.py"],
            additions=18, deletions=4,
            description=GOOD_DESCRIPTION,
            test_contents={
                "tests/test_config.py": "def test_x():\n    assert True\n"
            },
        )
        self.assertEqual(result["score"], 80)


TEMPLATE = """
## Summary

## Related issue

## Checklist
- [ ] Tests added or updated
- [ ] Documentation updated
"""


class TestTemplateCompliance(unittest.TestCase):
    def test_parse_requirements(self):
        reqs = pullflight.parse_template_requirements(TEMPLATE)
        self.assertEqual(
            [(r["kind"], r["text"]) for r in reqs],
            [("heading", "Summary"), ("heading", "Related issue"),
             ("heading", "Checklist"),
             ("checkbox", "Tests added or updated"),
             ("checkbox", "Documentation updated")],
        )

    def test_full_compliance_passes(self):
        description = (
            "## Summary\nFix.\n\n## Related issue\nFixes #1\n\n"
            "## Checklist\n- [x] Tests added or updated\n"
            "- [x] Documentation updated\n"
        )
        check = pullflight.check_template_compliance(description, TEMPLATE)
        self.assertEqual(check["status"], "pass")
        self.assertEqual(check["points"], 10)

    def test_missing_sections_are_named(self):
        check = pullflight.check_template_compliance(
            "## Summary\nFix only.\n", TEMPLATE
        )
        self.assertIn(check["status"], ("warn", "fail"))
        self.assertIn("Related issue", check["detail"])
        self.assertLess(check["points"], 10)

    def test_unchecked_checkbox_counts_as_missing(self):
        description = (
            "## Summary\nFix.\n\n## Related issue\n#1\n\n## Checklist\n"
            "- [ ] Tests added or updated\n- [x] Documentation updated\n"
        )
        check = pullflight.check_template_compliance(description, TEMPLATE)
        self.assertEqual(check["status"], "warn")
        self.assertIn("unchecked", check["detail"])

    def test_template_without_requirements_warns(self):
        check = pullflight.check_template_compliance("anything", "Thanks!\n")
        self.assertEqual(check["status"], "warn")

    def test_template_extends_max_score_and_percent(self):
        description = GOOD_DESCRIPTION + (
            "\n## Related issue\nFixes #123\n\n## Checklist\n"
            "- [x] Tests added or updated\n- [x] Documentation updated\n"
        )
        result = pullflight.score_change(
            files=["src/config.py", "tests/test_config.py"],
            additions=18, deletions=4,
            description=description,
            template_text=TEMPLATE,
        )
        self.assertEqual(result["max_score"], 110)
        self.assertEqual(result["score"], 110)
        self.assertEqual(result["score_percent"], 100)

    def test_find_pr_template_variants(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self.assertIsNone(pullflight.find_pr_template(root))
            (root / "docs").mkdir()
            (root / "docs" / "PULL_REQUEST_TEMPLATE.md").write_text("## Summary\n")
            self.assertEqual(
                pullflight.find_pr_template(root).name,
                "PULL_REQUEST_TEMPLATE.md",
            )
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            template_dir = root / ".github" / "PULL_REQUEST_TEMPLATE"
            template_dir.mkdir(parents=True)
            (template_dir / "bugfix.md").write_text("## Summary\n")
            self.assertEqual(pullflight.find_pr_template(root).name, "bugfix.md")


class TestPrMode(unittest.TestCase):
    def test_parse_pr_ref_forms(self):
        self.assertEqual(pullflight.parse_pr_ref("123")["number"], 123)
        parsed = pullflight.parse_pr_ref("owner/repo#45")
        self.assertEqual((parsed["owner"], parsed["repo"], parsed["number"]),
                         ("owner", "repo", 45))
        parsed = pullflight.parse_pr_ref(
            "https://github.com/owner/repo/pull/45"
        )
        self.assertEqual(parsed["number"], 45)
        with self.assertRaises(ValueError):
            pullflight.parse_pr_ref("not a pr")

    def test_extract_test_contents_from_diff(self):
        diff = (
            "diff --git a/src/a.py b/src/a.py\n"
            "+++ b/src/a.py\n@@ -1 +1 @@\n+return defaults\n"
            "diff --git a/tests/test_a.py b/tests/test_a.py\n"
            "+++ b/tests/test_a.py\n@@ -0,0 +1,2 @@\n"
            "+def test_a():\n+    assert f() == 1\n"
        )
        contents = pullflight.extract_test_contents_from_diff(diff)
        self.assertEqual(list(contents), ["tests/test_a.py"])
        self.assertIn("assert f() == 1", contents["tests/test_a.py"])

    def _fake_runner(self, template_text=None):
        def runner(cmd, capture_output, text, timeout):
            if cmd[:3] == ["gh", "pr", "view"]:
                payload = {
                    "title": "Fix", "body": GOOD_DESCRIPTION,
                    "additions": 18, "deletions": 4,
                    "files": [{"path": "src/config.py"},
                              {"path": "tests/test_config.py"}],
                    "url": "https://github.com/owner/repo/pull/45",
                }
                return types.SimpleNamespace(
                    returncode=0, stdout=json.dumps(payload), stderr="")
            if cmd[:3] == ["gh", "pr", "diff"]:
                return types.SimpleNamespace(
                    returncode=0,
                    stdout="+++ b/tests/test_config.py\n"
                           "+def test_x():\n+    assert f() == 1\n",
                    stderr="")
            if cmd[:2] == ["gh", "api"]:
                if template_text is None:
                    return types.SimpleNamespace(
                        returncode=1, stdout="", stderr="Not Found")
                encoded = base64.b64encode(
                    template_text.encode()).decode()
                return types.SimpleNamespace(
                    returncode=0, stdout=encoded, stderr="")
            raise AssertionError(f"unexpected command {cmd}")
        return runner

    def test_fetch_pr_with_fake_gh(self):
        pr = pullflight.fetch_pr(
            "owner/repo#45", runner=self._fake_runner(TEMPLATE))
        self.assertEqual(pr["files"],
                         ["src/config.py", "tests/test_config.py"])
        self.assertEqual(pr["additions"], 18)
        self.assertIn("tests/test_config.py", pr["test_contents"])
        self.assertEqual(pr["template_text"], TEMPLATE)

    def test_fetch_pr_without_template(self):
        pr = pullflight.fetch_pr("45", gh_repo="owner/repo",
                                runner=self._fake_runner())
        self.assertIsNone(pr["template_text"])

    def test_fetch_pr_auth_error_is_clear(self):
        def runner(cmd, capture_output, text, timeout):
            return types.SimpleNamespace(
                returncode=1, stdout="",
                stderr="To get started with GitHub CLI, please run: gh auth login")
        with self.assertRaises(ValueError) as ctx:
            pullflight.fetch_pr("45", runner=runner)
        self.assertIn("gh auth login", str(ctx.exception))

    def test_fetch_pr_missing_gh_is_clear(self):
        with mock.patch.object(pullflight.shutil, "which", return_value=None):
            with self.assertRaises(ValueError) as ctx:
                pullflight.fetch_pr("45")
        self.assertIn("GitHub CLI", str(ctx.exception))

    def test_cli_invalid_pr_ref_is_usage_error(self):
        with contextlib.redirect_stderr(io.StringIO()):
            code = pullflight.main(["--pr", "not a pr"])
        self.assertEqual(code, 2)


class TestTemplateCli(unittest.TestCase):
    def test_cli_template_flag_scores_compliance(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "template.md").write_text(TEMPLATE)
            (root / "pr.md").write_text(GOOD_DESCRIPTION)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = pullflight.main([
                    "--files", "src/config.py,tests/test_config.py",
                    "--additions", "18", "--deletions", "4",
                    "--description", str(root / "pr.md"),
                    "--template", str(root / "template.md"),
                ])
            self.assertIn("template_compliance", out.getvalue())
            self.assertIn("missing:", out.getvalue())
            self.assertEqual(code, 0)  # still above the 70% gate


class TestAuditFixes(unittest.TestCase):
    """False positives found auditing the scoring engine (2026-12-21)."""

    def test_self_equal_unittest_assertions_are_trivial(self):
        for snippet in ("self.assertEqual(1, 1)", "self.assertEqual(x, x)",
                        "self.assertIs(y, y)"):
            result = pullflight.analyze_test_content(
                "tests/test_a.py", f"def test_a():\n    {snippet}\n")
            self.assertEqual(result["status"], "trivial", snippet)

    def test_dead_branch_assertions_do_not_count(self):
        result = pullflight.analyze_test_content(
            "tests/test_a.py",
            "def test_a():\n    if False:\n        assert f() == 1\n")
        self.assertEqual(result["status"], "empty")

    def test_generic_identical_literal_assertions_are_trivial(self):
        for path, line in (("a.test.js", "assert.equal(1, 1);"),
                           ("a.test.js", "expect(2).toBe(2);"),
                           ("a_test.rs", "assert_eq!(1, 1);")):
            result = pullflight.analyze_test_content(path, line)
            self.assertEqual(result["status"], "trivial", line)

    def test_commented_out_assertions_do_not_count(self):
        result = pullflight.analyze_test_content(
            "a.test.js", "// expect(x).toBe(1)\n# assert x == 1\n")
        self.assertEqual(result["status"], "empty")

    def test_keyword_stuffed_description_does_not_pass(self):
        summary, evidence, _ = pullflight.check_description(
            "Summary reproduction evidence fail-to-pass ai-assisted")
        self.assertNotEqual(summary["status"], "pass")
        self.assertNotEqual(evidence["status"], "pass")

    def test_dependency_kind_allows_lockfile(self):
        files = ["package.json", "package-lock.json"]
        self.assertEqual(
            pullflight.check_unrelated_files(files)["status"], "warn")
        self.assertEqual(
            pullflight.check_unrelated_files(files, kind="dependency")["status"],
            "warn")  # package.json itself is still suspect
        self.assertEqual(
            pullflight.check_unrelated_files(
                ["src/a.py", "package-lock.json"], kind="dependency")["status"],
            "pass")

    def test_extract_deleted_test_files(self):
        diff = ("--- a/tests/test_old.py\n+++ /dev/null\n"
                "--- a/src/a.py\n+++ b/src/a.py\n")
        self.assertEqual(pullflight.extract_deleted_test_files(diff),
                         ["tests/test_old.py"])


if __name__ == "__main__":
    unittest.main()
