# Launch notes for the maintainer

## Public links

- [Pullflight](https://github.com/MohamedO6/pullflight)
- [Browser playground](https://mohamedo6.github.io/pullflight/)
- [v0.4.1](https://github.com/MohamedO6/pullflight/releases/tag/v0.4.1)
- [1,000-PR description signal sample](../benchmarks/EXPANDED.md)

## Show HN notes

Hacker News does not allow generated or AI-edited text, so these are facts to write
from, not text to paste. Write the title and the first comment yourself, starting with
`Show HN:` and linking to the repository.

1. **Open with pandas.** Its AGENTS.md tells coding agents not to open pull requests for
   their users. People may still use AI there if they open the PR themselves and
   disclose it, so do not say that pandas bans AI.
2. **Show the command.** `pullflight policy pandas-dev/pandas` quotes that rule with its
   file and line. Rerun it on the day, since projects change their rules.
3. **Show the block.** A change with no test assertion is blocked even at 80/100.
4. **Tell your own story.** One of your four [real PRs](../examples/real-prs.md) scored
   90/100 and was closed on policy grounds.
5. **Say what it cannot do.** The score describes the shape of a change, not whether it
   is correct or will be merged. Test checks are weaker outside Python.
6. **Give the quick try.** The [playground](https://mohamedo6.github.io/pullflight/)
   needs no installation.
7. **End with a question.** Ask maintainers which rule contributors miss most often.

## Short social draft

pandas tells coding agents not to open PRs for their users. Would yours have noticed?

Pullflight finds a project's contribution rules and checks your diff, tests and
description before you open the PR. No LLM, runs locally, MIT licensed.

`npx pullflight policy pandas-dev/pandas`

https://github.com/MohamedO6/pullflight

## Before launch day

- Ask a few maintainers and contributors to try it and say what is wrong or unclear.
- Run every command in the README quickstart on a clean machine.
- Keep the first few hours after posting free for replies.
- Do not ask anyone for votes or comments. Hacker News rules forbid it.
- Post in other communities on different days, with text that fits each one.

## First-week feedback

- Ask maintainers who opt in to try advisory mode and report inaccurate checks.
- Track install issues, false positives and missing integrations.
- Fix reproducible bugs first and document the limitations.
- Use GitHub traffic, downloads and repeat use to evaluate how the launch went.

The npm package is published. PyPI and a Marketplace listing remain separate follow-up work.
Follow each community's posting rules and use actual release facts.
