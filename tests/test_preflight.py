import subprocess
import tempfile
import unittest
from pathlib import Path

import pullflight

ROOT = Path(__file__).resolve().parents[1]


class Snapshot(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root / "calc.py"
        self.test = self.root / "test_点 calc.py"
        self.source.write_text("x=1\n")
        self.test.write_text("def test_old():\n    assert calc() == 1\n")
        self.git("init")
        self.commit()
        self.source.write_text("x=2\n")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.root), *args])

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-m", "snapshot")

    def check(self, *extra):
        args = pullflight.build_parser().parse_args([
            "--repo", str(self.root), "--description", str(ROOT / "examples/good-pr.md"),
            *extra])
        return pullflight.inspect_change(args)

    def test_clean(self):
        self.git("restore", "calc.py")
        self.assertEqual(self.check()["decision"], "BLOCKED")

    def test_missing_test(self):
        self.assertEqual(self.check("--min-score", "0")["decision"], "BLOCKED")

    def test_deleted(self):
        self.test.unlink()
        result = self.check()
        self.assertEqual(result["decision"], "BLOCKED")
        self.assertEqual(result["checks"][3]["points"], 0)

    def test_deleted_test_file_is_warned_not_silent(self):
        self.test.unlink()
        (self.root / "test_new.py").write_text(
            "def test_new():\n    assert calc() == 2\n")
        self.git("add", ".")
        result = self.check()
        self.assertEqual(result["deleted_test_files"], [self.test.name])
        self.assertTrue(any("deleted" in w for w in result["warnings"]))

    def test_rename_is_not_new_evidence(self):
        self.git("mv", self.test.name, "test_new.py")
        self.assertEqual(self.check()["decision"], "BLOCKED")

    def test_unchanged_assertion(self):
        self.test.write_text(self.test.read_text() + "    assert True\n")
        self.assertEqual(self.check()["decision"], "BLOCKED")

    def test_existing_dead_branch(self):
        self.test.write_text("def test_old():\n    if False:\n        pass\n")
        self.commit()
        self.test.write_text("def test_old():\n    if False:\n        assert calc() == 2\n")
        self.assertEqual(self.check()["decision"], "BLOCKED")

    def test_changed_multiline_assertion(self):
        self.test.write_text("def test_old():\n    assert (\n        calc() == 1\n    )\n")
        self.commit()
        self.test.write_text("def test_old():\n    assert (\n        calc() == 2\n    )\n")
        self.assertEqual(self.check()["decision"], "PASS")

    def test_documentation_only_does_not_include_executable_code(self):
        self.git("restore", "calc.py")
        (self.root / "docs").mkdir()
        (self.root / "docs/build.py").write_text("print('build')\n")
        self.git("add", ".")
        self.assertEqual(self.check()["decision"], "BLOCKED")

    def test_commit_is_stable(self):
        self.test.write_text("def test_new():\n    assert True\n")
        self.commit()
        before = self.check("--base", "HEAD~1")
        self.test.write_text("def test_new():\n    assert calc() == 2\n")
        (self.root / ".pullflight.toml").write_text('profile="relaxed"')
        self.assertEqual(before["decision"], "BLOCKED")
        self.assertEqual(before, self.check("--base", "HEAD~1"))
        self.assertEqual(self.check()["decision"], "PASS")

    def test_template(self):
        self.test.write_text("def test_new():\n    assert calc() == 2\n")
        result = self.check("--description", str(ROOT / "skills/pullflight/templates/pr-description.md"))
        self.assertEqual(result["decision"], "BLOCKED")
        self.assertLess(result["score"], 100)

    def test_no_override(self):
        with self.assertRaises(ValueError):
            self.check("--tests-changed")

    def test_change_specific_requirements(self):
        self.test.write_text("def test_new():\n    assert calc() == 2\n")
        self.assertEqual(self.check("--kind", "bugfix")["decision"], "PASS")
        for kind in ("feature", "performance", "dependency", "refactor"):
            with self.subTest(kind=kind):
                self.assertEqual(self.check("--kind", kind)["decision"], "BLOCKED")

    def test_docs(self):
        self.git("restore", "calc.py")
        (self.root / "guide.md").write_text("Hello")
        self.git("add", ".")
        self.assertEqual(self.check()["change_type"], "documentation")
        self.assertEqual(self.check()["decision"], "PASS")

    def test_config(self):
        (self.root / ".pullflight.toml").write_text("require_tests=false\n")
        self.assertEqual(self.check()["decision"], "PASS")
        (self.root / ".pullflight.toml").write_text("minimun=1")
        with self.assertRaises(ValueError):
            self.check()

    def test_legacy_config_and_precedence(self):
        (self.root / ".mergeable.toml").write_text("require_tests=false\n")
        self.assertEqual(self.check()["decision"], "PASS")
        (self.root / ".pullflight.toml").write_text("require_tests=true\n")
        self.assertEqual(self.check()["decision"], "BLOCKED")

    def test_comments_and_empty_headings(self):
        checks = pullflight.check_description("## Summary\n<!-- AI-assisted -->\n## Evidence\n")
        self.assertFalse(any(c["points"] for c in checks))
