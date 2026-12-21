"""Collect only public PR identifiers, outcomes and description check results."""
import csv
import json
import sys
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mergeable import check_description


def collect(repo):
    url = f"https://api.github.com/repos/{repo}/pulls?state=closed&per_page=100&sort=created&direction=desc"
    with urlopen(url, timeout=45) as response:
        for pr in json.load(response):
            checks = check_description(pr["body"])
            yield (repo, pr["number"], pr["created_at"], int(bool(pr["merged_at"])),
                   *(int(c["status"] == "pass") for c in checks))


if __name__ == "__main__":
    rows = [row for repo in ("psf/requests", "pallets/flask") for row in collect(repo)]
    with Path(__file__).with_name("sample.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["repo", "number", "created", "merged", "summary", "evidence", "disclosure"])
        writer.writerows(rows)
    print(len(rows), "PRs. Totals for merged, summary, evidence and disclosure:")
    for repo in sorted(set(r[0] for r in rows)):
        print(repo, [sum(r[i] for r in rows if r[0] == repo) for i in range(3, 7)])
