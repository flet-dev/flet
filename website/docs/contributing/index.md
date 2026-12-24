---
title: "Contributing to Flet"
sidebar_label: "Overview"
---

Flet is open source, and it's built with the help of the people who use it. This section is for
anyone who wants to change Flet itself: fix a bug, add a control or a property, improve the docs or
the command line. To build apps with Flet, start with [Getting started](../getting-started/installation.md)
instead.

## Ways to help

- **Report a bug.** Search the [issues](https://github.com/flet-dev/flet/issues) first, then open a
  new one with the smallest app that shows the problem, what you expected, what happened, and the
  output of `flet --version` and your OS.
- **Answer questions** in [Discussions](https://github.com/flet-dev/flet/discussions) and on
  [Discord](https://discord.gg/dzWXP8SHG8).
- **Fix the docs.** Every page has an "Edit this page" link at the bottom. Small fixes need no
  setup at all: edit the page on GitHub and open a pull request.
- **Fix a bug or add a feature.** For anything bigger than a small fix, open an issue or a
  discussion first, so we can agree on the approach before you spend time on it.
- **Write an extension.** Many Flutter packages fit better in their own `flet-<name>` package than
  in Flet itself. See [Extending Flet](../extend/index.md).

Contributions are accepted under the Flet Contributor License Agreement: the first time you
open a pull request, a bot asks you to sign it.

## How Flet is built

A Flet app has two halves that talk over a connection:

- the **Python SDK** (`sdk/python` in the repository), where your app's code runs, which keeps a
  tree of controls and sends its changes to the client;
- the **Flutter client** (`client`, built on the Dart package in `packages/flet`), which renders
  those controls as Flutter widgets and sends events back.

So a change to a control often touches both: a property is declared in Python and read in Dart. A
fix in the Python SDK alone needs only Python; a change to Dart code needs Flutter and a client you
build yourself. [Repository layout](repository-layout.md) explains where each part lives.

## Where to go next

1. [Set up a development environment](development-setup.md): the tools, the clone and a client
   built from source.
2. [Repository layout](repository-layout.md): what's where, and how Python and Dart fit together.
3. [Run apps against your changes](running-apps.md): with the client you built, or a debug client
   with hot reload.
4. [Testing](testing.md): unit tests, Dart tests and integration tests with golden screenshots.
5. [Writing documentation](documentation.md): docstrings, docs pages and the docs website.
6. [Sending a pull request](pull-requests.md): which branch, commit messages, changelog entries and
   review.

## AI coding agents

The repository has an [`AGENTS.md`](https://github.com/flet-dev/flet/blob/main/AGENTS.md) with
instructions for AI coding agents, and step-by-step skills in
[`.agents/skills`](https://github.com/flet-dev/flet/tree/main/.agents/skills), such as writing
integration tests or deprecating an API. They're written for agents but describe the same
conventions as this guide, so they're worth a read for people too. If an agent writes your change,
you're still the one who answers for it: run it, test it and read every line before you open the
pull request.
