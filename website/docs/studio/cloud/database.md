---
title: "Database"
---

# Database

A cloud database keeps your app's data on a server, so it's the same on every device and for
everyone who uses the app. The agent sets it up as it builds your app, and **Manage ›
Database** shows what's in it.

## How data is kept

Data lives in **collections**, such as `tasks` or `messages`. A collection holds
**documents**: a task with its title, due date and a photo.

```python
import fletbase
from fletbase import database

project = fletbase.project()
tasks = project.database.collection("tasks")

await tasks.add({"title": "Water the plants", "done": False})
open_tasks = await tasks.where(database.field("done") == False).order_by("title").get()
```

The database is realtime: **live lists** update by themselves when anyone changes the data:

```python
listener = tasks.on_snapshot(show_tasks)
```

Ask the agent for "a list that updates live" and it uses these.

## Browse and edit

Pick a collection to see its documents. Open one to edit it, add a new one, or delete it. A
document is shown as JSON, and you can download the files in it.

At the top of the page, choose between the app's cloud data and
[Local (this browser)](local-data.md). On Creator, the switch in the side menu picks
[development or production](index.md#development-and-production).

## Rules: who can see and change what

Every collection has rules, checked on the server for each read and write. The app's
code can't get around them, and neither can someone who takes the app apart. For example:

- everyone reads, only the author edits;
- people see only their own records;
- only admins change the catalog.

A new collection is locked until it has rules. Tell the agent who should be able to do what, in
plain words, and it writes them:

```text
Everyone in the club sees the events. Only admins add or change them.
```

**Rules** on a collection's page shows them, and **Versions** keeps every earlier set:
**Roll back to this** makes an old one active again. The agent asks before it changes the rules
of a collection in use.

:::warning
Hiding a button doesn't protect anything. If only some people may do something, say so to the
agent as a rule: "only admins can delete posts", not "hide the delete button".
:::

## Indexes

Indexes make queries fast in large collections. The agent adds the ones your app's queries
need, and a collection's page lists them.
