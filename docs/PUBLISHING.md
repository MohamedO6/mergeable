# Publishing the package

The [GitHub release](https://github.com/MohamedO6/pullflight/releases/latest)
provides the wheel, source distribution and npm archive. The npm package is
[published](https://www.npmjs.com/package/pullflight). PyPI is not set up yet, so
Python users install from the Git tag.

## PyPI

Use [PyPI trusted publishing](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
For a new project, create a pending publisher from the authenticated PyPI account.
Recheck the availability of `pullflight`.

| Setting | Value |
| --- | --- |
| Owner | MohamedO6 |
| Repository | pullflight |
| Workflow | publish.yml |
| Environment | pypi |

After setup, manually dispatch the **Publish existing release** workflow
on main with the reviewed release tag and registry `pypi` in the
[Actions tab](https://github.com/MohamedO6/pullflight/actions).

## npm

Version 0.4.1 was published by hand. To publish another version the same way,
download the npm archive from its GitHub release and run
`npm publish pullflight-X.Y.Z.tgz --access public`. The account needs two-factor
authentication, and a new version can take a few minutes to appear. A published
version number cannot be reused.

To publish from GitHub Actions instead, set up
[npm trusted publishing](https://docs.npmjs.com/trusted-publishers/) first.
Configure the repository above, workflow `publish.yml`, environment `npm`,
then manually dispatch with the tag and registry `npm`.

The workflow downloads the already released artifacts. It does not rebuild
or auto-publish on pushes. Confirm the package pages and test registry
installation before promoting registry commands in README.
