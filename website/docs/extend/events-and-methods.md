---
title: "Events and methods"
---

Properties go from Python to the client. This page covers the other directions: events and values
that the widget sends to Python, and methods that Python calls on the widget.

## Events

An event is an `on_<name>` field of the Python class, and the Dart widget triggers it by its
`<name>`:

```python
import flet as ft


@ft.control("Counter")
class Counter(ft.LayoutControl):
    on_limit_reached: ft.ControlEventHandler["Counter"] | None = None
    """
    Called when the counter reaches its limit.
    """
```

```dart
control.triggerEvent("limit_reached", count);
```

The app sets a handler, a function or an `async` function, that receives the event:

```python
def handle_limit_reached(e: ft.ControlEvent):
    print(f"Reached {e.data}")

counter = Counter(on_limit_reached=handle_limit_reached)
```

[`triggerEvent`](https://pub.dev/documentation/flet/latest/flet/Control/triggerEvent.html) sends the event only when the app has set a handler, so triggering often costs
nothing when nobody listens. [`triggerEventWithoutSubscribers`](https://pub.dev/documentation/flet/latest/flet/Control/triggerEventWithoutSubscribers.html) sends it in any case.

### Event data

With [`ft.ControlEventHandler`][flet.ControlEventHandler], the handler gets an [`ft.ControlEvent`][flet.ControlEvent], whose
`data` is the number, string or list that the Dart code passed.

Flet reads a map as the fields of the event, not as its `data`: send `{"count": 12}` to a
`ControlEventHandler` and `e.data` is `None`. For data with several fields, declare an event
class, so handlers get named, typed fields. Its fields match the keys of the map that Dart sends:

```python
from dataclasses import dataclass

import flet as ft


@dataclass
class TapEvent(ft.Event["Counter"]):
    x: float
    y: float


@ft.control("Counter")
class Counter(ft.LayoutControl):
    on_tap: ft.EventHandler[TapEvent] | None = None
```

```dart
control.triggerEvent("tap", {"x": details.localPosition.dx, "y": details.localPosition.dy});
```

```python
def handle_tap(e: TapEvent):
    print(e.x, e.y)
```

Flet builds the event from the map, converting values to the fields' types, such as an [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum)
from its value.

## Values the user changes

When the user changes something in the widget, such as the stars of a rating, send the new value
to Python with [`updateProperties()`](https://pub.dev/documentation/flet/latest/flet/Control/updateProperties.html), then trigger the event:

```dart
control.updateProperties({"stars": stars});
control.triggerEvent("change", stars);
```

The Python control's field then has the new value, and the handler sees it. Python accepts only
the fields that allow it: mark each field the Dart code sends with
[`ClientPolicy.WRITABLE`][flet.ClientPolicy.WRITABLE], as in
[`Annotated[..., ft.ClientPolicy.WRITABLE]`][flet.ClientPolicy.WRITABLE]. Python ignores any other property it receives, because
a client can send anything.

Add [`ClientPolicy.ENABLED_ONLY`][flet.ClientPolicy.ENABLED_ONLY] to each field or handler that the
widget updates or calls only while enabled. If the control has a `read_only` field, add
[`ClientPolicy.EDITABLE_ONLY`][flet.ClientPolicy.EDITABLE_ONLY] to the fields and handlers the
widget doesn't update or call while read-only.

```python
from typing import Annotated

import flet as ft


@ft.control("Rating")
class Rating(ft.LayoutControl):
    stars: Annotated[int, ft.ClientPolicy.WRITABLE, ft.ClientPolicy.ENABLED_ONLY] = 0
    on_change: Annotated[
        ft.ControlEventHandler["Rating"] | None, ft.ClientPolicy.ENABLED_ONLY
    ] = None
```

For events that only Python dispatches, mark the `on_*` handler with
[`ClientPolicy.SERVER_ONLY_EVENT`][flet.ClientPolicy.SERVER_ONLY_EVENT]. For a `bool` field the
widget only ever sets to `False`, such as an `open` the user can close but not open, add
[`ClientPolicy.CLOSE_ONLY`][flet.ClientPolicy.CLOSE_ONLY]. Subclasses inherit these restrictions.
[`ClientPolicy`][flet.ClientPolicy] describes each marker.

Treat a marked field as user input, in the same way as the data of an event: it can hold any
value, not only the ones the widget produces.

`updateProperties` also changes the property on the client, by default without building the widget
again. Pass `python: false` to change it only on the client, or `notify: true` to build the widget
again.

## Methods

A method lets Python ask the widget to do something, such as play, seek or take a picture, and get
a result back. The Python method calls `_invoke_method`, and a listener in Dart answers it:

```python
import flet as ft


@ft.control("Player")
class Player(ft.LayoutControl):
    async def seek(self, position: ft.DurationValue):
        """
        Moves the playback to `position`.
        """
        await self._invoke_method("seek", {"position": position})

    async def get_duration(self) -> ft.Duration | None:
        """
        Returns the duration of the current media.
        """
        ms = await self._invoke_method("get_duration")
        return ft.Duration(milliseconds=ms) if ms is not None else None
```

The widget registers the listener while it's on the page, so it's a [`StatefulWidget`](https://api.flutter.dev/flutter/widgets/StatefulWidget-class.html):

```dart
class _PlayerState extends State<PlayerControl> {
  @override
  void initState() {
    super.initState();
    widget.control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void dispose() {
    widget.control.removeInvokeMethodListener(_invokeMethod);
    super.dispose();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "seek":
        await _player.seek(parseDuration(args["position"])!);
      case "get_duration":
        return _player.duration?.inMilliseconds;
      default:
        throw Exception("Unknown Player method: $name");
    }
  }

  ...
}
```

- `args` is the map Python passed, encoded like properties: use the same parse functions as for
  properties, such as [`parseDuration`](https://pub.dev/documentation/flet/latest/flet/parseDuration.html) or [`parseColor`](https://pub.dev/documentation/flet/latest/flet/parseColor.html).
- The return value goes back to Python as the result of `_invoke_method`: `null`, a number, a
  string, a list or a map of those.
- An exception in the listener raises a [`RuntimeError`](https://docs.python.org/3/library/exceptions.html#RuntimeError) in Python, with the exception's message.
- `_invoke_method` waits for the result as long as the method runs, unless you pass `timeout`, in
  seconds, which raises a [`TimeoutError`](https://docs.python.org/3/library/exceptions.html#TimeoutError) when it passes. A control whose widget isn't built yet has
  no listener: the client waits up to 10 seconds for one, then fails the call.
- The control has to be on the page: `_invoke_method` raises a `RuntimeError` otherwise.

The public methods are `async`, so apps call them with `await`, from an `async` handler or
function. Write a docstring for each, like for Flet's own controls.
