---
title: "Create an extension"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

This tutorial creates an extension from Flet's template, runs its example app, and then wraps the
[flutter_spinkit](https://pub.dev/packages/flutter_spinkit) package to show an animated spinner with
a color and a size that Python sets.

You need the `flet` command (see [Installation](../getting-started/installation.md)) and
[uv](https://docs.astral.sh/uv/), which the template's example app uses. Building the app installs
Flutter if it's missing, and needs the build tools of your OS: see the
[prerequisites of `flet build`](../publish/index.md#prerequisites).

:::note
Flet already has a [`flet-spinkit`](../controls/spinkit/index.md) extension, whose Flutter package
has the same name as this tutorial's. Don't use both in one app.
:::

## Create the project

```bash
flet create --template extension --project-name flet-spinkit flet-spinkit
cd flet-spinkit
```

The project has a `FletSpinkit` control, which shows its `value` property in a Flutter `Text`
widget, and an example app in `examples/flet_spinkit_example` that uses it. [Extension
structure](structure.md) describes each file.

## Run the example app

The example app depends on the extension through a relative path, so it always uses your working
copy. Run it from its folder:

```bash
cd examples/flet_spinkit_example
```

<Tabs groupId="extension-run">
<TabItem value="build-run" label="flet build, then flet run">

Build a desktop client that includes the extension, then run the app with it:

```bash
uv run flet build macos   # or: windows, linux
uv run flet run
```

`flet run` finds the client in `build/<platform>` of the folder you run it from, and restarts the
app when you save its Python files.

</TabItem>
<TabItem value="debug" label="flet debug">

Build the app and run it in one step, on your desktop or on a device:

```bash
uv run flet debug macos   # or: windows, linux, web
uv run flet debug android -d <device-id>
```

`uv run flet debug --show-devices` lists the connected devices. Each run builds the app again,
with your latest Python and Dart code.

</TabItem>
</Tabs>

The first build takes several minutes. A window opens with the control's text:

<img src="/assets/extensions/example.png" className="screenshot-30" />

`uv run` installs the example's dependencies first, including your extension, which uv installs
from `../..` in editable mode.

### Change Python files

Python changes need no new build. Edit `src/main.py`, for example to change the colors and the
text:

```python title="src/main.py"
import flet as ft

from flet_spinkit import FletSpinkit


def main(page: ft.Page):
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    page.add(
        ft.Container(
            height=150,
            width=300,
            alignment=ft.Alignment.CENTER,
            bgcolor=ft.Colors.PINK_200,
            content=FletSpinkit(
                tooltip="My new PINK FletSpinkit Control tooltip",
                value="My new PINK FletSpinkit Flet Control",
            ),
        ),
    )


ft.run(main)
```

Save it: `flet run` restarts the app.

<img src="/assets/extensions/example-pink.png" className="screenshot-20" />

`flet run` and [`flet pack`](../publish/using-pyinstaller.md) without a build use the prebuilt
Flet client, which only includes the [built-in extensions](built-in-extensions.md): your controls
show as unknown controls there. Ship apps that use your extension with
[`flet build`](../cli/flet-build.md).

### Change Dart files

Changes to the Flutter package need a new build: run `uv run flet build macos` again (or
`flet debug`).

## Wrap a Flutter package

Now replace the `Text` widget with a spinner from `flutter_spinkit`.

**1. Add the dependency.** In `src/flutter/flet_spinkit/pubspec.yaml`, add `flutter_spinkit` under
`dependencies`:

```yaml title="src/flutter/flet_spinkit/pubspec.yaml"
dependencies:
  flet: ^1.0.0
  material_ui: ^1.6.0
  flutter:
    sdk: flutter

  flutter_spinkit: ^5.2.2
```

Keep the versions of `flet` and `material_ui` that the template wrote. With Flutter on your `PATH`,
`flutter pub add flutter_spinkit` in that folder does the same.

**2. Use the widget.** Replace `src/flutter/flet_spinkit/lib/src/flet_spinkit.dart` with:

```dart title="src/flutter/flet_spinkit/lib/src/flet_spinkit.dart"
import 'package:flet/flet.dart';
import 'package:flutter_spinkit/flutter_spinkit.dart';
import 'package:material_ui/material_ui.dart';

class FletSpinkitControl extends StatelessWidget {
  final Control control;

  const FletSpinkitControl({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    Widget spinner = SpinKitRotatingCircle(color: Colors.red, size: 100.0);

    return LayoutControl(control: control, child: spinner);
  }
}
```

[`LayoutControl`](controls.md#layout-controls) applies the properties every visual control has,
such as `width`, `opacity`, `tooltip` and the position in a `Stack`.

:::note
Flet's Dart code takes Material and Cupertino from the
[`material_ui`](https://pub.dev/packages/material_ui) and
[`cupertino_ui`](https://pub.dev/packages/cupertino_ui) packages, not from
`package:flutter/material.dart` and `package:flutter/cupertino.dart`, and so should your
extension. See
[Material and Cupertino now come from material_ui and cupertino_ui](../updates/breaking-changes/v1-1-0/material-ui-cupertino-ui.md).
:::

**3. Rebuild.** In `examples/flet_spinkit_example`, delete the previous build with
[`flet clean`](../cli/flet-clean.md), so that the new dependency is picked up, and build again:

```bash
uv run flet clean
uv run flet build macos
uv run flet run
```

<img src="/assets/extensions/spinkit1.gif" className="screenshot-30" />

## Add properties

The spinner's color and size are fixed in Dart. Make them properties that Python sets.

**1. Declare them in Python.** In `src/flet_spinkit/flet_spinkit.py`, replace the `value` field
with `color` and `size`:

```python title="src/flet_spinkit/flet_spinkit.py"
from typing import Optional

import flet as ft


@ft.control("FletSpinkit")
class FletSpinkit(ft.LayoutControl):
    """
    A rotating circle spinner.
    """

    color: Optional[ft.ColorValue] = None
    """
    The color of the circle.
    """

    size: ft.Number = 100.0
    """
    The size of the spinner, in virtual pixels.
    """
```

**2. Read them in Dart.** The Dart widget reads each property by its Python name:

```dart title="src/flutter/flet_spinkit/lib/src/flet_spinkit.dart"
  @override
  Widget build(BuildContext context) {
    Widget spinner = SpinKitRotatingCircle(
      color: control.getColor("color", context) ?? Colors.red,
      size: control.getDouble("size", 100.0)!,
    );

    return LayoutControl(control: control, child: spinner);
  }
```

A property that keeps its Python default isn't sent to Flutter, so the Dart code gives `size` the
same default, `100.0`. [Controls and properties](controls.md) lists the getters for each type.

**3. Use them in the app.** Properties of `LayoutControl`, such as `opacity`, `tooltip`, `top` and
`left`, work without any code of yours:

```python title="src/main.py"
import flet as ft

from flet_spinkit import FletSpinkit


def main(page: ft.Page):
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    page.add(
        ft.Stack(
            controls=[
                ft.Container(height=200, width=200, bgcolor=ft.Colors.BLUE_100),
                FletSpinkit(
                    color=ft.Colors.YELLOW,
                    size=150,
                    opacity=0.5,
                    tooltip="Spinkit tooltip",
                    top=0,
                    left=0,
                ),
            ]
        )
    )


ft.run(main)
```

Rebuild, since the Dart code changed, and run:

<img src="/assets/extensions/spinkit3.gif" className="screenshot-20" />

## Next steps

- [Extension structure](structure.md): what each file does, and the names that must match between
  Python, Dart and the package.
- [Events and methods](events-and-methods.md): send events and values from the widget to Python, and
  call Dart methods from Python.
- [Publish an extension](publishing.md), so that other apps can install it.
