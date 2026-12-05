---
title: "Writing documentation"
sidebar_label: "Documentation"
---

The documentation has two parts:

- **The API reference** (controls, services, types and their members) is generated from the
  docstrings in the Python source by [CrocoDocs](https://github.com/flet-dev/flet/tree/main/tools/crocodocs).
  To change what [`Divider.thickness`][flet.Divider.thickness] says, edit the docstring of `thickness` in `divider.py`.
- **Every other page**, such as this one, is a Markdown file in `website/docs`. The sidebar is
  `website/sidebars.yml`.

This page covers what most changes need. The
[`docs-conventions`](https://github.com/flet-dev/flet/blob/main/.agents/skills/docs-conventions/SKILL.md)
skill has every convention: cross-references, admonitions in docstrings, front matter, images and
code examples.

Every page has an "Edit this page" link at the bottom, for small fixes straight on GitHub.

## Tools

To build the website you need [uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Node.js](https://nodejs.org) 24, with Yarn, which Node's Corepack installs:

```bash
corepack enable
```

You don't need Flutter, unless your change touches code too: see
[Development setup](development-setup.md).

## Run the website locally

From the repository root:

```bash
task docs:serve
```

which runs, in `website`:

```bash
yarn install --immutable
yarn start
```

It generates the API pages, then serves the website at http://localhost:3000. Pages reload when you
save a Markdown file or a docstring.

`task docs:serve-fast` starts quicker: it skips the formatting of signatures and the lists that come
from the internet. Check your final result with `task docs:serve` or `task docs:build`. In
`website`, the same tasks run without `docs:`: `task serve`, `task serve-fast`, `task build`.

Before you open a pull request, build the website as CI does:

```bash
task docs:build
```

The build fails on a broken link. It only warns about a broken anchor (a link to a missing heading),
so search its output for `Broken anchor`.

## Docstrings

Docstrings use the Google style, with `Args:`, `Returns:`, `Raises:` and the other sections, and
Markdown. Some rules the generator relies on:

- Document a field with a docstring on the line after it.
- Link to other API symbols with reST roles and the symbol's full name, as in the example below.
  They render as links on the website.
- Use single backticks for code.
- Describe what the code does now. How it changed belongs in the changelog.

```python
thickness: Optional[Number] = None
"""
The thickness of the line drawn within the divider.

If `None`, :attr:`flet.DividerTheme.thickness` is used.
For a vertical line, use :class:`flet.VerticalDivider`.
"""
```

The roles are `class`, `attr`, `meth`, `func`, `data` and `mod`, each between colons.

## Pages

Pages are Markdown, with [Docusaurus' Markdown features](https://docusaurus.io/docs/markdown-features)
such as admonitions (`:::note`) and tabs. Link to API symbols with reference links whose key is the
symbol's full name:

```markdown
Call [`Page.update()`][flet.Page.update] after changing [`route`][flet.Page.route].
```

Link to other pages by their relative `.md` path, such as `[Testing](testing.md)`.

A new page also needs an entry in `website/sidebars.yml`. Don't edit `website/sidebars.js`: it's
generated from `sidebars.yml`.

## Examples and screenshots

The code examples on control pages are apps in `sdk/python/examples`, and their screenshots are the
golden screenshots of the integration tests in
`sdk/python/packages/flet/integration_tests/examples`. So an example is tested, and its screenshot
stays current, by running its test. See [Testing](testing.md#integration-tests).
