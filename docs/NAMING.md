# Pullflight: naming and migration

## Why the name changed

The original name, Mergeable, conflicts with an established [GitHub automation app](https://github.com/apps/mergeable) and a [PR inbox product](https://www.usemergeable.dev/). Pullflight combines pull requests and preflight, matching the contributor-side workflow and the tagline "Don't open PRs. Land them."

On 2026-12-22, before publication, a practical name search found:

- No PyPI or npm distribution named `pullflight` (both returned HTTP 404).
- No public repository at `MohamedO6/pullflight` before the rename.
- One GitHub repository matching the search `pullflight in:name`: [RAZERZ/PullFlightData](https://github.com/RAZERZ/PullFlightData), an aircraft-data application unrelated to PR tooling.
- No GitHub App named `pullflight` returned by the public endpoint.
- Web searches did not surface an exact-name developer product.

Availability can change. Recheck immediately before publishing. This is a practical product-name review, and does not establish trademark rights.

## Current names

| Surface | Name |
| --- | --- |
| Brand | Pullflight |
| Repository | [MohamedO6/pullflight](https://github.com/MohamedO6/pullflight) |
| Website | [Pullflight playground](https://mohamedo6.github.io/pullflight/) |
| npm | [`pullflight`](https://www.npmjs.com/package/pullflight) |
| PyPI | `pullflight` (not published yet) |
| CLI and Skill | `pullflight` |
| MCP server | `pullflight`, tools prefixed with `pullflight_` |
| Repository config | `.pullflight.toml` |

## Upgrade from Mergeable 0.3.x

Install version 0.4.1 from the new GitHub release:

```sh
pipx install git+https://github.com/MohamedO6/pullflight.git@v0.4.1
pullflight --version
pullflight init
```

If you have the former pipx installation `mergeable-preflight`, uninstall it first to prevent executable-name conflicts. Install the new Skill and retire the old one from your agent's configured skill directory.

The `mergeable` entry point and Python import remain supported by the new distribution for compatibility. The new configuration filename takes precedence. When absent, `.mergeable.toml` is read. Existing MCP configurations need to use `pullflight mcp` and the new tool names.

GitHub redirects the old repository URL and Git operations. Update your local remote if needed:

```sh
git remote set-url origin https://github.com/MohamedO6/pullflight.git
```

GitHub does not redirect old Action references or project Pages URLs after a repository rename. Update workflow `uses:` references to `MohamedO6/pullflight@<reviewed-version>`, and replace old playground links. See [GitHub's repository rename behavior](https://docs.github.com/en/repositories/creating-and-managing-repositories/renaming-a-repository).

Historical releases retain their original names and assets.
