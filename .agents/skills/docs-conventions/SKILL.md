---
name: docs-conventions
description: Use when writing or reviewing Flet documentation, including Python docstrings (Google style, reST roles, admonitions), Markdown docs (cross-references, images, code examples), and sidebar navigation.
---

# Documentation Conventions

Docs live in `website/docs/`. Docusaurus renders them as the website.

## Python Docstrings

Use **Google style** docstrings with sections: `Args:`, `Returns:`, `Raises:`, `Note:`, `Example:`, `Warning:`.

In `Args:`, `Returns:`, `Yields:` and `Raises:`, indent every line after an entry's first by 4 more
spaces. The docs parser drops a line that isn't indented in `Args:` and `Raises:`, and the website
shows it as a separate return value in `Returns:`:

```python
"""
Args:
    url: The URL to open, which must be absolute and use a scheme
        that an installed app handles.

Returns:
    `True` if an app opened the URL, or `False` if none is installed
        for its scheme.
"""
```

## Cross-references

### reST roles

Prefer these in Python docstrings. CrocoDocs renders them as links in
the API docs and they keep authoring terse when the auto-derived label is acceptable.

**Supported roles:** `:class:`, `:attr:`, `:meth:`, `:func:`, `:data:`, `:mod:`

```python
"""
If a parent is a :class:`~flet.ResponsiveRow`, this property determines
how many virtual columns the control spans.

See :attr:`value` or :attr:`flet.Text.size` for the current selection.

Calls :meth:`flet.Page.update` after modifying controls.
"""
```

**Rules:**

- **Qualified reference:** `:attr:`flet.Page.route`` — links to the member, displays inline code `Page.route`
- **Extension reference:** `:attr:`flet_map.Map.animation_curve`` — links to the extension member, displays inline code `Map.animation_curve`
- **Avoid `~` on members (`:attr:`, `:meth:`, etc.):** `:attr:`~flet.Page.route`` displays only `route`, hiding the class in the docs and IDE tooltips. On `:class:` it makes no difference
  - **Exception:** use it for a member the documented class inherits, where showing the parent would mislead. In `TextField`, `:attr:`~flet.FormFieldControl.label`` displays `label`, which is a `TextField` property too
- **Local member (same class):** `:attr:`value`` — no qualifier needed
- **Method with parens:** `:meth:`update`` — do NOT include `()` in the target

For plain class references like `:class:`flet.Page`` and extension references like
`:class:`flet_map.Map``, the website strips leading public package aliases automatically,
so they display as inline code `Page` and `Map`.

**Not supported:**

- Custom labels like `:class:`my label <flet.Page>`` — the label is always auto-derived from the target
- Roles for symbols not in CrocoDocs API data degrade to inline code

### Xrefs

Reference-style Markdown links of the form `[label][key]`, where `key` is the
fully-qualified dotted symbol path (same form as reST role targets).

Use as the default form for linking to API symbols from Markdown docs
(`.md` / `.mdx`).

Examples:

```markdown
Class: [`Page`][flet.Page]
Attribute: [`route`][flet.Page.route]
Method: [`Page.update()`][flet.Page.update]
Extension: [`Video.controls`][flet_video.Video.controls]
Plain text: [the route attribute][flet.Page.route]
```

**When to prefer over the other forms:**

- **Flexible labels** — the first `[ ]` accepts any text or inline code, unlike reST roles whose label is always auto-derived from the target
- **Path-independent** — keys are dotted symbol paths, so links don't break when source files are moved, renamed, or restructured (unlike Markdown link paths with `../` and `#flet.X.y` anchors)
- **Terser** than Markdown links to the same symbol — no relative path or anchor to maintain
- **Greppable** — searching for the dotted key finds every reference to that symbol across all docs

**Rules:**

- The label (inside the first `[ ]`) is the rendered text — inline code or plain text
- The key (inside the second `[ ]`) is the fully-qualified dotted path; do NOT include `()` for methods
- Unresolved keys render as broken reference-style links (silent fallback) — verify with a build or `yarn crocodocs:generate`

### Markdown links

Fallback for cases xrefs cannot cover:

