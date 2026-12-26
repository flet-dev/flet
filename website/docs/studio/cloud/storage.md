---
title: "Storage"
---

# Storage

Photos, documents and recordings are kept with your app's data: a file belongs to the
document it was added to, and the same [rules](database.md#rules-who-can-see-and-change-what)
decide who may open it.

```python
photo = database.file(data, name="cat.jpg")
await notes.add({"text": "Our cat", "photo": photo})
```

Ask the agent to "let people add photos" and it does the rest, with small **thumbnails**
in lists so they load quickly.

A file can be up to 100 MB. To see a file, open its document in **Manage › Database** and choose
**Download**.

## See what's stored

**Manage › Storage** shows how much your files and database take, against
[the app's limits](costs.md#limits), what they cost this month, and the largest collections.

**Waiting to be cleaned up** still counts towards the limit:

- **Uploads never saved** to a document are removed after an hour.
- **Files removed** from their documents, or whose documents were deleted, are kept for 30
  days, so data can be restored, and then deleted.
