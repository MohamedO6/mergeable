"""Entrypoint for a pull_request event on a full checkout."""
import html
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pullflight


def main():
    env = os.environ
    if env["GITHUB_EVENT_NAME"] != "pull_request":
        sys.exit("Use a pull_request event and fetch-depth: 0")
    mode = env["REVIEW_MODE"]
    if mode not in ("advisory", "enforce"):
        sys.exit("Choose advisory or enforce")
    pr = json.loads(Path(env["GITHUB_EVENT_PATH"]).read_text(encoding="utf8"))["pull_request"]
    argv = ["--repo", env["GITHUB_WORKSPACE"], "--base", pr["base"]["sha"],
            "--head", pr["head"]["sha"]]
    if env["REVIEW_MINIMUM"]:
        argv.extend(["--min-score", env["REVIEW_MINIMUM"]])
    result = pullflight.inspect_change(pullflight.build_parser().parse_args(argv),
                                      body=pr["body"] or "")
    with open(env["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
        print("### Pullflight review\n\n<pre>" + html.escape(pullflight.format_text(result))
              + "</pre>", file=summary)
    with open(env["GITHUB_OUTPUT"], "a", encoding="utf8") as output:
        print(f"score={result['score_percent']}\ndecision={result['decision']}", file=output)
    return int(mode == "enforce" and result["decision"] == "BLOCKED")


if __name__ == "__main__":
    sys.exit(main())
