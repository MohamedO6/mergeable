#!/usr/bin/env python3
"""pullflight — score a pull request before a maintainer has to.

Deterministic, standard-library-only checks on the shape of a change:
diff size, file scope, unrelated/generated files, test presence and
whether those tests contain real assertions, whether the description
covers the repository's own PR template, and whether it carries a
summary, reproduction evidence, and an AI-use disclosure.

This is a pre-submit quality gate, not a reviewer. It cannot tell whether
the code is correct or whether the repository wants the contribution at
all. A high score means "ready for a human to look at", never
"guaranteed to merge".

The optional ``--pr`` mode scores an already-open PR using the ``gh``
CLI (metadata and diff only — PR code is never executed). It is a
secondary convenience; the primary use is scoring your own change
before you open it.
"""

from __future__ import annotations

import argparse
import ast
import base64
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import textwrap

from preflight import git, rules

__version__ = "0.4.0"

# Files that almost never belong in a focused fix PR.
GENERATED_PATTERNS = [
    r"(^|/)node_modules/",
    r"(^|/)dist/",
    r"(^|/)build/",
    r"(^|/)__pycache__/",
    r"\.pyc$",
    r"\.min\.(js|css)$",
    r"(^|/)\.DS_Store$",
    r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Cargo\.lock|Gemfile\.lock|composer\.lock)$",
    r"\.(png|jpe?g|gif|ico|pdf|zip|tar|gz|whl|so|dll|exe)$",
]

# Files that are sometimes legitimate but deserve a second look in a fix PR.
SUSPECT_PATTERNS = [
    r"^\.github/workflows/",
    r"(^|/)\.gitignore$",
    r"(^|/)(setup\.py|pyproject\.toml|package\.json|Cargo\.toml)$",
]

TEST_PATTERNS = [
    # Test directories, in any language.
    r"(^|/)(tests?|__tests__|specs?|e2e|cypress|testdata)/",
    # Python: test_foo.py, foo_test.py, conftest.py
    r"(^|/)test_[^/]+\.py$",
    r"_test\.py$",
    r"(^|/)conftest\.py$",
    # Go / Ruby / Rust-style suffixes.
    r"_test\.(go|rb|rs|exs?|php)$",
    r"_spec\.(rb|js|ts|jsx|tsx)$",
    # JS/TS: foo.test.ts, foo.spec.js, ...
    r"\.(test|spec)\.(js|ts|jsx|tsx|mjs|cjs)$",
    r"_test\.(js|ts|jsx|tsx)$",
    # Java/Kotlin/C#/Swift/PHP: TestFoo.java, FooTest.java, FooTests.cs
    r"(^|/)Test[^/]*\.(java|kt|cs|swift|php|scala)$",
    r"Tests?\.(java|kt|cs|swift|php|scala)$",
    # C/C++: foo_test.cpp, test_foo.c
    r"_test\.(c|cc|cpp|cxx|h|hpp)$",
    r"(^|/)test_[^/]+\.(c|cc|cpp|cxx)$",
]

DOCS_PATTERNS = [r"\.(md|mdx|rst|adoc|txt)$"]


def _matches(patterns, path):
    return any(re.search(p, path) for p in patterns)


def is_test_file(path):
    return (not re.search(r"\.(md|rst|txt|json|csv|ya?ml|toml)$", path, re.I)
            and _matches(TEST_PATTERNS, path))


def is_docs_file(path):
    return _matches(DOCS_PATTERNS, path)


def classify_files(files):
    generated = [f for f in files if _matches(GENERATED_PATTERNS, f)]
    suspect = [f for f in files if f not in generated and _matches(SUSPECT_PATTERNS, f)]
    tests = [f for f in files if is_test_file(f)]
    return generated, suspect, tests


def _check(name, status, points, maximum, detail, fix=""):
    return {
        "name": name,
        "status": status,
        "points": points,
        "max_points": maximum,
        "detail": detail,
        "fix": fix,
    }


# ---------------------------------------------------------------------------
# Assertion quality: a test file that only asserts True proves nothing.
# ---------------------------------------------------------------------------

# Lines that look like assertions but can never fail.
TRIVIAL_ASSERTION_PATTERNS = [
    r"\bassert\s*\(\s*(true|1)\s*[,\)]",
    r"^\s*assert\s+(True|1)\s*(#.*)?$",
    r"\bassertTrue\s*\(\s*(true|True|1)\s*\)",
    r"\bassertFalse\s*\(\s*(false|False|0)\s*\)",
    r"\bAssert\.True\s*\(\s*true\s*\)",
    r"\bassert!\s*\(\s*true\s*\)",
    r"expect\s*\(\s*(true|1)\s*\)\s*\.\s*to(Be|Equal|be|equal)\s*\(\s*(true|1)\s*\)",
    r"\bassert_equal\s*\(?\s*(true|1)\s*,\s*(true|1)\b",
    r"\bXCTAssertTrue\s*\(\s*true\s*\)",
    # Identical literal arguments can never fail: assert.equal(1, 1),
    # assert_eq!(1, 1), XCTAssertEqual("a", "a"), assertEqual(x, x) is
    # handled by the Python AST path.
    r"\b\w*[Aa]ssert\w*\s*(?:\.\w+)?\s*!?\s*\(\s*(\d+(?:\.\d+)?|true|false|\"[^\"]*\"|'[^']*')\s*,\s*\1\s*[,\)]",
    r"\bexpect\s*\(\s*(\d+(?:\.\d+)?|true|false|\"[^\"]*\"|'[^']*')\s*\)\s*\.\s*to(?:Be|Equal)\s*\(\s*\1\s*\)",
]

