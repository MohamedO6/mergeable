# Changelog

## 0.4.2

- Publish to PyPI, so `pipx install pullflight` and `uvx pullflight` work by name.
- Shorten the README and move the details to `docs/USAGE.md`.
- Make the GitHub Action example ready to copy.
- State the pandas rule accurately: agents may not open PRs for a user, but
  AI-assisted PRs are not banned.
- No change to the checks or their scores.

## 0.4.1

- `pullflight policy owner/repo` also reads the contributing guide and PR template
  in the owner's `.github` repository.
- Policy lookup finds `.rst`, `.txt` and lowercase policy files and folders of PR
  templates. Flask's ban on AI-generated PRs was previously reported as `Unknown`.
- Bundle the PR description template with the Skill, so every install method
  includes the file the workflow points to.
- Accept more honest wording: AI disclosures such as "prepared with AI assistance",
  Before/After sections as evidence, and template items marked N/A.
- Give test credit for doctests and test functions that live beside the code.
- Fix "mergeable" being rewritten as "pullflight" in conflict guidance.

## 0.4.0

- New project name: Pullflight. The repository, CLI, package name, Skill,
  website and new MCP tool names now use Pullflight.
- Keep the former `mergeable` executable and Python import as compatibility
  aliases. Read `.mergeable.toml` when `.pullflight.toml` is absent.
- Retain the existing preflight checks and reports. See [naming and migration](docs/NAMING.md).

## 0.3.1

- Recognize compound constant expressions and statically false branches in Python.
- Exercise the Action, CLI, loopback playground and MCP tool contracts in integration tests.
- Expand CI to macOS, run the optional MCP suite and build distribution artifacts.
- Document a one-command Git installation while registry publication is pending.
- Publish a browser-based metadata playground with share links and Markdown downloads.
- Expand the public description-signal sample to 1,000 PRs across ten repositories.

## 0.3.0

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
- Brand identity (CONVERGE mark, banner, social preview, icons), README
  redesign, governance files and naming/package research.

## 0.2.0

Initial public CLI and contributor Skill.
