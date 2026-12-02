---
title: "SegmentedButton: selected property is a set"
---

# `SegmentedButton`: `selected` property is a set

:::note
This guide is accurate as of Flet 1.2.0. Later releases might add new APIs or
additional migration paths.

The [breaking changes and deprecations index](../index.md) lists the guides created for each release.
:::

## Summary

[`SegmentedButton.selected`][flet.SegmentedButton.selected] is now a `set[str]`, and
defaults to an empty set. Once the user changes the selection, it holds a `set`, so
code that reads it by index, such as `selected[0]`, fails with a `TypeError`.

A list still works when you create the button or assign `selected`, until the user
changes the selection.

## Context

Selected segments have no order and can't repeat, which is what a set is, and
Flutter's `SegmentedButton` takes a `Set`. Flet 1.0 made `selected` a list because
sets could not be sent to the client. Flet 1.2 sends sets, so `selected` is a set
again, as it was before 1.0.

## Migration guide

Pass a set:

```python
ft.SegmentedButton(
    selected={"day"},
    segments=[
        ft.Segment(value="day", label="Day"),
        ft.Segment(value="week", label="Week"),
    ],
)
```

Read the selection without an index. For a single selection:

```python
def handle_change(e: ft.Event[ft.SegmentedButton]):
    value = next(iter(e.control.selected))
```

Check for a segment with `in`, which works on both lists and sets:

```python
if "week" in button.selected:
    ...
```

## Timeline

- Changed in: `1.2.0`

## References

- Docs: [`SegmentedButton`][flet.SegmentedButton]
- Release notes: [Flet 1.2.0](../../release-notes.md)
