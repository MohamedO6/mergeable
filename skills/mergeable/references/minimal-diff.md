# Minimal diff

Maintainers merge what they can review. Every unrelated line is review
time you are asking a volunteer to donate.

## Rules

- **One issue, one fix, one PR.** Bundled concerns get closed or stall.
- **Smallest change that fixes the reproduction.** Match the surrounding
  style; do not reformat, rename, or "improve" adjacent code.
- **Only the files the fix needs.** Generated files, lockfiles, binaries,
  CI/config changes, and snapshot churn do not belong in a fix PR unless
  the issue explicitly requires them.
- **Tests cover this fix, not the neighbourhood.** Add or extend the
  test that proves the fix; resist adding a test suite.
- **Check the fork is current with upstream before coding.** Stale
  branches create conflicts that cost maintainer time.
- **Sweep sibling paths before pushing a review fix.** Automated and
  human reviewers re-read the whole diff each round and raise the same
  pattern one path at a time. Check other entry points, direct calls
  that bypass a wrapper, fallback branches, and edge inputs — and cover
  what the sweep finds in the same push.

## The test

If a reviewer asks "why is this line here?" about any line in the diff,
you should have a one-sentence answer tied to the issue. If not, the
line does not belong in this PR.
