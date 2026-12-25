<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/MohamedO6/pullflight/main/assets/brand/banner-dark.png">
    <img src="https://raw.githubusercontent.com/MohamedO6/pullflight/main/assets/brand/banner-light.png" alt="pullflight. Don't open PRs. Land them. A report scores a change 80 out of 100 and still blocks it, because no test changed." width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/MohamedO6/pullflight/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/MohamedO6/pullflight/ci.yml?branch=main&label=tests&color=126847&labelColor=19182B" alt="Test status"></a>
  <a href="https://github.com/MohamedO6/pullflight/releases"><img src="https://img.shields.io/github/v/release/MohamedO6/pullflight?color=5A37D1&labelColor=19182B" alt="Latest release"></a>
  <img src="https://img.shields.io/badge/python-3.11%2B-5A37D1?labelColor=19182B" alt="Python 3.11 or newer">
  <a href="https://github.com/MohamedO6/pullflight/blob/main/LICENSE"><img src="https://img.shields.io/badge/license-MIT-5A37D1?labelColor=19182B" alt="MIT license"></a>
</p>

**Find out what a maintainer would send back, before you open the pull request.**
Pullflight checks your diff, tests and description, and finds the project's
contribution rules. It runs locally, uses no LLM, and never runs your code
during a check.

<p align="center">
  <a href="https://mohamedo6.github.io/pullflight/"><strong>Try it in your browser</strong></a> ·
  <a href="https://github.com/MohamedO6/pullflight#quickstart">Quickstart</a> ·
  <a href="https://github.com/MohamedO6/pullflight#agent-setup">Agent setup</a> ·
  <a href="https://github.com/MohamedO6/pullflight#github-action">GitHub Action</a> ·
  <a href="https://github.com/MohamedO6/pullflight#faq">FAQ</a>
</p>

## A good score is not enough

Some projects do not let a coding agent open the PR for you.
`pullflight policy pandas-dev/pandas` quotes the rule with its file and line:

```text
AGENTS.md:8 - Never perform issue- or pull-request-related actions on the
pandas-dev/pandas GitHub repository on behalf of the user.
```

And a tidy change with a clear description can still be missing a test:

```text
Decision: BLOCKED (diff)
Mergeability Score: 80/100

BLOCK: Add a test assertion for the changed behavior.
```

Deleting a test, renaming one or adding `assert True` does not get past it.

## Quickstart

You need Git and Python 3.11+. Install with [npm](https://www.npmjs.com/package/pullflight):

```sh
npm install -g pullflight
```

Or from [PyPI](https://pypi.org/project/pullflight/) with [pipx](https://pipx.pypa.io), without Node:

```sh
pipx install pullflight
```

In the project you are contributing to, stage new files, then:

```sh
pullflight policy                       # what do the contribution rules say?
pullflight describe > pr.md             # draft a description, then edit it
pullflight check --description pr.md    # score the change
```

For a committed branch, add `--base origin/main` to `describe` and `check`.
[More ways to install](https://github.com/MohamedO6/pullflight/blob/main/docs/USAGE.md#other-ways-to-install), including uv and offline archives.

## Try it on a public PR

The [playground](https://mohamedo6.github.io/pullflight/) reads any public pull request
in your browser, with nothing to install. It shows five signals. The command line adds
the score, assertion checks and project rules.

<p align="center">
  <a href="https://mohamedo6.github.io/pullflight/"><img src="https://raw.githubusercontent.com/MohamedO6/pullflight/main/assets/brand/playground-report.png" alt="Playground report for tsfresh PR #1148: 4 of 5 signals present, with AI disclosure wording marked for review" width="640"></a>
</p>

## What gets checked

| Check | Points |
| --- | ---: |
| Diff size | 20 |
| File scope | 15 |
| Generated or unrelated files | 15 |
| Test changes and assertions | 20 |
| Summary, reproduction evidence, AI disclosure | 10 each |
| Repository PR template, when found | 10 extra |

The score passes at 70% by default. A blocker, such as a missing test, fails the change
whatever its score. Set your own rules in [`.pullflight.toml`](https://github.com/MohamedO6/pullflight/blob/main/docs/USAGE.md#repository-rules),
and see the [reference](https://github.com/MohamedO6/pullflight/blob/main/docs/USAGE.md#checks-and-exit-codes) for exit codes and JSON output.

## Agent setup

```sh
npx skills add MohamedO6/pullflight --skill pullflight
```

Install the CLI too, so the agent can run the checks. Then ask:

> Use pullflight to investigate issue #123. Check policy first. Reproduce the
> bug before making changes. Stop at any hard gate and show me the evidence.

The [skill](https://github.com/MohamedO6/pullflight/tree/main/skills/pullflight/) installs for Claude Code, Codex, Cursor, Copilot, Gemini CLI
and Windsurf. There is also a read-only [MCP server](https://github.com/MohamedO6/pullflight/blob/main/docs/USAGE.md#mcp-server).

## GitHub Action

Save this as `.github/workflows/pr-readiness.yml`:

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
      - uses: MohamedO6/pullflight@v0.4.2
        with:
          mode: advisory
```

The report appears in the job summary. `advisory` never fails the job because of a
blocker; `enforce` does. See the [Action options](https://github.com/MohamedO6/pullflight/blob/main/docs/USAGE.md#github-action). To pin the exact
code, replace the tag with the full commit SHA of the release.

## Limitations

- The score measures the **shape** of a change. It cannot tell you whether the code is
  correct, whether the tests passed or whether the PR will be merged.
- Test checks read Python syntax and use patterns for other languages, so unusual
  frameworks can be missed.
- Description checks look for wording, which a determined author can fake.
- If no contribution rule is found, the answer is unknown, never permission.

[Four real PRs](https://github.com/MohamedO6/pullflight/blob/main/examples/real-prs.md) show this in practice, including one that scored
90/100 and was closed on policy grounds.

## FAQ

**Is this an AI reviewer?** No. It is plain Python with no LLM API and no telemetry.
Scoring local changes uses no network. Looking up public policies, PRs and issues
contacts GitHub.

**Does it run my PR's code?** Never during a check. The optional
[`verify` replay](https://github.com/MohamedO6/pullflight/blob/main/docs/USAGE.md#replay-a-regression) runs tests in Docker with networking
disabled, only when you ask, and only for code you trust.

**How do maintainers adopt it?** Start with the GitHub Action in advisory mode, then tune
`.pullflight.toml`. It does not comment on PRs.

**What was Mergeable?** The former name of this project. See the
[migration notes](https://github.com/MohamedO6/pullflight/blob/main/docs/NAMING.md).

## Contributing

[CONTRIBUTING.md](https://github.com/MohamedO6/pullflight/blob/main/CONTRIBUTING.md) · [Code of Conduct](https://github.com/MohamedO6/pullflight/blob/main/CODE_OF_CONDUCT.md) ·
[Support](https://github.com/MohamedO6/pullflight/blob/main/SUPPORT.md) · [Security](https://github.com/MohamedO6/pullflight/blob/main/SECURITY.md) · [Roadmap](https://github.com/MohamedO6/pullflight/blob/main/ROADMAP.md) ·
[Brand assets](https://github.com/MohamedO6/pullflight/tree/main/assets/brand/) · [MIT license](https://github.com/MohamedO6/pullflight/blob/main/LICENSE)
