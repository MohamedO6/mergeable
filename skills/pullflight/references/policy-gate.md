# Policy gate

Before any code, answer these from the repository itself — not from
assumptions about how open source "usually" works. Rules differ by
repository, and they change.

## Read

- `CONTRIBUTING.md` (root, `.github/`, and `docs/`)
- Any AI policy, `AGENTS.md`, code of conduct, or new-contributor rules
- Organization-wide defaults in the `OWNER/.github` repository, which GitHub
  applies when the project has no file of its own. `pullflight policy
  owner/repo` reads them; the same command on a local checkout does not
- The PR template — its checkboxes are policy too
- Recent closed PRs: how is the policy enforced in practice, not just
  written? Aggressive closures, bans, and "issue first" redirects are
  signals even when the guide has not caught up.
- Sibling repositories under the same organisation: if one adopts a
  strict AI/new-contributor policy and starts closing PRs under it,
  treat the organisation's other repos as at risk.

## Record before coding

- AI rules: allowed? disclosure required, where, in what words?
- New-contributor rules: drive-by limits, genuine-use requirements,
  issue/discussion-first routes, good-first-issue reservations.
- CLA, DCO sign-off, attestation checkboxes: the exact action and link
  for each, surfaced to the user in one batch before raising.
- Formatting/lint/test commands exactly as CI runs them.

## Stop conditions

Stop and report — do not code around these:

- The policy forbids AI-generated code or text for this contribution.
- A personal attestation is required that only the human can make.
- The contribution route is issue/discussion-first and that step has
  not happened.
- Recent closures show this exact kind of PR being closed on sight.

A stopped contribution is a success of this gate, not a failure. It
saved a maintainer a review and saved the contributor a closure.
