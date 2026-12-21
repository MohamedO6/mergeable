"""Read tracked changes without executing project code or external diff drivers."""
import subprocess
from pathlib import Path


def git(root, *args):
    try:
        p = subprocess.run(["git", "--literal-pathspecs", "-C", str(root), *args],
                           capture_output=True, timeout=45)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(str(exc)) from exc
    if p.returncode:
        raise ValueError(p.stderr.decode("utf8", "replace").strip() or "git failed")
    return p.stdout.decode("utf8", "replace")


def commit(root, ref):
    return git(root, "rev-parse", "--verify", "--end-of-options",
               ref + "^{commit}").strip()


def diff(root, base=None, head="HEAD"):
    tip = commit(root, head)
    if base:
        start = git(root, "merge-base", commit(root, base), tip).strip()
        revs = [start, tip]
    else:
        revs = [tip]
    return ["diff", "--no-ext-diff", "--no-textconv", "--no-renames", *revs]


def stats(root, cmd):
    paths, added, removed = [], 0, 0
    for row in git(root, *cmd, "--numstat", "-z", "--").split("\0"):
        if row:
            a, d, path = row.split("\t", 2)
            paths.append(path)
            added += int(a) if a.isdigit() else 0
            removed += int(d) if d.isdigit() else 0
    return paths, added, removed


def additions(root, cmd, tests):
    """Only inspect added lines. A deletion or unchanged assertion earns no credit."""
    result = {}
    for path in tests:
        patch = git(root, *cmd, "--unified=0", "--no-color", "--", path)
        hunk = False
        lines = []
        for line in patch.splitlines():
            if line.startswith("@@ "):
                hunk = True
            elif hunk and line.startswith("+"):
                lines.append(line[1:])
        if lines:
            result[path] = "\n".join(lines)
    return result


def read(root, path, ref=None):
    """Read a policy file from a trusted revision or a repository-local regular file."""
    if ref:
        if not git(root, "ls-tree", ref, "--", path).startswith(("100644 ", "100755 ")):
            return None
        return git(root, "show", f"{ref}:{path}")
    target = (Path(root) / path).resolve()
    if target.is_relative_to(Path(root).resolve()) and target.is_file():
        return target.read_text(encoding="utf8", errors="replace")
    return None
