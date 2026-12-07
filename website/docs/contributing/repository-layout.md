---
title: "Repository layout"
---

The [flet-dev/flet](https://github.com/flet-dev/flet) repository holds the Python packages, the
Flutter client, the docs website and the tools that tie them together.

## What's where

| Path | Contents |
|------|----------|
| `sdk/python/` | the [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/) of the Python packages. Run every Python command here. |
| `sdk/python/packages/flet/` | the `flet` package: controls, services, the testing utilities |
| `sdk/python/packages/flet-cli/` | the [`flet` command line](../cli/index.md): `run`, `build`, `publish`, `test` and others |
| `sdk/python/packages/flet-desktop/`, `flet-web/` | the launcher of the desktop client, and the web server |
| `sdk/python/packages/flet-<name>/` | extensions, such as `flet-video` and `flet-charts`. The Dart side of each is in its `src/flutter/flet_<name>/`. |
| `sdk/python/packages/flet/integration_tests/` | tests that run apps in the real client, and their golden screenshots |
| `sdk/python/examples/` | example apps, which the docs show |
| `sdk/python/templates/` | the templates of [`flet create`](../cli/flet-create.md) and [`flet build`](../cli/flet-build.md) |
| `sdk/python/playground/` | your own test apps. git ignores this folder. |
| `packages/flet/` | the Dart package that renders Flet controls, published on pub.dev as [`flet`](https://pub.dev/packages/flet) |
| `client/` | the Flutter app of the desktop and web client, built on `packages/flet` |
| `website/` | this website, built with [Docusaurus](https://docusaurus.io) |
| `tools/crocodocs/` | the generator of the website's API pages, from the Python docstrings |
| `.github/workflows/` | CI |

Each of `sdk/python`, `client` and `website` has its own `Taskfile.yml`, and the root `Taskfile.yml`
includes them: `task` at the root lists every task.

## How Python and Dart fit together

A control exists twice: as a Python class that your app creates and changes, and as a Flutter
widget that draws it. Python sends the control's type and its properties to the client; the client
finds the widget registered for that type and gives it the properties.

Take [`Divider`][flet.Divider]. In Python, `@control` names its type, and each field is a property:

```python title="sdk/python/packages/flet/src/flet/controls/material/divider.py"
@control("Divider")
class Divider(Control):
    color: Optional[ColorValue] = None
    thickness: Optional[Number] = None
    leading_indent: Optional[Number] = None
    ...
```

In Dart, the core extension creates the widget for that type:

```dart title="packages/flet/lib/src/flet_core_extension.dart"
case "Divider":
  return DividerControl(key: key, control: control);
```

and the widget reads each property by its Python name:

```dart title="packages/flet/lib/src/controls/divider.dart"
thickness: control.getDouble("thickness"),
color: control.getColor("color", context),
indent: control.getDouble("leading_indent"),
```

The names are plain strings, and nothing checks that they match. A property spelled differently on
the two sides is silently ignored. So when you add or rename a property, change both sides and try
it in the client.

Extensions work the same way: the extension's Dart package registers its own types, in the
`FletExtension` of its `src/flutter/flet_<name>/`. See
[Extension structure](../extend/structure.md#the-flutter-package).

### Values that come back from the client

Some properties change on the client: a user drags a [`Slider`][flet.Slider] or types into a
[`TextField`][flet.TextField]. The Dart widget sends the new value with
`control.updateProperties()`, and Python accepts it only for a field marked as writable:

```python
value: Annotated[Optional[Number], ClientPolicy.WRITABLE] = None
```

Without the mark, Python ignores the value: the field keeps its old value, and the app never sees
what the user entered.
The other policies of [`ClientPolicy`][flet.ClientPolicy] limit when a value or event is accepted,
for example only while the control is enabled.

Events go the same way: the widget calls `control.triggerEvent("change", value)`, and Python calls
the control's `on_change` handler.

## Where a change goes

- **A bug in how a control looks or behaves on screen:** usually Dart, in `packages/flet/lib/src/controls/`.
- **A new property:** Python and Dart, plus its docstring, which becomes its documentation.
- **A bug in the app's logic, events or updates:** Python, in `sdk/python/packages/flet/src/flet/`.
- **`flet build`, [`flet run`](../cli/flet-run.md) and the other commands:** `sdk/python/packages/flet-cli/`, and the build
  template in `sdk/python/templates/` for `flet build`.
- **An extension:** its package in `sdk/python/packages/flet-<name>/`, both its Python and its Dart.
- **Documentation of an API:** the docstring in the Python source. Other pages: `website/docs/`.
  See [Writing documentation](documentation.md).
