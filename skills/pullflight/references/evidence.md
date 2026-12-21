# Evidence: fail-to-pass

Claims are cheap; agents produce them fluently. Evidence is what a
maintainer can verify in minutes.

## The standard

- **Fail-to-pass:** the new or updated test fails on the base commit and
  passes with your change. Run it both ways and keep the output. A test
  that passes on base does not exercise the fix, however plausible it
  looks.
- **Reproduction before/after:** the script from the reproduction step,
  failing on main, passing with the fix.
- **Targeted tests + formatter + linters**, run exactly as the
  repository's CI configures them. Passing tests alone do not clear a
  formatting check.
- **Wider module suite** when practical, so the fix does not break its
  neighbours.
- **Pre-existing failures labelled as such**, proven by running the same
  test on the same commit of main.
- **Honest gaps:** state plainly what you did not run and why. "Not run:
  the GPU test suite (no GPU here)" builds more trust than silence.
- **Real assertions:** a test file that is empty or only asserts
  `True` is not evidence, and the Mergeability Score CLI now fails it.
  Every new test needs assertions that can actually fail — that is
  what fail-to-pass means.

## In the description

Put the evidence where the reviewer will see it without hunting:
reproduction output, fail-to-pass result, suite result. Short, real,
copy-pasted from actual runs — never summarised from memory, never
invented. If a number is in the description, it came from a command you
ran on this change.
