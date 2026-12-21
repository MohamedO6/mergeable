"""Separate the numeric score from required checks."""
import re
import tomllib

from .git import read

PLACEHOLDER = re.compile(
    r"<(?:paste\b[^>\n]*|command|result|issue-number|test name|imperative title[^>]*|"
    r"anything you did[^>]*)>|\[(?:todo|fill (?:in|here))\]|^\s*(?:TODO|TBD)\s*$",
    re.I | re.M,
)


def valid_repo(name):
    return bool(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*/(?!\.{1,2}$)[a-zA-Z0-9_.-]+", name))


def clean(text):
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text or "", flags=re.S)
    return re.sub(r"^#{1,6}[ \t]+[^\n]*\n(?=\s*(?:#{1,6} |\Z))", "", text.rstrip()+"\n",
                  flags=re.M).strip()


def config(root, ref=None, profile=None):
    content = read(root, ".pullflight.toml", ref) if root else None
    if root and content is None:
        content = read(root, ".mergeable.toml", ref)
    raw = tomllib.loads(content or "")
    profile = profile or raw.pop("profile", "standard")
    raw.pop("profile", None)
    if profile not in ("strict", "standard", "relaxed"):
        raise ValueError("Unknown profile")
    strict = profile == "strict"
    values = dict(minimum=85 if strict else 60 if profile == "relaxed" else 70,
                  require_tests=profile != "relaxed", require_issue=strict,
                  require_ai_disclosure=strict, require_evidence=strict,
                  require_template=strict, max_files=0, max_lines=0)
    for key, value in raw.items():
        if key not in values or type(value) is not type(values[key]) or value < 0:
            raise ValueError(f"Invalid .pullflight.toml option: {key}")
        values[key] = value
    if values["minimum"] > 100:
        raise ValueError("Minimum score must be between 0 and 100")
    return values


def decide(result, files, lines, description, settings, docs, verified=True, kind="auto"):
    status = {c["name"]: c["status"] for c in result["checks"]}
    reasons = []
    if not files:
        reasons.append("No tracked changes. Stage new files or select a base.")
    if PLACEHOLDER.search(clean(description)):
        reasons.append("Replace unfinished description placeholders.")
    if not clean(description):
        reasons.append("Provide a PR description.")
    if kind == "auto":
        kind = "documentation" if docs else "code" if files else "empty"
    if kind == "bugfix" and status["reproduction_evidence"] != "pass":
        reasons.append("Describe how to reproduce the bug and the before/after result.")
    if kind == "performance" and not re.search(
            r"\bbenchmark\w*\b.*?\d+(?:\.\d+)?\s*(?:ms|ns|us|s|%|x|ops/s)",
            clean(description), re.I | re.S):
        reasons.append("Supply benchmark results with units.")
    if kind == "feature" and not any(map(lambda p: p.lower().endswith((".md", ".rst")), files)):
        reasons.append("Document the new feature in Markdown or reStructuredText.")
    if kind == "refactor" and not re.search(
            r"unchanged|preserv\w* behavio[u]?r|no behavio[u]?r\w* change",
            clean(description), re.I):
        reasons.append("Explain which behavior the refactor preserves.")
    if kind == "dependency" and not re.search(r"compatib|breaking|migration", clean(description), re.I):
        reasons.append("Describe dependency compatibility or migration requirements.")
    if not docs and settings["require_tests"] and status["tests_changed"] != "pass":
        reasons.append("Add a test assertion for the changed behavior.")
    if settings["require_issue"] and not re.search(r"(?:#|/issues/)\d+\b", clean(description)):
        reasons.append("Link an issue.")
    for key, name in [("require_ai_disclosure", "ai_disclosure"),
                      ("require_evidence", "reproduction_evidence"),
                      ("require_template", "template_compliance")]:
        if key == "require_evidence" and docs:
            continue
        if settings[key] and status.get(name, "pass") != "pass":
            reasons.append(f"Required check: {name}")
    for key, count in [("max_files", len(files)), ("max_lines", lines)]:
        if settings[key] and count > settings[key]:
            reasons.append(f"{key} limit exceeded ({settings[key]}).")
    if not 0 <= settings["minimum"] <= 100:
        raise ValueError("Minimum score must be between 0 and 100")
    if result["score_percent"] < settings["minimum"]:
        reasons.append(f"Below {settings['minimum']}% minimum.")
    warnings = []
    deleted_tests = result.get("deleted_test_files") or []
    if deleted_tests:
        # Removing coverage may be legitimate (replaced tests), but a
        # reviewer should see it stated, not discover it in the diff.
        warnings.append("Test file(s) deleted: " + ", ".join(deleted_tests[:5])
                        + ". Say in the description what replaces their coverage.")
    result.update(decision="BLOCKED" if reasons else "PASS",
                  blockers=reasons, warnings=warnings,
                  minimum=settings["minimum"],
                  mode="diff" if verified else "estimate",
                  change_type=kind)
    if reasons:
        result["verdict"] = "blocked by required checks"
    elif not verified:
        result["verdict"] = "estimate only, based on supplied metadata"
    return result
