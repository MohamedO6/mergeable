"""Interactive and agent-facing commands. No code execution during inspection."""
import argparse
import base64
import json
from importlib.util import find_spec
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path, PurePosixPath
from urllib.error import HTTPError

from . import git, rules

AGENTS = {"codex": "~/.agents/skills", "claude": "~/.claude/skills",
          "cursor": "~/.cursor/skills", "copilot": "~/.copilot/skills",
          "gemini": "~/.gemini/skills", "windsurf": "~/.codeium/windsurf/skills"}


def install(destination):
    source = Path(__file__).parent / "skill"
    if not source.is_dir():
        source = Path(__file__).resolve().parents[1] / "skills" / "pullflight"
    target = Path(destination).expanduser() / "pullflight"
    if target.exists():
        raise ValueError(f"{target} already exists. Choose a new target or back it up first.")
    shutil.copytree(source, target, ignore=shutil.ignore_patterns("__pycache__", "*.py"))
    return str(target)


POLICY_DIRS = ("", ".github", "docs")
POLICY_NAMES = ("contributing", "ai_policy", "agents", "pull_request_template")
# GitHub shows the owner's `.github` version of these when a project has none.
INHERITED = ("contributing", "pull_request_template")


def public_files(repo):
    """Return (paths, load) for the default branch of a public repository."""
    from .web import get
    if not rules.valid_repo(repo):
        raise ValueError("Expected owner/repo")
    tree = get(repo + "/git/trees/HEAD?recursive=1")
    if tree.get("truncated"):
        raise ValueError("Incomplete public tree. Use a local checkout.")
    blobs = {item["path"]: item["sha"] for item in tree["tree"] if item["type"] == "blob"}

    def load(path):
        if path in blobs:
            data = get(repo + "/git/blobs/" + blobs[path])
            return base64.b64decode(data["content"]).decode("utf8", "replace")
    return blobs.keys(), load


def policy_paths(paths, names=POLICY_NAMES):
    """Select policy files whatever their letter case or text format."""
    found = []
    for path in map(PurePosixPath, paths):
        name, folder = path.stem.lower(), path.parent
        if folder.name.lower() == "pull_request_template":  # a folder of templates
            name, folder = folder.name.lower(), folder.parent
        folder = "" if str(folder) == "." else str(folder).lower()
        if (name in names and folder in POLICY_DIRS
                and path.suffix.lower() in ("", ".md", ".rst", ".txt")):
            found.append((POLICY_DIRS.index(folder), names.index(name), str(path)))
    return [path for _, _, path in sorted(found)]


def local_paths(root):
    root = Path(root)
    folders = [root / d for d in (*POLICY_DIRS, ".github/PULL_REQUEST_TEMPLATE")]
    return [f.relative_to(root).as_posix() for d in folders if d.is_dir()
            for f in d.iterdir() if f.is_file()]


def owner_defaults(repo):
    """Return (paths, load) for the owner's `.github` repository, if public."""
    try:
        paths, load = public_files(repo.split("/")[0] + "/.github")
    except HTTPError as exc:
        if exc.code == 404:
            return [], None
        raise  # a rate limit must not read as "no policy"
    return policy_paths(paths, INHERITED), load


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
    if public:
        paths, load = public_files(public)
        sources = [("", policy_paths(paths), load)]
        owner = public.split("/")[0] + "/.github"
        if public.lower() != owner.lower():
            # Listed even when the project has its own file: that file is often
            # a stub, and the prefix shows where each line came from.
            sources.append((owner + ":", *owner_defaults(public)))
    else:
        sources = [("", policy_paths(local_paths(root)), lambda path: git.read(root, path))]
    for source, paths, load in sources:
        for path in paths:
            for n, line in enumerate((load(path) or "").splitlines(), 1):
                for key, pattern in patterns.items():
                    if re.search(pattern, line, re.I):
                        result[key].append(f"{source}{path}:{n} {line.strip()}")
    return {k: v or ["Unknown"] for k, v in result.items()}


