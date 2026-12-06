---
title: "Controls and properties"
---

Each control of an extension is a Python class and a Dart widget. The Python class declares the
control's properties, and the Dart widget reads them to build a Flutter widget.

## Kinds of controls

The Python base class decides what the control can do, and the Dart side follows it:

| Python base class | Use | Dart side |
|-------------------|-----|-----------|
| [`LayoutControl`][flet.LayoutControl] | Visual controls on the page, such as a chart or a card stack. | Wrap the widget in [`LayoutControl(control: control, child: ...)`](https://pub.dev/documentation/flet/latest/flet/LayoutControl-class.html). |
| [`Control`][flet.Control] | Visual controls that a parent places and sizes, such as the items of a menu. | Wrap the widget in [`BaseControl(control: control, child: ...)`](https://pub.dev/documentation/flet/latest/flet/BaseControl-class.html). |
| [`DialogControl`][flet.DialogControl] | Dialogs and popups that the app opens with [`page.show_dialog()`][flet.BasePage.show_dialog]. | Show the popup, and return an empty widget. See [Dialogs](#dialogs). |
| [`Service`][flet.Service] | Features without a widget, such as sensors or storage. | A [`FletService`](https://pub.dev/documentation/flet/latest/flet/FletService-class.html). See [Services](services.md). |

### Layout controls

`LayoutControl` brings the properties that place and size a control: [`width`][flet.LayoutControl.width], [`height`][flet.LayoutControl.height], [`left`][flet.LayoutControl.left],
[`top`][flet.LayoutControl.top], [`margin`][flet.LayoutControl.margin], [`rotate`][flet.LayoutControl.rotate], [`scale`][flet.LayoutControl.scale], [`offset`][flet.LayoutControl.offset], `animate_*` and others, plus the properties of
`Control`: [`visible`][flet.Control.visible], [`disabled`][flet.Control.disabled], [`opacity`][flet.Control.opacity], [`tooltip`][flet.Control.tooltip], [`expand`][flet.Control.expand], [`rtl`][flet.Control.rtl] and [`badge`][flet.Control.badge]. The
`LayoutControl` widget in Dart applies them all, so your widget only handles the properties you
add.

```python
@ft.control("flet_card_swiper.CardSwiper")
class CardSwiper(ft.LayoutControl):
    cards: list[ft.Control] = field(default_factory=list)
```

```dart
@override
Widget build(BuildContext context) {
  final cards = control.buildWidgets("cards");
  final swiper = CardSwiper(
    cardsCount: cards.length,
    cardBuilder: (context, index, horizontalPercent, verticalPercent) =>
        cards[index],
  );
  return LayoutControl(control: control, child: swiper);
}
```

### Dialogs

A dialog control inherits from `DialogControl`, which has an [`open`][flet.DialogControl.open] property and an [`on_dismiss`][flet.DialogControl.on_dismiss]
event. Its Dart widget opens the popup, for example with [`showDialog`](https://api.flutter.dev/flutter/material/showDialog.html) or [`showModalBottomSheet`](https://api.flutter.dev/flutter/material/showModalBottomSheet.html),
when `open` becomes `true`, and returns [`SizedBox.shrink()`](https://api.flutter.dev/flutter/widgets/SizedBox/SizedBox.shrink.html) instead of wrapping anything.

When the popup closes with a result, send the value and trigger the `change` event before you set
`open` to `false` and trigger `dismiss`: Python ignores the `change` of a closed dialog. See
[dialogs that report a pick](../updates/breaking-changes/v1-2-0/client-writable-properties.md#migration-guide).

## Properties

A property is a dataclass field of the Python class, with a type hint and a default. Its docstring,
on the line after it, documents it:

```python
import flet as ft


@ft.control("flet_card_swiper.CardSwiper")
class CardSwiper(ft.LayoutControl):
    visible_cards: int = 2
    """
    How many cards of the stack are visible at once.
    """

    loop: bool = True
    """
    Whether the first card comes back after the last one is swiped away.
    """
```

When the app changes a property and calls [`update()`][flet.BaseControl.update], or a handler returns, Flet sends the change
to the client, and the Dart widget builds again with the new value. Your widget doesn't subscribe
to anything: read the properties in `build`.

### Reading properties in Dart

The Dart widget reads each property by its Python name, with a getter for its type:

| Python type | Dart |
|-------------|------|
| `str` | [`control.getString("name", "default")`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getString.html) |
| `bool` | [`control.getBool("name", false)`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getBool.html) |
| `int` | [`control.getInt("name", 0)`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getInt.html) |
| `float`, [`ft.Number`][flet.Number] | [`control.getDouble("name", 0.0)`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getDouble.html) |
| [`ft.ColorValue`][flet.ColorValue] | [`control.getColor("name", context)`](https://pub.dev/documentation/flet/latest/flet/ColorParsers/getColor.html) |
| [`ft.DurationValue`][flet.DurationValue] | [`control.getDuration("name")`](https://pub.dev/documentation/flet/latest/flet/TimeParsers/getDuration.html) |
| [`ft.PaddingValue`][flet.PaddingValue], [`ft.MarginValue`][flet.MarginValue] | [`control.getPadding("name")`](https://pub.dev/documentation/flet/latest/flet/EdgeInsetsParsers/getPadding.html), [`control.getMargin("name")`](https://pub.dev/documentation/flet/latest/flet/EdgeInsetsParsers/getMargin.html) |
| [`ft.IconData`][flet.IconData] | [`control.getIconData("name")`](https://pub.dev/documentation/flet/latest/flet/IconParsers/getIconData.html) |
| [`ft.TextStyle`][flet.TextStyle] | [`control.getTextStyle("name", Theme.of(context))`](https://pub.dev/documentation/flet/latest/flet/TextParsers/getTextStyle.html) |
| an [`Enum`](https://docs.python.org/3/library/enum.html#enum.Enum) | [`parseEnum(MyEnum.values, control.getString("name"))`](https://pub.dev/documentation/flet/latest/flet/parseEnum.html) |
| anything else | [`control.get("name")`](https://pub.dev/documentation/flet/latest/flet/Control/get.html), the decoded value: a `Map`, a `List`, a number or a string |

The getters return `null` for a property that isn't set, or the default you pass. Flet's own
types have many more getters, in the [API reference](https://pub.dev/documentation/flet/latest/flet/) of the `flet` Dart package: search
it for the Python type's name, such as [`BorderRadius`][flet.BorderRadius], to find its getter,
[`getBorderRadius`](https://pub.dev/documentation/flet/latest/flet/BorderParsers/getBorderRadius.html).

An enum is sent as its value, and `parseEnum` finds the Dart enum value whose name matches it,
ignoring case. Give the Python members the Dart names as values, as Flet's own enums do, such as
[`SPACE_BETWEEN = "spaceBetween"`][flet.MainAxisAlignment.SPACE_BETWEEN] for Flutter's
[`MainAxisAlignment.spaceBetween`](https://api.flutter.dev/flutter/rendering/MainAxisAlignment.html#spaceBetween).
The [`flet-spinkit`](../controls/spinkit/index.md) extension mirrors
[flutter_spinkit](https://pub.dev/packages/flutter_spinkit)'s
[`SpinKitWaveType`](https://pub.dev/documentation/flutter_spinkit/latest/flutter_spinkit/SpinKitWaveType.html)
this way, as [`WaveType`][flet_spinkit.WaveType], the type of [`Wave.wave_type`][flet_spinkit.Wave.wave_type]:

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

A value type of your own, declared with [`@ft.value`][flet.value], is sent as a map of its fields, which
`control.get("name")` returns.

### Defaults must match

A property that keeps its default isn't sent to the client, so the Dart code gives it the same
default as Python:

```python
visible_cards: int = 2
loop: bool = True
```

```dart
final visibleCards = control.getInt("visible_cards", 2)!;
final loop = control.getBool("loop", true)!;
```

The same goes for the fields of value types, and for:

- durations: Python's [`Duration(milliseconds=150)`][flet.Duration] is [`Duration(milliseconds: 150)`](https://api.dart.dev/dart-core/Duration-class.html) in Dart;
- collections: an empty `field(default_factory=list)` isn't sent, so handle `null` with
  `?? const []`.

## Child controls

A property can hold other controls. Declare it with a control type, and build it in Dart with
[`buildWidget`](https://pub.dev/documentation/flet/latest/flet/WidgetFromControl/buildWidget.html) or [`buildWidgets`](https://pub.dev/documentation/flet/latest/flet/WidgetFromControl/buildWidgets.html), which render any control, Flet's or another extension's:

```python
from dataclasses import field

import flet as ft


@ft.control("InfoCard")
class InfoCard(ft.LayoutControl):
    title: ft.StrOrControl | None = None
    leading: ft.IconDataOrControl | None = None
    content: ft.Control | None = None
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
| [`ft.Control`][flet.Control] | `buildWidget("name")` | the child's widget, or `null` |
| `list[ft.Control]` | `buildWidgets("name")` | the visible children's widgets |
| [`ft.StrOrControl`][flet.StrOrControl] | [`buildTextOrWidget("name")`](https://pub.dev/documentation/flet/latest/flet/WidgetFromControl/buildTextOrWidget.html) | a [`Text`](https://api.flutter.dev/flutter/widgets/Text-class.html) for a string, or the control's widget |
| [`ft.IconDataOrControl`][flet.IconDataOrControl] | [`buildIconOrWidget("name")`](https://pub.dev/documentation/flet/latest/flet/WidgetFromControl/buildIconOrWidget.html) | an [`Icon`](https://api.flutter.dev/flutter/widgets/Icon-class.html) for an icon, or the control's widget |

They skip children whose `visible` is `False`.

## Stateful widgets

A widget that keeps Flutter state, such as a controller or an animation, is a [`StatefulWidget`](https://api.flutter.dev/flutter/widgets/StatefulWidget-class.html).
Its state outlives a property change: read the properties in `build`, and compare the values you
pass to the controller in [`didUpdateWidget`](https://api.flutter.dev/flutter/widgets/State/didUpdateWidget.html) or `build`, since the `control` object stays the same
across changes. Release the state in [`dispose`](https://api.flutter.dev/flutter/widgets/State/dispose.html), which runs when the control leaves the page.

## Documenting properties

Write each property's docstring as for Flet's own controls: what it does, its unit, and the
default when that's not obvious from the type. [Publish an extension](publishing.md#documentation)
shows how to turn them into a documentation site.
