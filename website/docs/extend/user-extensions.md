---
title: "Creating an Extension"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

While [Flet controls](/docs/controls) leverage many built-in [Flutter widgets](https://docs.flutter.dev/ui/widgets) to enable the creation of complex applications, not all Flutter widgets or third-party packages can be directly supported by the Flet team or included in the core Flet framework. At the same time, the Flutter ecosystem is vast and offers developers a wide range of possibilities to extend functionality beyond the core.

To address this, the Flet framework provides an extensibility mechanism. This allows you to incorporate widgets and APIs from your own custom Flutter packages or [third-party libraries](https://pub.dev/packages?sort=popularity) directly into your Flet application.

In this guide, you will learn how to create Flet extension from template and then customize it to integrate 3rd-party Flutter package into your Flet app.

### Prerequisites

To integrate custom Flutter package into Flet you need to have basic understanding of how to create Flutter apps and packages in Dart language and have Flutter development environment configured. See [Flutter Getting Started](https://docs.flutter.dev/get-started/install) for more information about Flutter and Dart.

## Create Flet extension from template

Flet now makes it easy to create and build projects with your custom controls based on Flutter widgets or Flutter 3rd-party packages. In the example below, we will be creating a custom Flet extension based on the [flutter_spinkit](https://pub.dev/packages/flutter_spinkit) package.

**Step 1.** Create new virtual environment and [install Flet](../getting-started/installation.md) there.

**Step 2.** Create new extension project from template.

```
flet create --template extension --project-name flet-spinkit
```

A project with new FletSpinkit control will be created. The control is just a Flutter Text widget with a `value` property, which we will customize later.

**Step 3.** Build example app.

Flet project created from extension template has `examples/flet_spinkit_example` folder with the example app.

When in the folder where your `pyproject.toml` for the app is (`examples/flet_spinkit_example`), run `flet build` command, for example, for macos:

```
flet build macos -v
```

Open the app and see the new custom Flet Control:

```
open build/macos/flet-spinkit-example.app
```

<img src="/assets/extensions/example.png" className="screenshot-30" />

#### Change Python files

Once the project was built for desktop once, you can make changes to your python files and run it without rebuilding.

:::note
`flet run` uses the app built in `build/<platform>` under the folder you run it
from, so run it from the project's folder. Without a build, `flet run` and
[`flet pack`](../publish/using-pyinstaller.md) use the prebuilt Flet client,
which only includes the [built-in extensions](built-in-extensions.md): your
extension's controls show as unknown controls there. Ship apps that use it with
[`flet build`](../cli/flet-build.md).
:::

First, if you are not using uv, install dependencies from pyproject.toml:

```
pip install .
```
or
```
poetry install
```

Now you can make changes to your example app main.py:

```python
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

and run:

```
flet run
```

<img src="/assets/extensions/example-pink.png" className="screenshot-20" />

#### Change Flutter package

When you make any changes to your flutter package, you need to rebuild:

```
flet build macos -v
```

If you need to debug, run this command:

```
build/macos/flet-spinkit-example.app/Contents/MacOS/flet-spinkit-example --debug
```

## Integrate 3rd-party Flutter package

Let's integrate [flutter_spinkit](https://pub.dev/packages/flutter_spinkit) package into our Flet app.

**Step 1.** Add dependency

Go to `src/flutter/flet_spinkit` folder and run this command to add dependency to `flutter_spinkit` to `pubspec.yaml`:

```
flutter pub add flutter_spinkit
```

Read more information about using Flutter packages [here](https://docs.flutter.dev/packages-and-plugins/using-packages).

**Step 2.** Modify `dart` file

In the `src/flutter/flet_spinkit/lib/src/flet_spinkit.dart` file, add import statement and replace Text widget with `SpinKitRotatingCircle` widget:

:::note
Flet's Dart code takes Material and Cupertino from the
[`material_ui`](https://pub.dev/packages/material_ui) and
[`cupertino_ui`](https://pub.dev/packages/cupertino_ui) packages, not from
`package:flutter/material.dart` and `package:flutter/cupertino.dart`, and so
should your extension. See
[Material and Cupertino now come from material_ui and cupertino_ui](../updates/breaking-changes/v1-1-0/material-ui-cupertino-ui.md).
:::

```dart
import 'package:flet/flet.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_spinkit/flutter_spinkit.dart';

class FletSpinkitControl extends StatelessWidget {
  final Control control;

  const FletSpinkitControl({
    super.key,
    required this.control,
  });

  @override
  Widget build(BuildContext context) {
    Widget myControl = SpinKitRotatingCircle(color: Colors.red, size: 100.0);

    return LayoutControl(control: control, child: myControl);
  }
}
```

**Step 3.** Rebuild example app

Go to `examples/flet_spinkit_example`, delete the previous build with [`flet clean`](../cli/flet-clean.md) and rebuild your app:

```
flet clean
flet build macos -v
```

**Step 4.** Run your app

<img src="/assets/extensions/spinkit1.gif" className="screenshot-30" />

## Flet extension structure

After creating new Flet project from extension template, you will see the following folder structure:

```
├── LICENSE
├── mkdocs.yml
├── README.md
├── docs
│   ├── index.md
│   └── FletSpinkit.md
├── examples
│   └── flet_spinkit_example
│       ├── README.md
│       ├── pyproject.toml
│       └── src
│           └── main.py
├── pyproject.toml
└── src
    ├── flet_spinkit
    │   ├── __init__.py
    │   └── flet_spinkit.py
    └── flutter
        └── flet_spinkit
            ├── lib
            │   ├── flet_spinkit.dart
            │   └── src
            │       ├── extension.dart
            │       └── flet_spinkit.dart
            ├── flet-extension.toml
            └── pubspec.yaml
```

Flet extension consists of:
* **package**, located in `src` folder
* **example app**, located in `examples/flet_spinkit_example` folder
* **docs**, located in `docs` folder

### Package

Package is the component that will be used in your app. It consists of two parts: Python and Flutter.

#### Python

##### flet_spinkit.py

Defines the Python-side Flet control. `FletSpinkit` is registered with `@ft.control("FletSpinkit")` and inherits from `ft.LayoutControl`, which ties it to the Flutter `Control.type` handled in the extension. The class currently includes a value: str property and a placeholder docstring.

#### Flutter

##### pubspec.yaml

Flutter package manifest for the extension. Declares SDK constraints and dependencies. Notable deps:

* `flet` for Flet extension APIs
* `flutter_spinkit` for the spinner widgets used by the control

##### flet-extension.toml

[Build settings](#build-settings) that `flet build` applies to apps using the
extension. The template's file only contains comments, so it applies nothing.

##### flet_spinkit.dart

Library entrypoint. Exports the public `Extension` class from `extension.dart`.

##### src/extension.dart

Registers the extension with Flet. `Extension.createWidget` maps `Control.type` to the Flutter widget; currently maps "FletSpinkit" to FletSpinkitControl.

##### src/flet_spinkit.dart

Flutter wrapper widget for the control. `FletSpinkitControl` builds a `SpinKitRotatingCircle` and wraps it with `LayoutControl` so layout/state from the Python control are applied.

### Example app

##### src/main.py

Python program that uses Flet Python control.

##### pyproject.toml

Here you specify dependency to your package, which can be:

* **Path dependency**

Absolute path to your Flet extension folder, for example:

```
dependencies = [
  "flet-spinkit @ file:///Users/user-name/projects/flet-spinkit",
  "flet>=1.0.0",
]
```

* **Git dependency**

Link to git repository, for example:

```
dependencies = [
  "flet-spinkit @ git+https://github.com/flet-dev/flet-spinkit.git",
  "flet>=1.0.0",
]
```

* **PyPi dependency**

Name of the package published on pypi.org, for example:

```
dependencies = [
  "flet-ads",
  "flet>=1.0.0",
]
```

### Docs

If you are planning to share your extension with community, you can easily generate documentation from your source code using [mkdocs](https://www.mkdocs.org/).

Flet extension comes with a `docs` folder containing initial files for your documentation and a `mkdocs.yml` file at the project root.

From the folder that contains `mkdocs.yml`, run the following command to see how your docs look locally:

```
mkdocs serve
```

Open http://127.0.0.1:8000 in your browser:

<img src="/assets/extensions/mkdocs.png" className="screenshot-50" />

Once your documentation is ready, if your package is hosted on GitHub, your can run the following command to host your documentation on GitHub pages:

```
mkdocs gh-deploy
```

You may find [this guide](https://realpython.com/python-project-documentation-with-mkdocs/#step-5-build-your-documentation-with-mkdocs) helpful to get started with mkdocs.

## Customize properties

In the example above, Spinkit control creates a hardcoded Flutter widget. Now let's customize its properties.

### Common properties

Generally, there are three types of controls in Flet:

1. Visual controls that are added to the app/page surface, such as FletSpinkit.

2. Dialog and other popup controls (dialogs, pickers, panels, etc.) that are opened from the page (for example, `page.show_dialog(dlg)`).

3. Services (Clipboard, Battery, Audio, etc.) that are created as standalone instances and automatically registered with the page.

When creating a visual control that should participate in layout (size, position, transforms, margin, etc.), define a dataclass-based control annotated with `@ft.control("control_name")` and inherit from [`LayoutControl`](../controls/layoutcontrol.md). In its Dart counterpart (`src/flet_spinkit.dart`), wrap your Flutter widget with `LayoutControl(...)`.

When creating a dialog or other popup control (opened with `page.show_dialog(...)`), define a dataclass-based control annotated with `@ft.control("control_name")` and inherit from [`DialogControl`](../controls/dialogcontrol.md). In its Dart counterpart, show the dialog/popup (for example, `showDialog` or `showModalBottomSheet`) and return a placeholder widget like `SizedBox.shrink()` instead of wrapping with `LayoutControl(...)` or `BaseControl(...)`. When the popup closes with a result, send the value and trigger `change` before you send `open=False` and trigger `dismiss`: Python ignores a closed dialog's `change`. See [dialogs that report a pick](../updates/breaking-changes/v1-2-0/client-writable-properties.md#migration-guide).

When creating a service control (Clipboard, Battery, Audio, etc.), define a dataclass-based control annotated with `@ft.control("control_name")` and inherit from [`Service`](../controls/service.md). In its Dart counterpart, implement `FletService` and register it via `FletExtension.createService` (no widget wrapper).

You can use all `LayoutControl`, `DialogControl`, and `Service` properties inherited by your dataclass-based control without re-declaring them as fields (unless you want to override defaults or metadata).

If you have created your extension project from Flet extension template, your Python Control is already inherited from `LayoutControl` and you can use its properties in your example app:

```python
import flet as ft

from flet_spinkit import FletSpinkit

def main(page: ft.Page):
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    page.add(
        ft.Stack(
            [
                ft.Container(height=200, width=200, bgcolor=ft.Colors.BLUE_100),
                FletSpinkit(
                    value="FletSpinkit",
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

<img src="/assets/extensions/spinkit2.gif" className="screenshot-30" />

### Control-specific properties

Now that you have taken full advantage of the properties Flet `LayoutControl` offer, let's define the properties that are specific to the new Control you are building.

In the FletSpinkit example, let's define its `color` and `size`.

In Python class, define new `color` and `size` properties:

```python
from typing import Optional

import flet as ft

@ft.control("FletSpinkit")
class FletSpinkit(ft.LayoutControl):
    """
    FletSpinkit Control description.
    """

    color: Optional[ft.ColorValue] = None
    size: float = 100.00
```

In `src/flet_spinkit.dart` file, use helper methods `getColor` and `getDouble` to access color and size values:

```dart
import 'package:flet/flet.dart';
import 'package:material_ui/material_ui.dart';
import 'package:flutter_spinkit/flutter_spinkit.dart';

class FletSpinkitControl extends StatelessWidget {
  final Control control;

  const FletSpinkitControl({
    super.key,
    required this.control,
  });

  @override
  Widget build(BuildContext context) {
    Widget myControl = SpinKitRotatingCircle(
      color: control.getColor("color", context),
      size: control.getDouble("size") ?? 100.0,
    );

    return LayoutControl(control: control, child: myControl);
  }
}
```

Use `color` and `size` properties in your app:

```python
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

Rebuild and run:

<img src="/assets/extensions/spinkit3.gif" className="screenshot-20" />

:::warning[Important: Default values must match on both sides]

Properties with default values on the Python side are **not sent to Flutter** when the user hasn't changed them from the default. This means your Dart code **must provide the same default value** for every property that has one in Python.

For example, if your Python control declares:

```python
size: float = 100.0
animate: bool = True
```

Then your Dart code **must** use matching defaults:

```dart
// Correct - defaults match Python
final size = control.getDouble("size", 100.0)!;
final animate = control.getBool("animate", true)!;

// Wrong - no default, will be null when user doesn't set the property
final size = control.getDouble("size");      // returns null!
final animate = control.getBool("animate");  // returns null!
```

This also applies to `@ft.value` types parsed with helper functions. If a value type field has a default, the corresponding `parseDouble()`, `parseBool()`, `parseDuration()`, etc. call on the Dart side must provide the same default.

Common pitfalls:

- **Missing defaults**: `control.getDouble("prop")` instead of `control.getDouble("prop", 0.0)!`
- **Mismatched defaults**: Python has `True` but Dart defaults to `false`
- **Unit mismatches**: Python uses `Duration(milliseconds=150)` but Dart uses `Duration(microseconds: 150)`
- **Empty collections**: `field(default_factory=list)` means an empty list won't be sent; Dart must handle null with `?? const []`

:::

You can find source code for this example [here](https://github.com/flet-dev/flet-spinkit).

### Sending values to Python

When a user changes something in the widget, send the new value to the Python control
with `updateProperties()`, then call `triggerEvent()` to run the `on_*` handler:

```dart
widget.control.updateProperties({"stars": stars});
widget.control.triggerEvent("change", stars);
```

Mark each field the Dart code sends with [`ClientPolicy.WRITABLE`][flet.ClientPolicy.WRITABLE], as in
`Annotated[..., ft.ClientPolicy.WRITABLE]`. Add [`ClientPolicy.ENABLED_ONLY`][flet.ClientPolicy.ENABLED_ONLY] to each field or handler that the
widget updates or calls only while enabled. If the control has a `read_only` field, add
[`ClientPolicy.EDITABLE_ONLY`][flet.ClientPolicy.EDITABLE_ONLY] to the fields and handlers the widget doesn't update or call while read-only.

```python
from typing import Annotated, Optional

import flet as ft


@ft.control("Rating")
class Rating(ft.LayoutControl):
    stars: Annotated[int, ft.ClientPolicy.WRITABLE, ft.ClientPolicy.ENABLED_ONLY] = 0
    on_change: Annotated[
        Optional[ft.ControlEventHandler["Rating"]], ft.ClientPolicy.ENABLED_ONLY
    ] = None
```

For events that only Python dispatches, mark the `on_*` handler with
[`ClientPolicy.SERVER_ONLY_EVENT`][flet.ClientPolicy.SERVER_ONLY_EVENT]. For a `bool` field the widget only ever sets to `False`, such as an `open` the user
can close but not open, add [`ClientPolicy.CLOSE_ONLY`][flet.ClientPolicy.CLOSE_ONLY]. Subclasses inherit these restrictions.
[`ClientPolicy`][flet.ClientPolicy] describes each marker.

Python ignores any other property it receives, because a client can send anything. Treat
a marked field as user input in the same way as the data of an event: it can hold any
value, not only the ones the widget produces.

## Dedicated data channels

Property updates and method calls between Python and Dart go over Flet's MsgPack-framed control protocol. That works well for widget state and small events but caps at ~1 GB/s with several allocations per frame. For widgets that need to move **bulk binary data** — image frames, audio buffers, file blobs, ML inference tensors — Flet provides **dedicated `DataChannel`s** that bypass MsgPack entirely and reach memory-bandwidth-class throughput on every supported platform.

Examples of widgets that benefit:

- A chart receiving a stream of bitmaps from Python (1080p RGBA at 60 fps ≈ 480 MB/s — far above what the control protocol can sustain)
- A camera widget pushing frames Dart → Python for ML inference
- A microphone widget streaming PCM samples to a Python DSP pipeline

For sub-KB widget state, you don't need this — the regular property protocol is faster end-to-end at that size. Reach for `DataChannel` when payloads start at a few KB and especially when they stream at high rates.

### How it works

Allocation lives on the **Dart side**: the widget calls `FletBackend.of(context).openDataChannel()` in `initState`, then **fires a control event named `data_channel_open`** carrying `{channel_name, channel_id}`. The Python side declares an `on_data_channel_open` handler, retrieves the matching channel via `Control.get_data_channel(channel_id)`, and starts sending/receiving bytes.

Transport is chosen per deployment mode automatically — dedicated `PythonBridge` per channel in embedded native (`flet build` for desktop/mobile), raw-byte frames muxed over `postMessage` with Transferable ArrayBuffer in Pyodide, muxed over the protocol socket in `flet run` dev mode, muxed over WebSocket with a Python server. **Widget code is identical across all modes.**

### Python-side API

```python
from typing import Callable, Optional

import flet as ft


@ft.control("MyImageChart")
class MyImageChart(ft.LayoutControl):
    on_data_channel_open: Optional[ft.EventHandler[ft.DataChannelOpenEvent]] = None

    def init(self) -> None:
        # `init` is the @ft.control post-construct hook (runs before `did_mount`).
        # Wire up the channel-capture handler here.
        self._frames: Optional[ft.DataChannel] = None
        if self.on_data_channel_open is None:
            self.on_data_channel_open = self._capture_channel

    def _capture_channel(self, e: ft.DataChannelOpenEvent) -> None:
        # `e.channel_name` is the label the Dart side put in the event
        # payload — dispatch on it when a widget opens multiple channels.
        # Single-channel widgets can ignore it.
        self._frames = self.get_data_channel(e.channel_id)
        # Optional: subscribe to bytes flowing Dart → Python.
        self._frames.on_bytes(self._on_frame_from_dart)

    def will_unmount(self) -> None:
        if self._frames is not None:
            self._frames.close()
        super().will_unmount()

    def push_frame(self, rgba_bytes: bytes) -> None:
        """Python → Dart — fire-and-forget byte send."""
        if self._frames is not None:
            self._frames.send(rgba_bytes)

    def _on_frame_from_dart(self, payload: bytes) -> None:
        # Called from the transport's delivery thread (under the GIL in
        # embedded native mode). Push to a `queue.Queue` and let a worker
        # drain — don't do heavy CPU work here, it'll starve the transport.
        ...
```

`ft.DataChannel` is an abstract class — instances come back from `Control.get_data_channel(channel_id)`. Its surface:

- `send(payload: bytes)` — Python → Dart, fire-and-forget
- `on_bytes(callback: Callable[[bytes], None] | None)` — register a handler for bytes pushed from Dart; pass `None` to clear
- `close()` — release the channel (idempotent). It isn't closed automatically when the control unmounts, so close it in the control's `will_unmount()`

The `ft.DataChannelOpenEvent` fields are `channel_name: str` and `channel_id: int`. The field is `channel_name`, not `name`, because `name` is reserved on the base `Event` class for the event's own name (`"data_channel_open"`).

### Dart-side API

```dart
import 'package:flet/flet.dart';

class MyImageChartState extends State<MyImageChartWidget> {
  late final DataChannel _frames;
  StreamSubscription<Uint8List>? _sub;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (_sub != null) return;  // initialise lazily, once
    _frames = FletBackend.of(context).openDataChannel();
    _sub = _frames.messages.listen(_onFrameFromPython);
    // Tell Python about the channel via a regular control event.
    widget.control.triggerEvent("data_channel_open", {
      "channel_name": "frames",
      "channel_id": _frames.id,
    });
  }

  void _onFrameFromPython(Uint8List bytes) {
    // hand to a Texture, dart:ui.Image.fromPixels, etc.
  }

  void _pushFrameToPython(Uint8List bytes) {
    _frames.send(bytes);
  }

  @override
  void dispose() {
    _sub?.cancel();
    _frames.close();
    super.dispose();
  }
}
```

`DataChannel` Dart-side surface:

- `int get id` — the channel identifier that goes into the `data_channel_open` event payload
- `Stream<Uint8List> get messages` — bytes pushed from Python
- `bool send(Uint8List bytes)` — Dart → Python, fire-and-forget
- `void close()` — release the channel (idempotent)

`FletBackend.of(context)` doesn't subscribe the widget to changes, so the channel can be allocated in `initState` or, as above, in `didChangeDependencies` guarded to run once.

Neither side imports `serious_python` or `dart_bridge`. The DataChannel API surface lives entirely in `package:flet` / `flet`, so your extension's dependencies stay the same.

### Multiple channels per widget

A control can open as many channels as it needs — each `openDataChannel()` call mints a unique id. Disambiguate them by `channel_name` in the event:

```dart
// Dart — open two channels, label each
_frames = FletBackend.of(context).openDataChannel();
_audio  = FletBackend.of(context).openDataChannel();
widget.control.triggerEvent("data_channel_open", {
  "channel_name": "frames",
  "channel_id": _frames.id,
});
widget.control.triggerEvent("data_channel_open", {
  "channel_name": "audio",
  "channel_id": _audio.id,
});
```

```python
# Python — dispatch on channel_name
def _on_data_channel_open(self, e: ft.DataChannelOpenEvent) -> None:
    match e.channel_name:
        case "frames":
            self._frames = self.get_data_channel(e.channel_id)
        case "audio":
            self._audio = self.get_data_channel(e.channel_id)
```

### Threading + backpressure

The `on_bytes` handler runs **synchronously under the GIL** on whatever OS thread the transport delivered from. For anything CPU-heavy (PNG decode, ML inference) push the payload onto a `queue.Queue` or `asyncio.Queue` and let a worker drain — blocking the delivery thread will starve the transport.

The receiving side's queue is **unbounded by default**. If a producer outpaces the consumer (camera frames into a slow decoder, matplotlib rotation into Flutter paint), memory grows. For media-streaming widgets, implement backpressure or a drop-old policy on the producer side. A reference example is [`MatplotlibChartCanvas`](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-charts/src/flet_charts/matplotlib_chart_canvas.py) — it uses a 1-byte ack frame from Dart so the producer waits per-frame, mirroring matplotlib WebAgg's `waiting` flag pattern.

### See also

- **First-party reference widget**: `MatplotlibChartCanvas` — a complete migration from `_invoke_method` PNG dispatch to a 1-byte-opcode data channel, including backpressure ack and the GPU / CPU rendering strategies. [Python](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-charts/src/flet_charts/matplotlib_chart_canvas.py) · [Dart](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-charts/src/flutter/flet_charts/lib/src/matplotlib_chart_canvas.dart)
- **Full design / performance notes** (wire format, cross-mode operation, concurrency model, empirical numbers): [`dedicated-data-channels.md`](https://github.com/flet-dev/serious-python/blob/main/docs/dedicated-data-channels.md) in `flet-dev/serious-python`.
- **Wire-format protocol upgrade** for anyone implementing a custom Flet backend or sidecar: [Flet protocol framing upgraded for DataChannel support](/docs/updates/breaking-changes/v0-86-0/data-channel-protocol-upgrade).

## Build settings

Some Flutter packages need settings that only the app can make, such as Gradle
options in the Android app module. Instead of asking every app to add them to its
`pyproject.toml`, an extension declares them in a `flet-extension.toml` file, and
[`flet build`](../cli/flet-build.md) applies them to each app that installs the
extension.

Prefer what Flutter applies on its own when it can. When the Flutter package is
an Android plugin, receivers, services and permissions in its
`android/src/main/AndroidManifest.xml` are merged into the app's manifest by
every build, without `flet-extension.toml`. The extension template's Flutter
package is not a plugin; Flutter merges nothing from it until `pubspec.yaml`
declares one:

```yaml title="pubspec.yaml"
flutter:
  plugin:
    platforms:
      android:
        package: dev.flet.flet_spinkit
        pluginClass: FletSpinkitPlugin
```

The plugin also needs an `android/` project with that plugin class. See the
[`android/` folder](https://github.com/flet-dev/flet/tree/main/sdk/python/packages/flet-notifications/src/flutter/flet_notifications/android)
of `flet-notifications` for a minimal one, whose class does nothing, and add
`android/**` to the package's `package-data` if its entry lists files.

### Settings

The file uses the keys of the app's `[tool.flet]` table,
without the `tool.flet` prefix. It supports these settings:

| Setting | App setting |
| --- | --- |
| `[android.compile_options]` | [Java compile options](../publish/android.md#java-compile-options) |
| `[android].gradle_dependencies` | [Gradle dependencies](../publish/android.md#gradle-dependencies) |

For example, an extension whose Flutter package requires core library
desugaring:

```toml title="flet-extension.toml"
[android]
gradle_dependencies = 'coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")'

[android.compile_options]
isCoreLibraryDesugaringEnabled = "true"
```

`flet build` lists the settings each extension applies. It ignores other keys,
with a warning, and fails when the file has a `[tool]` table.

### Combining with app settings

Extension settings are defaults; the app's own settings take precedence:

* Compile options are merged, and the app's value of an option wins. Two
  extensions setting an option to different values is a conflict, which fails
  the build. The app resolves it by setting that option itself.
* Gradle dependencies of extensions are placed before the app's. Each is added
  once, and is left out when the app's declarations already contain it.

### Packaging

Put the file in the Flutter package, next to its `pubspec.yaml`, and include it
in the package's `package-data` entry, so it ships with the rest of the Flutter
package. The extension template does both: its `["**/*"]` entry includes every
file of the Flutter package.

```toml title="pyproject.toml"
[tool.setuptools.package-data]
"flutter.flet_spinkit" = [
    "lib/**",
    "pubspec.yaml",
    "flet-extension.toml",
]
```

`flet build` finds the file through the `RECORD` of the installed distribution,
so other places in the wheel work too, as long as the file is inside one of its
packages. For example, to keep it next to `pyproject.toml`, have the build
backend place it inside a package of the wheel:

<Tabs groupId="build-backend">
<TabItem value="hatchling" label="hatchling">
```toml title="pyproject.toml"
[tool.hatch.build.targets.wheel.force-include]
"flet-extension.toml" = "flet_spinkit/flet-extension.toml"
```
</TabItem>
<TabItem value="setuptools" label="setuptools">
Setuptools only packs files from inside a package, so add a symbolic link there
that points to the file, and list the link in `package-data`. The wheel contains
the file itself.

```bash
ln -s ../../../flet-extension.toml src/flutter/flet_spinkit/flet-extension.toml
```

On Windows, Git checks out symbolic links as plain text files unless they are
enabled, so build the wheel where they are.
</TabItem>
</Tabs>

Setuptools' `data-files` does not work: it installs the file outside the
extension's packages, and `flet build` warns that the settings were not applied.

A distribution can contain one `flet-extension.toml`. Its settings are not
applied when an app's
[cleanup settings](../publish/index.md#compilation-and-cleanup) remove the file
or the package's `.dist-info` metadata. `flet build` warns about a removed file,
and about removed metadata of a package with a Flutter package. Without its
metadata, a package without one can't be identified, so keep `.dist-info`
directories when using extensions.

## Boot screen

An extension can provide a custom **boot screen** — the screen shown while your
packaged app is starting, before the first page appears (see
[Boot screen](../publish/index.md#boot-screen) in the publishing guide for the
end-user/configuration side). This lets you fully brand the launch experience,
including custom layouts and animations, instead of using the built-in `flet`
screen.

### The `createBootScreen` hook

Override `createBootScreen` on your `FletExtension` (in `src/extension.dart`). A
single extension can serve multiple named screens:

```dart
import 'package:flet/flet.dart';
import 'package:material_ui/material_ui.dart';

import 'my_boot_screen.dart';

class Extension extends FletExtension {
  @override
  Widget? createBootScreen(String name, Map<String, dynamic> options,
      ValueListenable<BootStatus> status) {
    switch (name) {
      case "my_screen":
        return MyBootScreen(options: options, status: status);
      default:
        return null; // not handled — Flet tries the next extension, then the built-in "flet" screen
    }
  }
}
```

The hook receives:

- **`name`** — the configured screen name (from `[tool.flet.boot_screen].name`).
  Return `null` for names you don't handle.
- **`options`** — the `[tool.flet.boot_screen.<name>]` table from `pyproject.toml`
  as a `Map<String, dynamic>`. Put whatever options your screen needs there.
- **`status`** — a `ValueListenable<BootStatus>` that reports the current boot
  state. Watch it with a `ValueListenableBuilder` to update the UI live.

`BootStatus` carries:

| Field | Type | Description |
|-------|------|-------------|
| `stage` | `BootStage` | `BootStage.preparing` (unpacking the app bundle — Android only) or `BootStage.startingUp` (Python runtime + app starting). |
| `error` | `String?` | Non-null when startup failed; the message is ready for display. |

### Example widget

```dart
import 'package:flet/flet.dart';
import 'package:material_ui/material_ui.dart';

class MyBootScreen extends StatelessWidget {
  final Map<String, dynamic> options;
  final ValueListenable<BootStatus> status;

  const MyBootScreen({super.key, required this.options, required this.status});

  @override
  Widget build(BuildContext context) {
    // Read options from pyproject.toml. Colors accept hex (#rrggbb) or named
    // colors via Flet's HexColor helper.
    final bgcolor =
        HexColor.fromString(null, options["bgcolor"] as String?) ?? Colors.black;

    return ValueListenableBuilder<BootStatus>(
      valueListenable: status,
      builder: (context, boot, _) {
        if (boot.error != null) {
          return Scaffold(
            backgroundColor: bgcolor,
            body: Center(
              child: Text(boot.error!,
                  style: const TextStyle(color: Colors.redAccent)),
            ),
          );
        }
        final message = boot.stage == BootStage.preparing
            ? "Preparing…"
            : "Starting up…";
        return Scaffold(
          backgroundColor: bgcolor,
          body: Center(
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const CircularProgressIndicator(),
                const SizedBox(height: 16),
                Text(message, style: const TextStyle(color: Colors.white)),
              ],
            ),
          ),
        );
      },
    );
  }
}
```

Then select your screen by name in the app's `pyproject.toml`:

```toml
[tool.flet.boot_screen]
name = "my_screen"

[tool.flet.boot_screen.my_screen]
bgcolor = "#101020"
```

:::note
In a packaged app, the boot screen is rendered by a persistent host overlay so
your widget is **not** remounted between the prepare and startup phases — the
same instance (and its animations) is reused, and the host fades it out when the
app is ready. Drive your UI from `status`, and don't rely on the app's `Theme`
for colors during the prepare phase — read them from `options` so the screen
looks consistent throughout. The host also reads `fade_out_duration` (ms) from
your `options` to control that fade-out.
:::

:::tip[Real-world example]
The [`flet-spinkit`](../controls/spinkit/index.md#boot-screen) extension ships a
complete `spinkit` boot screen built exactly this way — see
[`boot_screen.dart`](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-spinkit/src/flutter/flet_spinkit/lib/src/boot_screen.dart)
and its [`extension.dart`](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-spinkit/src/flutter/flet_spinkit/lib/src/extension.dart).
:::

## App-wide widgets

Some Flutter packages expect an ancestor that a whole app provides, such as a
design system's theme or its localizations. A widget placed around a single
control is enough for the control itself, but not for the dialogs and popups
the package opens: they are shown on the app's navigator, above every control.

Override `wrapApp` on your `FletExtension` to wrap the app's content. It is
called with a context below the app's Material theme and localizations, and its
result goes above the navigator, so everything the app shows can find the
widgets it adds:

```dart
class Extension extends FletExtension {
  @override
  Widget wrapApp(BuildContext context, Widget child) {
    return MyDesignTheme(
      data: MyDesignThemeData(brightness: Theme.of(context).brightness),
      child: child,
    );
  }
}
```

Every page of every app built with your extension is wrapped, whether or not it
uses your controls, so keep the wrapper cheap and make sure it doesn't change how
other controls look: an inherited theme is fine, but a widget that sets the
default text style or icon theme would restyle Flet's own controls.

:::tip[Real-world example]
The [`flet-fluent-ui`](../controls/fluentui/index.md) extension provides a Fluent
theme and localizations this way, so that its date and time picker popups work;
see its [`utils/theme.dart`](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-fluent-ui/src/flutter/flet_fluent_ui/lib/src/utils/theme.dart).
:::

## Examples

Flet has controls that are implemented as [built-in extensions](built-in-extensions.md) and could serve as a starting point for your own controls.
