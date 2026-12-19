---
title: "Publish an extension"
---

An extension is a Python package, so you publish it like any other, usually to
[PyPI](https://pypi.org). Apps then add it to their dependencies, and
[`flet build`](../cli/flet-build.md) includes its Flutter package in their client.

## Before you publish

- **Name.** Flet's extensions are named `flet-<name>`, with a Python package `flet_<name>`. Check
  that the name is free on PyPI.
- **Flet versions.** The extension depends on Flet twice: on the `flet` Python package in
  `pyproject.toml`, and on the `flet` Dart package in `src/flutter/<package>/pubspec.yaml`. An app
  can't install the extension when its Flet version is outside the Python range. The Dart range
  is only a declaration: `flet build` compiles every extension against the app's own Flet, so test
  the extension with each Flet version it claims to support, and keep both ranges the same.

  ```toml title="pyproject.toml"
  dependencies = [
      "flet>=1.2.0",
  ]
  ```

  ```yaml title="src/flutter/flet_card_swiper/pubspec.yaml"
  dependencies:
    flet: ^1.2.0
  ```

- **Platforms.** List the platforms the extension works on in its `README.md`: the template has a
  table for it. Flutter packages often support some platforms only.
- **Version.** Set `version` in `pyproject.toml`, and raise it for each release.

## Build and check the package

```bash
uv build
```

[`uv build`](https://docs.astral.sh/uv/concepts/projects/build/) writes a source distribution and a wheel to `dist/`. Check that the wheel contains the
Flutter package, with its `pubspec.yaml`, `lib/` and every other folder it needs, such as
`android/` for a plugin:

```bash
unzip -l dist/*.whl | grep flutter/
```

Then try the wheel in an app that installs it from the file instead of the extension's folder:

```toml title="pyproject.toml"
dependencies = [
  "flet-card-swiper @ file:///absolute/path/to/flet-card-swiper/dist/flet_card_swiper-0.1.0-py3-none-any.whl",
]
```

## Publish to PyPI

Create a [PyPI API token](https://pypi.org/help/#apitoken), then:

```bash
uv publish --token <your-token>
```

### From GitHub Actions

This workflow publishes the extension each time you publish a
[GitHub release](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
It checks that the release tag is the version in `pyproject.toml`, with or without a leading `v`,
builds the package, checks that the wheel contains the Flutter package, and uploads it with
[trusted publishing](https://docs.pypi.org/trusted-publishers/), without a token:

```yaml title=".github/workflows/publish.yml"
name: Publish

on:
  release:
    types: [published]

jobs:
  publish:
    runs-on: ubuntu-latest
    environment: pypi
    permissions:
      id-token: write
    steps:
      - uses: actions/checkout@v7

      - uses: astral-sh/setup-uv@v10.4.0

      - name: Check that the release tag matches the version
        run: |
          version=$(uv version --short)
          if [ "${GITHUB_REF_NAME#v}" != "$version" ]; then
            echo "::error::Release tag $GITHUB_REF_NAME doesn't match version $version in pyproject.toml"
            exit 1
          fi

      - name: Build
        run: uv build

      - name: Check that the wheel contains the Flutter package
        run: |
          files=$(unzip -Z1 dist/*.whl)
          for pattern in '^flutter/[^/]+/pubspec\.yaml$' '^flutter/[^/]+/lib/'; do
            if ! grep -qE "$pattern" <<< "$files"; then
              echo "::error::The wheel has no file matching $pattern. Check package-data in pyproject.toml."
              exit 1
            fi
          done

      - name: Publish to PyPI
        run: uv publish
```

Before the first release, add the repository as a
[trusted publisher](https://docs.pypi.org/trusted-publishers/adding-a-publisher/) of the project on PyPI: the
owner and name of the repository, the workflow `publish.yml` and the environment `pypi`. For a
project that isn't on PyPI yet, add it as a
[pending publisher](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/);
the first upload creates the project. GitHub creates the `pypi` environment on the first run. In
the repository's settings, you can make the
[environment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)
wait for your approval before each upload.

Then, for each release, raise `version` in `pyproject.toml`, push, and publish a release tagged
with that version, such as `v0.2.0`.

Apps then add the extension to their dependencies:

```toml title="pyproject.toml"
dependencies = [
  "flet-card-swiper",
  "flet>=1.2.0",
]
```

## Documentation

The template has a starter documentation site, built with [MkDocs](https://www.mkdocs.org) and
[mkdocstrings](https://mkdocstrings.github.io), which documents the controls from their docstrings:
`mkdocs.yml` and the `docs/` folder. Preview it with:

```bash
uv run mkdocs serve
```

and publish it to GitHub Pages with [`uv run mkdocs gh-deploy`](https://www.mkdocs.org/user-guide/deploying-your-docs/#github-pages).

Write docstrings for every control, property, event and method, as Flet's own controls have, and
include an example app that shows the main features. Flet's
[built-in extensions](built-in-extensions.md) are documented on this site from their docstrings,
and their source shows what that looks like.

## Help people find it

- **List it in [Awesome Flet](https://github.com/flet-dev/awesome-flet)**, the community's list of
  Flet projects. Open a pull request that adds it under *Community Extensions*, as its
  [contributing guide](https://github.com/flet-dev/awesome-flet/blob/main/CONTRIBUTING.md)
  describes: one sentence that says what it does and names the Flutter package it wraps.

  ```markdown
  - [flet-card-swiper](https://github.com/<your-account>/flet-card-swiper) - Stack of cards that the user swipes away. Wraps [`flutter_card_swiper`](https://pub.dev/packages/flutter_card_swiper).
  ```

- **Add topics to its GitHub repository**, such as `flet`, `flet-extension` and `python`, with the
  gear icon next to *About* on the repository's page. GitHub lists repositories by topic, as on
  [github.com/topics/flet](https://github.com/topics/flet).
- **Keep its PyPI keywords.** The template's `pyproject.toml` sets
  [`keywords = ["flet", "flet-extension"]`](https://packaging.python.org/en/latest/specifications/pyproject-toml/#keywords), which PyPI's search uses. Add the words people would
  search for, such as `swipe` or `cards`.
