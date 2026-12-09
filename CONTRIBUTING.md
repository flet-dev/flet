# Contributing to Flet

Thank you for helping improve Flet! The contributor guide is on the website:
**[flet.dev/docs/contributing](https://flet.dev/docs/contributing)**. Its pages are in
[`website/docs/contributing`](website/docs/contributing) too.

- [Overview](https://flet.dev/docs/contributing): ways to help, and how Flet is built
- [Development setup](https://flet.dev/docs/contributing/development-setup): the tools, the clone
  and a client built from source, on Linux, macOS and Windows
- [Repository layout](https://flet.dev/docs/contributing/repository-layout): what's where, and how
  Python and Dart fit together
- [Running apps](https://flet.dev/docs/contributing/running-apps): run apps against your changes,
  with hot reload of Dart code
- [Testing](https://flet.dev/docs/contributing/testing): unit, Dart and integration tests
- [Documentation](https://flet.dev/docs/contributing/documentation): docstrings, docs pages and the
  docs website
- [Pull requests](https://flet.dev/docs/contributing/pull-requests): branches, commit messages,
  changelog entries and review

## Quick start

With [git](https://git-scm.com/downloads), [uv](https://docs.astral.sh/uv/getting-started/installation/),
[FVM](https://fvm.app/documentation/getting-started/installation),
[Task](https://taskfile.dev/installation/) and your OS's build tools for Flutter
([Development setup](https://flet.dev/docs/contributing/development-setup) lists them):

```bash
git clone https://github.com/<your-username>/flet.git
cd flet
git remote add upstream https://github.com/flet-dev/flet.git
git fetch upstream       # release tags, from which a source checkout reads its version
task setup               # Python packages, pre-commit hooks, Flutter, client packages
task setup-linux         # Linux and WSL2 only: system packages to build the client
task client:build        # build the desktop client
task client:build-web    # build the web client
```

Then set `FLET_VIEW_PATH` and `FLET_WEB_PATH` to the absolute paths of the builds
(`task --summary client:build-<linux|macos|windows>` prints them), and:

```bash
task new-app -- hello                  # creates sdk/python/playground/hello.py
task dev-app -- hello                  # terminal 1: serve the app on port 8550
task dev-client                        # terminal 2: debug client, with hot reload
task test                              # Python unit tests
task test-dart                         # Dart tests
task lint                              # pre-commit hooks on the staged files
```

`task` lists every task, and `task --summary <task>` shows how to use one.

## Maintainers

[RELEASING.md](RELEASING.md) describes how Flet is released.
