# Examples

Two PR descriptions, scored by the `pullflight.py` CLI from the
repository root. Both are invented for illustration — the point is the
contrast in shape, not the specific bug.

## The pullflight one — 100/100

```bash
python3 pullflight.py \
  --description examples/good-pr.md \
  --files src/config.py,tests/test_config.py \
  --additions 18 --deletions 4
```

Small diff, two files, a test that fails on base and passes with the
fix, reproduction output, honest AI disclosure. A maintainer can verify
this in minutes.

## The slop one — 10/100

```bash
python3 pullflight.py \
  --description examples/slop-pr.md \
  --files src/a.py,src/b.py,src/c.py,src/d.py,package-lock.json,dist/bundle.min.js,README.md,.github/workflows/ci.yml \
  --additions 2400 --deletions 1800
```

4,200 changed lines across 8 files, lockfile and built bundle in the
diff, no tests, no reproduction, no evidence, no disclosure — and a
summary that claims "improved performance and robustness" with no
number behind it. This is the PR that gets closed unread, and the CLI
says so before a maintainer has to (exit code 1).

## Try it on your own change

```bash
# From inside your clone, before opening the PR:
python3 /path/to/pullflight.py --repo . --description pr-description.md

# Or against the branch you are about to push:
python3 /path/to/pullflight.py --repo . --base origin/main \
  --description pr-description.md --json
```
