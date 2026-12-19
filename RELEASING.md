# Releasing Flet

How maintainers release Flet. To contribute, see the
[contributor guide](https://flet.dev/docs/contributing) instead.

A pushed `v*` tag publishes packages to PyPI, and a stable one to pub.dev too. Push one only to release.

## Branches

- `main` has the latest stable release. Fixes for it are merged here, and patch releases are tagged here.
- `flet-<major>.<minor>`, such as `flet-1.2`, is the release branch of the next minor version.
  Feature and fix pull requests target it. Merge `main` into it after each patch release, so it has
  those fixes too.

## What CI does with a tag

`.github/workflows/ci.yml` runs on every tag that matches `vX.Y.Z` or `vX.Y.Z.devN`, builds every
package and client, runs the tests, and publishes:

| Tag | PyPI | pub.dev | GitHub Release |
|-----|------|---------|----------------|
| `v1.2.0.dev0` (pre-release) | pre-release packages | no | pre-release, with the packages, clients and templates, and generated notes |
| `v1.2.0` (stable) | packages | `flet` Dart package | release, with the packages, clients and templates, and the version's `CHANGELOG.md` section as notes |

CI writes the version of the tag into the packages: the `version = "0.1.0"` of the `pyproject.toml`
files and the empty versions in `version.py` files stay as they are in git.

## Start a release cycle

1. Create the release branch from `main`, such as `flet-1.2`, and push it.
2. Create the milestone of the version, such as `1.2.0`, and add the issues and pull requests planned for it.
3. Add a `## 1.2.0` section to `CHANGELOG.md` and `packages/flet/CHANGELOG.md`, for pull requests to
   add their entries to.

## Publish a pre-release

On the release branch, tag the commit `vX.Y.Z.devN`, starting at `dev0`, and push the tag:

```bash
git tag v1.2.0.dev0
git push origin v1.2.0.dev0
```

Increase `N` for the next one.

## Publish a stable release

1. Prepare the release on the release branch (the
   [`prepare-flet-release`](.agents/skills/prepare-flet-release/SKILL.md) skill has every step):
   - set the version in `packages/flet/pubspec.yaml`, and run `fvm flutter pub get` in `client` to
     update `client/pubspec.lock`;
   - complete and sort the changelogs: `CHANGELOG.md`, `packages/flet/CHANGELOG.md` and
     `sdk/python/packages/*/CHANGELOG.md`, with `packages/flet/CHANGELOG.md`'s section kept in step
     with the root one;
   - for breaking changes and deprecations, update `website/docs/updates/release-notes.md` and the
     breaking changes pages;
   - check that the issues and pull requests of the changelog have the release's milestone.
2. Open a pull request from the release branch to `main`, titled "Flet X.Y.Z", and merge it with a
   merge commit, not a squash.
3. Tag the merge commit on `main` `vX.Y.Z`, and push the tag.
4. When CI is done, close the milestone, and delete the release's pre-releases from GitHub Releases.
5. Create the release branch of the next version.

## Publish a patch release

Merge the fixes into `main`, each with its changelog entry under the new version's section, and the
version set in `packages/flet/pubspec.yaml` (with `client/pubspec.lock` updated). Then tag `main`
`vX.Y.Z`, push the tag, and merge `main` into the release branch.

## Python versions of `flet build`

The Python versions that `flet build` can bundle come from
[python-build](https://github.com/flet-dev/python-build)'s `manifest.json`, pinned to one release by
`PYTHON_BUILD_RELEASE_DATE` in `sdk/python/packages/flet-cli/src/flet_cli/utils/python_versions.py`.
When you change it, keep serious_python's `pythonReleaseDate` on the same python-build release.