# Assertion idioms across common test frameworks.
REAL_ASSERTION_PATTERNS = [
    # Python (also the fallback when a diff snippet does not parse)
    r"^\s*assert\s+(?!True\b|1\s*(#|$))",
    r"\bself\.assert\w+\s*\(",
    r"\bpytest\.raises\s*\(",
    r"\bassert_that\s*\(",
    # JS/TS: Jest/Vitest/Chai/Node assert
    r"\bexpect\s*\(.+\)\s*\.\s*(to\w*|not|resolves|rejects)\b",
    r"\bassert\s*\.\s*\w+\s*\(",
    r"\bassert\s*\((?!\s*(true|1)\s*[,\)])",
    r"\.should\s*\.\s*(equal|be|throw|have)\b",
    # Go: testing + testify
    r"\bt\.(Error|Errorf|Fatal|Fatalf)\s*\(",
    r"\b(require|assert)\.\w+\s*\(",
    # Java/Kotlin: JUnit/Hamcrest/AssertJ
    r"\bassert(Equals|NotEquals|ArrayEquals|True|False|Null|NotNull|Throws|That|Same|NotSame)\s*\(",
    r"\bassertThat\s*\(",
    # Ruby: Minitest/RSpec
    r"\bassert_(equal|not_equal|raises|in_delta|includes|match|nil|empty)\b",
    r"^\s*(assert|refute)(\s|\(|_)",
    r"\bexpect\s*\(.+\)\.to(_not)?\b",
    # Rust
    r"\bassert(_eq|_ne)?!\s*\((?!\s*true\s*\))",
    # C/C++: GoogleTest/Catch2
    r"\b(EXPECT|ASSERT)_\w+\s*\(",
    r"\bREQUIRE\s*\(",
    r"\bCHECK\s*\(",
    # PHP/PHPUnit, C#/NUnit/xUnit, Swift/XCTest
    r"\$this->assert\w+\s*\(",
    r"\bAssert\.\w+\s*\(",
    r"\bXCTAssert\w*\s*\(",
]


def _fixed_pair(a, b):
    # Repeated calls may legitimately test idempotence or determinism.
    return (isinstance(a, ast.Constant) and isinstance(b, ast.Constant)
            or isinstance(a, ast.Name) and isinstance(b, ast.Name) and a.id == b.id)


