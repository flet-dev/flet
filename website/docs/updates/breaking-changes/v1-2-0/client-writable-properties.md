---
title: "Extensions: properties sent from Dart must be declared"
---

# Extensions: properties sent from Dart must be declared

:::note
This guide is accurate as of Flet 1.2.0. Later releases might add new APIs or
additional migration paths.

The [breaking changes and deprecations index](../index.md) lists the guides created for each release.
:::

## Summary

Starting with Flet 1.2.0, Python applies a property that a control's Dart code sends
with `updateProperties()` only if its Python field is marked with [`ClientPolicy.WRITABLE`][flet.ClientPolicy.WRITABLE], as in
`Annotated[..., ft.ClientPolicy.WRITABLE]`. Every other property sent by a client is ignored.
[`ClientPolicy`][flet.ClientPolicy] describes each marker.

All controls that ship with Flet declare theirs. A control from an extension has to do
the same if its Dart code sends values to Python. Without the declaration, the widget
shows the new value, but the Python field keeps the old one. For example,
`e.control.value` is out of date in an event handler.

Flet logs a warning, once per control class and field, when it ignores a value for a field
whose annotation omits `ft.ClientPolicy.WRITABLE`. For example:

```text
Ignored a value a client sent for Rating.stars. If the control's Dart code updates this property, mark its Python field with Annotated[..., ft.ClientPolicy.WRITABLE].
```

