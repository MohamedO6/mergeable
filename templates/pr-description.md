<!--
pullflight PR description template.
Delete the comments, fill every section with real output from real runs.
If a section does not apply, say why instead of deleting it silently.
-->

# <imperative title: what this fixes, in one line>

## Summary

<!-- What was broken, what this changes, and what it deliberately does
     not touch. Two to five sentences. Link the issue. -->

Fixes #<issue-number>

## Reproduction

<!-- The smallest script/test that shows the bug, run on main BEFORE
     this change, with its actual output. -->

On main, before this change:

```
<paste the failing output>
```

## Evidence (fail-to-pass)

<!-- Proof, not claims. -->

- New/updated test `<test name>` fails on the base commit and passes
  with this change.
- Targeted tests: <command> → <result>
- Full/module suite: <command> → <result>
- Formatter/linters as CI runs them: <result>
- Not run: <anything you did not run, and why>

## AI disclosure

<!-- Exactly as this repository's policy requires. Example: -->

AI-assisted: an AI coding agent helped draft this change. I reproduced
the issue myself, reviewed every line, and ran the tests above locally
before opening this PR.