- docs-only Python strings — the `docs_reason` parameter of `@deprecated`, extracted validation messages, or short admonition text
- links to non-API content (other doc pages, external URLs, anchors that aren't API symbols)
- when the xref entry is missing and you need a working link before regenerating

Use relative `.md` paths with dot-format anchors.

### What to link

On each page, link the first mention of every documented name, so readers can look it up:

- Python classes, properties, methods and types: xrefs.
- `flet` commands, such as `flet build`: their page, `../cli/flet-build.md`.
- Dart symbols of the `flet` package: its API reference on pub.dev, under
  `https://pub.dev/documentation/flet/latest/flet/`:
  - a class: `Control-class.html`;
  - a member: `Control/triggerEvent.html`;
  - a member of a Dart extension: the extension's name, such as `LiteralParsers/getInt.html` for
    `getInt`, which `extension LiteralParsers on Control` declares;
  - a function or an enum: `parseEnum.html`, `BootStage.html`.
- Flutter's own classes, such as `StatefulWidget`: `https://api.flutter.dev`. A wrapped package's
  classes: its API reference on pub.dev.

A mention in a code block doesn't count: link the name in the text around it. Check new external
links with `curl -s -o /dev/null -w '%{http_code}' <url>`. A Dart symbol added since the last
release has no page until the next release is published.

Examples:

```markdown
Control: [`Page`](../controls/page.md)
Type: [`DragTargetEvent.global_position`](../types/dragtargetevent.md#flet.DragTargetEvent.global_position)
Plain text: [route](../controls/page.md#flet.Page.route)
Method: [`Page.update()`](../controls/page.md#flet.Page.update)
```

## Admonitions in docstrings

Google-style section headers render as Docusaurus admonitions:

```python
"""
Note:
    Has effect only if the direct parent is a :class:`~flet.Column`.

Warning:
    This property is deprecated. Use :attr:`new_prop` instead.

Example:
    Setting up a basic layout:
    ``ft.Column(controls=[ft.Text("Hello")])``
"""
```

Supported kinds: `Note`, `Warning`, `Danger`, `Tip`, `Info`.
Unsupported kinds (e.g. `Limitation`, `Example`) are normalized to `note`.
Empty admonitions are skipped.

## Inherited properties a class doesn't support

When a class inherits a property it can't support, such as one its Flutter widget has no setting
for, take the property out of the class's constructor instead of documenting that it has no effect.
Redeclare it with every `field()` option that turns it off, and keep a short docstring for readers
of the code:

```python
semantic_child_count: Optional[int] = field(
    default=None, init=False, repr=False, compare=False, metadata={"skip": True}
)
"""
Not available: the list can't set the number of children that contribute
semantic information.
"""
```

- `init=False`: passing it to the constructor raises a `TypeError`.
- `repr=False` and `compare=False`: the class's repr and `==` leave it out.
- `metadata={"skip": True}`: a value set on the attribute afterwards is never sent to the client.
- CrocoDocs hides a field that a class redeclares from a base class with `init=False`, so the class's
  page doesn't list it, while the base class's page still does. A field that is `init=False` in its
  own class, such as a read-only value, is still documented.
- Code that passed the property now fails, so it's a breaking change: add a migration guide and a
  changelog entry, as `flet-deprecation` describes under "Release Docs Updates", with the guide
  under the release's "Breaking changes".

## Admonitions

```markdown
:::note
Basic note without title.
:::

:::warning[Important]
Warning with a custom title.
:::
```

Supported types: `note`, `info`, `tip`, `warning`, `danger`.

## Front matter

```yaml
---
class_name: "flet.Container"
examples: "controls/container"
example_images: "test-images/examples/material/golden/macos/container"
example_media: "examples/controls/container/media"
title: "Container"
---
```

- `examples` — root-relative path under `sdk/python/examples/`
- `example_images` / `example_media` — root-relative under `website/static/docs/`

## Images

Use the CrocoDocs `Image` component. Paths without `../` are resolved against `/docs/`:

```jsx
import {Image} from '@site/src/components/crocodocs';

<Image src={frontMatter.example_images + '/image_for_docs.png'} width="55%" />
```

For absolute paths (one-off assets in `static/`):

```jsx
<Image src="/docs/assets/controls/charts/bar-chart-diagram.svg" width="65%" />
```

## Code examples

```jsx
import {CodeExample} from '@site/src/components/crocodocs';

<CodeExample path={frontMatter.examples + '/example_1.py'} />
```

Paths are relative to the configured `examples_root` (`sdk/python/examples/`).

Code written in a page follows the same style as the examples:

- Optional types use `X | None`, not `Optional[X]`.
- Event handlers are named `handle_<event>`, such as `handle_swipe` for `on_swipe` or
  `handle_skip` for a Skip button's `on_click`.
- Example names are realistic: a control is named for what it is, such as `CardSwiper`, without a
  `Flet` prefix.
- Format the Python code as ruff does, with 88-character lines.

## File trees

Write a file tree as `tree` prints it, in a `tree` code block. The `remark-file-tree` plugin
renders it with icons and connector lines, and the Markdown stays readable on GitHub:

````markdown
```tree
my_app/
├── pyproject.toml
└── src/
    └── main.py      # the app
```
````

- Indent each level by 4 characters: `├── `, `└── `, `│   ` or spaces.
- End folder names with `/`. An entry with entries under it is a folder too.
- Text after ` # ` is a note, shown next to the entry, or under it in a narrow column. Backticks
  in a note render as inline code.
- `title="..."` after `tree` adds a caption.
- A note may end with `(N)!`, or be only that, for a longer note: the entry gets the marker of
  annotated code blocks, which opens item N of the numbered list after the tree. Use it for notes
  with links or more than a few words, and keep short notes inline:

  ````markdown
  ```tree
  my_app/
  ├── pyproject.toml   # the app's settings (1)!
  └── src/
      └── main.py      # the app
  ```

  1. The name, the dependencies and the build settings. See [Publish](../publish/index.md).
  ````

## Inline HTML

Use `<kbd>...</kbd>` in Python docstrings for keyboard keys, for example
`<kbd>Enter</kbd>` or `<kbd>Shift</kbd>`. CrocoDocs preserves this tag in API
docs.

## Sidebar Navigation

Edit `website/sidebars.yml` to change navigation structure:

```yaml
docs:
  Reference:
    Controls:
      _generated_index:
        title: Controls
        slug: /controls
        description: Browse the complete catalog of controls available in Flet.
      Core:
        _generated_index:
          title: Core controls
          slug: /controls/core
          description: ...
        Column: controls/column.md
      Material:
        _generated_index: ...
        AlertDialog: controls/alertdialog.md
      Cupertino:
        _generated_index: ...
        CupertinoButton: controls/cupertinobutton.md
      Shadcn:
        _index: controls/shadcnui/index.md
        Button: controls/shadcnui/button.md
      Fluent:
        _index: controls/fluentui/index.md
        Button: controls/fluentui/button.md
      Extensions:
        _generated_index: ...
        Charts: ...
```

Reference → Controls has six folders, in this order: **Core**, **Material**, **Cupertino**, **Shadcn**, **Fluent** and **Extensions** (Extensions always last). Core, Material, Cupertino and Extensions use `_generated_index` (a card grid); Shadcn and Fluent have their own overview pages via `_index`. When adding a control, keep entries alphabetical inside the folder and pick the folder from where the control's Python class lives:

- `flet/controls/core` → **Core**; `flet/controls/material` → **Material**; `flet/controls/cupertino` → **Cupertino**.
- Built-in controls outside those packages (`Page`, `MultiView`, `Router`) → **Core**.
- Controls from extension packages (`flet-charts`, `flet-map`, `flet-color-pickers`, ...) → **Extensions**, even when they look Material (for example ColorPicker).
- `flet-shadcn-ui` controls → **Shadcn** (label is capitalized "Shadcn").
- `flet-fluent-ui` controls → **Fluent**.
- Exception: `Container` lives in `flet/controls/material` but is listed under **Core**.

Sub-controls (controls that can only be used inside a specific parent control, e.g. `DataCell`, `TableColumn`, `MenuItem`) get their own page, nested under the parent's entry with `_index` pointing at the parent page. One page documents exactly one class; never add a second class's `ClassSummary`/`ClassMembers` to a page.

Sidebar folders only affect navigation: doc URLs come from file paths, so a page stays at `/docs/controls/<name>` whichever folder lists it. Do not move doc files into `core/`, `material/` or `cupertino/` subdirectories.

After editing, regenerate `sidebars.js`:

```bash
cd website && yarn crocodocs:generate
```
