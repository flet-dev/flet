---
title: "Local data"
---

# Local data

A journal, a habit tracker or a shopping list for one person doesn't need a server. Such an app
can keep its data in a **local database**, on the device it runs on. It's free, works offline, and
doesn't need Cloud.

## Local or cloud?

| The data | Use |
|---|---|
| stays on this device | a local database |
| follows a person to their other devices | [Cloud](index.md), with sign-in |
| is shared between people | [Cloud](index.md) |
| is a setting, such as the theme | `SharedPreferences` |

Describe the app and the agent chooses. Say "keep everything on the device" if that matters to
you. The code is much the same for both, so an app can move to Cloud later:

```python
from fletbase import database

db = database.local("journal")
await db.collection("entries").add({"text": "Went sailing"})
```

An app can use both, such as private notes on the device and shared posts in the cloud. A local
database and a cloud one don't sync with each other.

## See the preview's data

**Manage › Database › Local (this browser)** shows what your app's preview has saved. You can edit
and delete documents, and a running preview shows the change within moments. You can also:

- **Export** a database to a file, and **import** it back;
- **Delete all local data**, to see your app as on a first run. There's no undo: export first to
  keep a copy.

This is the preview in this browser only. **View app** and installed apps keep their own data on
each device, where Studio can't see it. Clearing the browser's data deletes the preview's too.
