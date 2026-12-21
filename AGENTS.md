# AGENTS.md

Instructions for AI coding agents working in this repository. Paths are relative to the repo root.
The contributor guide for people is in `website/docs/contributing/` (flet.dev/docs/contributing), and
the release process in `RELEASING.md`.

## Skills

Step-by-step procedures for common tasks live in `.agents/skills/<name>/SKILL.md`. Read the matching
skill before you start such a task.

| Skill                                   | Use it to                                                                          |
|-----------------------------------------|------------------------------------------------------------------------------------|
| `docs-conventions`                      | write docstrings, docs pages, cross-references and sidebar entries                 |
| `docs-build-and-verify`                 | build the docs site and check its links, images and cross-references               |
| `flet-validation`                       | add or change property validation and its `Raises:` docstrings                     |
| `flet-deprecation`                      | deprecate or remove an API                                                         |
| `write-changelog-entry`                 | add or revise a changelog entry                                                    |
| `implement-flet-extension`              | wrap a Flutter package as a new `flet-<name>` extension                            |
| `create-flet-control-integration-tests` | write integration tests and golden screenshots for a control                       |
| `update-flet-control-doc-gifs`          | regenerate the control screenshots and GIFs shown in the docs                      |
| `create-flet-example-projects`          | turn example scripts into example projects under `sdk/python/examples`             |
| `test-flet-apps-dev`                    | run and debug an app against the local Python packages and Flutter client          |
| `imperative-to-declarative-flet`        | convert an app to the declarative style (`ft.component`, hooks)                    |
| `run-tests`                             | pick and run the tests a change needs: Python unit, Dart and integration tests     |
| `prepare-flet-release`                  | bump versions and write release notes (maintainers only, when asked)               |

`website/.agents/skills/flet-release-announcement` holds the release blog post skill.

## Repository layout

| Path                                           | Contents                                                                    |
|------------------------------------------------|-----------------------------------------------------------------------------|
| `sdk/python/`                                  | uv workspace of the Python packages. Run every Python command from here.    |
| `sdk/python/packages/flet/`                    | the `flet` package: controls, services, testing utilities                   |
| `sdk/python/packages/flet-cli/`                | the `flet` command line: `run`, `build`, `publish`, `test` and others       |
| `sdk/python/packages/flet-desktop/`, `flet-web/` | desktop client launcher and web server                                    |
| `sdk/python/packages/flet-<name>/`             | extensions. The Flutter side of each is in `src/flutter/flet_<name>/`.      |
| `sdk/python/packages/flet/integration_tests/`  | tests that run apps in the real Flutter client, with golden screenshots     |
| `sdk/python/examples/`                         | example apps, also used by the docs                                         |
| `sdk/python/templates/`                        | cookiecutter templates for `flet create` and `flet build` (Jinja paths)     |
| `packages/flet/`                               | the Dart package that renders Flet controls                                 |
| `client/`                                      | the Flutter client app (desktop and web) built on `packages/flet`           |
| `website/`                                     | the Docusaurus docs site. API pages are generated from Python docstrings.   |
| `tools/crocodocs/`                             | the generator of those API pages                                            |

### How Python and Dart fit together

A Python control declared with `@control("Text")` is rendered by the Dart widget registered under
`case "Text":` (`packages/flet/lib/src/flet_core_extension.dart` for core controls, the extension's
own Dart code otherwise). The Dart side reads Python field names as snake_case strings, such as
`control.getDouble("size")`. A name that doesn't match on both sides fails silently: the property is
ignored. When you add or rename a property, change both sides and test it in the client.

