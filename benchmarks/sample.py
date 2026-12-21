"""Collect only public PR identifiers, outcomes and description check results."""
import argparse
import csv
import json
import sys
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pullflight import check_description


def collect(repo):
    url = f"https://api.github.com/repos/{repo}/pulls?state=closed&per_page=100&sort=created&direction=desc"
    with urlopen(url, timeout=45) as response:
        for pr in json.load(response):
            checks = check_description(pr["body"])
            yield (repo, pr["number"], pr["created_at"], int(bool(pr["merged_at"])),
                   *(int(c["status"] == "pass") for c in checks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expanded", action="store_true", help="sample ten projects")
    parser.add_argument("--output", type=Path, default=None)
    args = parser.parse_args()
    repos = ("psf/requests", "pallets/flask")
    if args.expanded:
        repos += ("pytest-dev/pytest", "django/django", "pandas-dev/pandas",
                  "expressjs/express", "vitejs/vite", "golang/go",
                  "rust-lang/rust", "junit-team/junit-framework")
    rows = [row for repo in repos for row in collect(repo)]
    target = args.output or Path(__file__).with_name("expanded.csv" if args.expanded else "sample.csv")
    with target.open("w", newline="", encoding="utf8") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["repo", "number", "created", "merged", "summary", "evidence", "disclosure"])
        writer.writerows(rows)
    print(len(rows), "PRs. Totals for merged, summary, evidence and disclosure:")
    for repo in sorted(set(r[0] for r in rows)):
        print(repo, [sum(r[i] for r in rows if r[0] == repo) for i in range(3, 7)])
