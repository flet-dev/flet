---
title: "Extension structure"
---

An extension project, as `flet create --template extension --project-name flet-spinkit` creates it:

```
flet-spinkit/
├── pyproject.toml                 the Python package: name, dependencies, package data
├── README.md
├── mkdocs.yml                     documentation site (optional)
├── docs/
├── examples/
│   └── flet_spinkit_example/      an app that uses the extension
│       ├── pyproject.toml
│       └── src/main.py
└── src/
    ├── flet_spinkit/              Python package
    │   ├── __init__.py
    │   └── flet_spinkit.py        the FletSpinkit control
    └── flutter/
        └── flet_spinkit/          Flutter package
            ├── pubspec.yaml
            ├── flet-extension.toml
            └── lib/
                ├── flet_spinkit.dart    exports the Extension class
                └── src/
                    ├── extension.dart   maps control types to widgets
                    └── flet_spinkit.dart  the FletSpinkitControl widget
```

## Names that must match

Flet connects the Python and Dart parts by name, without checking them: a name that doesn't match
shows up only when the app runs, as an unknown control or a property that has no effect.

| Name | Python | Dart |
|------|--------|------|
| Control type | `@ft.control("FletSpinkit")` | `case "FletSpinkit":` in `Extension.createWidget` or `createService` |
| Property | the field `size` | `control.getDouble("size")` |
| Event | the field `on_change` | `control.triggerEvent("change", ...)` |
| Method | `self._invoke_method("start")` | `case "start":` in the method listener |

The Flutter package has names that must match too, because [`flet build`](../cli/flet-build.md)
generates the code that loads it:

- The folder under `src/flutter`, the `name` in `pubspec.yaml` and the library file in `lib/` have
  the same name, `flet_spinkit`. `flet build` imports `package:flet_spinkit/flet_spinkit.dart`.
- That library exports a class named `Extension`, which extends `FletExtension`. `flet build`
  creates it with `flet_spinkit.Extension()`.
- The name is a valid Dart package name (lowercase letters, digits and underscores), and differs
  from the Flutter packages of the app's other extensions.

### Control types are shared by every extension

The client asks each extension of the app in turn to render a control, and Flet's own controls
last. A type name is therefore global: two extensions with a `"Chart"` type conflict, and an
extension type named like a Flet control, such as `"Text"`, replaces that control in every app
that uses the extension. Start your type names with a prefix of your own, such as `"FletSpinkit"`
or `"SpinKitWave"`.

## The Python package

`src/flet_spinkit/` is an ordinary Python package. Its controls are dataclasses declared with
`@ft.control`, and `__init__.py` exports them:

```python title="src/flet_spinkit/__init__.py"
from flet_spinkit.flet_spinkit import FletSpinkit
```

Apps import them from there: `from flet_spinkit import FletSpinkit`.
[Controls and properties](controls.md) describes the classes.

## The Flutter package

`src/flutter/flet_spinkit/` is a Flutter package that depends on `flet`.

`lib/flet_spinkit.dart` exports the extension class:

```dart title="lib/flet_spinkit.dart"
library flet_spinkit;

export "src/extension.dart" show Extension;
```

`lib/src/extension.dart` creates a widget for each control type of the extension, and returns
`null` for the others:

```dart title="lib/src/extension.dart"
import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';

import 'flet_spinkit.dart';

class Extension extends FletExtension {
  @override
  Widget? createWidget(Key? key, Control control) {
    switch (control.type) {
      case "FletSpinkit":
        return FletSpinkitControl(control: control);
      default:
        return null;
    }
  }
}
```

`FletExtension` has other methods to override:

| Method | Use |
|--------|-----|
| `createWidget(key, control)` | Return the widget of a control type, or `null`. |
| `createService(control)` | Return the `FletService` of a service type, or `null`. See [Services](services.md). |
| `createBootScreen(name, options, status)` | Return a boot screen. See [Boot screens](boot-screens.md). |
| `wrapApp(context, child)` | Wrap every page of the app. See [App-wide widgets](app-wide-widgets.md). |
| `ensureInitialized()` | Run setup code once, when the app starts, before any control is created. |

`flet-extension.toml` holds the [build settings](build-settings.md) that apps need for the
package. The template's file only has comments.

## How the package ships

The Flutter package is part of the Python package's wheel. The template's `pyproject.toml`
includes every file of it as package data of the `flutter.flet_spinkit` package:

```toml title="pyproject.toml"
[tool.setuptools.package-data]
"flutter.flet_spinkit" = ["**/*"]
```

An installed extension therefore has a `flutter/flet_spinkit/` folder in `site-packages`. When
`flet build` installs an app's dependencies, it collects these folders, adds each one to the
client's `pubspec.yaml` as a path dependency, and creates its `Extension`. Nothing else
registers an extension: installing the Python package is enough.

If you list the files instead of `**/*`, include `pubspec.yaml`, `lib/**`, and any other folder
the package needs, such as `android/**` or `ios/**` for a plugin.

## The example app

`examples/flet_spinkit_example` is an app that depends on the extension, in its `pyproject.toml`:

```toml title="examples/flet_spinkit_example/pyproject.toml"
[project]
dependencies = [
    "flet-spinkit",
    "flet>=1.0.0",
]

[tool.flet.dev_packages]
flet-spinkit = "../.."

[tool.uv.sources]
flet-spinkit = { path = "../../", editable = true }
```

Two settings point at the extension's folder instead of PyPI:

- `[tool.uv.sources]` makes `uv run` install it in editable mode, so the app's Python always uses
  your current code.
- `[tool.flet.dev_packages]` makes `flet build` and `flet debug` install it from that folder into
  the app they build. A relative path is relative to the app's folder.

Other apps install the extension like any Python package: from PyPI once you
[publish it](publishing.md), or before that from git or a folder:

```toml
dependencies = [
  "flet-spinkit @ git+https://github.com/<your-account>/flet-spinkit.git",
  # or a folder: "flet-spinkit @ file:///absolute/path/to/flet-spinkit",
  "flet>=1.0.0",
]
```
