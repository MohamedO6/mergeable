"""Read tracked changes without executing project code or external diff drivers."""
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PythonDiff:
    source: str
    changed: set[int]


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
    return ["diff", "--no-ext-diff", "--no-textconv", "--find-renames", *revs]


def stats(root, cmd):
    paths, added, removed = [], 0, 0
    fields = iter(git(root, *cmd, "--numstat", "-z", "--").split("\0"))
    for row in fields:
        if row:
            a, d, path = row.split("\t", 2)
            if not path:
                next(fields)  # pre-rename path
                path = next(fields)
            paths.append(path)
            added += int(a) if a.isdigit() else 0
            removed += int(d) if d.isdigit() else 0
    return paths, added, removed


def additions(root, cmd, tests, *, revision=None):
    """Only inspect added lines. A deletion or unchanged assertion earns no credit."""
    result = {}
    if not tests:
        return result
    renames = {}
    fields = iter(git(root, *cmd, "--name-status", "-z", "--").split("\0"))
    for status in fields:
        if status:
            old = next(fields)
            if status.startswith("R"):
                renames[next(fields)] = old
    for path in tests:
        paths = [renames[path], path] if path in renames else [path]
        patch = git(root, *cmd, "--unified=0", "--no-color", "--", *paths)
        number = None
        changed = set()
        lines = []
        for line in patch.splitlines():
            header = re.match(r"^@@ -[0-9,]+ \+(\d+)", line)
            if header:
                number = int(header[1])
            elif number is not None and line.startswith("+"):
                lines.append(line[1:])
                changed.add(number)
                number += 1
            elif number is not None and line.startswith(" "):
                number += 1
        if lines:
            if path.endswith(".py"):
                # Preserve enclosing control flow without crediting unchanged assertions.
                result[path] = PythonDiff(read(root, path, revision) or "", changed)
            else:
                result[path] = "\n".join(lines)
    return result


def deleted(root, cmd):
    """Paths deleted by the diff (status D), renames excluded."""
    result = []
    fields = iter(git(root, *cmd, "--name-status", "-z", "--").split("\0"))
    for status in fields:
        if status:
            path = next(fields)
            if status.startswith("R"):
                path = next(fields)
            elif status == "D":
                result.append(path)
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