An extension's `on_*` handlers receive ordinary Dart events by default. Use
[`ClientPolicy.ENABLED_ONLY`][flet.ClientPolicy.ENABLED_ONLY] or [`ClientPolicy.SERVER_ONLY_EVENT`][flet.ClientPolicy.SERVER_ONLY_EVENT] on handlers with the restrictions described
in the [migration guide](#migration-guide).

## Background

A client decides what it sends, and on the web anyone can connect one. Python used to
apply every property it received, including private attributes and fields no widget ever
updates, such as `Control.data`, `Page.client_ip` and the state behind `Page.auth`. It also
changed value objects in place, including ones an app shares between sessions, and ran any
event on any control. Apps could therefore be made to run a handler on state chosen by the
client.

## Migration guide

For a widget that reports the selected rating, keep the existing Dart call:

```dart
widget.control.updateProperties({"stars": stars});
```

Mark the corresponding Python field and keep its existing type and default:

```python
from typing import Annotated

import flet as ft


@ft.control("Rating")
class Rating(ft.LayoutControl):
    stars: Annotated[int, ft.ClientPolicy.WRITABLE] = 0
```

Use the enum member directly in `Annotated`. Keep the existing field type,
validation rules, and `field(...)` options.

Subclasses inherit the marker with the field. If a subclass redeclares the field, its
new annotation determines whether the client can write it. To accept updates in just
one widget, mark the field on that subclass and preserve the inherited default and
constructor options.

Add [`ClientPolicy.ENABLED_ONLY`][flet.ClientPolicy.ENABLED_ONLY] to each field or handler the widget updates or
calls only while enabled. Flet checks both the control and its ancestors.
Add [`ClientPolicy.EDITABLE_ONLY`][flet.ClientPolicy.EDITABLE_ONLY] to the fields and handlers a widget with a `read_only` field
doesn't update or call while read-only.
Use [`ClientPolicy.SERVER_ONLY_EVENT`][flet.ClientPolicy.SERVER_ONLY_EVENT] for events dispatched exclusively by Python,
such as a notification that the server has saved a rating. Add
[`ClientPolicy.CLOSE_ONLY`][flet.ClientPolicy.CLOSE_ONLY] to a `bool` field the widget only sets to `False`, such as
the `open` of a panel a user can close but not open; Python ignores a `True` from the
client. The `open` of a `DialogControl` subclass already has both markers, unless the
subclass redeclares `open`: then its declaration needs `ft.ClientPolicy.WRITABLE`, and
keeps `CLOSE_ONLY`.

```python
from typing import Annotated, Optional

import flet as ft


@ft.control("Rating")
class Rating(ft.LayoutControl):
    stars: Annotated[int, ft.ClientPolicy.WRITABLE, ft.ClientPolicy.ENABLED_ONLY] = 0
    on_change: Annotated[
        Optional[ft.ControlEventHandler["Rating"]], ft.ClientPolicy.ENABLED_ONLY
    ] = None
    on_saved: Annotated[
        Optional[ft.ControlEventHandler["Rating"]], ft.ClientPolicy.SERVER_ONLY_EVENT
    ] = None
```

Subclasses retain inherited `ENABLED_ONLY`, `SERVER_ONLY_EVENT` and `CLOSE_ONLY`
restrictions when they redeclare a field to change its default or refine its handler type.

Once Python counts a dialog as closed, it ignores the dialog's own events, such as
`change`, as it does for a hidden control; `dismiss` still arrives. If
the Dart code of a dialog or picker reports a pick when it closes, report it while the
dialog is still open: send the value, trigger `change`, then send `open=False` and
trigger `dismiss`. Code that sends the value and `open=False` together and triggers
`change` afterwards still updates the value, but Python drops its `change`:

```dart
void onClosed(DateTime? picked) {
  if (picked != null) {
    widget.control.updateProperties({"value": picked});
    widget.control.triggerEvent("change", picked);
  }
  widget.control.updateProperties({"open": false});
  widget.control.triggerEvent("dismiss", picked == null);
}
```

Python checks each event when it arrives, so `change` is accepted even if `open=False`
is applied before its handler runs. The handler can then see `open` as `False`, as in
earlier releases.

Upgrade a separately deployed client, such as a custom Flutter app built against an
earlier `flet` package, together with the Python server: its pickers still use the
earlier order and their `on_change` doesn't run.

An extension using these policies needs `flet>=1.2.0`.

Controls written only in Python need no change.

## Other changes

These affect what a client can do, and may matter to an app:

- **Hidden controls.** Python ignores what a client sends for a control that has
  `visible=False`, is inside one, or is inside a closed dialog. The exceptions are the
  `blur`, `dismiss`, `drag_complete`, `animation_end`, `size_change`, `hover`, `enter` and
  `exit` events, and `open` for a dialog that is closing. `Page.visible` has no effect, as
  on the client, and a service or the `Window` is never treated as hidden.
- **Disabled controls.** For the controls that declare it, Python ignores the events and
  values their widget holds back while the control or an ancestor is disabled, such as
  `click` and `long_press` of a button, or `value` and `change` of a `TextField`. Widgets
  that keep working while disabled, such as `GestureDetector`, `SearchBar`, `AutoComplete`
  and the date and time pickers, are unaffected.
- **Read-only controls.** Python ignores `value` and `change` of a read-only control
  that ships with Flet, such as a `TextField` with `read_only=True`. An extension marks
  its own with `ft.ClientPolicy.EDITABLE_ONLY`.
- **Dialogs.** A client can close a dialog, but not open one. A closed dialog accepts
  more than a hidden control does, so a `DatePicker` that was never opened doesn't
  run `on_change`.
- **Events only Python triggers.** Python ignores `connect`, `disconnect`, `close`,
  `login`, `logout` and `views_pop_until` on the page when they come from a client. An
  extension can mark its own Python-originated event handlers with `ft.ClientPolicy.SERVER_ONLY_EVENT`.
- **Values of the wrong type.** Python ignores a `dict` or `list` sent for a field that
  holds a single value.
- **Values and events on their way.** A click or a value already on its way when a handler
  disables or hides the control is ignored, and this goes by the state in Python, even if
  the client hasn't received it yet: call `update()` before a long `await` after disabling a
  field. For a value, the client gets the server's value back, so the widget and the Python
  field stay the same.
- **Nested values.** A client's update of a nested value, such as `Page.media` or
  `TextField.selection`, replaces it with a copy, so a shared object is never changed.
  Read `page.media` when you need it instead of keeping a reference to it. In declarative
  apps, a value object declared as a constant is sent again on the next render, like any
  other declared value.
- **Client-supplied ids.** `DragTargetEvent.src` is `None` unless the source is a
  `Draggable`, in the same group for an accepted drop. `ContextMenuSelectEvent.item` is
  `None` unless the item belongs to that menu.

These rules follow what a real client does, so they don't replace authorization in your
app. See [Security](../../../publish/web/dynamic-website/index.md#security).

## Timeline

- Changed in: `1.2.0`

## References

- Docs: [Sending values to Python](../../../extend/events-and-methods.md#values-the-user-changes)
- API: [`ClientPolicy`][flet.ClientPolicy]
- Release notes: [Flet 1.2.0](../../release-notes.md)
