# Changelog

## 0.3.0 development

- Separate required checks from the score. Empty diffs and unfinished descriptions block submission.
- Inspect added assertion lines at the selected revision. Skip unchanged tests and pure renames.
- Package the CLI, Skill and references together. The CLI requires Python 3.11 or newer.
- Add repository profiles, Markdown output, a GitHub Action, policy lookup, draft descriptions,
  a local public PR playground, an optional MCP server and opt-in Docker replay.
- Keep manual estimates separate from observed changes. Manual file and count flags
  can no longer override Git or GitHub input.
- Close audit false positives: self-equal, dead-branch and commented-out
  assertions no longer count; keyword-stuffed descriptions no longer pass;
  deleted test files surface as warnings; dependency updates may move lockfiles.
- Add `mergeable doctor` and `mergeable issue` commands.
- Brand identity (M-check mark, banner, social preview, icons), README
  redesign, governance files and naming/package research.

## 0.2.0

Initial public CLI and contributor Skill.
