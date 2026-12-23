# Launch notes for the maintainer

## Public links

- [Pullflight](https://github.com/MohamedO6/pullflight)
- [Browser playground](https://mohamedo6.github.io/pullflight/)
- [v0.4.1](https://github.com/MohamedO6/pullflight/releases/tag/v0.4.1)
- [1,000-PR description signal sample](../benchmarks/EXPANDED.md)

## Show HN draft

**Show HN: Pullflight – PR preflight for AI agents and open-source contributors**

I built an MIT-licensed toolkit that checks a PR before submission. It gives
contributors and coding agents a checklist for scope, changed assertions,
descriptions, PR templates and repository policies.

The CLI runs without an LLM API. It includes a Skill, a read-only MCP server,
an advisory GitHub Action and opt-in Docker regression replay.

Try the public playground: https://mohamedo6.github.io/pullflight/

I also collected description signals from 1,000 closed PRs in ten projects.
This is a descriptive sample, and I am looking for maintainers' feedback on
false positives, missing checks and rules that should vary by project.

## Short social launch draft

Don't open PRs. Land them.

Pullflight is an open-source PR preflight toolkit for coding agents and human
contributors. Inspect a public PR in your browser, or install the CLI to
check changed assertions, scope and descriptions locally.

Try it: https://mohamedo6.github.io/pullflight/

## First-week feedback

- Ask maintainers who opt in to try advisory mode and report inaccurate checks.
- Track install issues, false positives and missing integrations.
- Fix reproducible bugs first and document the limitations.
- Use GitHub traffic, downloads and repeat use to evaluate how the launch went.

The npm package is published. PyPI and a Marketplace listing remain separate follow-up work.
Follow each community's posting rules and use actual release facts.
