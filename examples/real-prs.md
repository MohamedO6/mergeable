# Real PRs, scored as-is

These are real pull requests by this repo's author, scored after the
fact with the secondary `--pr` mode on 2026-12-21, before later scoring
changes. Current diffs, templates and scores may differ. Scores are
reported exactly as the tool produced them — including the
uncomfortable one. Base checks total 100; when the checker finds a PR
template, template compliance adds a further 10-point check, which is
why aeon#4145 is scored out of 110. It earned 80 base points and
3 template points (4 of 13 items, scaled to 10 and rounded).
83/110 is about 75.45%, displayed as 75%.

| PR | Outcome | Score | What the tool flagged |
|---|---|---|---|
| [blue-yonder/tsfresh#1148](https://github.com/blue-yonder/tsfresh/pull/1148) | merged | **95/100** | Only a missing explicit Summary heading |
| [aeon-toolkit/aeon#4145](https://github.com/aeon-toolkit/aeon/pull/4145) | merged | **83/110** | No reproduction evidence or AI disclosure in the description; covered only 4/13 of aeon's PR template |
| [the-dual-space/pymoo#840](https://github.com/the-dual-space/pymoo/pull/840) | merged | **75/100** | No reproduction evidence or AI disclosure in the description |
| [skrub-data/skrub#2502](https://github.com/skrub-data/skrub/pull/2502) | **closed, not merged** | **90/100** | Shape was fine — small diff, real assertions, disclosure present. It was closed on contribution-policy grounds, not code shape |

Reproduce any row yourself:

```bash
python3 pullflight.py --pr blue-yonder/tsfresh#1148
python3 pullflight.py --pr skrub-data/skrub#2502
```

## What this actually shows

- The score measures the *shape* of a change, not whether a project
  wants it. skrub#2502 scored 90/100 and was still closed — which is
  exactly why the skill's first hard gate is the repository's
  contribution/AI policy, before any code is written. A high score
  means *ready for a human to look at*, never *guaranteed to merge*.
- Two merged PRs lost points for missing reproduction evidence and AI
  disclosure in the description. They merged anyway — maintainers are
  not scoring rubrics — but those are the cheapest points to earn
  before opening, and some projects now require the disclosure.
- Template compliance is the easiest thing to get wrong on a big
  project (aeon#4145 covered 4/13 template items). Checking the
  repo's own template before opening is free maintainer goodwill.
