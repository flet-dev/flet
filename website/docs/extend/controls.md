---
title: "Controls and properties"
---

Each control of an extension is a Python class and a Dart widget. The Python class declares the
control's properties, and the Dart widget reads them to build a Flutter widget.

## Kinds of controls

The Python base class decides what the control can do, and the Dart side follows it:

| Python base class | Use | Dart side |
|-------------------|-----|-----------|
| [`LayoutControl`][flet.LayoutControl] | Visual controls on the page, such as a chart or a spinner. | Wrap the widget in `LayoutControl(control: control, child: ...)`. |
| [`Control`][flet.Control] | Visual controls that a parent places and sizes, such as the items of a menu. | Wrap the widget in `BaseControl(control: control, child: ...)`. |
| [`DialogControl`][flet.DialogControl] | Dialogs and popups that the app opens with `page.show_dialog()`. | Show the popup, and return an empty widget. See [Dialogs](#dialogs). |
| [`Service`][flet.Service] | Features without a widget, such as sensors or storage. | A `FletService`. See [Services](services.md). |

### Layout controls

`LayoutControl` brings the properties that place and size a control: `width`, `height`, `left`,
`top`, `margin`, `rotate`, `scale`, `offset`, `animate_*` and others, plus the properties of
`Control`: `visible`, `disabled`, `opacity`, `tooltip`, `expand`, `rtl` and `badge`. The
`LayoutControl` widget in Dart applies them all, so your widget only handles the properties you
add.

```python
@ft.control("FletSpinkit")
class FletSpinkit(ft.LayoutControl):
    size: ft.Number = 100.0
```

```dart
@override
Widget build(BuildContext context) {
  final spinner = SpinKitRotatingCircle(size: control.getDouble("size", 100.0)!);
  return LayoutControl(control: control, child: spinner);
}
```

### Dialogs

A dialog control inherits from `DialogControl`, which has an `open` property and an `on_dismiss`
event. Its Dart widget opens the popup, for example with `showDialog` or `showModalBottomSheet`,
when `open` becomes `true`, and returns `SizedBox.shrink()` instead of wrapping anything.

When the popup closes with a result, send the value and trigger the `change` event before you set
`open` to `false` and trigger `dismiss`: Python ignores the `change` of a closed dialog. See
[dialogs that report a pick](../updates/breaking-changes/v1-2-0/client-writable-properties.md#migration-guide).

## Properties

A property is a dataclass field of the Python class, with a type hint and a default. Its docstring,
on the line after it, documents it:

```python
from typing import Optional

import flet as ft


@ft.control("FletSpinkit")
class FletSpinkit(ft.LayoutControl):
    color: Optional[ft.ColorValue] = None
    """
    The color of the spinner. Defaults to the theme's primary color.
    """

    size: ft.Number = 100.0
    """
    The size of the spinner, in virtual pixels.
    """
```

When the app changes a property and calls `update()`, or a handler returns, Flet sends the change
to the client, and the Dart widget builds again with the new value. Your widget doesn't subscribe
to anything: read the properties in `build`.

### Reading properties in Dart

The Dart widget reads each property by its Python name, with a getter for its type:

| Python type | Dart |
|-------------|------|
| `str` | `control.getString("name", "default")` |
| `bool` | `control.getBool("name", false)` |
| `int` | `control.getInt("name", 0)` |
| `float`, `ft.Number` | `control.getDouble("name", 0.0)` |
| `ft.ColorValue` | `control.getColor("name", context)` |
| `ft.DurationValue` | `control.getDuration("name")` |
| `ft.PaddingValue`, `ft.MarginValue` | `control.getPadding("name")`, `control.getMargin("name")` |
| `ft.IconData` | `control.getIconData("name")` |
| `ft.TextStyle` | `control.getTextStyle("name", Theme.of(context))` |
| an `Enum` | `parseEnum(MyEnum.values, control.getString("name"))` |
| anything else | `control.get("name")`, the decoded value: a `Map`, a `List`, a number or a string |

The getters return `null` for a property that isn't set, or the default you pass. Flet's own
types have many more getters, in the `utils/` folder of the
[`flet` Dart package](https://github.com/flet-dev/flet/tree/main/packages/flet/lib/src/utils); a
search for the Python type's name, such as `getBorderRadius` or `getGradient`, finds its getter.

An enum is sent as its value, and `parseEnum` finds the Dart enum value whose name matches it,
ignoring case. Give the Python members the Dart names as values, as Flet's own enums do, such as
`SPACE_BETWEEN = "spaceBetween"` for Flutter's `MainAxisAlignment.spaceBetween`. The `flet-spinkit`
extension mirrors `flutter_spinkit`'s `SpinKitWaveType` this way:

```python
class WaveType(Enum):
    START = "start"
    CENTER = "center"
    END = "end"
```

```dart
final waveType = parseEnum(SpinKitWaveType.values,
    control.getString("wave_type"), SpinKitWaveType.start)!;
```

A value type of your own, declared with `@ft.value`, is sent as a map of its fields, which
`control.get("name")` returns.

### Defaults must match

A property that keeps its default isn't sent to the client, so the Dart code gives it the same
default as Python:

```python
size: float = 100.0
animate: bool = True
```

```dart
// Matches the Python defaults:
final size = control.getDouble("size", 100.0)!;
final animate = control.getBool("animate", true)!;

// Returns null when the app doesn't set the property:
final size = control.getDouble("size");
```

The same goes for the fields of value types, and for:

- durations: Python's `Duration(milliseconds=150)` is `Duration(milliseconds: 150)` in Dart;
- collections: an empty `field(default_factory=list)` isn't sent, so handle `null` with
  `?? const []`.

## Child controls

A property can hold other controls. Declare it with a control type, and build it in Dart with
`buildWidget` or `buildWidgets`, which render any control, Flet's or another extension's:

```python
from dataclasses import field
from typing import Optional

import flet as ft


@ft.control("FletCard")
class FletCard(ft.LayoutControl):
    title: Optional[ft.StrOrControl] = None
    leading: Optional[ft.IconDataOrControl] = None
    content: Optional[ft.Control] = None
    actions: list[ft.Control] = field(default_factory=list)
```

```dart
@override
Widget build(BuildContext context) {
  final title = control.buildTextOrWidget("title");
  final leading = control.buildIconOrWidget("leading");
  final content = control.buildWidget("content");
  final actions = control.buildWidgets("actions");
  ...
}
```

| Python type | Dart | Returns |
|-------------|------|---------|
| `ft.Control` | `buildWidget("name")` | the child's widget, or `null` |
| `list[ft.Control]` | `buildWidgets("name")` | the visible children's widgets |
| `ft.StrOrControl` | `buildTextOrWidget("name")` | a `Text` for a string, or the control's widget |
| `ft.IconDataOrControl` | `buildIconOrWidget("name")` | an `Icon` for an icon, or the control's widget |

They skip children whose `visible` is `False`.

## Stateful widgets

A widget that keeps Flutter state, such as a controller or an animation, is a `StatefulWidget`.
Its state outlives a property change: read the properties in `build`, and compare the values you
pass to the controller in `didUpdateWidget` or `build`, since the `control` object stays the same
across changes. Release the state in `dispose`, which runs when the control leaves the page.

## Documenting properties

Write each property's docstring as for Flet's own controls: what it does, its unit, and the
default when that's not obvious from the type. [Publish an extension](publishing.md#documentation)
shows how to turn them into a documentation site.
