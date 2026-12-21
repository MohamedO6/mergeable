# Contributing to pullflight

This project holds itself to its own standard. Contributions that
follow the workflow in `skills/pullflight/SKILL.md` get reviewed first.

- **One concern per PR.** Small, focused, with a test or a concrete
  example showing the improvement.
- **Reproduce before fixing.** For CLI bugs, include the command and
  its actual output before and after your change.
- **Tests must pass:** `python3 -m unittest discover -s tests -v`
  (standard library only — the CLI has no dependencies and should
  stay that way).
- **Honest claims only.** No invented benchmarks, star counts, or
  testimonials in docs or descriptions.
- **Disclose AI assistance** in your PR description, as this project's
  own template asks. AI-assisted contributions are welcome here;
  undisclosed or unverified ones are not.
- New checks for the CLI need a test and a one-sentence justification
  tied to a real way PRs get closed.
