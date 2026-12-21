"""Run the same test files on two committed snapshots in disposable containers."""
import re
import subprocess
import tempfile
from pathlib import Path

from . import git


def snapshot(root, revision, folder, only=None):
    for entry in git.git(root, "ls-tree", "-rz", revision).split("\0"):
        if not entry:
            continue
        meta, path = entry.split("\t", 1)
        if only is not None and path not in only:
            continue
        mode, kind, oid = meta.split()
        if mode == "120000" or kind != "blob":
            raise ValueError("Verification currently requires regular files without submodules")
        parts = path.split("/")
        if any(part.lower() in ("", ".", "..", ".git") or "\\" in part
               or ":" in part or part.split(".")[0].upper() in
               ("CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)),
                *(f"LPT{i}" for i in range(1, 10))) for part in parts):
            raise ValueError("Unexpected snapshot path")
        target = (folder / path).resolve()
        if not target.is_relative_to(folder):
            raise ValueError("Unexpected snapshot path")
        target.parent.mkdir(exist_ok=True, parents=True)
        with target.open("wb") as output:
            proc = subprocess.run(["git", "-C", str(root), "cat-file", "blob", oid],
                                  stdout=output, timeout=30)
            if proc.returncode:
                raise ValueError("Failed to read a committed snapshot file")
        if mode == "100755":
            target.chmod(0o755)


def verify(root, base, image, command, runner=subprocess.run):
    import pullflight
    if command[:1] == ["--"]:
        command = command[1:]
    if not command or not re.fullmatch(r"[a-zA-Z0-9][\w./:@-]*", image):
        raise ValueError("Supply --image IMAGE -- TEST_COMMAND")
    diff = git.diff(root, base)
    start, tip = diff[-2:]
    paths = git.stats(root, diff)[0]
    tests = set(git.additions(root, diff, [p for p in paths if pullflight.is_test_file(p)],
                              revision=tip))
    if not tests:
        raise ValueError("No new or updated test files to replay")
    result = {"base": start, "head": tip, "tests": sorted(tests), "command": command}
    for key, revision in (("before", start), ("after", tip)):
        with tempfile.TemporaryDirectory() as tmp:
            # Keep the private parent at 0700. Mount only its readable child.
            folder = Path(tmp).resolve() / "snapshot"
            folder.mkdir()
            folder.chmod(0o755)
            snapshot(root, revision, folder)
            if key == "before":
                snapshot(root, tip, folder, tests)
            cidfile = folder.parent / "container.id"
            cmd = ["docker", "run", "--cidfile", str(cidfile),
                   "--rm", "--pull=never", "--network=none",
                   "--read-only", "--cap-drop=ALL", "--security-opt=no-new-privileges",
                   "--pids-limit=128", "--memory=1g", "--cpus=1", "--tmpfs", "/tmp",
                   "--mount", f"type=bind,src={folder},dst=/work,readonly",
                   "-w", "/work", image, *command]
            try:
                p = runner(cmd, capture_output=True, timeout=120)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                # The daemon can outlive the CLI. Only remove this invocation's container.
                if cidfile.is_file():
                    cid = cidfile.read_text(encoding="ascii").strip()
                    if re.fullmatch(r"[0-9a-f]{64}", cid):
                        runner(["docker", "rm", "-f", cid], capture_output=True, timeout=15)
                raise
            if p.returncode not in (0, 1):
                raise ValueError(f"Container/test error ({p.returncode}): {p.stderr[-500:]!r}")
            result[key] = dict(exit=p.returncode,
                               output=(p.stdout + p.stderr)[-4000:].decode("utf8", "replace"))
    result["fail_to_pass"] = result["before"]["exit"] == 1 and result["after"]["exit"] == 0
    return result
