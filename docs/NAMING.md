# Naming and package-name research

Checked 2026-12-21. Availability can change; re-check before publishing.

## The conflict

**Mergeable** is also an established GitHub automation project
([mergeability/mergeable](https://github.com/mergeability/mergeable),
an AGPL-3.0 [GitHub App](https://github.com/apps/mergeable)) that enforces PR/issue conventions for
maintainers. This
project is different in kind: a **contributor-side, pre-submission**
preflight toolkit (CLI + Agent Skill + MCP + Action) that runs
locally before a PR is opened. The README states this distinction
explicitly so nobody installs the wrong tool.

Renaming the repository is the maintainer's decision and has not
been done. The tagline and positioning carry the differentiation:
"Don't open PRs. Land them."

## Package names (checked, nothing published)

| Registry | `mergeable` | `mergeable-preflight` |
| --- | --- | --- |
| PyPI | No distribution found (appears available; may still be reserved or blocked) | No distribution found (appears available) |
| npm | **Taken** (pelias, v0.0.0, object-merge utility) | Not found (appears available) |

Decision: publish as **`mergeable-preflight`** on both registries so
the install name is identical everywhere (`uvx --from mergeable-preflight mergeable`,
`pipx install mergeable-preflight`, `npx mergeable-preflight`), while
the command itself stays `mergeable`. `pyproject.toml` and
`package.json` already use this name. Publishing itself requires the
maintainer's explicit go-ahead and registry accounts; no package has
been published yet, and the README says so.
