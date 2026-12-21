# Description signals in 200 closed PRs

See also the [expanded 1,000-PR sample](EXPANDED.md), collected across ten projects.

On 2026-12-21 the public GitHub API returned 100 closed PRs per
repository, sorted by descending creation time. Creation dates in
[the saved sample](sample.csv) span 2026-04-25 to 2026-11-02.
Each row records a public identifier, creation time, merge outcome and three
binary flags. A flag is 1 only when the corresponding description check
returned `pass`.

| Project | Closed sample | Merged | Summary match | Evidence match | Disclosure match |
| --- | ---: | ---: | ---: | ---: | ---: |
| psf/requests | 100 | 30 | 52 | 1 | 7 |
| pallets/flask | 100 | 6 | 29 | 2 | 3 |

Only three descriptions matched both reproduction and proof patterns.
Read [requests #7585](https://github.com/psf/requests/pull/7585),
[flask #6153](https://github.com/pallets/flask/pull/6153) and
[flask #6115](https://github.com/pallets/flask/pull/6115) to inspect those matches.

Missing matches can reflect wording or project conventions. These counts
cannot establish actual test coverage or AI use. We sampled closed contributions
from two projects, omitted open PRs and did no manual labeling. This is a
description check baseline. It does not measure predictive accuracy or causality.

Run `python benchmarks/sample.py` to replace the CSV with a fresh API sample.
The saved flags were generated at commit `0d84cd8`. Later scoring changes,
selection and edited PR descriptions may change the results.
