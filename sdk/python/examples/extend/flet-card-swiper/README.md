# flet-card-swiper

A [Flet](https://flet.dev) extension with a `CardSwiper` control: a stack of cards that the user
swipes away, one at a time. It is based on the
[flutter_card_swiper](https://pub.dev/packages/flutter_card_swiper) Flutter package.

This is the project that the [extension tutorial](https://flet.dev/docs/extend/user-extensions)
builds, step by step, from the `flet create --template extension` template. Compare it with yours
when a step doesn't work.

## Platform Support

| Platform  | iOS | Android | Web | Windows | macOS | Linux |
|-----------|-----|---------|-----|---------|-------|-------|
| Supported | ✅   | ✅       | ✅   | ✅       | ✅     | ✅     |

## Run the example

`examples/flet_card_swiper_example` is a travel picker: swipe right to keep a destination, left to
skip it. The extension's Dart code must be compiled into a Flet client first, so build the app once,
then run it:

```bash
cd examples/flet_card_swiper_example
uv run flet build macos  # or: windows, linux
uv run flet run
```

`flet run` uses the client under `build/<platform>/`, and reloads the app when its Python code
changes. Rebuild after changing the Dart code. On mobile and web, use
[`flet debug`](https://flet.dev/docs/cli/flet-debug) instead, such as `uv run flet debug android`.

## Documentation

`docs/` holds a documentation site that [MkDocs](https://www.mkdocs.org) builds from the docstrings
of the controls. Preview it with:

```bash
uv run mkdocs serve
```
