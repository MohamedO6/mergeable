# Publishing the package

The [GitHub release](https://github.com/MohamedO6/mergeable/releases/latest)
already provides the wheel, source distribution and npm archive. Install
directly from the Git tag while registry publication is pending.

## PyPI

Use [PyPI trusted publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
For a new project, create a pending publisher from the authenticated PyPI account.
Recheck the availability of `mergeable-preflight`.

| Setting | Value |
| --- | --- |
| Owner | MohamedO6 |
| Repository | mergeable |
| Workflow | publish.yml |
| Environment | pypi |

After setup, manually dispatch the **Publish existing release** workflow
on main with the reviewed release tag and registry `pypi` in the
[Actions tab](https://github.com/MohamedO6/mergeable/actions).

## npm

Recheck the package name in the [npm registry](https://www.npmjs.com/).
For a first release, an authenticated maintainer may need to publish the
reviewed npm archive directly. Download it from the GitHub release and
run `npm publish mergeable-preflight-0.3.1.tgz --access public`.

For releases after npm trusted publishing is configured, see the
[official npm instructions](https://docs.npmjs.com/trusted-publishers/).
Configure the repository above, workflow `publish.yml`, environment `npm`,
then manually dispatch with the tag and registry `npm`.

The workflow downloads the already released artifacts. It does not rebuild
or auto-publish on pushes. Confirm the package pages and test registry
installation before promoting registry commands in README.
