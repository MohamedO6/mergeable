# Description signals across 1,000 closed pull requests

On 2026-12-21 we collected the 100 most recently created closed GitHub PRs
from each of ten projects. The 1,000 distinct records span April 25 through
December 21, 2026. The sample includes Python, JavaScript, Go, Rust and Java
projects. We record a flag only when the development 0.3.1 description
checker returns a pass.

| Project | Merged | Summary match | Evidence match | Disclosure match |
| --- | ---: | ---: | ---: | ---: |
| django/django | 28 | 5 | 3 | 1 |
| expressjs/express | 26 | 31 | 1 | 1 |
| golang/go | 0 | 3 | 0 | 0 |
| junit-team/junit-framework | 93 | 60 | 0 | 0 |
| pallets/flask | 6 | 26 | 2 | 1 |
| pandas-dev/pandas | 79 | 37 | 1 | 33 |
| psf/requests | 30 | 50 | 1 | 1 |
| pytest-dev/pytest | 47 | 37 | 5 | 2 |
| rust-lang/rust | 73 | 2 | 0 | 0 |
| vitejs/vite | 51 | 19 | 6 | 3 |
| Total | **433** | **270** | **19** | **42** |

The flags matched 27% of descriptions for summary, 1.9% for combined
reproduction/evidence wording and 4.2% for disclosure wording. These are
pattern match rates, and the projects differ markedly.

## Limitations

This is a convenience sample of closed GitHub PRs. Some projects use
review processes outside GitHub, which can make GitHub merge flags
unrepresentative. There is no manual ground truth. A missing match could
reflect wording or an irrelevant check. A matching disclosure does not
establish actual AI use. Merge outcomes do not establish correctness or
the usefulness of a contribution. We do not estimate predictive accuracy,
generalize to all open source, or infer causality.

## Reproduce

The [saved CSV](expanded.csv) contains public PR identifiers and flags.
To collect a fresh sample, run:

```sh
python benchmarks/sample.py --expanded --output /path/to/new-sample.csv
```

API results change as PRs are closed or edited. The original
[200-PR baseline](README.md) is preserved for comparison.
