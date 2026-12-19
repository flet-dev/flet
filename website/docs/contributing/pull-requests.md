---
title: "Sending a pull request"
sidebar_label: "Pull requests"
---

## Before you start

For anything bigger than a small fix, open an issue or a
[discussion](https://github.com/flet-dev/flet/discussions) first, or comment on the existing issue,
so we can agree on the approach before you write the code. Keep each pull request to one change: a
fix and an unrelated cleanup are two pull requests.

## Pick the branch

New features and most fixes go to the **release branch** of the next version, named
`flet-<major>.<minor>`, such as `flet-1.2`. To find it:

```bash
git fetch upstream
git branch -r --list 'upstream/flet-*'
```

Fixes for the current stable release, which ship in a patch release, go to `main`. When you're not
sure, use the release branch and ask in the pull request.

Create your branch from that branch, in your fork:

```bash
git switch -c fix/divider-thickness upstream/flet-1.2
```

and keep it current with `git pull --rebase upstream flet-1.2`, or by merging the release branch
into yours.

## Make the change

Along with the code:

- **Docstrings:** a new or changed API needs a docstring that describes it, which becomes its page
  on this website. See [Writing documentation](documentation.md).
- **Tests:** see [Testing](testing.md) for which kind fits your change.
- **Changelog:** add an entry for every change users notice. See [Changelog](#changelog).
- **Breaking changes and deprecations** need a migration guide too. The
  [`flet-deprecation`](https://github.com/flet-dev/flet/blob/main/.agents/skills/flet-deprecation/SKILL.md)
  skill describes how Flet deprecates and removes APIs.

### Formatting and linting

The pre-commit hooks of `sdk/python/.pre-commit-config.yaml` format and check the Python files of
each commit: Ruff, ruff-format, sort-all, trailing whitespace and typos. `task setup` installs them,
or `task pre-commit-install`. To run them on files without committing:

```bash
task lint -- sdk/python/packages/flet/src/flet/controls/material/divider.py
```

or, from `sdk/python`, `uv run pre-commit run --files <files>`. The existing code isn't free of lint
errors, so fix only what your change touches.

Format the Dart files you change with `fvm dart format <files>`, from the folder of their package,
after `fvm flutter pub get`.

### Changelog

Add a line to the section of the upcoming version, under the heading that fits (New features,
Improvements, Bug fixes and others), in the changelog of the people who'll notice the change:

- `CHANGELOG.md` at the root, for app developers: almost every change;
- `packages/flet/CHANGELOG.md`, for developers of extensions and of the Dart package, when the Dart
  API they use changes;
- `sdk/python/packages/<package>/CHANGELOG.md`, for a change to one package, such as an extension.

Describe what changed for the user in one sentence, and end with the issue, the pull request and
your GitHub name:

```markdown
* Fix `Divider` ignoring `thickness` inside a `ListView` ([#1234](https://github.com/flet-dev/flet/issues/1234), [#1240](https://github.com/flet-dev/flet/pull/1240)) by @your-name.
```

You know the pull request's number once you've opened it: add it then.

## Commit messages and the title

Pull requests are squash-merged, so the title becomes the commit message on the branch. Write it in
the [Conventional Commits](https://www.conventionalcommits.org) form, with a prefix such as `fix:`,
`feat:`, `docs:`, `refactor:`, `perf:`, `chore:` or `ci:`, an optional scope, and code names in
backticks:

```text
fix: `Divider` ignoring `thickness` inside a `ListView`
feat(flet-cli): add `flet clean --cache`
```

`!` after the prefix (`feat!:`) marks a breaking change. Your branch's own commits can be as many
and as small as you like.

## Open the pull request

Push your branch to your fork and open the pull request against the branch you picked. In the
description, say what changed and why, link the issue it fixes (`Fixes #1234`), and show how you
tested it: the test you added, an app that shows the change, and screenshots or a recording for a
visual change.

The first time, a bot asks you to sign the Contributor License Agreement in a comment. We can merge
your pull request only after you've signed it.

## Review

CI runs the tests and builds the client and the docs. A maintainer reviews your change, often with
suggestions or questions. Push new commits to answer them; you don't need to squash them. Once it's
approved and CI passes, a maintainer merges it.
