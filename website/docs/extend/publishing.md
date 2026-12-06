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

From GitHub Actions, [trusted publishing](https://docs.pypi.org/trusted-publishers/) uploads
without a token. See [Publishing your package](https://docs.astral.sh/uv/guides/package/) in the
uv documentation.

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