def describe(root, base):
    import pullflight
    files, added, deleted = git.stats(root, git.diff(root, base))
    if not files:
        raise ValueError("No tracked changes to describe")
    template = pullflight.find_pr_template(root)
    content = git.read(root, template.relative_to(root)) if template else None
    if not content:
        content = "## Summary\n\n[TODO]\n\n## Reproduction\n\n[TODO]\n\n## Evidence\n\n[TODO]\n\n## AI disclosure\n\n[TODO]"
    summary = f"{len(files)} changed files (+{added}, -{deleted})\n\n"
    return summary + "\n".join("- " + json.dumps(p, ensure_ascii=False) for p in files) + "\n\n" + content


def _tool_version(name, args=("--version",)):
    path = shutil.which(name)
    if not path:
        return None
    try:
        out = subprocess.run([path, *args], capture_output=True, text=True,
                             timeout=10)
        if out.returncode:
            return None
        return out.stdout.strip().splitlines()[0]
    except (OSError, subprocess.TimeoutExpired, IndexError, UnicodeError):
        return None


def doctor(root=".", check_auth=False):
    """Diagnose installation and environment. Read-only; no network
    except an optional `gh auth status` check when explicitly requested."""
    import pullflight
    checks = []

    def add(name, status, detail, fix=""):
        checks.append({"name": name, "status": status,
                       "detail": detail, "fix": fix})

    add("pullflight", "pass", f"version {pullflight.__version__} "
        f"on {sys.platform}")
    if sys.version_info >= (3, 11):
        add("python", "pass", platform.python_version())
    else:
        add("python", "fail", platform.python_version(),
            "Install Python 3.11 or newer.")
    git_version = _tool_version("git")
    if git_version:
        add("git", "pass", git_version)
    else:
        add("git", "fail", "not found or version check failed",
            "Install Git; pullflight reads diffs from it.")
    root = Path(root)
    if (root / ".git").exists():
        add("repository", "pass", f"{root.resolve()} is a Git checkout")
    else:
        add("repository", "warn", f"{root.resolve()} has no .git directory",
            "Run check/policy inside the target repository checkout.")
    config = root / ".pullflight.toml"
    if not config.is_file() and (root / ".mergeable.toml").is_file():
        config = root / ".mergeable.toml"
    if config.is_file():
        try:
            rules.config(str(root))
            add("config", "pass", f"{config.name} parses and validates")
        except (OSError, ValueError) as exc:
            add("config", "fail", str(exc), f"Fix {config.name}.")
    else:
        add("config", "pass", "no .pullflight.toml; standard profile applies")
    gh_version = _tool_version("gh")
    if gh_version and not check_auth:
        add("gh", "pass", gh_version + " (authentication not checked)")
    elif gh_version:
        try:
            auth = subprocess.run(["gh", "auth", "status"],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=15)
            add("gh", "pass" if auth.returncode == 0 else "warn",
                gh_version + ("; authenticated" if auth.returncode == 0
                              else "; not authenticated"),
                "" if auth.returncode == 0
                else "Run `gh auth login` for --pr mode.")
        except (OSError, subprocess.TimeoutExpired):
            add("gh", "warn", gh_version, "Could not verify gh auth.")
    else:
        add("gh", "warn", "not found (optional)",
            "Install the GitHub CLI only for --pr mode.")
    for name, purpose in (("node", "the npx launcher"),
                          ("docker", "opt-in regression replay")):
        version = _tool_version(name)
        add(name, "pass" if version else "warn",
            version or f"not found (optional, for {purpose})")
    installed = [key for key, path in AGENTS.items()
                 if (Path(path).expanduser() / "pullflight" / "SKILL.md").is_file()]
    add("agent skill", "pass" if installed else "warn",
        "installed for: " + ", ".join(installed) if installed
        else "not installed for any known agent",
        "" if installed else "Run `pullflight init` or `pullflight init --list`.")
    try:
        mcp_found = find_spec("mcp") is not None
    except (ImportError, ValueError):
        mcp_found = False
    if mcp_found:
        add("mcp extra", "pass", "mcp package detected")
    else:
        add("mcp extra", "warn", "not installed (optional)",
            'Install with: python -m pip install "pullflight[mcp]" '
            "once published, or from a checkout.")
    ok = all(c["status"] != "fail" for c in checks)
    return {"ok": ok, "checks": checks}


