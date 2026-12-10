---
title: "ResizablePanel: default_size is deprecated"
---

# `ResizablePanel`: `default_size` is deprecated

:::note
This guide is accurate as of Flet 1.2.0. Later releases might add new APIs or
additional migration paths.

The [breaking changes and deprecations index](../index.md) lists the guides created for each release.
:::

## Summary

In `flet-shadcn-ui`, [`ResizablePanel.default_size`][flet_shadcn_ui.ResizablePanel.default_size]
is deprecated in favor of [`ResizablePanel.size`][flet_shadcn_ui.ResizablePanel.size].

Setting `default_size` logs a deprecation warning. It still sets the panel's
starting size when `size` is not set, so existing apps keep working.

## Context

`default_size` was read only when the panel group was first shown, so an app
could not change a panel's size afterwards, and could not read the size the user
dragged it to.

`size` covers both. Setting it moves the panel at any time, and when the user
drags a divider, or double-taps one to reset it, the new size is written back to
it. [`ResizablePanelGroup.on_resize`][flet_shadcn_ui.ResizablePanelGroup.on_resize]
reports the new sizes of all panels.

## Migration guide

Rename `default_size` to `size`:

```python
shad.ResizablePanelGroup(
    width=500,
    height=200,
    panels=[
        shad.ResizablePanel(size=0.3, content=ft.Text("One")),
        shad.ResizablePanel(size=0.7, content=ft.Text("Two")),
    ],
)
```

The same rules apply to `size` as to `default_size`: it is between `0` and `1`,
within the panel's `min_size` and `max_size`, and the sizes of all panels add up
to `1`.

To change the sizes later, set `size` on each panel and update the group:

```python
group.panels[0].size = 0.5
group.panels[1].size = 0.5
group.update()
```

## Timeline

- Deprecated in: `1.2.0`
- Removal in: `1.5.0`

## References

- Issue: [#7095](https://github.com/flet-dev/flet/issues/7095)
- Pull request: [#7196](https://github.com/flet-dev/flet/pull/7196)
- Docs: [`ResizablePanel`][flet_shadcn_ui.ResizablePanel],
  [`ResizablePanelGroup`][flet_shadcn_ui.ResizablePanelGroup]
- Release notes: [Flet 1.2.0](../../release-notes.md)
