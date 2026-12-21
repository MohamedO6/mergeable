"""Loopback playground for public GitHub PRs. No token or checkout required."""
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

from . import rules


def get(path):
    with urlopen("https://api.github.com/repos/" + path, timeout=15) as response:
        body = response.read(8_000_001)
    if len(body) > 8_000_000:
        raise ValueError("Response too large for preview")
    return json.loads(body)


def analyze(url):
    match = re.fullmatch(r"https://github\.com/([\w-]+/[\w.-]+)/pull/([0-9]+)/?", url)
    if not match or not rules.valid_repo(match[1]) or int(match[2]) < 1:
        raise ValueError("Enter a public github.com pull request URL")
    api = match[1] + "/pulls/" + match[2]
    data = get(api)
    if data["changed_files"] > 100:
        raise ValueError("For more than 100 files use the CLI")
    entries = get(api + "/files?per_page=100")
    return score_public_patch(data, entries)


def score_public_patch(data, entries):
    """Score already fetched public metadata, usable in Python or a browser runtime."""
    import pullflight
    if data["changed_files"] > 100:
        raise ValueError("For more than 100 files use the CLI")
    if len(entries) != data["changed_files"]:
        raise ValueError("Incomplete file list. Retry after the PR settles.")
    paths = [f["filename"] for f in entries]
    tests = {}
    for entry in entries:
        path = entry["filename"]
        if pullflight.is_test_file(path):
            lines = [line[1:] for line in entry.get("patch", "").splitlines() if line.startswith("+")]
            if lines:
                tests[path] = "\n".join(lines)
    body = data["body"] or ""
    deleted_tests = [f["filename"] for f in entries
                     if f.get("status") == "removed"
                     and pullflight.is_test_file(f["filename"])]
    result = pullflight.score_change(paths, data["additions"], data["deletions"],
                                    bool(tests), body, tests,
                                    deleted_test_files=deleted_tests)
    report = rules.decide(result, paths, data["additions"] + data["deletions"], body,
                          rules.config(None), bool(paths) and all(map(pullflight.is_docs_file, paths)))
    report["mode"] = "public-preview"
    report["warnings"].append("Public patch preview: repository rules, PR templates and full test context are not inspected.")
    if any("patch" not in entry for entry in entries):
        report["warnings"].append("GitHub omitted one or more patches; assertion evidence may be incomplete.")
    return report


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        query = urlsplit(self.path)
        if self.headers.get("Host") not in (f"127.0.0.1:{self.server.server_port}",
                                             f"localhost:{self.server.server_port}"):
            return self.send_error(403)
        if query.path == "/":
            data = Path(__file__).with_name("index.html").read_bytes()
            mime = "text/html"
        elif query.path == "/check":
            try:
                report = analyze(parse_qs(query.query).get("url", [""])[0])
            except (ValueError, OSError, KeyError) as exc:
                report = {"error": str(exc)}
            data = json.dumps(report).encode()
            mime = "application/json"
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def serve(port):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/", flush=True)
        server.serve_forever()
