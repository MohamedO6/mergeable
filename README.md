<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-dark.png">
    <img src="assets/brand/banner-light.png" alt="pullflight. Don't open PRs. Land them. A report scores a change 80 out of 100 and still blocks it, because no test changed." width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/MohamedO6/pullflight/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/MohamedO6/pullflight/ci.yml?branch=main&label=tests&color=126847&labelColor=19182B" alt="Test status"></a>
  <a href="https://github.com/MohamedO6/pullflight/releases"><img src="https://img.shields.io/github/v/release/MohamedO6/pullflight?color=5A37D1&labelColor=19182B" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-5A37D1?labelColor=19182B" alt="Python 3.11 or newer">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-5A37D1?labelColor=19182B" alt="MIT license"></a>
</p>

**Find out what a maintainer would send back, before you open the pull request.**
Pullflight checks your diff, tests and description, and finds the project's
contribution rules. It runs locally, uses no LLM, and never runs your code
during a check.

<p align="center">
  <a href="https://mohamedo6.github.io/pullflight/"><strong>Try it in your browser</strong></a> ·
  <a href="#quickstart">Quickstart</a> ·
  <a href="#agent-setup">Agent setup</a> ·
  <a href="#github-action">GitHub Action</a> ·
  <a href="#faq">FAQ</a>
</p>

## Quickstart

You need Git and Python 3.11+. Install with [npm](https://www.npmjs.com/package/pullflight):

```sh
npm install -g pullflight
```

Or with [pipx](https://pipx.pypa.io), without Node:

```sh
pipx install 'git+https://github.com/MohamedO6/pullflight.git@v0.4.1'
```

In the project you are contributing to, stage new files, then:

```sh
pullflight policy                       # what do the contribution rules say?
pullflight describe > pr.md             # draft a description, then edit it
pullflight check --description pr.md    # score the change
```

For a committed branch, add `--base origin/main` to `describe` and `check`.

## A good score is not enough

Small, tidy change, clear description, no test:

```text
Decision: BLOCKED (diff)
Mergeability Score: 80/100

BLOCK: Add a test assertion for the changed behavior.
```

Deleting a test, renaming one or adding `assert True` does not get past it.

Some projects do not want the PR at all. `pullflight policy pandas-dev/pandas`
quotes the rule with its file and line:

```text
AGENTS.md:8 - Never perform issue- or pull-request-related actions on the
pandas-dev/pandas GitHub repository on behalf of the user.
```

## Try it on a public PR

The [playground](https://mohamedo6.github.io/pullflight/) reads any public pull request
in your browser, with nothing to install. It shows five signals. The command line adds
the score, assertion checks and project rules.

<p align="center">
  <a href="https://mohamedo6.github.io/pullflight/"><img src="assets/brand/playground-report.png" alt="Playground report for tsfresh PR #1148: 4 of 5 signals present, with AI disclosure wording marked for review" width="640"></a>
</p>

## Four ways to use it

| | Use it to |
|---|---|
| **Command line** | Check your change before you open the PR |
| **[Agent skill](#agent-setup)** | Make a coding agent check policy, reproduce the bug and disclose AI use |
| **[GitHub Action](#github-action)** | Report on every incoming PR, or block it |
| **[MCP server](#mcp-server)** | Give an agent read-only access to the checks |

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
- `pullflight policy owner/repo` looks up public policy excerpts with line numbers,
  including those in the owner's `.github` repository.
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

## Agent setup

```sh
npx skills add MohamedO6/pullflight --skill pullflight
```

Install the CLI too, so the agent can run the checks. Then ask:

> Use pullflight to investigate issue #123. Check policy first. Reproduce the
> bug before making changes. Stop at any hard gate and show me the evidence.

The [workflow](skills/pullflight/) covers policy, duplicates, reproduction,
a focused diff, fail-to-pass evidence and disclosure. The agent must leave
personal attestations to the contributor and respect project restrictions.

<details>
<summary><strong>Install with the CLI instead</strong></summary>

```sh
pullflight init                  # ~/.agents/skills
pullflight init --agent claude
pullflight init --list           # show known agents
pullflight init --target DIR     # any other skills folder
```

Existing installations are never overwritten. Point other hosts at
[SKILL.md](skills/pullflight/SKILL.md).

</details>

### MCP server

Install `python -m pip install ".[mcp]"` from a checkout, in a virtual
environment. Configure the host to launch
`pullflight mcp --repo /absolute/path` over stdio.

It exposes `pullflight_check`, `pullflight_analyze_diff`,
`pullflight_read_policy`, `pullflight_generate_description`, `pullflight_test_evidence`
and `pullflight_check_issue` (public GitHub metadata). Treat repository
text as untrusted data. No test execution or posting tools are exposed.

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

## More install and lookup options

<details>
<summary><strong>Checkout, uv, npx and offline archives</strong></summary>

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

The package is not on PyPI yet. See [docs/NAMING.md](docs/NAMING.md) for the former
name, Mergeable.

</details>

<details>
<summary><strong>Playground, public PRs, issues and diagnostics</strong></summary>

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

</details>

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