def _constant_truth(node):
    """Recognize constant conditions without evaluating project code."""
    if isinstance(node, ast.Constant):
        return bool(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        value = _constant_truth(node.operand)
        return None if value is None else not value
    if isinstance(node, ast.BoolOp):
        values = [_constant_truth(value) for value in node.values]
        if isinstance(node.op, ast.Or):
            return True if True in values else False if all(v is False for v in values) else None
        return False if False in values else True if all(v is True for v in values) else None
    if isinstance(node, ast.Compare) and len(node.comparators) == 1:
        left, right = node.left, node.comparators[0]
        if isinstance(left, ast.Constant) and isinstance(right, ast.Constant):
            import operator
            operations = {ast.Eq: operator.eq, ast.NotEq: operator.ne, ast.Lt: operator.lt,
                          ast.LtE: operator.le, ast.Gt: operator.gt, ast.GtE: operator.ge}
            operation = operations.get(type(node.ops[0]))
            if operation:
                try:
                    return operation(left.value, right.value)
                except TypeError:
                    return None
    return None


def _is_trivial_expr(node):
    if _constant_truth(node) is not None:
        return True
    if isinstance(node, ast.Compare) and len(node.comparators) == 1:
        return _fixed_pair(node.left, node.comparators[0])
    if isinstance(node, ast.BoolOp):
        for value in node.values:
            if isinstance(value, ast.Constant) and bool(value.value) == isinstance(node.op, ast.Or):
                return True
        return all(_is_trivial_expr(value) for value in node.values)
    return False


def _live_nodes(tree):
    """Skip statically unreachable branches and terminated statement lists."""
    stack = [tree]
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, (ast.If, ast.While, ast.IfExp)):
            truth = _constant_truth(node.test)
            if truth is not None:
                selected = node.body if truth else node.orelse
                stack.extend(selected if isinstance(selected, list) else [selected])
                continue
        for _, value in ast.iter_fields(node):
            if isinstance(value, ast.AST):
                stack.append(value)
            elif isinstance(value, list):
                for child in value:
                    if isinstance(child, ast.AST):
                        stack.append(child)
                    if isinstance(child, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                        break


def _analyze_python_assertions(text, changed=None):
    """Count (real, trivial) assertions via AST; None if unparseable."""
    try:
        tree = ast.parse(text if changed is not None else textwrap.dedent(text))
    except SyntaxError:
        return None
    real = trivial = 0
    for node in _live_nodes(tree):
        if changed is not None and isinstance(node, (ast.Assert, ast.Call)):
            if changed.isdisjoint(range(node.lineno, node.end_lineno + 1)):
                continue
        if isinstance(node, ast.Assert):
            if _is_trivial_expr(node.test):
                trivial += 1
            else:
                real += 1
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            if re.match(r"assert[A-Z_]", name):
                # unittest-style: self.assertEqual(...), assert_that(...)
                if name in ("assertTrue", "assertFalse") and node.args \
                        and _constant_truth(node.args[0]) is not None:
                    trivial += 1
                elif name in ("assertEqual", "assertEquals", "assertIs",
                              "assertAlmostEqual") and len(node.args) >= 2 \
                        and _fixed_pair(node.args[0], node.args[1]):
                    # assertEqual(1, 1) / assertEqual(x, x) can never fail.
                    trivial += 1
                else:
                    real += 1
            elif name == "raises":
                real += 1
    return real, trivial


_CODE_TOKEN = re.compile(
    r"""//[^\n]*|/\*[\s\S]*?(?:\*/|\Z)|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`"""
)


def _analyze_generic_assertions(text, path):
    # Strip C-style comments without truncating URLs inside quoted strings.
    if path.endswith((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".java",
                      ".go", ".rs", ".c", ".cpp", ".cs", ".kt", ".swift")):
        literals = {}

        def mask(match):
            token = match.group()
            if token.startswith("/"):
                return " " + "\n" * token.count("\n")
            return '"s%d"' % literals.setdefault(token, len(literals))

        text = _CODE_TOKEN.sub(mask, text).replace(";", "\n")
    real = trivial = 0
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith(("//", "#", "*", "/*")):
            continue  # commented-out assertions prove nothing
        if _matches(TRIVIAL_ASSERTION_PATTERNS, line):
            trivial += 1
        elif _matches(REAL_ASSERTION_PATTERNS, line):
            real += 1
    return real, trivial


def analyze_test_content(path, text):
    """Classify one test file's content.

    Returns {"real": n, "trivial": n, "status": "real"|"trivial"|"empty"}.
    "trivial" means assertions exist but none of them can fail;
    "empty" means no assertions were found at all.
    """
    counts = None
    if isinstance(text, git.PythonDiff):
        counts = _analyze_python_assertions(text.source, text.changed) or (0, 0)
    elif path.endswith(".py"):
        counts = _analyze_python_assertions(text or "")
    if counts is None:
        counts = _analyze_generic_assertions(text or "", path)
    real, trivial = counts
    if real > 0:
        status = "real"
    elif trivial > 0:
        status = "trivial"
    else:
        status = "empty"
    return {"real": real, "trivial": trivial, "status": status}


# ---------------------------------------------------------------------------
# Shape checks
# ---------------------------------------------------------------------------

def check_diff_size(additions, deletions):
    maximum = 20
    if additions is None and deletions is None:
        return _check(
            "diff_size", "warn", maximum // 2, maximum,
            "diff size unknown (no --repo, --additions, or --deletions given)",
            "Pass --repo or --additions/--deletions so the size can be checked.",
        )
    total = (additions or 0) + (deletions or 0)
    if total <= 100:
        return _check("diff_size", "pass", maximum, maximum,
                      f"{total} changed lines — small enough to review carefully")
    if total <= 300:
        return _check(
            "diff_size", "warn", maximum // 2, maximum,
            f"{total} changed lines — reviewable, but big for one fix",
            "Split unrelated work into its own PR; keep this one to a single fix.",
        )
    return _check(
        "diff_size", "fail", 0, maximum,
        f"{total} changed lines — too big for a maintainer to review as one fix",
        "Cut it down: one issue, one fix, no drive-by refactors or reformatting.",
    )


def check_file_scope(files):
    maximum = 15
    if not files:
        return _check(
            "file_scope", "warn", maximum // 2, maximum,
            "changed files unknown (no --repo or --files given)",
            "Pass --repo or --files so the scope can be checked.",
        )
    count = len(files)
    if count <= 3:
        return _check("file_scope", "pass", maximum, maximum,
                      f"{count} file(s) changed — focused")
    if count <= 6:
        return _check(
            "file_scope", "warn", maximum // 2, maximum,
            f"{count} files changed — check every one earns its place",
            "Drop files that are not needed for this fix.",
        )
    return _check(
        "file_scope", "fail", 0, maximum,
        f"{count} files changed — reads as several changes bundled together",
        "Split into separate PRs, one concern each.",
    )


LOCKFILE_PATTERN = r"(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|poetry\.lock|Cargo\.lock|Gemfile\.lock|composer\.lock)$"


def check_unrelated_files(files, kind="auto"):
    maximum = 15
    if not files:
        return _check(
            "unrelated_files", "warn", maximum // 2, maximum,
            "changed files unknown, so generated/unrelated files cannot be checked",
            "Pass --repo or --files so the file list can be checked.",
        )
    generated, suspect, _ = classify_files(files)
    if kind == "dependency":
        # A dependency update is expected to move its lockfile.
        generated = [f for f in generated if not re.search(LOCKFILE_PATTERN, f)]
    if generated:
        status = "fail" if len(generated) >= 2 else "warn"
        points = 0 if status == "fail" else maximum // 2
        return _check(
            "unrelated_files", status, points, maximum,
            "generated/lock/binary files in the diff: " + ", ".join(generated[:5]),
            "Remove generated, lockfile, and binary changes unless the fix requires them.",
        )
    if suspect:
        return _check(
            "unrelated_files", "warn", maximum // 2, maximum,
            "build/CI/config files in the diff: " + ", ".join(suspect[:5]),
            "Keep CI/config changes out of a fix PR unless the issue asks for them.",
        )
    return _check("unrelated_files", "pass", maximum, maximum,
                  "no generated, lockfile, binary, or CI/config files in the diff")


INLINE_TEST_MARKERS = [
    r"(?m)^\s*>>>\s+\S",                    # doctest example
    r"(?m)^\s*(?:async\s+)?def\s+test_\w+\s*\(",  # test fn in a source file
    r"#\[test\]",                            # Rust inline test
]


def _added_text(text):
    """Text of the added lines, for plain content or a PythonDiff."""
    if isinstance(text, git.PythonDiff):
        lines = text.source.splitlines()
        return "\n".join(
            lines[n - 1] for n in sorted(text.changed) if 1 <= n <= len(lines)
        )
    return text or ""


def analyze_inline_tests(path, text):
    """Real inline tests in a non-test file (doctests, test functions
    living beside the code — some repos' convention). Returns the
    count of real assertions/examples; 0 means no inline test credit.
    A bare assert in production code earns nothing."""
    added = _added_text(text)
    if not any(re.search(p, added) for p in INLINE_TEST_MARKERS):
        return 0
    real = 0
    lines = added.splitlines()
    for i, line in enumerate(lines):
        match = re.match(r"\s*>>>\s+(.+)$", line)
        if match:
            expr = match.group(1).strip()
            # Needs a non-trivial expression and an expected-output line.
            if expr in ("True", "1", "pass") or expr.startswith(("import ", "from ")):
                continue
            following = lines[i + 1].strip() if i + 1 < len(lines) else ""
            if following and not following.startswith((">>>", "...")):
                real += 1
    if re.search(r"(?m)^\s*(?:async\s+)?def\s+test_\w+\s*\(|#\[test\]", added):
        counts = _analyze_python_assertions(added) if path.endswith(".py") else None
        if counts is None:
            counts = _analyze_generic_assertions(added, path)
        real += counts[0]
    return real


def check_tests(files, tests_changed, test_contents=None):
    maximum = 20
    inline = {}
    if test_contents:
        inline = {
            path: analyze_inline_tests(path, text)
            for path, text in test_contents.items()
            if not is_test_file(path)
        }
        inline = {p: n for p, n in inline.items() if n > 0}
    if inline and not tests_changed:
        total = sum(inline.values())
        return _check(
            "tests_changed", "pass", maximum, maximum,
            f"inline tests added or updated with real assertions "
            f"({total} found in {len(inline)} file(s): "
            + ", ".join(sorted(inline)[:3]) + ")",
        )
    if tests_changed is None and files:
        _, _, tests = classify_files(files)
        tests_changed = bool(tests)
    if tests_changed:
        analyzed = {}
        if test_contents:
            analyzed = {
                path: analyze_test_content(path, text)
                for path, text in test_contents.items()
                if is_test_file(path)
            }
        if analyzed:
            bad = [p for p, a in analyzed.items() if a["status"] != "real"]
            good = [p for p, a in analyzed.items() if a["status"] == "real"]
            total_real = sum(a["real"] for a in analyzed.values())
            if bad and not good:
                kinds = ", ".join(
                    f"{p} ({analyzed[p]['status']})" for p in bad[:5]
                )
                return _check(
                    "tests_changed", "fail", 0, maximum,
                    "test file(s) contain no real assertions — empty or "
                    f"trivial (assert True-style) only: {kinds}",
                    "Write assertions that can actually fail: the test must "
                    "fail on the base commit and pass with the fix.",
                )
            if bad:
                return _check(
                    "tests_changed", "warn", maximum // 2, maximum,
                    "some test file(s) have no real assertions: "
                    + ", ".join(bad[:5]),
                    "Give every new test file assertions that can fail, "
                    "or drop the empty ones.",
                )
            return _check(
                "tests_changed", "pass", maximum, maximum,
                f"tests added or updated with real assertions "
                f"({total_real} found in {len(good)} file(s))",
            )
        return _check("tests_changed", "pass", maximum, maximum,
                      "tests were added or updated with the change")
    if files and all(is_docs_file(f) for f in files):
        return _check(
            "tests_changed", "warn", maximum // 2, maximum,
            "no tests changed, but the diff is documentation-only",
            "Fine for docs; say so in the description.",
        )
    if tests_changed is None:
        return _check(
            "tests_changed", "warn", maximum // 2, maximum,
            "unknown whether tests changed",
            "Pass --files or --tests-changed/--no-tests-changed.",
        )
    return _check(
        "tests_changed", "fail", 0, maximum,
        "code changed but no test was added or updated",
        "Add a test that fails without the fix and passes with it (fail-to-pass).",
    )


def _has_section(text, keywords):
    lowered = text.lower()
    return any(k in lowered for k in keywords)


def check_description(description):
    """Return the three description checks (summary, evidence, disclosure)."""
    text = rules.clean(description)
    if rules.PLACEHOLDER.search(text):
        text = ""
    words = len(text.split())
    substantive = len(set(text.lower().split())) >= 8

    summary_max = 10
    if _has_section(text, ["summary", "what this changes", "what changed", "## what", "why"]) \
            and words >= 20 and substantive:
        summary = _check("description_summary", "pass", summary_max, summary_max,
                         "description has a summary/what/why section")
    elif _has_section(text, ["summary", "what this changes", "what changed", "## what", "why"]):
        # Headings alone are keyword stuffing, not a summary.
        summary = _check(
            "description_summary", "warn", summary_max // 2, summary_max,
            f"description has summary wording but only {words} words of substance",
            "Say what was broken and what this changes, in a few sentences.",
        )
    elif words >= 40:
        summary = _check(
            "description_summary", "warn", summary_max // 2, summary_max,
            f"description is {words} words but has no clear summary section",
            "Add a short 'Summary' section: what was broken, what this changes.",
        )
    else:
        summary = _check(
            "description_summary", "fail", 0, summary_max,
            f"description is only {words} words with no summary",
            "Explain what was broken and what this changes, in a 'Summary' section.",
        )

    evidence_max = 10
    # Explicit Before/After sections are reproduction evidence too: a
    # heading or bold/line-start label, not the bare word in prose.
    def _label(word):
        return bool(re.search(
            r"^#{1,6}\s*" + word + r"\b"
            r"|^\*\*" + word + r"\b[^*\n]*\*\*"
            r"|^" + word + r"\b[^:\n]{0,30}:",
            text, re.I | re.M,
        ))

    has_before = _label("before")
    has_after = _label("after")
    has_repro = has_before or _has_section(
        text, ["reproduc", "before this", "on main", "on the base", "fails without"]
    )
    has_proof = has_after or _has_section(
        text,
        ["fail-to-pass", "fail to pass", "fails on", "passes with", "passes after",
         "after this", "test output", "evidence"],
    )
    if re.search(r"(?im)^#{1,6}\s+(?:reproduction|evidence)[^\n]*\n\s*(?:none|n/a|not run)\s*$", text):
        has_proof = False
    if has_repro and has_proof and words >= 20 and substantive:
        evidence = _check("reproduction_evidence", "pass", evidence_max, evidence_max,
                          "description shows reproduction and before/after evidence")
    elif has_repro or has_proof:
        evidence = _check(
            "reproduction_evidence", "warn", evidence_max // 2, evidence_max,
            "description mentions reproduction or evidence, but not both sides",
            "Show both: how it failed before (on main) and that it passes now.",
        )
    else:
        evidence = _check(
            "reproduction_evidence", "fail", 0, evidence_max,
            "no reproduction or before/after evidence in the description",
            "Add the failing reproduction on main and the passing result with the fix.",
        )

    disclosure_max = 10
    # Equivalent phrasings count ("prepared with AI assistance" is the
    # same disclosure as "AI-assisted"); a bare mention of AI as the
    # subject of the change ("fixes the AI model") does not.
    disclosure_patterns = [
        r"\bai[- ]assisted\b",
        r"\bai[- ]generated\b",
        r"\bwith ai assistance\b",
        r"\bai assistance\b",
        r"\bassistance (?:from|of) (?:an? )?ai\b",
        r"\bwith (?:the )?(?:help|assistance) of (?:an? )?ai\b",
        r"\bprepared with (?:an? )?ai\b",
        r"\bwritten with (?:an? )?ai\b",
        r"\bgenerated (?:with|by) (?:an? )?ai\b",
        r"\bassisted by (?:an? )?ai\b",
        r"\bused (?:an? )?ai\b",
        r"\busing (?:an? )?ai\b",
        r"\bwith (?:an? )?ai (?:tool|tools|assistant)\b",
        r"\bai (?:tool|tools|assistant) (?:was|were) used\b",
        r"\bno ai was used\b",
        r"\bno ai (?:assistance|tools?) (?:was|were) used\b",
        r"\bdid not use (?:any )?ai\b",
        r"\bwithout (?:any )?ai (?:assistance|help|tools?)\b",
        r"\bwritten without ai\b",
        r"\b(?:used|using|with) (?:claude|chatgpt|gpt-?\d|copilot|codex|gemini|cursor)\b",
        r"\bassisted-by\s*:",
        r"\bco-authored-by\s*:\s*(?:claude|copilot|chatgpt|codex)\b",
    ]
    if any(re.search(p, text, re.I) for p in disclosure_patterns):
        disclosure = _check("ai_disclosure", "pass", disclosure_max, disclosure_max,
                            "description discloses AI use (or states none was used)")
    else:
        disclosure = _check(
            "ai_disclosure", "fail", 0, disclosure_max,
            "no AI-use disclosure in the description",
            "Disclose AI assistance exactly as the repository's policy requires; "
            "if none was used, say so.",
        )

    return [summary, evidence, disclosure]


# ---------------------------------------------------------------------------
# PR-template compliance: cover the sections the repo actually asks for.
# ---------------------------------------------------------------------------

TEMPLATE_CANDIDATES = [
    ".github/PULL_REQUEST_TEMPLATE.md",
    ".github/pull_request_template.md",
    "docs/PULL_REQUEST_TEMPLATE.md",
    "docs/pull_request_template.md",
    "PULL_REQUEST_TEMPLATE.md",
    "pull_request_template.md",
    ".github/PULL_REQUEST_TEMPLATE.txt",
]


def find_pr_template(root):
    """Return the repo's PR template Path under root, or None."""
    root = Path(root)
    for candidate in TEMPLATE_CANDIDATES:
        path = root / candidate
        if path.is_file():
            return path
    template_dir = root / ".github" / "PULL_REQUEST_TEMPLATE"
    if template_dir.is_dir():
        templates = sorted(template_dir.glob("*.md"))
        if templates:
            return templates[0]
    return None


def _normalize(text):
    text = re.sub(r"[^a-z0-9 ]+", " ", (text or "").lower())
    return re.sub(r"\s+", " ", text).strip()


def parse_template_requirements(template_text):
    """Extract required headings and checkboxes from a PR template."""
    requirements = []
    for line in (template_text or "").splitlines():
        heading = re.match(r"^#{1,6}\s+(.+?)\s*#*\s*$", line)
        if heading:
            text = heading.group(1).strip()
            if text:
                requirements.append({"kind": "heading", "text": text})
            continue
        checkbox = re.match(r"^\s*[-*]\s*\[( |x|X)\]\s*(.+)$", line)
        if checkbox:
            requirements.append({"kind": "checkbox", "text": checkbox.group(2).strip()})
    return requirements


def check_template_compliance(description, template_text):
    maximum = 10
    requirements = parse_template_requirements(template_text)
    if not requirements:
        return _check(
            "template_compliance", "warn", maximum // 2, maximum,
            "PR template found but it has no headings or checkboxes to check",
            "Read the template yourself and cover what it asks for.",
        )
    description = rules.clean(description)
    normalized_desc = _normalize(description)
    missing = []
    for req in requirements:
        needle = _normalize(req["text"])
        if not needle:
            continue
        if req["kind"] == "checkbox":
            present = needle in normalized_desc
            checked = any(
                re.search(r"\[[xX]\]", line) and needle in _normalize(line)
                for line in (description or "").splitlines()
            )
            # An honest declared N/A on the item's own line is an
            # answer, not a skipped template box.
            declared_na = any(
                needle in _normalize(line)
                and re.search(r"\bn/?a\b|not applicable", line, re.I)
                for line in (description or "").splitlines()
            )
            if checked or declared_na:
                continue
            missing.append(req["text"] + (" (unchecked)" if present else ""))
        else:
            words = [w for w in needle.split() if len(w) > 3]
            if needle in normalized_desc or (
                words and all(w in normalized_desc for w in words)
            ):
                continue
            missing.append(req["text"])
    total = len(requirements)
    covered = total - len(missing)
    points = round(maximum * covered / total)
    if not missing:
        return _check(
            "template_compliance", "pass", maximum, maximum,
            f"description covers all {total} section(s)/checkbox(es) "
            "from the repo's PR template",
        )
    status = "warn" if covered * 2 >= total else "fail"
    return _check(
        "template_compliance", status, points, maximum,
        f"description covers {covered}/{total} of the repo PR template; "
        "missing: " + "; ".join(missing[:5]),
        "Fill in every section and checkbox the template asks for — "
        "maintainers read a skipped template as a drive-by.",
    )


# ---------------------------------------------------------------------------
# Scoring
# ---------------------------------------------------------------------------

def verdict_for(score_percent):
    if score_percent >= 85:
        return "ready for a maintainer to review"
    if score_percent >= 70:
        return "nearly there — fix the warnings before opening"
    if score_percent >= 50:
        return "needs work — a maintainer will likely ask for changes or close it"
    return "not ready — this reads as a drive-by; do not open it yet"


def score_change(files=None, additions=None, deletions=None,
                 tests_changed=None, description="",
                 test_contents=None, template_text=None, kind="auto",
                 deleted_test_files=None):
    """Score a change. Base checks total 100; when a PR template is
    supplied, template compliance adds a further 10-point check and the
    verdict is based on the percentage."""
    files = list(files or [])
    checks = [
        check_diff_size(additions, deletions),
        check_file_scope(files),
        check_unrelated_files(files, kind=kind),
        check_tests(files, tests_changed, test_contents=test_contents),
    ]
    checks.extend(check_description(description))
    if template_text is not None:
        checks.append(check_template_compliance(description, template_text))
    score = sum(c["points"] for c in checks)
    maximum = sum(c["max_points"] for c in checks)
    percent = round(100 * score / maximum) if maximum else 0
    return {
        "score": score,
        "max_score": maximum,
        "score_percent": percent,
        "verdict": verdict_for(percent),
        "checks": checks,
        "deleted_test_files": list(deleted_test_files or []),
    }


def git_diff_stats(repo, base=None):
    """Return (files, additions, deletions) from git, or raise ValueError."""
    return git.stats(repo, git.diff(repo, base))


# ---------------------------------------------------------------------------
# Secondary mode: score an open PR via the gh CLI (never executes its code)
# ---------------------------------------------------------------------------

def parse_pr_ref(ref):
    """Parse a PR number, owner/repo#123, or GitHub PR URL."""
    ref = str(ref).strip()
    url = re.fullmatch(r"https?://github\.com/([^/]+/[^/]+)/pull/([1-9][0-9]*)/?", ref)
    match = url or re.fullmatch(r"([^#]+)#([1-9][0-9]*)", ref)
    if match and rules.valid_repo(match[1]):
        owner, repo = match[1].split("/")
        return {"owner": owner, "repo": repo, "number": int(match[2]),
                "target": ref if url else match[2]}
    if re.fullmatch(r"[1-9][0-9]*", ref):
        return {"owner": None, "repo": None, "number": int(ref), "target": ref}
    raise ValueError(
        f"could not parse PR reference {ref!r}: use a number, "
        "owner/repo#123, or a https://github.com/owner/repo/pull/123 URL"
    )


def extract_test_contents_from_diff(diff_text):
    """Collect added lines per test file from a unified diff, plus
    non-test files whose added lines carry inline tests (doctests or
    test functions beside the code)."""
    contents = {}
    current = None
    in_hunk = False
    for line in (diff_text or "").split("\n"):
        if line.startswith("diff --git "):
            in_hunk, current = False, None
        elif line.startswith("@@ "):
            in_hunk = True
        elif not in_hunk and line.startswith("+++ "):
            path = line[4:].strip()
            if path.startswith("b/"):
                path = path[2:]
            current = path if path != "/dev/null" else None
            if current:
                contents.setdefault(current, [])
            continue
        if current and line.startswith("+"):
            contents[current].append(line[1:])
    result = {}
    for path, lines in contents.items():
        text = "\n".join(lines)
        if is_test_file(path) or analyze_inline_tests(path, text) > 0:
            result[path] = text
    return result


def extract_deleted_test_files(diff_text):
    """Test files deleted by a unified diff (+++ /dev/null)."""
    deleted, previous = [], None
    in_hunk = False
    for line in (diff_text or "").split("\n"):
        if line.startswith("diff --git "):
            in_hunk, previous = False, None
        elif line.startswith("@@ "):
            in_hunk = True
        if in_hunk:
            continue
        if line.startswith("--- "):
            previous = line[4:].strip()
            if previous.startswith("a/"):
                previous = previous[2:]
        elif line.startswith("+++ ") and line[4:].strip() == "/dev/null":
            if previous and is_test_file(previous):
                deleted.append(previous)
            previous = None
    return deleted


def _run_gh(runner, cmd):
    try:
        return runner(cmd, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"could not run gh: {exc}") from exc


def fetch_pr(ref, gh_repo=None, runner=None):
    """Fetch PR metadata/diff via gh. Raises ValueError with a clear
    message when gh is missing or unauthenticated. Never runs PR code."""
    parsed = parse_pr_ref(ref)
    if runner is None:
        if not shutil.which("gh"):
            raise ValueError(
                "the --pr mode needs the GitHub CLI (gh), which was not "
                "found on PATH. Install it from https://cli.github.com "
                "and run `gh auth login`, or score your local change "
                "with --repo instead."
            )
        runner = subprocess.run
    repo = gh_repo
    if repo and not rules.valid_repo(repo):
        raise ValueError("Expected owner/repo")
    if not repo and parsed["owner"]:
        repo = f"{parsed['owner']}/{parsed['repo']}"
    base_cmd = ["gh", "pr"]
    repo_args = ["--repo", repo] if repo else []

    view = _run_gh(runner, base_cmd + ["view", parsed["target"], "--json",
                                       "title,body,additions,deletions,files,url"]
                   + repo_args)
    if view.returncode != 0:
        stderr = (view.stderr or "").strip()
        if re.search(r"auth|login|not logged", stderr, re.IGNORECASE):
            raise ValueError(
                "gh is not authenticated. Run `gh auth login` first, "
                "then retry."
            )
        raise ValueError(f"gh pr view failed (exit {view.returncode})")
    try:
        data = json.loads(view.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError(f"could not parse gh pr view output: {exc}") from exc

    files = [f.get("path", "") for f in data.get("files", []) if f.get("path")]

    if not repo and data.get("url"):
        info = parse_pr_ref(data["url"])
        repo = f"{info['owner']}/{info['repo']}"
    diff = _run_gh(runner, base_cmd + ["diff", parsed["target"]] + repo_args)
    if diff.returncode:
        raise ValueError(f"Cannot inspect PR diff (exit {diff.returncode})")
    test_contents = extract_test_contents_from_diff(diff.stdout)

    template_text = None
    if repo:
        for candidate in TEMPLATE_CANDIDATES:
            api = _run_gh(runner, ["gh", "api",
                                   f"repos/{repo}/contents/{candidate}",
                                   "--jq", ".content"])
            if api.returncode == 0 and api.stdout.strip():
                try:
                    template_text = base64.b64decode(
                        api.stdout.strip()).decode("utf-8", errors="replace")
                    break
                except (ValueError, UnicodeDecodeError):
                    template_text = None

    return {
        "title": data.get("title", ""),
        "body": data.get("body") or "",
        "files": files,
        "additions": data.get("additions"),
        "deletions": data.get("deletions"),
        "test_contents": test_contents,
        "deleted_test_files": extract_deleted_test_files(diff.stdout),
        "template_text": template_text,
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def format_text(result):
    if result["max_score"] == 100:
        header = f"Mergeability Score: {result['score']}/{result['max_score']}"
    else:
        header = (f"Mergeability Score: {result['score']}/{result['max_score']} "
                  f"({result['score_percent']}%)")
    lines = [header, f"Verdict: {result['verdict']}", ""]
    if "decision" in result:
        lines.insert(0, f"Decision: {result['decision']} ({result['mode']})")
        lines.extend(f"BLOCK: {reason}" for reason in result["blockers"])
        lines.extend(f"WARN: {warning}" for warning in result.get("warnings", []))
    marks = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
    for check in result["checks"]:
        lines.append(
            f"[{marks[check['status']]}] {check['name']} "
            f"({check['points']}/{check['max_points']}) — {check['detail']}"
        )
        if check["fix"] and check["status"] != "pass":
            lines.append(f"       fix: {check['fix']}")
    lines.append("")
    lines.append(
        "Note: this checks the shape of the change, not its correctness. "
        "A high score means ready for human review, not guaranteed to merge."
    )
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        prog="pullflight",
        epilog="Commands: check, preview, policy, issue, describe, init, verify, doctor, mcp, playground. Use COMMAND --help for options.",
        description="Score a pull request before a maintainer has to. "
                    "Don't open PRs. Land them.",
    )
    parser.add_argument("--version", action="version",
                        version=f"pullflight {__version__}")
    parser.add_argument("--repo", help="path to a git repository; diff stats "
                        "are read from git (working tree vs HEAD, or --base...HEAD). "
                        "Changed test files are read for assertion checks and "
                        "the repo's PR template is auto-discovered")
    parser.add_argument("--base", help="base ref to diff against (with --repo), "
                        "e.g. origin/main")
    parser.add_argument("--files", help="comma-separated changed files "
                        "(overrides --repo file list)")
    parser.add_argument("--additions", type=int, help="lines added")
    parser.add_argument("--deletions", type=int, help="lines deleted")
    tests = parser.add_mutually_exclusive_group()
    tests.add_argument("--tests-changed", action="store_true", default=None,
                       help="tests were added or updated")
    tests.add_argument("--no-tests-changed", action="store_false",
                       dest="tests_changed", help="no tests were changed")
    parser.add_argument("--description", help="path to a file containing the "
                        "PR description (Markdown)")
    parser.add_argument("--template", help="path to the repository's PR "
                        "template file; the description is checked against "
                        "its headings and checkboxes (auto-discovered with "
                        "--repo unless --no-template)")
    parser.add_argument("--no-template", action="store_true",
                        help="skip PR-template auto-discovery")
    parser.add_argument("--pr", help="secondary mode: score an open PR by "
                        "number, owner/repo#123, or URL, using the gh CLI "
                        "(metadata and diff only; PR code is never executed)")
    parser.add_argument("--gh-repo", help="owner/repo for --pr when only a "
                        "PR number is given")
    parser.add_argument("--min-score", type=int, default=None,
                        help="exit 0 only if the score percentage is at "
                        "least this (default: 70)")
    parser.add_argument("--json", action="store_true",
                        help="output JSON instead of text")
    parser.add_argument("--profile", choices=["standard", "strict", "relaxed"])
    parser.add_argument("--kind", choices=["auto", "bugfix", "feature", "dependency",
                                           "performance", "refactor"], default="auto")
    parser.add_argument("--head", default="HEAD", help="tip to compare with --base")
    parser.add_argument("--markdown", action="store_true", help="write a Markdown report")
    parser.add_argument("--plain", action="store_true", help="plain terminal output")
    return parser


def inspect_change(args, body=''):
    root = args.repo or "."
    ref = None
    template = None
    description = body
    files = []
    added, deleted = args.additions, args.deletions
    contents = {}
    deleted_tests = []
    observed = bool(args.repo or args.pr)
    if args.repo and args.pr:
        raise ValueError("Choose --repo or --pr")
    if args.head != "HEAD" and not args.base or args.base and not args.repo:
        raise ValueError("--head requires --base and --base requires --repo")
    if observed and any(v is not None for v in (args.files, added, deleted, args.tests_changed)):
        raise ValueError("Manual estimates cannot override a Git or GitHub diff")
    if args.pr:
        pr = fetch_pr(args.pr, gh_repo=args.gh_repo)
        files, added, deleted = pr["files"], pr["additions"], pr["deletions"]
        contents, description = pr["test_contents"], pr["body"]
        deleted_tests = pr.get("deleted_test_files", [])
        if not args.no_template:
            template = pr["template_text"]
    elif args.repo:
        cmd = git.diff(root, args.base, args.head)
        files, added, deleted = git.stats(root, cmd)
        # Test files for assertion checks, plus other changed files so
        # inline tests (doctests / test functions beside the code, some
        # repos' convention) are seen too.
        contents = git.additions(
            root, cmd,
            [f for f in files if not _matches(GENERATED_PATTERNS, f)],
            revision=cmd[-1] if args.base else None)
        deleted_tests = [f for f in git.deleted(root, cmd) if is_test_file(f)]
        if args.base:
            ref = git.commit(root, args.base)
        if not args.no_template and not args.template:
            if ref:
                for name in TEMPLATE_CANDIDATES:
                    template = git.read(root, name, ref)
                    if template is not None:
                        break
            else:
                path = find_pr_template(root)
                if path:
                    template = git.read(root, path.relative_to(root))
    elif args.files:
        files = [f.strip() for f in args.files.split(",") if f.strip()]
    if args.description:
        description = Path(args.description).read_text(encoding="utf-8")
    if args.template:
        template = Path(args.template).read_text(encoding="utf-8")
    if min(added or 0, deleted or 0) < 0:
        raise ValueError("Diff counts cannot be negative")
    settings = rules.config(root if args.repo else None, ref, args.profile)
    if args.min_score is not None:
        settings["minimum"] = args.min_score
    observed_tests = any(
        is_test_file(p) or analyze_inline_tests(p, t) > 0
        for p, t in contents.items()
    )
    result = score_change(files, added, deleted, observed_tests if observed else args.tests_changed,
                          description, contents, template, kind=args.kind,
                          deleted_test_files=deleted_tests)
    docs = bool(files) and all(map(is_docs_file, files))
    return rules.decide(result, files, (added or 0) + (deleted or 0), description,
                        settings, docs, observed, args.kind)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    try:
        if argv and argv[0] in ("init", "policy", "issue", "describe", "verify",
                                "doctor", "mcp", "playground", "preview"):
            from preflight.commands import run
            return run(argv)
        if argv and argv[0] == "check":
            argv.pop(0)
            if not any(v.split("=")[0] in ("--repo", "--files", "--pr") for v in argv):
                argv.extend(["--repo", "."])
        args = build_parser().parse_args(argv)
        result = inspect_change(args)
        if args.json:
            print(json.dumps(result, indent=2))
        elif args.markdown:
            import html
            print("### Pullflight review\n\n<pre>" + html.escape(format_text(result)) + "</pre>")
        else:
            if sys.stdout.isatty() and not args.plain:
                filled = result["score_percent"] // 5
                print("[" + "#" * filled + "-" * (20 - filled) + "]",
                      f"{result['score_percent']}%")
            print(format_text(result))
        return int(result["decision"] == "BLOCKED")
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
