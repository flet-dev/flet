---
title: "Extending Flet"
sidebar_label: "Overview"
---

Flet's controls are built on [Flutter widgets](https://docs.flutter.dev/ui/widgets). When a widget
or a native API you need has no Flet control, you can add one yourself: an **extension** wraps a
Flutter package, such as one from [pub.dev](https://pub.dev), or Dart code of your own, and gives it
a Python API. Your apps then use its controls like Flet's own.

## What an extension is

An extension is a Python package that contains two parts:

- **Python classes**, one per control, that your app creates and changes. Declared with
  [`@ft.control`][flet.control], they declare the control's properties, events and methods.
- **A Flutter package** that renders each control. It builds the widget from the properties Python
  sets, sends events back, and answers method calls.

The two parts talk through Flet's protocol: Python sends property changes and method calls, Flutter
sends events and the values the user changes.

```mermaid
flowchart LR
    subgraph py["Python package (your app's process)"]
        A["@ft.control(&quot;CardSwiper&quot;)<br/>class CardSwiper(ft.LayoutControl)"]
    end
    subgraph fl["Flutter package (the app's client)"]
        B["case &quot;CardSwiper&quot;:<br/>CardSwiperControl(control)"]
    end
    A -- "properties, method calls" --> B
    B -- "events, changed values" --> A
```

The Flutter part has to be compiled into the app's client. The prebuilt client that [`flet run`](../cli/flet-run.md)
downloads only contains Flet's own controls and its [built-in extensions](built-in-extensions.md),
so an app that uses your extension runs with [`flet build`](../cli/flet-build.md) or
[`flet debug`](../cli/flet-debug.md), which build a client that includes it. A client without it
shows the control as [`Unknown control`](../troubleshooting.md#unknown-control).

## What an extension can add

- **Controls** that appear on the page, such as a chart, a map or a video player. See
  [Controls and properties](controls.md).
- **Dialogs and popups** that the app opens with [`page.show_dialog()`][flet.BasePage.show_dialog].
- **Services** without a visible widget, such as access to the flashlight, sensors or secure
  storage. See [Services](services.md).
- **Build settings** that apps need for the Flutter package, such as Android Gradle options. See
  [Build settings](build-settings.md).
- **Boot screens**, shown while a packaged app starts. See [Boot screens](boot-screens.md).
- **App-wide widgets**, such as a design system's theme, around every page. See
  [App-wide widgets](app-wide-widgets.md).

## Where to start

You need some Flutter and Dart: enough to read a package's documentation and write a widget that
uses it. The [Flutter documentation](https://docs.flutter.dev/get-started) covers both. You don't
need to install Flutter yourself: `flet build` installs the version it needs.

Both sides have an API reference: this site documents the Python classes, such as
[`ft.LayoutControl`][flet.LayoutControl], and pub.dev the [`flet` Dart package](https://pub.dev/documentation/flet/latest/flet/), such as
[`Control`](https://pub.dev/documentation/flet/latest/flet/Control-class.html), whose getters read the properties.

1. [Create an extension](user-extensions.md) from the template, and wrap a Flutter package.
2. Read [Extension structure](structure.md) for what each file does and the names that must match.
3. Add properties, events and methods: [Controls and properties](controls.md),
   [Events and methods](events-and-methods.md).
4. [Publish](publishing.md) it, so other apps can install it, and list it in Awesome Flet.

Flet's [built-in extensions](built-in-extensions.md) are extensions too, built in the same way:
their source is a good place to see how a feature is done.
