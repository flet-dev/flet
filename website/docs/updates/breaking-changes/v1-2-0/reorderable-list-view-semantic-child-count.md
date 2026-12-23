---
title: "ReorderableListView: semantic_child_count is removed"
---

# `ReorderableListView`: `semantic_child_count` is removed

:::note
This guide is accurate as of Flet 1.2.0. Later releases might add new APIs or
additional migration paths.

The [breaking changes and deprecations index](../index.md) lists the guides created for each release.
:::

## Summary

[`ReorderableListView`][flet.ReorderableListView] no longer accepts
`semantic_child_count`: passing it raises a `TypeError`.

## Context

`ReorderableListView` inherits its properties from [`ListView`][flet.ListView],
including [`semantic_child_count`][flet.ListView.semantic_child_count]. Flutter's
`ReorderableListView` has no such setting, so the value was ignored.

## Migration guide

Remove `semantic_child_count` from the arguments passed to `ReorderableListView`.
Nothing changes on screen or for screen readers, since the value was ignored.

## Timeline

- Removed in: `1.2.0`

## References

- Issue: [#6439](https://github.com/flet-dev/flet/issues/6439)
- Pull request: [#7227](https://github.com/flet-dev/flet/pull/7227)
- Docs: [`ReorderableListView`][flet.ReorderableListView]
- Release notes: [Flet 1.2.0](../../release-notes.md)
