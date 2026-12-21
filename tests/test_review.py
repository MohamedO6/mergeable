import unittest

import pullflight as m


class ReviewScoring(unittest.TestCase):
    def test_constant_compound_expressions_and_dead_branches(self):
        for source in ("assert 1 == 1 or f()", "self.assertTrue(1 == 1 or f())",
                       "if False or False:\n    assert f()", "assert not False",
                       "if not True:\n    assert f()", "assert f() and (2 < 1)"):
            with self.subTest(source=source):
                self.assertNotEqual(m.analyze_test_content("test_a.py", source)["status"], "real")
        for source in ("assert f() and True", "assert f() or False", "assert f() == f()"):
            self.assertEqual(m.analyze_test_content("test_a.py", source)["status"], "real")

    def test_python_unreachable_and_constant(self):
        for line in ("assert True or f()", "assert 1 < 2", "assert False",
                     "return\n    assert f()", "if True:\n        pass\n    else:\n        assert f()",
                     "self.assertEqual(1, 2)", "assertion_helper()"):
            with self.subTest(line=line):
                result = m.analyze_test_content("test_a.py", "def test_a():\n    " + line)
                self.assertNotEqual(result["status"], "real")

    def test_repeated_calls_can_check_determinism(self):
        for line in ("assert f() == f()", "self.assertEqual(f(), f())"):
            self.assertEqual(m.analyze_test_content("test_a.py", line)["status"], "real")

    def test_comments_and_literals(self):
        for line in ("let x = 0; // expect(x).toBe(1)", "/*\nexpect(x).toBe(1)\n*/",
                     "expect(false).toBe(false)", 'const msg = "expect(x).toBe(1)"',
                     "const msg = `expect(x).toBe(1)`",
                     "const msg = `line one\nexpect(x).toBe(1)`"):
            with self.subTest(line=line):
                self.assertNotEqual(m.analyze_test_content("x.test.ts", line)["status"], "real")
        for line in ("expect(1).toBe(1); expect(f()).toBe(1)", "expect(url).toBe('https://host/')"):
            self.assertEqual(m.analyze_test_content("x.test.ts", line)["status"], "real")

    def test_padded_keywords_do_not_get_full_credit(self):
        for text in ("Summary reproduction evidence fail-to-pass ai-assisted " * 5,
                     "## Summary\n" + "word " * 30 + "\n## Reproduction\nNone\n## Evidence\nNone"):
            self.assertNotEqual(m.check_description(text)[1]["status"], "pass")
        self.assertNotEqual(m.check_description("## Disclosure\nTBD")[2]["status"], "pass")
        self.assertNotEqual(m.check_description("A security disclosure was filed.")[2]["status"], "pass")

    def test_non_test_data_never_counts_as_a_test(self):
        for path in ("tests/README.md", "tests/fixture.json"):
            self.assertFalse(m.is_test_file(path))