def issue_report(repository, number, fetch=None):
    """Readiness signals for a public issue. Read-only; never posts,
    claims or contacts maintainers. Body text is untrusted data."""
    if fetch is None:
        from .web import get as fetch
    if not rules.valid_repo(repository) or number < 1:
        raise ValueError("Expected owner/repo and a positive issue number")
    item = fetch(f"{repository}/issues/{number}")
    body = rules.clean(item.get("body"))
    labels = [label["name"] for label in item.get("labels", [])]
    signals = {
        "open": item.get("state") == "open",
        "is_pull_request": "pull_request" in item,
        "assigned": bool(item.get("assignees")),
        "comments": item.get("comments", 0),
        "labels": labels,
        "new_contributor_label": any(
            re.search(r"good first|help wanted|beginner|starter", label, re.I)
            for label in labels),
        "has_reproduction": bool(re.search(
            r"reproduc|steps to|expected|actual|traceback|error", body, re.I)),
        "body_words": len(body.split()),
        "open_questions": body.count("?"),
    }
    blockers = []
    if signals["is_pull_request"]:
        blockers.append("This is a pull request, not an issue.")
    if not signals["open"]:
        blockers.append("Issue is closed.")
    if signals["assigned"]:
        blockers.append("Issue is assigned; ask before duplicating work.")
    if signals["body_words"] < 20:
        blockers.append("Issue body is very short; expected behavior is unclear.")
    if not signals["has_reproduction"]:
        blockers.append("No reproduction or expected/actual description found.")
    return {"repository": repository, "number": number,
            "url": item.get("html_url"), "title": item.get("title"),
            "signals": signals, "blockers": blockers,
            "ready": not blockers,
            "note": "Signals only. Read the thread and recent maintainer "
                    "decisions; a related PR may already exist."}


def run(argv):
    command = argv[0]
    parser = argparse.ArgumentParser(prog="pullflight " + command)
    if command == "init":
        destination = parser.add_mutually_exclusive_group()
        destination.add_argument("--target", help="skills parent directory")
        destination.add_argument("--agent", choices=AGENTS, default="codex")
        destination.add_argument("--list", action="store_true", help="show detected directories")
    elif command == "playground":
        parser.add_argument("--port", type=int, default=8765)
    elif command == "issue":
        parser.add_argument("ref", help="owner/repo#123")
    elif command == "preview":
        parser.add_argument("url", help="public GitHub PR URL")
        parser.add_argument("--json", action="store_true")
    else:
        parser.add_argument("--repo", default=".")
    if command == "doctor":
        parser.add_argument("--json", action="store_true")
        parser.add_argument("--check-auth", action="store_true", help="also run gh auth status")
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
        print(json.dumps(policy(args.repo, args.public), indent=2, ensure_ascii=True))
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
    elif command == "preview":
        import pullflight
        from .web import analyze
        report = analyze(args.url)
        print(json.dumps(report, indent=2) if args.json else pullflight.format_text(report))
        return int(report["decision"] == "BLOCKED")
    elif command == "doctor":
        report = doctor(args.repo, args.check_auth)
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            marks = {"pass": "PASS", "warn": "WARN", "fail": "FAIL"}
            for check in report["checks"]:
                print(f"[{marks[check['status']]}] {check['name']} — "
                      f"{check['detail']}")
                if check["fix"] and check["status"] != "pass":
                    print(f"       fix: {check['fix']}")
        return int(not report["ok"])
    elif command == "issue":
        match = re.fullmatch(r"([\w-]+/[\w.-]+)#(\d+)", args.ref)
        if not match:
            raise ValueError("Expected owner/repo#123")
        report = issue_report(match[1], int(match[2]))
        print(json.dumps(report, indent=2, ensure_ascii=True))
        return int(not report["ready"])
    return 0