A field that the Dart widget updates (such as a text field's `value`) must be declared
`Annotated[..., ft.ClientPolicy.WRITABLE]`, or Python ignores the update. `ClientPolicy` in
`sdk/python/packages/flet/src/flet/controls/base_control.py` has the other policies.

## Setup

Use uv for everything Python: no `pip install`, no hand-made virtual environments, no bare `python`.

```bash
cd sdk/python && uv sync --group all && uv run pre-commit install
```

Flutter is pinned in `.fvmrc`. Run it through [fvm](https://fvm.app) (`fvm flutter ...`), not a
global `flutter`.

## Tests

From the repo root (the `run-tests` skill says which tests a change needs, and how to read and
report their results):

```bash
task test                                         # Python unit tests, as CI runs them (under a minute)
task test -- packages/flet/tests/test_colors.py   # only these, relative to sdk/python
task test-dart                                    # Dart tests of packages/flet, as CI runs them
task test-integration -- controls/material        # integration tests of one directory
```

Integration tests start the Flutter client, so they need a desktop session and take minutes. Test
file names repeat across directories, so run one directory (or file) at a time, as CI does, and
don't run the whole suite unless asked.

### Writing tests

- A control's behavior lives in its Dart widget. Test it with a Dart widget test in
  `packages/flet/test/widgets/<control>_test.dart`, or with an integration test, not with a Python
  unit test. Python unit tests, in `sdk/python/packages/<package>/tests/`, cover Python code: the
  object model and diffing, sessions, hooks, the CLI.
- Add a test to the existing file of the area it covers. Start a new file only for an area that has
  none.
- Group Python unit tests in `Test...` classes, one per behavior and named after it, such as
  `TestMissingDirectoryIsDropped`. Once the class names the subject, keep method names short.
  Helpers and fixtures stay module-level functions. Integration tests are the exception: they are
  module-level `async def test_*` functions, like the rest of `integration_tests/`.
- Give every test class, test function and fixture a docstring that states the behavior it
  checks, in the present tense.
- Test behavior that users notice. Don't write trivial tests, such as that a property's name or
  value reaches the Flutter widget, the order of positional arguments, or that a field is
  keyword-only.
- A regression test must fail on the code before the fix: check that it does.

## Formatting and linting

The pre-commit hooks in `sdk/python/.pre-commit-config.yaml` are the formatting rules: ruff (lint and
import sorting), ruff-format, sort-all, end-of-file-fixer, trailing-whitespace and typos. No CI job
runs them, so run them on the files you changed:

```bash
cd sdk/python && uv run pre-commit run --files <changed files>
```

Ruff settings are in `sdk/python/pyproject.toml`: 88-character lines, Google docstrings, double
quotes. A plain `ruff check .` from `sdk/python` fails on the Jinja templates and applies fixes
(`fix = true`). To only check, run `uv run ruff check --no-fix --exclude templates .`. The existing
code isn't free of lint errors, so fix only what your change touches.

## Running an app against local sources

Without extra settings, Flet downloads a published desktop client, so changes to Dart code have no
effect. In a source checkout the download fails too, because the version in
`flet_desktop/version.py` is empty. Build the client and point Flet at it:

```bash
cd client
fvm flutter build macos   # or: windows, linux
fvm flutter build web --wasm
```

Set these to absolute paths:

- `FLET_VIEW_PATH`: the folder of the built desktop client.
  - macOS: `client/build/macos/Build/Products/Release`, which holds `Flet.app`.
  - Windows: `client\build\windows\x64\runner\Release`, which holds `flet.exe`.
  - Linux: `client/build/linux/<x64 or arm64>/release/bundle`, which holds `flet`.
- `FLET_WEB_PATH`: `client/build/web`, used in web mode.

Then, from `sdk/python`:

```bash
uv run flet run path/to/main.py        # desktop, reloads when the script changes
uv run flet run -w path/to/main.py     # web
uv run python path/to/main.py          # desktop, through ft.run(), without reloading
```

To debug the client itself, start the app as a web server on port 8550
(`uv run flet run -w -p 8550 path/to/main.py`), then run the client from `client/` with
`fvm flutter run -d <macos|windows|linux|chrome>`. In debug mode it connects to
`http://localhost:8550`. The `test-flet-apps-dev` skill describes these setups in detail.

### Stopping an app

To stop a desktop app, close the client: close its window, or end the client process
(`Flet.app/Contents/MacOS/Flet` on macOS, `flet.exe` on Windows, `flet` on Linux). Python then exits
on its own, together with `flet run` and `uv`. A web app run with `python main.py` stops on SIGTERM.

Ending the Python side first leaves processes behind:

- `python main.py` in desktop mode ignores the first SIGTERM while the client is open. A second one
  ends Python, and the client stays open.
- Killing `flet run` leaves the app's Python process running (it keeps its port in web mode) and the
  client open.

When you can't close the client, end every process started for the script by matching its path,
end the client process, and check that nothing is left:

```bash
pkill -TERM -f "/absolute/path/to/main.py"
pgrep -fl "/absolute/path/to/main.py"
```

On macOS, Flet opens the client with `open`, so the client isn't a child of the Python process and
outlives a process-group kill. Stop every app you started before you finish your task.

## Code and docstring style

- Google-style docstrings (`Args:`, `Returns:`, `Raises:`, `Note:`, `Example:`), with type hints on
  public APIs. `Raises:` names the exception type.
- Single backticks for code in docstrings and Markdown, never double backticks. Some older modules still
  have double backticks; don't copy them.
- Link to API symbols with reST roles in Python docstrings (`:class:`, `:attr:`, `:meth:`, `:func:`,
  `:data:`, `:mod:`), and with xrefs in Markdown docs. `docs-conventions` has the details.

  ```python
  """Calls :meth:`flet.Page.update` after changing :attr:`flet.Page.route`."""
  ```

  ```markdown
  Set [`Page.route`][flet.Page.route] to navigate.
  ```

- Give every function and method a docstring, private and nested ones included; a one-line
  summary is enough for a small helper. In Dart and Java, use `///` and `/** */` doc comments.
- Document a constant, field or attribute (including `self.x = ...` in `__init__`) with a
  docstring on the line after it, not with a `#` or `#:` comment.
- Docstrings and comments describe what the code does now, not how it changed.
- Keep `__all__` lists sorted (the `sort-all` hook does it).

## Branches, commits and pull requests

- Feature and fix PRs target the active release branch, named `flet-<major>.<minor>` (for example
  `flet-1.2`); `git branch -r --list 'origin/flet-*'` lists it. Fixes for the current stable release
  target `main`.
- Commit messages and PR titles follow Conventional Commits: `fix:`, `feat:`, `docs:`, `chore:`,
  `refactor:`, `perf:` or `ci:`, with an optional scope such as `fix(flet-cli):`, and `!` for a
  breaking change (`feat!:`). Put code names in backticks.
- Write a commit body that explains what changed and why. Don't add `(#1234)`: the squash merge adds
  the PR number.
- Add a changelog entry for every change users notice, in the root `CHANGELOG.md` under the
  upcoming version. `packages/flet/CHANGELOG.md` is for changes that Dart and extension developers
  see, and `sdk/python/packages/<package>/CHANGELOG.md` for changes to one package.
  `write-changelog-entry` says which file to use and how to word the entry.

## Files not to edit by hand

| Path                                                     | Why                                                                     |
|----------------------------------------------------------|-------------------------------------------------------------------------|
| `website/sidebars.js`                                    | generated from `website/sidebars.yml` (gitignored)                      |
| `sdk/python/uv.lock`                                     | gitignored, don't commit it                                             |
| `version = "0.1.0"` in `pyproject.toml` files            | CI sets the real version from the release tag                           |
| `--FAT_CLIENT_*--` blocks in `client/`                   | CI removes them to build the light client; keep the markers             |
| `sdk/python/playground/`                                 | gitignored scratch space for throwaway apps                             |

## Don't, unless asked

- Create or push tags. A `v*` tag publishes packages to PyPI and pub.dev.
- Bump versions or write release notes.
- Change `.fvmrc` (the Flutter version).
- Run the whole integration test suite.
