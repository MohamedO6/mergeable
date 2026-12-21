"""Interactive and agent-facing commands. No code execution during inspection."""
import argparse
import base64
import json
import re
import shutil
from pathlib import Path

from . import git

AGENTS = {"codex": "~/.agents/skills", "claude": "~/.claude/skills",
          "cursor": "~/.cursor/skills", "copilot": "~/.copilot/skills",
          "gemini": "~/.gemini/skills", "windsurf": "~/.codeium/windsurf/skills"}


def install(destination):
    source = Path(__file__).parent / "skill"
    if not source.is_dir():
        source = Path(__file__).resolve().parents[1] / "skills" / "mergeable"
    target = Path(destination).expanduser() / "mergeable"
    if target.exists():
        raise ValueError(f"{target} already exists. Choose a new target or back it up first.")
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    return str(target)


def public_files(repo):
    from .web import get
    if not re.fullmatch(r"[\w-]+/[\w.-]+", repo):
        raise ValueError("Expected owner/repo")
    tree = get(repo + "/git/trees/HEAD?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Incomplete public tree. Use a local checkout.")
    blobs = {item["path"]: item["sha"] for item in tree["tree"] if item["type"] == "blob"}

    def load(path):
        if path in blobs:
            data = get(repo + "/git/blobs/" + blobs[path])
            return base64.b64decode(data["content"]).decode("utf8", "replace")
    return load


def policy(root, public=None):
    """Quote policy text with provenance and leave interpretation to a human."""
    patterns = {
        "AI": r"\b(ai|llms?|copilot|chatgpt|generative)\b",
        "issues": r"\bissues?\b",
        "attestations": r"\b(cla|dco|sign.off|contributor license)\b",
        "tests": r"\b(tests?|testing|pytest)\b",
        "new contributors": r"first.time|new contributor",
    }
    result = {key: [] for key in patterns}
    load = public_files(public) if public else lambda path: git.read(root, path)
    for directory in ("", ".github/", "docs/"):
        for file in ("CONTRIBUTING.md", "AI_POLICY.md", "AGENTS.md", "PULL_REQUEST_TEMPLATE.md"):
            path = directory + file
            for n, line in enumerate((load(path) or "").splitlines(), 1):
                for key, pattern in patterns.items():
                    if re.search(pattern, line, re.I):
                        result[key].append(f"{path}:{n} {line.strip()}")
    return {k: v or ["Unknown"] for k, v in result.items()}


def describe(root, base):
    import mergeable
    files, added, deleted = git.stats(root, git.diff(root, base))
    if not files:
        raise ValueError("No tracked changes to describe")
    template = mergeable.find_pr_template(root)
    content = git.read(root, template.relative_to(root)) if template else None
    if not content:
        content = "## Summary\n\n[TODO]\n\n## Reproduction\n\n[TODO]\n\n## Evidence\n\n[TODO]\n\n## AI disclosure\n\n[TODO]"
    summary = f"{len(files)} changed files (+{added}, -{deleted})\n\n"
    return summary + "\n".join("- " + json.dumps(p, ensure_ascii=False) for p in files) + "\n\n" + content


def run(argv):
    command = argv[0]
    parser = argparse.ArgumentParser(prog="mergeable " + command)
    if command == "init":
        destination = parser.add_mutually_exclusive_group()
        destination.add_argument("--target", help="skills parent directory")
        destination.add_argument("--agent", choices=AGENTS, default="codex")
        destination.add_argument("--list", action="store_true", help="show detected directories")
    elif command == "playground":
        parser.add_argument("--port", type=int, default=8765)
    else:
        parser.add_argument("--repo", default=".")
    if command in ("verify", "describe"):
        parser.add_argument("--base", required=command == "verify")
    if command == "verify":
        parser.add_argument("--image", required=True, help="trusted local Docker image with dependencies")
        parser.add_argument("test", nargs=argparse.REMAINDER)
    if command == "policy":
        parser.add_argument("public", nargs="?", help="public GitHub owner/repo")
    args = parser.parse_args(argv[1:])
    if command == "init":
        if args.list:
            for key, path in AGENTS.items():
                parent = Path(path).expanduser().parent
                print(key, path, "(parent found)" if parent.is_dir() else "")
        else:
            print(install(args.target or AGENTS[args.agent]))
    elif command == "policy":
        print(json.dumps(policy(args.repo, args.public), indent=2, ensure_ascii=False))
    elif command == "describe":
        print(describe(args.repo, args.base))
    elif command == "verify":
        from .verify import verify
        outcome = verify(args.repo, args.base, args.image, args.test)
        print(json.dumps(outcome, indent=2))
        return int(not outcome["fail_to_pass"])
    elif command == "mcp":
        from .server import serve
        serve(Path(args.repo).resolve())
    elif command == "playground":
        from .web import serve
        serve(args.port)
    return 0
