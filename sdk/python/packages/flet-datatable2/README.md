# flet-datatable2

[![pypi](https://img.shields.io/pypi/v/flet-datatable2.svg)](https://pypi.python.org/pypi/flet-datatable2)
[![downloads](https://static.pepy.tech/badge/flet-datatable2/month)](https://pepy.tech/project/flet-datatable2)
[![python](https://img.shields.io/badge/python-%3E%3D3.10-%2334D058)](https://pypi.org/project/flet-datatable2)
[![license](https://img.shields.io/badge/License-Apache_2.0-green.svg)](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-datatable2/LICENSE)

> **Deprecated since Flet 1.2.0, to be removed in Flet 1.5.0.**
> `DataTable2` is now part of Flet: use [`ft.DataTable`](https://flet.dev/docs/controls/datatable/)
> with `scroll` set. See the [migration guide](https://flet.dev/docs/updates/breaking-changes/v1-2-0/datatable2-merged-into-datatable).

This package keeps existing apps working: `DataTable2`, `DataColumn2` and `DataRow2` are now
thin wrappers that send Flet's own `DataTable`, `DataColumn` and `DataRow`, with their renamed
properties mapped, and warn that they are deprecated. The package no longer has a Flutter part,
so `flet build` doesn't need to bundle an extension for it.

## Migrating

| flet-datatable2 | Flet 1.2 |
|---|---|
| `fdt.DataTable2(...)` | `ft.DataTable(scroll=ft.ScrollMode.AUTO, ...)` |
| `fdt.DataColumn2(size=S, fixed_width=w)` | `ft.DataColumn(size=ft.DataColumnSize.S, width=w)` |
| `fdt.DataRow2(specific_row_height=h, on_tap=...)` | `ft.DataRow(height=h, on_tap=...)` |
| `data_row_height=h` | `data_row_min_height=h, data_row_max_height=h` |
| `min_width=w` | `min_content_width=w` |
| `bottom_margin=m` | `bottom_padding=m` |
| Both `visible_*_scroll_bar` flags set to `True` | `scroll=ft.ScrollMode.ALWAYS` |
| `fdt.DataColumnSize` | `ft.DataColumnSize` |
| Every other property | Same name on `ft.DataTable` |

`DataColumn.width` includes all cell padding. To preserve a legacy fixed column's
rendered width, start with `max(50, fixed_width)` and include any outside table
margin on that column. For example, a last column with `fixed_width=80` and
the default 24-pixel horizontal margin becomes `width=104`.

The deprecated wrapper also supports setting scrollbar visibility separately
for each axis. On the core table, `scroll` applies to both axes.

Then remove `flet-datatable2` from your project's dependencies.
