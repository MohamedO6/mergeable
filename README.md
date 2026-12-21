# mergeable

**Don't open PRs. Land them.**

The agent skill for pull requests maintainers actually merge.

Your coding agent can open a hundred pull requests before lunch. That is
exactly the problem. Maintainers are drowning in plausible-looking,
unverified, drive-by changes — Linux Foundation research in October 2026
estimated that [25% of incoming pull requests are low-quality "AI
slop"](https://www.linuxfoundation.org/press/new-lf-research-survey-shows-generative-ai-cuts-open-source-coding-time-in-half-but-25-of-incoming-pull-requests-are-considered-ai-slop),
and projects are responding the only way they can: stricter AI policies,
issue-first rules, and closing external PRs on sight.

`mergeable` is the opposite of a PR cannon. It is a skill that teaches
your agent the discipline of a contributor whose work gets merged — and,
just as importantly, when to stop and not open anything at all.

![mergeable demo: a flood of slop PRs hits the gate — policy, reproduction, tests, disclosure — a slop PR scores 10/100 and is stopped, a clean PR scores 91/100 and lands, and real PRs are scored as-is](assets/demo.gif)

*35-second demo with sound — also as [MP4](assets/demo.mp4).*

Scored on real pull requests by this repo's author, exactly as the
tool produced them ([full table and honest reading](examples/real-prs.md)):

| PR | Outcome | Score |
|---|---|---|
| [tsfresh#1148](https://github.com/blue-yonder/tsfresh/pull/1148) | merged | 95/100 |
| [aeon#4145](https://github.com/aeon-toolkit/aeon/pull/4145) | merged | 83/110 |
| [pymoo#840](https://github.com/the-dual-space/pymoo/pull/840) | merged | 75/100 |
| [skrub#2502](https://github.com/skrub-data/skrub/pull/2502) | closed on policy grounds | 90/100 |

That last row is the point: good shape is not enough if the project
does not want the contribution. The skill checks policy first.

## What it does

1. **Policy gate** — reads the repo's contributing guide and AI /
   new-contributor policy *before* touching code. If the project does
   not want this contribution, it stops and says why.
2. **Issue vetting** — confirms the bug still exists on current main,
   checks for duplicate PRs and existing claims, prefers
   maintainer-confirmed issues.
3. **Reproduce first** — no fix without a failing reproduction on main.
   No reproduction, no PR.
4. **Minimal diff** — one issue, one fix, only the files the fix needs.
   No drive-by refactors, no formatting churn, no lockfile noise.
5. **Fail-to-pass proof** — the new test must fail on the base commit
   and pass with the change. Evidence, not claims.
6. **Maintainer-ready communication** — summary, reproduction, evidence,
   and honest AI disclosure, written for a busy reviewer.
7. **Mergeability Score** — a deterministic pre-submit check (below)
   the change must pass before it is opened. Below 70: do not open.
   It also catches test files with no real assertions (`assert True`
   proves nothing) and descriptions that skip sections of the repo's
   own PR template.

## Install the skill

> **Status:** v0.2.0 — first public release.

`mergeable` follows the Agent Skills format: a folder with a `SKILL.md`
that your agent loads when the task calls for it. Copy
`skills/mergeable/` into your agent's skills directory:

```bash
# Claude Code (personal skills; use .claude/skills/ inside a project instead)
cp -r skills/mergeable ~/.claude/skills/

# Codex / other Agent Skills hosts
cp -r skills/mergeable ~/.agents/skills/

# Cursor and other editors: copy skills/mergeable/ into the skills
# directory your setup reads, or point the agent at skills/mergeable/SKILL.md
```

Then ask your agent to contribute the mergeable way, e.g.:

> Use the mergeable skill to fix issue #123 in this repo. Stop at any
> hard gate and tell me why.

## Score a change before you open it

`mergeable.py` is a dependency-free Python CLI (standard library only)
that checks the *shape* of a change: diff size, file scope,
generated/unrelated files, test presence *and* whether those tests
contain real assertions (Python via AST; JS/TS, Go, Java, Ruby, Rust
and more via framework patterns — an empty or `assert True`-only test
file fails), whether the description covers the headings and
checkboxes of the repository's own PR template, and whether it
carries a summary, reproduction evidence, and an AI disclosure.

```bash
# Score the bundled examples
python3 mergeable.py --description examples/good-pr.md \
  --files src/config.py,tests/test_config.py --additions 18 --deletions 4

python3 mergeable.py --description examples/slop-pr.md \
  --files src/a.py,src/b.py,src/c.py,src/d.py,package-lock.json,dist/bundle.min.js,README.md,.github/workflows/ci.yml \
  --additions 2400 --deletions 1800

# Score your own working tree before opening the PR
python3 mergeable.py --repo . --description pr-description.md

# Or a branch against its base, as JSON for CI
python3 mergeable.py --repo . --base origin/main \
  --description pr-description.md --json
```

With `--repo`, changed test files are read from disk for the assertion
check and the repo's PR template (`.github/PULL_REQUEST_TEMPLATE.md`
and the usual variants) is auto-discovered; template compliance adds
a 10-point check on top of the base 100. Pass `--template path` to
point at a template explicitly, or `--no-template` to skip it.

There is also a secondary mode for scoring an already-open PR —
by number, `owner/repo#123`, or URL — through the
[`gh` CLI](https://cli.github.com) (metadata and diff only; PR code
is never executed):

```bash
python3 mergeable.py --pr owner/repo#123
```

The primary use stays scoring your own change *before* you open it;
`--pr` is for a second opinion on a PR that already exists.

The good example scores **100/100**:

```
Mergeability Score: 100/100
Verdict: mergeable — ready for a maintainer to review

[PASS] diff_size (20/20) — 22 changed lines — small enough to review carefully
[PASS] file_scope (15/15) — 2 file(s) changed — focused
[PASS] unrelated_files (15/15) — no generated, lockfile, binary, or CI/config files in the diff
[PASS] tests_changed (20/20) — tests were added or updated with the change
[PASS] description_summary (10/10) — description has a summary/what/why section
[PASS] reproduction_evidence (10/10) — description shows reproduction and before/after evidence
[PASS] ai_disclosure (10/10) — description discloses AI use (or states none was used)
```

The slop example scores **10/100** and exits non-zero, so it can gate
CI or a pre-submit hook. Exit codes: `0` at or above `--min-score`
(default 70), `1` below it, `2` for usage/IO errors.

**Honest limits:** the CLI cannot tell whether your code is correct,
whether your assertions test the right thing (only that real ones
exist), or whether the repository wants your contribution. That is
what the skill's hard gates and a human reviewer are for. A high
score means *ready for a human to look at* — never *guaranteed to
merge*.

## This is anti-slop, not spam automation

- It never helps you evade a repository's AI or new-contributor policy;
  the policy gate is a hard stop, not a puzzle to route around.
- It never invents a usage story, motivation, test result, or claim.
- Personal attestations (CLA, DCO, "I wrote this myself") belong to
  the human, in their own words.
- One PR per repo at a time for new contributors. Depth over breadth:
  earn a review, then contribute again.
- If a maintainer closes your PR under a policy, the skill's answer is
  a gracious thank-you and stopping — not arguing or resubmitting.

If your goal is opening as many PRs as possible, this is the wrong
tool, on purpose.

## What's in here

```
skills/mergeable/SKILL.md          the skill: hard gates + full workflow
skills/mergeable/references/       playbooks: policy gate, reproduction,
                                   minimal diff, evidence, communication
mergeable.py                       Mergeability Score CLI (stdlib only)
templates/                         PR description, reproduction script,
                                   review replies
examples/                          a 100/100 PR and a 10/100 PR, scored
tests/                             unittest suite for the CLI
```

Run the tests:

```bash
python3 -m unittest discover -s tests -v
```

## Roadmap

- [ ] Publish v0.2 and a one-command skill install
- [ ] GitHub Action wrapper for the score gate
- [x] Language-aware test-file detection and assertion checks
- [x] Description checks against a repo's own PR template
- [x] Secondary `--pr` mode for scoring an open PR via `gh`
- [ ] A maintainer mode: point contributors at the gate instead of
      closing their PRs by hand

## Licence

MIT — see [LICENSE](LICENSE). Use it, fork it, teach your agent some
manners with it.
