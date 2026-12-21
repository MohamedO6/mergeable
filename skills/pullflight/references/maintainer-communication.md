# Maintainer communication

You are a guest in someone else's project. Write like it.

## The description

- Summary first: what was broken, what this changes, linked issue.
- Reproduction and evidence (see `evidence.md`).
- AI disclosure exactly as the repository's policy requires.
- No marketing language, no "this significantly improves robustness"
  without a number behind it, no claims the diff does not support.

## Review rounds

- Verify every review comment against the code before changing
  anything; fix only what the evidence supports, and say what you
  changed and where.
- Answer in the thread where the comment lives.
- One push per round, with sibling paths swept (see `minimal-diff.md`),
  instead of a drip of partial fixes.
- Recheck the live PR before reporting a fix as outstanding or asking
  the user for approval — the thread may already be answered.
- Before posting any reply in the user's name, re-read the thread after
  the triggering comment; a parallel sweep may have already replied.
  Never post a duplicate thank-you.

## Conflicts

Recheck mergeability and head commit immediately before pushing a
conflict fix — GitHub recomputes mergeability asynchronously, and a PR
reported conflicting (especially on a changelog-only conflict) can
become pullflight on its own. Resolve narrow conflicts with one commit
touching only the conflicted files, built from current main plus the
branch addition it must keep, verified locally before pushing. Do not
rebase by default.

## Closures

If a maintainer closes the PR under a policy, accept it graciously and
briefly. Do not argue, do not reopen, do not resubmit the same change
elsewhere in the repo. A good closure response is remembered longer
than the PR.
