---
title: "DropdownM2: fit_parent_size and text_vertical_align are removed"
---

# `DropdownM2`: `fit_parent_size` and `text_vertical_align` are removed

:::note
This guide is accurate as of Flet 1.2.0. Later releases might add new APIs or
additional migration paths.

The [breaking changes and deprecations index](../index.md) lists the guides created for each release.
:::

## Summary

[`fit_parent_size`][flet.TextField.fit_parent_size] and
[`text_vertical_align`][flet.TextField.text_vertical_align] moved from
[`FormFieldControl`][flet.FormFieldControl] to [`TextField`][flet.TextField], and
[`CupertinoTextField`][flet.CupertinoTextField] inherits them.
[`DropdownM2`][flet.DropdownM2] no longer accepts them: passing either one raises a
`TypeError`.

## Context

Only text fields use these two properties. `DropdownM2` accepted them and ignored
them, and declaring them on the base class hid them from the `TextField` docs page.

## Migration guide

Remove `fit_parent_size` and `text_vertical_align` from the arguments passed to
`DropdownM2`, including arguments shared with a `TextField`. The dropdown looks the
same, because it ignored both.

Before:

```python
ft.DropdownM2(
    label="Color",
    options=[ft.dropdownm2.Option(key="red"), ft.dropdownm2.Option(key="blue")],
    text_vertical_align=ft.VerticalAlignment.START,
)
```

After:

```python
ft.DropdownM2(
    label="Color",
    options=[ft.dropdownm2.Option(key="red"), ft.dropdownm2.Option(key="blue")],
)
```

## Timeline

- Changed in: `1.2.0`

## References

- Docs: [`TextField`][flet.TextField], [`DropdownM2`][flet.DropdownM2]
- Pull request: [#7211](https://github.com/flet-dev/flet/pull/7211)
- Release notes: [Flet 1.2.0](../../release-notes.md)
