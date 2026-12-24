---
class_name: "flet.DataTable"
examples: "controls/material/data_table"
example_images: "test-images/examples/controls/material/golden/macos/datatable"
title: "DataTable"
---

import {ClassMembers, ClassSummary, CodeExample, Image} from '@site/src/components/crocodocs';

<ClassSummary name={frontMatter.class_name} image={frontMatter.example_images + '/image_for_docs.png'} imageCaption="DataTable" imageWidth="25%"/>

## Examples

<CodeExample path={frontMatter.examples + '/data_table/main.py'} language="python" />

<Image src={frontMatter.example_images + '/basic.png'} width="40%" />

<CodeExample path={frontMatter.examples + '/spacing/main.py'} language="python" />

<Image src={frontMatter.example_images + '/spacing_flow.gif'} width="55%" />

<CodeExample path={frontMatter.examples + '/adaptive_row_heights/main.py'} language="python" />

<Image src={frontMatter.example_images + '/adaptive_row_heights.png'} width="55%" />

<CodeExample path={frontMatter.examples + '/sortable_and_selectable/main.py'} language="python" />

<Image src={frontMatter.example_images + '/sortable_and_selectable.png'} width="55%" />

<CodeExample path={frontMatter.examples + '/handling_events/main.py'} language="python" />

<Image src={frontMatter.example_images + '/handling_events_flow.gif'} width="55%" />

## Scrolling mode

By default, a `DataTable` is as big as its content and scrolls with its parent, such as a
[`Column`][flet.Column] with [`scroll`][flet.ScrollableControl.scroll] set.

Set [`scroll`][flet.DataTable.scroll] to switch the table to scrolling mode. The table then
fills its parent and scrolls itself in both directions:

- the heading row stays on top, and more rows can too ([`fixed_top_rows`][flet.DataTable.fixed_top_rows]);
- the first columns can stay on the left ([`fixed_left_columns`][flet.DataTable.fixed_left_columns]);
- columns share the table width by their [`size`][flet.DataColumn.size] (S, M or L), or have a
  fixed [`width`][flet.DataColumn.width];
- rows can have their own [`height`][flet.DataRow.height], [`decoration`][flet.DataRow.decoration]
  and tap events, such as [`on_tap`][flet.DataRow.on_tap] and
  [`on_secondary_tap`][flet.DataRow.on_secondary_tap].

Properties that work only in scrolling mode say so in their description.

A table in scrolling mode needs a bounded height: give it [`expand`][flet.Control.expand] or a
[`height`][flet.LayoutControl.height]. Inside a scrolling `Column`, it shows an error instead.

```python
ft.DataTable(
    scroll=ft.ScrollMode.AUTO,
    expand=True,
    fixed_left_columns=1,
    columns=[
        ft.DataColumn(ft.Text("Name"), size=ft.DataColumnSize.L),
        ft.DataColumn(ft.Text("Qty"), numeric=True, width=80),
    ],
    rows=[...],
)
```

:::note
Scrolling mode replaces `DataTable2` from the deprecated `flet-datatable2` package. See
[DataTable2 is now DataTable with `scroll`](/docs/updates/breaking-changes/v1-2-0/datatable2-merged-into-datatable).
:::

<CodeExample path={frontMatter.examples + '/scrolling/main.py'} language="python" />

<Image src={frontMatter.example_images + '/scrolling.png'} width="55%" />

<CodeExample path={frontMatter.examples + '/column_widths/main.py'} language="python" />

<Image src={frontMatter.example_images + '/column_widths.png'} width="65%" />

<CodeExample path={frontMatter.examples + '/empty_state/main.py'} language="python" />

<Image src={frontMatter.example_images + '/empty_state.png'} width="55%" />

<ClassMembers name={frontMatter.class_name} />
