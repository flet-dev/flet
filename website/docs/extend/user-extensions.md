---
title: "Create an extension"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

This tutorial wraps [flutter_card_swiper](https://pub.dev/packages/flutter_card_swiper), a stack of
cards that the user swipes away, as a Flet control. With it, you build "Where to next?", a travel
picker: swipe a destination right to keep it, or left to skip it.

<figure className="doc-screenshot-figure"><img alt="The finished travel picker, in the example app's window" className="doc-screenshot" src="/docs/assets/extensions/tutorial/travel-picker.gif" width="420" /></figure>

On the way, the control gets each part most extensions need:

- [the Flutter package](#wrap-flutter_card_swiper), with the cards as child controls;
- [properties](#add-properties) that Python sets;
- [an event](#send-swipes-to-python) that tells Python which card was swiped, and where;
- [methods](#swipe-from-python) that Python calls to swipe and undo.

You need the `flet` command (see [Installation](../getting-started/installation.md)) and
[uv](https://docs.astral.sh/uv/), which the extension's example app uses. Building the app installs
Flutter if it's missing, and needs the build tools of your OS: see the
[prerequisites of `flet build`](../publish/index.md#prerequisites).

The finished project is in the Flet repository, in
[`sdk/python/examples/extend/flet-card-swiper`](https://github.com/flet-dev/flet/tree/main/sdk/python/examples/extend/flet-card-swiper).
Compare it with yours when a step doesn't work.

## Create the project

Create it from the extension template with [`flet create`](../cli/flet-create.md):

```bash
flet create --template extension --project-name flet-card-swiper flet-card-swiper
cd flet-card-swiper
```

The project holds two packages that work together, and an app to try them:

```tree
flet-card-swiper/
├── src/
│   ├── flet_card_swiper/          # the Python package: the control's class
│   │   └── flet_card_swiper.py
│   └── flutter/flet_card_swiper/  # the Flutter package: the widget that renders it
│       ├── pubspec.yaml
│       └── lib/src/flet_card_swiper.dart
└── examples/flet_card_swiper_example/
    └── src/main.py                # an app that uses the control
```

The template's `CardSwiper` control shows its `value` property in a Flutter [`Text`](https://api.flutter.dev/flutter/widgets/Text-class.html) widget.
[Extension structure](structure.md) describes every file.

## Run the example app

The example app depends on the extension through a relative path, so it always uses your working
copy. Run it from its folder:

```bash
cd examples/flet_card_swiper_example
```

<Tabs groupId="extension-run">
<TabItem value="build-run" label="flet build, then flet run">

Build a desktop client that includes the extension, then run the app with it:

```bash
uv run flet build macos   # or: windows, linux
uv run flet run
```

[`flet run`](../cli/flet-run.md) finds the client in `build/<platform>` of the folder you run it from, and restarts the
app when you save `src/main.py`.

</TabItem>
<TabItem value="debug" label="flet debug">

[`flet debug`](../cli/flet-debug.md) builds the app and runs it in one step, on your desktop or on a
device:

```bash
uv run flet debug macos   # or: windows, linux, web
uv run flet debug android -d <device-id>
```

`uv run flet debug --show-devices` lists the connected devices. Each run builds the app again,
with your latest Python and Dart code.

</TabItem>
</Tabs>

The first build takes several minutes. A window opens with the control's text:

<figure className="doc-screenshot-figure"><img alt="The example app's window, showing the template's control" className="doc-screenshot" src="/docs/assets/extensions/tutorial/template.png" width="400" /></figure>

`uv run` installs the example's dependencies first, including your extension, which uv installs
from `../..` in editable mode.

### Change Python files

Python changes need no new build: the app keeps using the client you built. `flet run` restarts
the app when you save `src/main.py`, but it doesn't watch the extension's Python package in
`../../src`. After changing the extension's Python files, stop `flet run` with
<kbd>Ctrl</kbd>+<kbd>C</kbd> and start it again.

### Change Dart files

Changes to the Flutter package need a new build: run `uv run flet build macos` again, or
[`flet debug`](../cli/flet-debug.md). After you add a Dart dependency, run [`uv run flet clean`](../cli/flet-clean.md)
before the build, so that it's picked up.

### Use the built client

`flet run` without a build, and [`flet pack`](../publish/using-pyinstaller.md), use the prebuilt
Flet client, which only includes the [built-in extensions](built-in-extensions.md): your control
shows as an unknown control there. Ship apps that use your extension with
[`flet build`](../cli/flet-build.md).

## Wrap flutter_card_swiper

**1. Add the dependency.** In `src/flutter/flet_card_swiper/pubspec.yaml`, add
`flutter_card_swiper` under `dependencies`:

```yaml title="src/flutter/flet_card_swiper/pubspec.yaml"
dependencies:
  flet: ^1.1.4
  material_ui: ^1.6.0
  flutter:
    sdk: flutter

  flutter_card_swiper: ^7.2.0
```

Keep the versions of [`flet`](https://pub.dev/packages/flet) and [`material_ui`](https://pub.dev/packages/material_ui) that the template wrote. With Flutter on your `PATH`,
[`flutter pub add flutter_card_swiper`](https://dart.dev/tools/pub/cmd/pub-add) in that folder does the same.

**2. Declare the cards in Python.** The cards are Flet controls that the app builds, so the
control holds them in a list. Replace `src/flet_card_swiper/flet_card_swiper.py` with:

```python title="src/flet_card_swiper/flet_card_swiper.py"
from dataclasses import field

import flet as ft


@ft.control("flet_card_swiper.CardSwiper")
class CardSwiper(ft.LayoutControl):
    """
    A stack of cards that the user swipes away, one at a time.
    """

    cards: list[ft.Control] = field(default_factory=list)
    """
    The cards, from the top of the stack down.
    """
```

[`@ft.control`][flet.control] gives the control its type name, `"flet_card_swiper.CardSwiper"`,
which the Flutter package maps to its widget. The package name in front keeps it apart from Flet's
controls and those of other extensions. [`ft.LayoutControl`][flet.LayoutControl] gives the control the
properties every visual control has, such as [`width`][flet.LayoutControl.width],
[`height`][flet.LayoutControl.height], [`opacity`][flet.Control.opacity] and
[`tooltip`][flet.Control.tooltip].

**3. Build the widget in Dart.** Replace `src/flutter/flet_card_swiper/lib/src/flet_card_swiper.dart`
with:

```dart title="src/flutter/flet_card_swiper/lib/src/flet_card_swiper.dart"
import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_card_swiper/flutter_card_swiper.dart';

class CardSwiperControl extends StatelessWidget {
  final Control control;

  const CardSwiperControl({super.key, required this.control});

  @override
  Widget build(BuildContext context) {
    final cards = control.buildWidgets("cards");
    if (cards.isEmpty) {
      return LayoutControl(control: control, child: const SizedBox());
    }

    Widget swiper = CardSwiper(
      cardsCount: cards.length,
      numberOfCardsDisplayed: cards.length < 2 ? cards.length : 2,
      cardBuilder: (context, index, horizontalPercent, verticalPercent) =>
          cards[index],
    );

    return LayoutControl(control: control, child: swiper);
  }
}
```

- [`control`](https://pub.dev/documentation/flet/latest/flet/Control-class.html) holds the Python control's properties, by their Python names.
- [`buildWidgets("cards")`](https://pub.dev/documentation/flet/latest/flet/WidgetFromControl/buildWidgets.html) turns the controls in `cards` into Flutter widgets, so they render, and
  update, like anywhere else in Flet. [Child controls](controls.md#child-controls) has the other
  helpers, such as [`buildWidget`](https://pub.dev/documentation/flet/latest/flet/WidgetFromControl/buildWidget.html) for a single control.
- [`LayoutControl`](controls.md#layout-controls) applies the properties of `ft.LayoutControl`.

The [`CardSwiper`](https://pub.dev/documentation/flutter_card_swiper/latest/flutter_card_swiper/CardSwiper-class.html) widget shows at most as many cards at once as the stack holds, hence the check on
[`numberOfCardsDisplayed`](https://pub.dev/documentation/flutter_card_swiper/latest/flutter_card_swiper/CardSwiper/numberOfCardsDisplayed.html).

**4. Use it in the app.** Replace `examples/flet_card_swiper_example/src/main.py` with an app that
makes a card for each destination:

```python title="examples/flet_card_swiper_example/src/main.py"
import flet as ft

from flet_card_swiper import CardSwiper

DESTINATIONS = [
    ("Paris", "France", ft.Icons.LOCATION_CITY, ft.Colors.PINK_300),
    ("Kyoto", "Japan", ft.Icons.TEMPLE_BUDDHIST, ft.Colors.RED_300),
    ("Reykjavík", "Iceland", ft.Icons.LANDSCAPE, ft.Colors.BLUE_300),
    ("Bali", "Indonesia", ft.Icons.BEACH_ACCESS, ft.Colors.TEAL_300),
    ("Zermatt", "Switzerland", ft.Icons.DOWNHILL_SKIING, ft.Colors.INDIGO_300),
    ("Cape Town", "South Africa", ft.Icons.SAILING, ft.Colors.AMBER_400),
]


def destination_card(city: str, country: str, icon: ft.IconData, color: str):
    return ft.Container(
        bgcolor=color,
        border_radius=24,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=96, color=ft.Colors.WHITE),
                ft.Text(
                    city, size=32, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
                ),
                ft.Text(country, size=18, color=ft.Colors.WHITE),
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Where to next?"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    page.add(
        CardSwiper(
            cards=[destination_card(*d) for d in DESTINATIONS],
            width=320,
            height=420,
        )
    )


ft.run(main)
```

The `CardSwiper` widget takes all the space it's given, so give the control a `width` and a
`height`.

**5. Rebuild.** In `examples/flet_card_swiper_example`, delete the previous build, so that the new
dependency is picked up, and build again:

```bash
uv run flet clean
uv run flet build macos
uv run flet run
```

Drag the top card away with the mouse, in any direction. The cards come back after the last one.

<figure className="doc-screenshot-figure"><img alt="The example app's window, showing the destination cards" className="doc-screenshot" src="/docs/assets/extensions/tutorial/cards.png" width="400" /></figure>

## Add properties

The number of cards on show is fixed in Dart, and the stack starts over after the last card. Make
both properties that Python sets.

**1. Declare them in Python**, in the class:

```python title="src/flet_card_swiper/flet_card_swiper.py"
    visible_cards: int = 2
    """
    How many cards of the stack are visible at once.
    """

    loop: bool = True
    """
    Whether the first card comes back after the last one is swiped away.
    """
```

**2. Read them in Dart.** The widget reads each property by its Python name, with a getter for its
type, here [`getInt`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getInt.html) and [`getBool`](https://pub.dev/documentation/flet/latest/flet/LiteralParsers/getBool.html):

```dart title="src/flutter/flet_card_swiper/lib/src/flet_card_swiper.dart"
    Widget swiper = CardSwiper(
      cardsCount: cards.length,
      numberOfCardsDisplayed:
          control.getInt("visible_cards", 2)!.clamp(1, cards.length),
      isLoop: control.getBool("loop", true)!,
      cardBuilder: (context, index, horizontalPercent, verticalPercent) =>
          cards[index],
    );
```

A property that keeps its Python default isn't sent to Flutter, so each getter gets the same
default as the Python field: `2` and `true`. [Controls and properties](controls.md) lists the getters
for each type.

**3. Use them.** A trip has an end, so turn the loop off in the app:

```python title="examples/flet_card_swiper_example/src/main.py"
        CardSwiper(
            cards=[destination_card(*d) for d in DESTINATIONS],
            loop=False,
            width=320,
            height=420,
        )
```

Rebuild, since the Dart code changed, and run. The stack now empties after the last card.

## Send swipes to Python

The app can't tell yet which destinations you kept. Add an `on_swipe` event that says which card
was swiped, and in which direction.

**1. Declare the event in Python.** Its data has two fields, so it gets a class of its own, a subclass of
[`ft.Event`][flet.Event], and the direction gets an enum. Add them above the control, and the handler in the control:

```python title="src/flet_card_swiper/flet_card_swiper.py"
from dataclasses import dataclass, field
from enum import Enum

import flet as ft


class SwipeDirection(Enum):
    """
    A direction to swipe a card in.
    """

    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


@dataclass
class SwipeEvent(ft.Event["CardSwiper"]):
    """
    The event of :attr:`CardSwiper.on_swipe`.
    """

    index: int
    """
    The index, in :attr:`CardSwiper.cards`, of the card swiped away.
    """

    direction: SwipeDirection
    """
    The direction the card was swiped in.
    """


@ft.control("flet_card_swiper.CardSwiper")
class CardSwiper(ft.LayoutControl):
    ...

    on_swipe: ft.EventHandler[SwipeEvent] | None = None
    """
    Called when a card is swiped away.
    """
```

Export the new names from the package, so that apps can import them, in
`src/flet_card_swiper/__init__.py`:

```python title="src/flet_card_swiper/__init__.py"
from flet_card_swiper.flet_card_swiper import (
    CardSwiper,
    SwipeDirection,
    SwipeEvent,
)

__all__ = ["CardSwiper", "SwipeDirection", "SwipeEvent"]
```

**2. Trigger it in Dart.** The `CardSwiper` widget calls [`onSwipe`](https://pub.dev/documentation/flutter_card_swiper/latest/flutter_card_swiper/CardSwiper/onSwipe.html) for each card swiped away. Send the event
from there with [`triggerEvent`](https://pub.dev/documentation/flet/latest/flet/Control/triggerEvent.html), and a map whose keys are the fields of
`SwipeEvent`:

```dart title="src/flutter/flet_card_swiper/lib/src/flet_card_swiper.dart"
    final cards = control.buildWidgets("cards");
    // Hidden cards aren't built: the positions in `cards` of the built ones.
    final positions = [
      for (final (i, card)
          in control.children("cards", visibleOnly: false).indexed)
        if (card.visible) i,
    ];
    // ...
      onSwipe: (previousIndex, currentIndex, direction) {
        control.triggerEvent(
          "swipe",
          {"index": positions[previousIndex], "direction": direction.name},
        );
        return true;
      },
```

The event's name is the field's, without `on_`. `buildWidgets` leaves out the cards whose
`visible` is `False`, so `previousIndex` counts only the cards on screen, and `positions` turns it
into the card's index in the Python list. Flet turns the map into a `SwipeEvent`, and `"right"`
into `SwipeDirection.RIGHT`. Returning `true` lets the swipe happen.

**3. Handle it in the app.** Keep the cities swiped right, and show them below the cards:

```python title="examples/flet_card_swiper_example/src/main.py"
from flet_card_swiper import CardSwiper, SwipeDirection, SwipeEvent

...

def main(page: ft.Page):
    page.title = "Where to next?"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    trip: list[str] = []
    status = ft.Text("Swipe right to keep a destination, left to skip it.")

    def handle_swipe(e: SwipeEvent):
        if e.direction == SwipeDirection.RIGHT:
            trip.append(DESTINATIONS[e.index][0])
        status.value = f"Kept: {', '.join(trip) or 'none yet'}"

    page.add(
        CardSwiper(
            cards=[destination_card(*d) for d in DESTINATIONS],
            loop=False,
            width=320,
            height=420,
            on_swipe=handle_swipe,
        ),
        status,
    )
```

Flet updates the page after each event handler, so the new text shows without a call to
[`page.update()`][flet.Page.update]. Rebuild and run, then swipe a few cards right.

## Swipe from Python

Some users prefer buttons to gestures. Give the control `swipe()` and `undo()` methods, and the app
three buttons.

**1. Declare the methods in Python**, in the control. Each one asks the widget to run a method of
the same name:

```python title="src/flet_card_swiper/flet_card_swiper.py"
    async def swipe(self, direction: SwipeDirection = SwipeDirection.RIGHT):
        """
        Swipes the top card away, as if the user did.

        Args:
            direction: The direction to swipe the card in.
        """
        await self._invoke_method("swipe", {"direction": direction})

    async def undo(self):
        """
        Brings back the last card swiped away.
        """
        await self._invoke_method("undo")
```

**2. Run them in Dart.** The `CardSwiper` widget swipes and undoes through a [`CardSwiperController`](https://pub.dev/documentation/flutter_card_swiper/latest/flutter_card_swiper/CardSwiperController-class.html), which the
widget has to keep between builds. So the widget becomes a [`StatefulWidget`](https://api.flutter.dev/flutter/widgets/StatefulWidget-class.html): its [`State`](https://api.flutter.dev/flutter/widgets/State-class.html) creates
the controller, and listens to method calls with
[`addInvokeMethodListener`](https://pub.dev/documentation/flet/latest/flet/Control/addInvokeMethodListener.html) while it's on the page. Replace the Dart file with:

```dart title="src/flutter/flet_card_swiper/lib/src/flet_card_swiper.dart"
import 'package:flet/flet.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_card_swiper/flutter_card_swiper.dart';

const _directions = {
  "left": CardSwiperDirection.left,
  "right": CardSwiperDirection.right,
  "top": CardSwiperDirection.top,
  "bottom": CardSwiperDirection.bottom,
};

class CardSwiperControl extends StatefulWidget {
  final Control control;

  const CardSwiperControl({super.key, required this.control});

  @override
  State<CardSwiperControl> createState() => _CardSwiperControlState();
}

class _CardSwiperControlState extends State<CardSwiperControl> {
  final _controller = CardSwiperController();

  @override
  void initState() {
    super.initState();
    widget.control.addInvokeMethodListener(_invokeMethod);
  }

  @override
  void dispose() {
    widget.control.removeInvokeMethodListener(_invokeMethod);
    _controller.dispose();
    super.dispose();
  }

  Future<dynamic> _invokeMethod(String name, dynamic args) async {
    switch (name) {
      case "swipe":
        _controller.swipe(_directions[args["direction"]]!);
      case "undo":
        _controller.undo();
      default:
        throw Exception("Unknown CardSwiper method: $name");
    }
  }

  @override
  Widget build(BuildContext context) {
    final cards = widget.control.buildWidgets("cards");
    // Hidden cards aren't built: the positions in `cards` of the built ones.
    final positions = [
      for (final (i, card)
          in widget.control.children("cards", visibleOnly: false).indexed)
        if (card.visible) i,
    ];
    if (cards.isEmpty) {
      return LayoutControl(control: widget.control, child: const SizedBox());
    }

    Widget swiper = CardSwiper(
      controller: _controller,
      cardsCount: cards.length,
      numberOfCardsDisplayed:
          widget.control.getInt("visible_cards", 2)!.clamp(1, cards.length),
      isLoop: widget.control.getBool("loop", true)!,
      cardBuilder: (context, index, horizontalPercent, verticalPercent) =>
          cards[index],
      onSwipe: (previousIndex, currentIndex, direction) {
        widget.control.triggerEvent(
          "swipe",
          {"index": positions[previousIndex], "direction": direction.name},
        );
        return true;
      },
    );

    return LayoutControl(control: widget.control, child: swiper);
  }
}
```

`args` is the map that Python passed, with the enum as its value, `"right"`. A swipe from Python
calls `onSwipe` too, so the app's handler sees every swipe, whatever made it.

**3. Add the buttons.** The methods are `async`, so the handlers that call them are too. Undo also
takes the city back out of the trip, so the app remembers the order of the swipes. The finished
app:

```python title="examples/flet_card_swiper_example/src/main.py"
import flet as ft

from flet_card_swiper import CardSwiper, SwipeDirection, SwipeEvent

DESTINATIONS = [
    ("Paris", "France", ft.Icons.LOCATION_CITY, ft.Colors.PINK_300),
    ("Kyoto", "Japan", ft.Icons.TEMPLE_BUDDHIST, ft.Colors.RED_300),
    ("Reykjavík", "Iceland", ft.Icons.LANDSCAPE, ft.Colors.BLUE_300),
    ("Bali", "Indonesia", ft.Icons.BEACH_ACCESS, ft.Colors.TEAL_300),
    ("Zermatt", "Switzerland", ft.Icons.DOWNHILL_SKIING, ft.Colors.INDIGO_300),
    ("Cape Town", "South Africa", ft.Icons.SAILING, ft.Colors.AMBER_400),
]


def destination_card(city: str, country: str, icon: ft.IconData, color: str):
    return ft.Container(
        bgcolor=color,
        border_radius=24,
        content=ft.Column(
            alignment=ft.MainAxisAlignment.CENTER,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Icon(icon, size=96, color=ft.Colors.WHITE),
                ft.Text(
                    city, size=32, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE
                ),
                ft.Text(country, size=18, color=ft.Colors.WHITE),
            ],
        ),
    )


def main(page: ft.Page):
    page.title = "Where to next?"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    trip: list[str] = []
    swiped: list[str] = []
    status = ft.Text("Swipe right to keep a destination, left to skip it.")

    def show_trip():
        if len(swiped) == len(DESTINATIONS):
            status.value = f"Your trip: {', '.join(trip) or 'nowhere yet'}"
        else:
            status.value = f"Kept: {', '.join(trip) or 'none yet'}"

    def handle_swipe(e: SwipeEvent):
        city = DESTINATIONS[e.index][0]
        swiped.append(city)
        if e.direction == SwipeDirection.RIGHT:
            trip.append(city)
        show_trip()

    swiper = CardSwiper(
        cards=[destination_card(*d) for d in DESTINATIONS],
        loop=False,
        width=320,
        height=420,
        on_swipe=handle_swipe,
    )

    async def handle_skip():
        await swiper.swipe(SwipeDirection.LEFT)

    async def handle_keep():
        await swiper.swipe(SwipeDirection.RIGHT)

    async def handle_undo():
        if swiped:
            await swiper.undo()
            city = swiped.pop()
            if city in trip:
                trip.remove(city)
            show_trip()

    page.add(
        swiper,
        ft.Row(
            alignment=ft.MainAxisAlignment.CENTER,
            controls=[
                ft.IconButton(
                    ft.Icons.CLOSE, icon_color=ft.Colors.RED, on_click=handle_skip
                ),
                ft.IconButton(ft.Icons.UNDO, on_click=handle_undo),
                ft.IconButton(
                    ft.Icons.FAVORITE, icon_color=ft.Colors.GREEN, on_click=handle_keep
                ),
            ],
        ),
        status,
    )


ft.run(main)
```

Rebuild and run. Swipe with the mouse or the buttons, change your mind with undo, and see your trip
when the stack is empty.

Your project now matches the [finished project](https://github.com/flet-dev/flet/tree/main/sdk/python/examples/extend/flet-card-swiper).

## Next steps

- [Extension structure](structure.md): what each file does, and the names that must match between
  Python, Dart and the package.
- [Controls and properties](controls.md), and [Events and methods](events-and-methods.md): the
  other property types, values that the user changes in the widget, and methods that return
  results.
- [Publish an extension](publishing.md), so that other apps can install it, and help people find
  it.
