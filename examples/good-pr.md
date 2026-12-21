# Fix crash when parsing an empty config file

## Summary

`load_config()` crashed with `IndexError` when the config file was empty,
instead of returning the documented default configuration. This change
checks for empty input before indexing into the parsed lines and returns
the defaults, matching the behaviour already documented in the README.
No other code paths are touched.

Fixes #123

## Reproduction

On main, before this change:

```python
>>> from config import load_config
>>> load_config("empty.toml")
IndexError: list index out of range
```

## Evidence (fail-to-pass)

- New test `test_empty_config_returns_defaults` fails on the base commit
  with the `IndexError` above and passes with this change.
- Full test suite: 214 passed, 0 failed.
- The diff is one guard clause in `src/config.py` plus the new test in
  `tests/test_config.py`.

## AI disclosure

AI-assisted: an AI coding agent helped draft the fix and the test.
I reproduced the bug myself, reviewed every line, and ran the full
test suite locally before opening this PR.
