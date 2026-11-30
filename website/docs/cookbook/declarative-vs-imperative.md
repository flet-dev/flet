---
title: "Declarative vs Imperative"
examples: "cookbook/declarative_vs_imperative_crud_app"
---

import {CodeExample} from '@site/src/components/crocodocs';

By default, a Flet app follows an **imperative** approach: you directly change control properties like `visible` and `value`, add or remove controls, and Flet pushes the change to the page for you. That's fine for small apps, but it doesn't scale well — as a screen grows, the logic for keeping related controls in sync gets duplicated across event handlers, and it's easy to miss one and end up with an inconsistent UI.

Flet also supports a **declarative** approach: the state of your app is the single source of truth, and the UI is derived from it. You don't change controls or their properties directly; instead, only change application state, by assigning to [an observable field](#observables) or calling [a hook's setter](#hooks). Flet [components](#components) detect the change and re-render UI that depends on it.

This article shows the same simple "User Manager" app built both ways — imperative and declarative — so you can compare the two approaches directly. It's a classic CRUD app: list users, add a new user, edit inline, and delete:

<figure className="doc-screenshot-figure"><img alt="view" className="doc-screenshot" src="/docs/assets/cookbook/declarative-vs-imperative-crud-app/crud1.png" style={{width: "45%"}} /></figure>

<figure className="doc-screenshot-figure"><img alt="inline edit" className="doc-screenshot" src="/docs/assets/cookbook/declarative-vs-imperative-crud-app/crud2.png" style={{width: "55%"}} /></figure>

## Imperative

In this example, clicking a button changes control properties directly (`visible`, `value`) and adds or removes controls from the page's control list — that's what makes it imperative. Flet pushes each change to the page automatically.

* **Add** creates a new `Item` row from the `first_name`/`last_name` `TextField` values, appends it to `page.controls`, and clears both fields.
* **Edit** resets the `TextField`s to the row's `first_name`/`last_name`, sets `visible=False` on `text`, `edit_button`, and `delete_button`, and `visible=True` on `edit_text`, `save_button`, and `cancel_button` — switching the row into edit mode.
* **Save** copies the two `TextField` values into `first_name`/`last_name` and `text.value`, then sets `visible=True` on `text`, `edit_button`, and `delete_button`, and `visible=False` on `edit_text`, `save_button`, and `cancel_button` — returning to read-only mode with the new values.
* **Cancel** sets `visible=True` on `text`, `edit_button`, and `delete_button`, and `visible=False` on `edit_text`, `save_button`, and `cancel_button` — returning to read-only mode without saving.
* **Delete** removes the row's `Item` instance from `page.controls`.

<CodeExample path={frontMatter.examples + '/imperative/main.py'} language="python" displayTitle={false} />

## Declarative

In [this example](#example), clicking a button doesn't change controls directly. Instead, it changes application state that exists separately from UI. As soon as the state changes, Flet detects it and re-renders UI.

To understand how Flet stores state and detects when it changes, you need to understand the concepts that lay in the declarative approach: [Observables](#observables), [Components](#components), and [Hooks](#hooks).

### Observables

Observables (`@ft.observable`) are classes whose instances hold your application's state. In this "User Manager" app, each `User` instance holds one person's name, and a single `App` instance holds the list of users. The `@ft.observable` decorator makes their attribute and collection changes trackable: assigning to a field like `user.first_name`, or changing a list field like `app.users.append(...)`, notifies the components subscribed to it, triggering them to re-render.

```python
@ft.observable
@dataclass
class User:
    first_name: str
    last_name: str

    def update(self, first_name: str, last_name: str):
        self.first_name = first_name  # notifies subscribed components
        self.last_name = last_name
```

### Components

Components (`@ft.component`) are functions that take arguments — like `user` and `delete_user` in `UserView(user, delete_user)` — and return the controls describing the UI for its current state. Only the arguments that are themselves `@ft.observable` instances, like `user`, get subscribed to; a plain callback like `delete_user` is just passed through.

```python
@ft.component
def UserView(user: User, delete_user) -> ft.Control:
    return ft.Row([
        ft.Text(f"{user.first_name} {user.last_name}"),
        ft.Button("Delete", on_click=lambda: delete_user(user)),
    ])
```

Unlike the imperative example, a component doesn't change an existing control's properties or modify `page.controls`. It just returns a new set of controls each render, and Flet reconciles that against what's already on screen, patching only what changed.

A component renders once when it's first created, and again whenever an observable it's subscribed to — received as an argument, or held via a hook — is changed, or a hook's setter replaces its value; only that component re-renders, not the whole app. On each render, it subscribes again to every such observable. The subscription is to the whole object, not individual fields — which is why, in the example below, editing one user only re-renders its `UserView` (it is subscribed to that one `user`), while adding or deleting re-renders all of `AppView` (it is subscribed to `app`, and a user list change is a change to `app`).

### Hooks

Hooks (`ft.use_state`) hold local state scoped to one component instance — like a row's "editing" flag. A plain local variable won't do the job: it resets on every render, and changing it doesn't trigger one. Calling a hook's setter re-renders that component, using the same mechanism as observables — just scoped to one component.

```python
# Broken: a plain local resets on every render, and changing it doesn't trigger one
@ft.component
def UserView(user: User, delete_user) -> ft.Control:
    is_editing = False
    if not is_editing:
        return ft.Row([
            ft.Text(f"{user.first_name} {user.last_name}"),
            ft.Button("Edit", on_click=lambda: (is_editing := True)),  # no re-render
        ])
    ...

# Correct: hook state survives across renders and triggers one when set
@ft.component
def UserView(user: User, delete_user) -> ft.Control:
    is_editing, set_is_editing = ft.use_state(False)
    if not is_editing:
        return ft.Row([
            ft.Text(f"{user.first_name} {user.last_name}"),
            ft.Button("Edit", on_click=lambda: set_is_editing(True)),
        ])
    ...
```

### Input controls

An input control like a `TextField` has a value that both the user and your code can change. A component can handle it in one of two ways.

**Controlled**: the value lives in state, and `on_change` writes what the user types back to it. This is the recommended way, and what the example below does. The state always matches the screen, so your code sets the text, including to `""`, by changing the state:

```python
@ft.component
def NameField() -> ft.Control:
    name, set_name = ft.use_state("")
    return ft.Row([
        ft.TextField(value=name, on_change=lambda e: set_name(e.control.value)),
        ft.Button("Clear", on_click=lambda: set_name("")),
    ])
```

**Uncontrolled**: the field keeps what the user types, and your code reads its `value` only when it needs it, for example on submit. Pass `value=None`, which keeps the user's text when the component re-renders; with the default `value=""`, a re-render would replace the text with `""`. The `value` stays `None` until the user edits the field or your code clears it, so read it as `field.value or ""`.

Like every control a component returns, an uncontrolled field is read-only for your code: setting its `value` raises an error saying the control is frozen. To empty it, call [`clear()`][flet.TextField.clear]:

```python
@ft.component
def NameForm() -> ft.Control:
    async def submit():
        print(f"Hello, {name.value or 'stranger'}!")
        await name.clear()

    return ft.Row([
        name := ft.TextField(label="Name", value=None),
        ft.Button("Submit", on_click=submit),
    ])
```

### Example

The state lives in instances of two `@ft.observable` classes: `User` (`first_name`, `last_name`) and `App` (`users: list[User]`). `@ft.component` functions read that state and return controls — `UserView` renders one row, read-only or editing; `AddUserForm` renders the add form. Each row's "editing" flag and input buffers are local `ft.use_state` hooks: they're view-only and don't belong on `User`.

* **Add** (in `AddUserForm`) calls `add_user_and_clear()`, which calls `app.add_user(...)` — appending a `User` to `app.users` — then clears its own local `use_state` buffers. `AppView` holds `app` via `use_state`, so this re-renders `AppView`, regenerating the whole user list.
* **Edit** calls `start_edit()`, which resets the local buffer hooks to the user's current values and calls `set_is_editing(True)` — re-rendering just that row's `UserView` into its editing form.
* **Save** calls `save()`, which calls `user.update(...)` and `set_is_editing(False)` — `user` was passed directly into this `UserView`, so only this one row re-renders with the new values.
* **Cancel** calls `cancel()`, which calls `set_is_editing(False)` — re-rendering that row back to read-only without touching `user`.
* **Delete** calls `app.delete_user(user)`, removing it from `app.users` — like Add, this re-renders all of `AppView`, not just the one row.

<figure className="doc-screenshot-figure"><img alt="declarative data flow diagram" className="doc-screenshot" src="/docs/assets/cookbook/declarative-vs-imperative-crud-app/crud-declarative.drawio.png" style={{width: "55%"}} /></figure>

<CodeExample path={frontMatter.examples + '/declarative/main.py'} language="python" displayTitle={false} />

## Conclusion

Imperative and declarative aren't just two ways to write the same code — they're two different ways to think about UI. Imperative asks "what should change on screen right now?" — you list, step by step, exactly what to change for each interaction. Declarative asks "what does my data look like right now?" — you describe the UI as a function of that data, and let Flet figure out what changed on screen.

That shift pays off most as an app gets more interactive:

* **Debugging** — since the UI is derived from state, a bug is either "the state is wrong" or "the render is wrong," not "some event handler forgot to update a flag." You can inspect the state directly instead of tracing through a chain of mutations.
* **Testing** — `app.add_user(...)` and `user.update(...)` are just regular Python methods with no Flet controls involved. You can call them directly in a test and check the result, with no page or rendering required.
* **Multiple views of the same data** — if two parts of the UI need to reflect the same state (a badge count, a list, a chart), each just reads from that state instead of being kept in sync by hand.
* **Complex, multi-step UIs** — wizards, filters, undo/redo — where many pieces of UI depend on overlapping state, declarative code scales by adding more state and components, not more handler-to-handler coordination.

For more declarative examples, see the [declarative examples collection](https://github.com/flet-dev/flet/tree/main/sdk/python/examples/apps/declarative) — including a [Counter](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/declarative/counter/main.py), a [To-Do app](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/declarative/todo/main.py), and games like [Tic-Tac-Toe](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/declarative/tic_tac_toe/main.py) and [Minesweeper](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/declarative/minesweeper/main.py). You can also try them interactively in the [Flet Studio](https://studio.flet.dev/gallery/declarative?utm_source=flet.dev&utm_medium=docs&utm_campaign=cookbook-declarative-vs-imperative).
