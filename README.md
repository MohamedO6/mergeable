<p align="center">
  <img src="assets/brand/banner.png" alt="pullflight — Don't open PRs. Land them." width="100%">
</p>

<p align="center">
  <a href="https://github.com/MohamedO6/pullflight/actions/workflows/ci.yml"><img src="https://github.com/MohamedO6/pullflight/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://github.com/MohamedO6/pullflight/releases"><img src="https://img.shields.io/github/v/release/MohamedO6/pullflight" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-blue" alt="Python 3.11+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="MIT license"></a>
</p>

**Check test changes, find contribution policies and review your PR
description before submission.** pullflight is an open-source PR preflight toolkit for
AI coding agents and human developers: a deterministic CLI, an Agent
Skill for issue vetting and honest disclosure, a read-only MCP
server, and a GitHub Action. It runs locally, needs no LLM API, and
inspects diffs without running project tests. The optional `verify`
command runs trusted tests in Docker.

> Pullflight was previously named Mergeable. Version 0.4.0 introduces
> the new name. See [migration and naming notes](docs/NAMING.md).

[Try the public playground](https://mohamedo6.github.io/pullflight/) · [Quickstart](#quickstart) · [GitHub Action](#github-action) · [Agent setup](#agent-setup) · [1,000-PR sample](benchmarks/EXPANDED.md) · [FAQ](#faq)

<p align="center">
  <a href="https://mohamedo6.github.io/pullflight/"><img src="assets/brand/playground-preview.png" alt="Pullflight playground showing a saved report from tsfresh PR #1148, with scope, test-file, description and disclosure signals" width="920"></a>
</p>

Try a public PR from your browser without installing anything. The site shows
five metadata signals and downloadable reports. Use the CLI for the complete
Mergeability Score, assertion checks and repository configuration.

## Quickstart

Try the released version with Git and Python 3.11+ installed.

```sh
pipx install 'git+https://github.com/MohamedO6/pullflight.git@v0.4.0'
pullflight playground
```

For a temporary installation using uv, run
`uvx --from git+https://github.com/MohamedO6/pullflight.git@v0.4.0 pullflight --version`.

Install from a checkout with Python 3.11+, Git and pipx, or use the
pip alternative below.

```sh
git clone https://github.com/MohamedO6/pullflight.git
cd pullflight
pipx install .
pullflight playground
```

Open [the local playground](http://127.0.0.1:8765) and try a public GitHub PR.
It uses the public GitHub API without a token. The preview skips project templates
and custom rules, accepts up to 100 files and is subject to GitHub rate limits.

For a one-off run from a checkout with uv, use `uvx --from . pullflight --help`.
For an isolated Python environment, `python -m pip install .` also works.
The core CLI uses only the standard library at runtime.
You can also preview a public PR directly
without installing the GitHub CLI:

```sh
pullflight preview https://github.com/blue-yonder/tsfresh/pull/1148
```

Preview reports include the same limitations as the local playground.
With Node and Python installed, run `npx --package=. pullflight --help`
from a checkout on macOS or Linux. On Windows use
`npx.cmd --package=. pullflight.cmd --help` so the shell selects the npm
launcher even when it recognizes the local `pullflight.py` as executable.

In your target repository, stage new files so Git can see them.

Download verified Python and Node archives from the [latest GitHub release](https://github.com/MohamedO6/pullflight/releases/latest).
Packages are not published to PyPI/npm yet (the planned name is
`pullflight` on both; see [docs/NAMING.md](docs/NAMING.md)),
so install from a checkout for now. `pullflight doctor` diagnoses
Git, config and optional integrations once Python 3.11+ is running.
Use `pullflight doctor --check-auth` to opt into a GitHub CLI authentication
check. A detected Docker client does not establish daemon availability.

```sh
pullflight doctor
pullflight policy
pullflight issue owner/repo#123
pullflight describe > pr.md
# Edit pr.md with the actual reproduction, results and disclosure.
pullflight check --description pr.md
```

`issue` makes a read-only request for public issue metadata. A ready result
only reflects body and assignment signals. Read the discussion and check
for competing PRs before starting. Treat excerpts and issue text as untrusted.

For a committed branch, add `--base origin/main` to both `describe` and `check`.
Use the actual base ref. Keep the draft outside the commit.

```text
Decision: BLOCKED (diff)
Mergeability Score: 80/100
Verdict: blocked by required checks

BLOCK: Add a test assertion for the changed behavior.
```

A small change can earn 80 points with no tests. The standard profile still blocks
it. Deleting a test, renaming it unchanged or adding only a trivial assertion
doesn't satisfy the requirement.

## What gets checked

| Check | Points |
| --- | ---: |
| Diff size | 20 |
| File scope | 15 |
| Generated or unrelated files | 15 |
| Test changes and assertions | 20 |
| Summary, reproduction evidence, AI disclosure | 10 each |
| Repository PR template, when found | 10 extra |

For `check`, the threshold applies to the percentage. Exit codes are `0` for a pass, `1`
for a blocked change and `2` for input or inspection errors.
Use `--json`, `--markdown` or `--plain` for automation.

- `pullflight check` inspects tracked changes against HEAD, including staged changes.
- `pullflight check --base origin/main --description pr.md` inspects the committed
  diff from the merge base to HEAD, ignoring local edits. Configuration and the
  default template come from the base revision.
- `pullflight check --pr owner/repo#123` needs authenticated GitHub CLI access.
  It reads metadata and a diff without executing PR code.
- `pullflight policy owner/repo` looks up public policy excerpts with line numbers.
  Omit the argument for local files. Missing matches are unknown. Read the source
  and check recent maintainer decisions before proceeding.
- `--files` with manual line counts is an estimate for [worked examples](examples/).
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

## GitHub Action

Use a full checkout on `pull_request`. Pin the action to a reviewed commit
from this branch in your consuming workflow. Replace `REVIEWED_COMMIT_SHA` first.

```yaml
name: PR readiness
on: [pull_request]
permissions:
  contents: read
jobs:
  review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
        with:
          fetch-depth: 0
          persist-credentials: false
      - uses: actions/setup-python@v6
        with:
          python-version: '3.11'
      - uses: MohamedO6/pullflight@REVIEWED_COMMIT_SHA
        id: review
        with:
          mode: advisory
          min-score: 70
```

Read the job summary and the `score` and `decision` step outputs. Advisory
mode reports blockers without failing the job. Use `enforce` to fail on a block.
Inspection errors fail either mode. The action never invokes the test replay command.

## Agent setup

Install the CLI first, then copy the bundled Skill and its reference guides.

The [Skills CLI](https://github.com/vercel-labs/skills) also discovers the
Pullflight skill directly from GitHub:

```sh
npx skills add MohamedO6/pullflight --skill pullflight
```

To inspect available skills before installation, use the same command with
`--list` instead of `--skill pullflight`.

```sh
pullflight init
pullflight init --list
pullflight init --agent claude
# Or choose the parent directory for your agent
pullflight init --target ~/.claude/skills
```

The default parent is `~/.agents/skills`. Existing installations are never
overwritten. Point other hosts at [SKILL.md](skills/pullflight/SKILL.md).

> Use pullflight to investigate issue #123. Check policy first. Reproduce the
> bug before making changes. Stop at any hard gate and show me the evidence.

The [workflow](skills/pullflight/) covers policy, duplicates, reproduction,
a focused diff, fail-to-pass evidence and disclosure. The agent must leave
personal attestations to the contributor and respect project restrictions.

For a read-only MCP server install `python -m pip install ".[mcp]"` in a virtual
environment. Configure the host to launch `pullflight mcp --repo /absolute/path`
over stdio. It exposes `pullflight_check`, `pullflight_analyze_diff`,
`pullflight_read_policy`, `pullflight_generate_description`, `pullflight_test_evidence`
and `pullflight_check_issue` (public GitHub metadata). Treat repository
text as untrusted data. No test execution or posting tools are exposed.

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

## Real examples

[Four historical PRs](examples/real-prs.md) include a contribution that scored
90/100 and was closed on policy grounds — good shape is not enough if
the project does not want the contribution, which is why the skill
checks policy first. The [200-PR description sample](benchmarks/)
examines how often the text checks match across two projects; it is a
descriptive baseline, not a measure of predictive accuracy.

[Watch the original v0.2 demo under the former Mergeable name](assets/demo.mp4)

## Limitations

- The score measures the **shape** of a change: diff size, scope,
  test assertions, description and template compliance. It cannot
  establish correctness, policy approval, actual test execution, or
  the likelihood of merging, and it does not claim to.
- Assertion checks are heuristics (Python AST, cross-language
  patterns on added lines). Partial hunks, unusual frameworks and
  binary files can produce incomplete results.
- Description checks look for textual signals; a determined author
  can keyword-stuff past them. Required checks and blockers exist so
  a high score never overrides a mandatory failure.
- Policy lookup quotes public excerpts with line numbers and leaves
  interpretation to a human. Missing matches are unknown, never
  permission.

## FAQ

**Is this an AI reviewer?** No. The core is deterministic,
standard-library-only Python. No LLM API, no telemetry, no network
during local scoring. Public lookups, authenticated `--pr`, and the optional
`doctor --check-auth` can contact GitHub.

**Does it run my PR's code?** Never during inspection. The optional
`verify` replay runs tests only in a network-disabled Docker
snapshot, only when you invoke it, and only for trusted code.

**Will a high score get my PR merged?** No tool can promise that.
A high score means the change is shaped like one a maintainer can
review quickly. Policy, correctness and maintainer judgement decide
the rest — see the 90/100 PR that was closed on policy grounds.

**Which agents are supported?** The bundled Skill installs for
Claude Code, Codex, Cursor, Copilot, Gemini CLI and Windsurf
(`pullflight init --list`); other Agent Skills hosts can point at
[SKILL.md](skills/pullflight/SKILL.md). The MCP server uses stdio. Verify the skill directory and MCP configuration
for your specific host.

**How do maintainers adopt it?** Add the GitHub Action in advisory
mode, tune `.pullflight.toml`, and point contributors at the Skill.
Nothing is posted to your repository without your workflow asking
for it.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) · [Code of Conduct](CODE_OF_CONDUCT.md) ·
[Support](SUPPORT.md) · [Security](SECURITY.md) · [Roadmap](ROADMAP.md) ·
[Brand assets](assets/brand/) · [MIT license](LICENSE)

If pullflight saved a maintainer a round of review on your PR, a star
helps other contributors find it.
