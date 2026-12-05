---
title: "Services"
---

A service gives Python access to something without a widget: a device feature such as the
flashlight or the sensors, storage, or a platform API. Flet's [`Clipboard`][flet.Clipboard] and
the [`flet-flashlight`](../services/flashlight/index.md) extension are services.

## Python

A service inherits from [`Service`][flet.Service]. It has properties, events and methods like a
control, but no layout properties:

```python title="src/flet_flashlight/flashlight.py"
import flet as ft


@ft.control("Flashlight")
class Flashlight(ft.Service):
    """
    Turns the flashlight of the device on and off.
    """

    async def on(self):
        """
        Turns the flashlight on.
        """
        await self._invoke_method("on")

    async def off(self):
        """
        Turns the flashlight off.
        """
        await self._invoke_method("off")

    async def is_available(self) -> bool:
        """
        Whether the device has a flashlight.
        """
        return await self._invoke_method("is_available")
```

An app creates the service and uses it; it isn't added to the page:

```python
async def main(page: ft.Page):
    flashlight = Flashlight()

    async def toggle(e):
        await flashlight.on()

    page.add(ft.Button("Light", on_click=toggle))
```

Creating it registers it with the current page, so it works as soon as it's created. Keep a
reference to it, such as a variable of `main`: the page removes the services that the app no
longer references.

A service that needs properties or handlers from its start sets them in `init()`, which runs before
the registration.

## Dart

The Dart side is a `FletService`, which `createService` of the extension returns for the
service's type:

```dart title="lib/src/extension.dart"
class Extension extends FletExtension {
  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "Flashlight":
        return FlashlightService(control: control);
      default:
        return null;
    }
  }
}
```

A `FletService` has three methods to override:

| Method | Called |
|--------|--------|
| `init()` | Once, when the app registers the service. Add the method listener and start listening to the platform here. |
| `update()` | After each change to the service's properties. |
| `dispose()` | When the service is removed. Remove listeners and release what `init()` acquired. |

```dart title="lib/src/flashlight.dart"
import 'package:flet/flet.dart';
import 'package:torch_light/torch_light.dart';

class FlashlightService extends FletService {
  FlashlightService({required super.control});

  @override
  void init() {
    super.init();
    control.addInvokeMethodListener(_invokeMethod);
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "on":
        await TorchLight.enableTorch();
      case "off":
        await TorchLight.disableTorch();
      case "is_available":
        return await TorchLight.isTorchAvailable();
      default:
        throw Exception("Unknown Flashlight method: $name");
    }
  }

  @override
  void dispose() {
    control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }
}
```

Call `super.init()` and `super.dispose()` in your overrides. A service reads its properties with
the same getters as a widget, such as `control.getBool("enabled", false)`, and sends events with
`control.triggerEvent()`: see [Controls and properties](controls.md) and
[Events and methods](events-and-methods.md).

## Platform support

A service often wraps a Flutter plugin that works on some platforms only. Check the platform in the
listener, and throw an exception with a clear message on the others: Python gets it as a
`RuntimeError`. `isMobilePlatform()`, `isDesktopPlatform()` and `isWebPlatform()` from
`package:flet` tell where the app runs.
