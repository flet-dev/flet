---
title: "Extension structure"
---

An extension project, as [`flet create --template extension --project-name flet-card-swiper`](../cli/flet-create.md) creates
it for the [tutorial](user-extensions.md):

```tree
flet-card-swiper/
├── pyproject.toml                    # the Python package (1)!
├── README.md
├── mkdocs.yml                        # documentation site (2)!
├── docs/
├── examples/
│   └── flet_card_swiper_example/     # an app that uses the extension
│       ├── pyproject.toml
│       └── src/main.py
└── src/
    ├── flet_card_swiper/             # Python package
    │   ├── __init__.py
    │   └── flet_card_swiper.py       # the CardSwiper control
    └── flutter/
        └── flet_card_swiper/         # Flutter package
            ├── pubspec.yaml
            ├── flet-extension.toml   # build settings (3)!
            └── lib/
                ├── flet_card_swiper.dart        # exports the Extension class
                └── src/
                    ├── extension.dart           # maps control types to widgets (4)!
                    └── flet_card_swiper.dart    # the CardSwiperControl widget
```

1. The name, the dependencies, and the package data that puts the Flutter package in the
   wheel. See [How the package ships](#how-the-package-ships).
2. A starter site, with `docs/`, that MkDocs builds from the docstrings of the controls. See
   [Documentation](publishing.md#documentation).
3. Settings that apps need to build with the package, such as Gradle options. The template's
   file only has comments. See [Build settings](build-settings.md).
4. Creates the widget of each control type, and returns `null` for the others. See
   [The Flutter package](#the-flutter-package).

The tutorial's [finished project](https://github.com/flet-dev/flet/tree/main/sdk/python/examples/extend/flet-card-swiper) has these files, with the code that the tutorial adds.

## Names that must match

Flet connects the Python and Dart parts by name, without checking them: a name that doesn't match
shows up only when the app runs, as an unknown control or a property that has no effect.

| Name | Python | Dart |
|------|--------|------|
| Control type | `@ft.control("CardSwiper")` | `case "CardSwiper":` in [`Extension.createWidget`](https://pub.dev/documentation/flet/latest/flet/FletExtension/createWidget.html) or [`createService`](https://pub.dev/documentation/flet/latest/flet/FletExtension/createService.html) |
| Property | the field `visible_cards` | [`control.getInt("visible_cards")`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getInt.html) |
| Event | the field `on_swipe` | [`control.triggerEvent("swipe", ...)`](https://pub.dev/documentation/flet/latest/flet/Control/triggerEvent.html) |
| Method | `self._invoke_method("swipe")` | `case "swipe":` in the method listener |

The Flutter package has names that must match too, because [`flet build`](../cli/flet-build.md)
generates the code that loads it:

- The folder under `src/flutter`, the `name` in `pubspec.yaml` and the library file in `lib/` have
  the same name, `flet_card_swiper`. `flet build` imports
  `package:flet_card_swiper/flet_card_swiper.dart`.
- That library exports a class named `Extension`, which extends [`FletExtension`](https://pub.dev/documentation/flet/latest/flet/FletExtension-class.html). `flet build`
  creates it with `flet_card_swiper.Extension()`.
- The name is a valid Dart package name (lowercase letters, digits and underscores), and differs
  from the Flutter packages of the app's other extensions.

### Control types are shared by every extension

The client asks each extension of the app in turn to render a control, and Flet's own controls
last. A type name is therefore global: two extensions with a `"Chart"` type conflict, and an
extension type named like a Flet control, such as `"Text"`, replaces that control in every app
that uses the extension. Give your controls names that Flet doesn't use, and specific enough
that other extensions are unlikely to use them: `"CardSwiper"` rather than `"Swiper"`.

`flet create` names the template's control after the project, in CamelCase and without the
`flet-` prefix: `flet-card-swiper` gives `CardSwiper`, used as the class name and the type. When
the rest doesn't start with a letter, or gives `None`, `True` or `False`, the prefix stays, so the
class name is valid: `flet-3d-viewer` gives `Flet3dViewer`. Check the name it gives: `flet-text` gives the type
`"Text"`, which replaces Flet's `Text`. Change the type in `@ft.control(...)` and in the Dart
`case` to one Flet doesn't use, such as `"FletText"`. The class name can stay.

## The Python package

`src/flet_card_swiper/` is an ordinary Python package. Its controls are dataclasses declared
with [`@ft.control`][flet.control], and `__init__.py` exports them:

```python title="src/flet_card_swiper/__init__.py"
from flet_card_swiper.flet_card_swiper import CardSwiper
```

Apps import them from there: `from flet_card_swiper import CardSwiper`.
[Controls and properties](controls.md) describes the classes.

## The Flutter package

`src/flutter/flet_card_swiper/` is a Flutter package that depends on `flet`.

`lib/flet_card_swiper.dart` exports the extension class:

```dart title="lib/flet_card_swiper.dart"
library flet_card_swiper;

export "src/extension.dart" show Extension;
```

`lib/src/extension.dart` creates a widget for each control type of the extension, and returns
`null` for the others:

```dart title="lib/src/extension.dart"
import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';

import 'flet_card_swiper.dart';

class Extension extends FletExtension {
  @override
  Widget? createWidget(Key? key, Control control) {
    switch (control.type) {
      case "CardSwiper":
        return CardSwiperControl(control: control);
      default:
        return null;
    }
  }
}
```

`FletExtension` has other methods to override:

| Method | Use |
|--------|-----|
| [`createWidget(key, control)`](https://pub.dev/documentation/flet/latest/flet/FletExtension/createWidget.html) | Return the widget of a control type, or `null`. |
| [`createService(control)`](https://pub.dev/documentation/flet/latest/flet/FletExtension/createService.html) | Return the [`FletService`](https://pub.dev/documentation/flet/latest/flet/FletService-class.html) of a service type, or `null`. See [Services](services.md). |
| [`createBootScreen(name, options, status)`](https://pub.dev/documentation/flet/latest/flet/FletExtension/createBootScreen.html) | Return a boot screen. See [Boot screens](boot-screens.md). |
| [`wrapApp(context, child)`](https://pub.dev/documentation/flet/latest/flet/FletExtension/wrapApp.html) | Wrap every page of the app. See [App-wide widgets](app-wide-widgets.md). |
| [`ensureInitialized()`](https://pub.dev/documentation/flet/latest/flet/FletExtension/ensureInitialized.html) | Run setup code once, when the app starts, before any control is created. |

`flet-extension.toml` holds the [build settings](build-settings.md) that apps need for the
package. The template's file only has comments.

## How the package ships

The Flutter package is part of the Python package's wheel. The template's `pyproject.toml`
includes every file of it as package data of the `flutter.flet_card_swiper` package:

```toml title="pyproject.toml"
[tool.setuptools.package-data]
"flutter.flet_card_swiper" = ["**/*"]
```

An installed extension therefore has a `flutter/flet_card_swiper/` folder in `site-packages`. When
`flet build` installs an app's dependencies, it collects these folders, adds each one to the
client's `pubspec.yaml` as a path dependency, and creates its `Extension`. Nothing else
registers an extension: installing the Python package is enough.

If you list the files instead of `**/*`, include `pubspec.yaml`, `lib/**`, and any other folder
the package needs, such as `android/**` or `ios/**` for a plugin.

## The example app

`examples/flet_card_swiper_example` is an app that depends on the extension, in its
`pyproject.toml`:

```toml title="examples/flet_card_swiper_example/pyproject.toml"
[project]
dependencies = [
    "flet-card-swiper",
    "flet>=1.0.0",
]

[tool.flet.dev_packages]
flet-card-swiper = "../.."

[tool.uv.sources]
flet-card-swiper = { path = "../../", editable = true }
```

Two settings point at the extension's folder instead of PyPI:

- [`[tool.uv.sources]`](https://docs.astral.sh/uv/concepts/projects/dependencies/#dependency-sources) makes `uv run` install it in editable mode, so the app's Python always uses
  your current code.
- [`[tool.flet.dev_packages]`](../publish/index.md#app-dependencies) makes `flet build` and [`flet debug`](../cli/flet-debug.md) install it from that folder into
  the app they build. A relative path is relative to the app's folder.

Other apps install the extension like any Python package: from PyPI once you
[publish it](publishing.md), or before that from git or a folder:

```toml
dependencies = [
  "flet-card-swiper @ git+https://github.com/<your-account>/flet-card-swiper.git",
  # or a folder: "flet-card-swiper @ file:///absolute/path/to/flet-card-swiper",
  "flet>=1.0.0",
]
```
