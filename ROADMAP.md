# Roadmap

Honest status: what exists, what is next, what is not promised.
Nothing here is a release date commitment.

## Shipped in 0.3.0

- Deterministic scoring with required checks separated from the
  numeric score; empty diffs and unfinished descriptions block.
- Added-assertion inspection (Python AST + cross-language patterns),
  deleted-test warnings, PR-template compliance.
- Repository profiles (`.mergeable.toml`), change-kind gates
  (bugfix, feature, performance, refactor, dependency).
- CLI: `check`, `policy`, `issue`, `describe`, `init`, `verify`,
  `doctor`, `mcp`, `playground`; JSON and Markdown reports.
- Agent Skill for Claude Code, Codex, Cursor and compatible hosts;
  read-only MCP server; advisory/enforce GitHub Action.
- Local public-PR playground; opt-in Docker fail-to-pass replay.
- 200-PR description baseline (descriptive, not predictive).

## Shipped in 0.3.1

- Public browser metadata playground and report download.
- Expanded 1,000-PR sample across ten projects.
- macOS CI, optional MCP integration tests and installable release archives.

## Next

- Publish `mergeable-preflight` to PyPI and npm so installation is
  one command (`uvx`, `pipx`, `npx`) instead of a checkout.
- GitHub Action Marketplace listing with versioned tags.
- Manually label a stratified subset of the expanded 1,000-PR sample before making accuracy claims.
- More agent-host setup guides, verified per host.

## Later / exploratory

- Full assertion-level scoring in the hosted playground (the current browser
  preview uses public GitHub metadata only).
- Shell completions; `explain` and `config` commands.
- Repository contribution-readiness reports for maintainers.

## Not planned

- Spam automation, mass PR submission, or anything that bypasses a
  repository's contribution policy.
- Predicting merge probability. The score measures the shape of a
  change, never whether a project wants it.
- Mandatory LLM APIs or telemetry. The core stays local,
  deterministic and standard-library-only.
