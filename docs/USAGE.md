# Pullflight reference

The [README](../README.md) covers the quickstart. This page has the details.

- [Checks and exit codes](#checks-and-exit-codes)
- [Repository rules](#repository-rules)
- [Other ways to install](#other-ways-to-install)
- [Playground, public PRs, issues and diagnostics](#playground-public-prs-issues-and-diagnostics)
- [Agent skill installation](#agent-skill-installation)
- [MCP server](#mcp-server)
- [GitHub Action](#github-action)
- [Replay a regression](#replay-a-regression)

## Checks and exit codes

For `check`, the threshold applies to the percentage. Exit codes are `0` for a pass, `1`
for a blocked change and `2` for input or inspection errors.
Use `--json`, `--markdown` or `--plain` for automation.

- `pullflight check` inspects tracked changes against HEAD, including staged changes.
- `pullflight check --base origin/main --description pr.md` inspects the committed
  diff from the merge base to HEAD, ignoring local edits. Configuration and the
  default template come from the base revision.
- `pullflight check --pr owner/repo#123` needs authenticated GitHub CLI access.
  It reads metadata and a diff without executing PR code.
- `pullflight policy owner/repo` looks up public policy excerpts with line numbers,
  including those in the owner's `.github` repository.
  Omit the argument for local files. Missing matches are unknown. Read the source
  and check recent maintainer decisions before proceeding.
- `--files` with manual line counts is an estimate for [worked examples](../examples/).
  It cannot verify assertions and cannot override an observed diff.

Local Git checks use the Python AST at the selected revision and count
assertions overlapping changed lines. The GitHub CLI and playground see
only patch snippets. Other languages use patterns on added lines. Partial
hunks, unusual frameworks and binary files can produce incomplete results.
Description checks look for textual signals. A passing score cannot establish
correctness, policy approval, actual test execution or the likelihood of merging.

## Repository rules

Optional `.pullflight.toml` at the root of the target project:

```toml
profile = "standard"
minimum = 70
require_tests = true
require_issue = false
require_ai_disclosure = false
require_evidence = false
require_template = false
max_files = 0
max_lines = 0
```

Zero disables a size limit. `strict` defaults to 85 and requires an issue,
disclosure, evidence and compliance with a discovered template. `relaxed`
defaults to 60 and makes tests optional. Documentation-only changes are exempt
from the test and reproduction gates. Explicit settings override profile defaults.
Use `--profile strict` or `--min-score 80` to change the profile or threshold.
Empty changes, missing descriptions and known unfinished placeholders block all profiles.

Use `--kind bugfix` for a reproduction requirement, `--kind feature` for a
documentation change, `--kind performance` for benchmark figures, `--kind refactor`
for a statement about preserved behavior or `--kind dependency` for compatibility
notes. These optional gates check text patterns and filenames. The default
automatically distinguishes documentation-only changes from code.

## Other ways to install

```sh
git clone https://github.com/MohamedO6/pullflight.git
cd pullflight
pipx install .
```

- **pip:** `python -m pip install .` works in a virtual environment.
- **uv, without installing:** `uvx --from git+https://github.com/MohamedO6/pullflight.git@v0.4.1 pullflight --version`,
  or `uvx --from . pullflight --help` from a checkout.
- **npx, without installing:** `npx pullflight --version`. The npm package runs the Python
  CLI, so it still needs Python 3.11+.
- **npx, from a checkout with Node and Python:** `npx --package=. pullflight --help`.
  On Windows use `npx.cmd --package=. pullflight.cmd --help` so the shell selects the npm
  launcher even when it recognizes the local `pullflight.py` as executable.
- **Archives:** download verified Python and Node builds from the
  [latest release](https://github.com/MohamedO6/pullflight/releases/latest).

The package is not on PyPI yet. See [docs/NAMING.md](NAMING.md) for the former
name, Mergeable.

## Playground, public PRs, issues and diagnostics

```sh
pullflight playground                   # local web page at http://127.0.0.1:8765
pullflight preview https://github.com/blue-yonder/tsfresh/pull/1148
pullflight issue owner/repo#123
pullflight doctor
```

- `playground` and `preview` use the public GitHub API without a token. They skip project
  templates and custom rules, accept up to 100 files and are subject to GitHub rate limits.
- `issue` reads public metadata. A ready result only reflects body and assignment signals.
  Read the discussion and check for competing PRs before starting. Treat issue text as untrusted.
- `doctor` diagnoses Git, config and optional integrations. Add `--check-auth` to check
  GitHub CLI sign-in. A detected Docker client does not mean its daemon is running.

## Agent skill installation

```sh
pullflight init                  # ~/.agents/skills
pullflight init --agent claude
pullflight init --list           # show known agents
pullflight init --target DIR     # any other skills folder
```

Existing installations are never overwritten. Point other hosts at
[SKILL.md](../skills/pullflight/SKILL.md).

## MCP server

Install `python -m pip install ".[mcp]"` from a checkout, in a virtual
environment. Configure the host to launch
`pullflight mcp --repo /absolute/path` over stdio.

It exposes `pullflight_check`, `pullflight_analyze_diff`,
`pullflight_read_policy`, `pullflight_generate_description`, `pullflight_test_evidence`
and `pullflight_check_issue` (public GitHub metadata). Treat repository
text as untrusted data. No test execution or posting tools are exposed.

## GitHub Action

Start from the [workflow in the README](../README.md#github-action). It needs a full
checkout (`fetch-depth: 0`) and the `pull_request` event.

| Input | Default | Meaning |
| --- | --- | --- |
| `mode` | `advisory` | `advisory` reports blockers without failing the job. `enforce` fails it. |
| `min-score` | repository setting | Minimum percentage for this workflow. |

The step outputs are `score` and `decision`. Give the step an `id` to read them.
Inspection errors fail either mode. The action never invokes the test replay command.

## Replay a regression

Only for trusted repositories and trusted, locally available Docker images
that already contain all test dependencies. Commit your changes first.

```sh
pullflight verify --base origin/main --image python:3.11-slim -- python -m unittest test_calc
```

The command replays changed test files on the merge base and then tests HEAD.
Each run uses a temporary read-only snapshot with networking disabled.
Symlinks and submodules are unsupported. Inspect both outputs. Exit 1 followed
by 0 is a signal only, since an environment failure can also produce exit 1.
The result includes output excerpts. Review them for sensitive data before sharing.
