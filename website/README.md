# Website

The source of [flet.dev](https://flet.dev), built with [Docusaurus](https://docusaurus.io). The API
pages are generated from the Python docstrings by [CrocoDocs](../tools/crocodocs).

With uv and Node.js 24 (`corepack enable` installs Yarn), from the repository root:

```bash
task docs:serve    # serve at http://localhost:3000, with live reload
task docs:build    # build into website/build and check the links, as CI does
```

[Writing documentation](docs/contributing/documentation.md) explains how the docs are organized and
written.
