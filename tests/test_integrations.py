"""Exercise the same public entry points used by CI, agents and the playground."""
import asyncio
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from preflight import server, web

ROOT = Path(__file__).resolve().parents[1]


class Integrations(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "checkout"
        self.repo.mkdir()
        self.git("init")
        (self.repo / "calc.py").write_text("x=1\n")
        self.commit()
        self.base = self.git("rev-parse", "HEAD").strip()
        (self.repo / "calc.py").write_text("x=2\n")
        (self.repo / "test_calc.py").write_text("from calc import x\nassert x == 2\n")
        self.commit()
        self.tip = self.git("rev-parse", "HEAD").strip()
        self.description = (ROOT / "examples/good-pr.md").read_text(encoding="utf8")

    def git(self, *args):
        return subprocess.check_output(["git", "-C", str(self.repo), *args], text=True)

    def commit(self):
        self.git("add", ".")
        self.git("-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
                 "-c", "commit.gpgsign=false", "commit", "-m", "fixture")

    def test_action_output_and_modes(self):
        event, summary, output = [self.root / n for n in ("event.json", "summary.md", "out.txt")]
        event.write_text(json.dumps({"pull_request": {
            "base": {"sha": self.base}, "head": {"sha": self.tip},
            "body": "<script>alert(1)</script>\n[TODO]"}}))
        env = {"GITHUB_EVENT_NAME": "pull_request", "GITHUB_EVENT_PATH": str(event),
               "GITHUB_WORKSPACE": str(self.repo), "GITHUB_STEP_SUMMARY": str(summary),
               "GITHUB_OUTPUT": str(output), "REVIEW_MINIMUM": ""}
        for mode, code in (("advisory", 0), ("enforce", 1)):
            result = subprocess.run([sys.executable, "-I", str(ROOT / "action.py")],
                                    env=os.environ.copy() | env | {"REVIEW_MODE": mode},
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, code, result.stderr)
        self.assertIn("decision=BLOCKED", output.read_text())
        self.assertIn("BLOCK:", summary.read_text(encoding="utf8"))
        self.assertNotIn("<script>", summary.read_text(encoding="utf8"))

    @unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP extra")
    def test_mcp_tool_contracts(self):
        app = server.build(self.repo)
        async def inspect():
            tools = await app.list_tools()
            expected = {"pullflight_check", "pullflight_read_policy", "pullflight_analyze_diff",
                        "pullflight_generate_description", "pullflight_check_issue",
                        "pullflight_test_evidence"}
            self.assertEqual({t.name for t in tools}, expected)
            result = await app.call_tool("pullflight_check", {
                "description": self.description, "base": self.base})
            self.assertIn("PASS", str(result))
            result = await app.call_tool("pullflight_test_evidence", {"base": self.base})
            self.assertIn("test_calc.py", str(result))
            self.assertIn('"real"', str(result))
        asyncio.run(inspect())

    def test_cli_installed_style_check(self):
        result = subprocess.run([sys.executable, str(ROOT / "pullflight.py"), "check",
                                 "--repo", str(self.repo), "--base", self.base, "--json"],
                                capture_output=True, text=True, cwd=self.root)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(json.loads(result.stdout)["decision"], "BLOCKED")


class Playground(unittest.TestCase):
    def test_cli_public_preview_uses_same_analyzer(self):
        import contextlib
        import io
        import pullflight
        report = {"decision": "BLOCKED", "score": 60}
        with patch("preflight.web.analyze", return_value=report) as analyze:
            with contextlib.redirect_stdout(io.StringIO()) as output:
                code = pullflight.main(["preview", "https://github.com/org/project/pull/1", "--json"])
            self.assertEqual(code, 1)
            self.assertEqual(json.loads(output.getvalue()), report)
            analyze.assert_called_once_with("https://github.com/org/project/pull/1")

    def test_loopback_handler(self):
        httpd = web.ThreadingHTTPServer(("127.0.0.1", 0), web.Handler)
        thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(httpd.server_close)
        self.addCleanup(httpd.shutdown)
        url = f"http://127.0.0.1:{httpd.server_port}"
        with urlopen(url, timeout=5) as result:
            self.assertIn(b"Pullflight", result.read())
        with patch("preflight.web.analyze", return_value={"score": 90}) as analyze:
            with urlopen(url + "/check?url=example", timeout=5) as response:
                self.assertEqual(json.load(response)["score"], 90)
            analyze.assert_called_once_with("example")
        with self.assertRaises(HTTPError) as error:
            urlopen(Request(url, headers={"Host": "untrusted.example"}), timeout=5)
        self.assertEqual(error.exception.code, 403)
