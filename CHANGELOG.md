# Changelog

## 0.3.0 development

- Separate required checks from the score. Empty diffs and unfinished descriptions block submission.
- Inspect added assertion lines at the selected revision. Skip unchanged tests and pure renames.
- Package the CLI, Skill and references together. The CLI requires Python 3.11 or newer.
- Add repository profiles, Markdown output, a GitHub Action, policy lookup, draft descriptions,
  a local public PR playground, an optional MCP server and opt-in Docker replay.
- Keep manual estimates separate from observed changes. Manual file and count flags
  can no longer override Git or GitHub input.

## 0.2.0

Initial public CLI and contributor Skill.
