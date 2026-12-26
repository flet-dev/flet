---
title: "Rate limits"
---

# Rate limits

Rate limits stop one person, or a runaway script, from flooding your app and spending your
credits. Every app with Cloud starts with these, on both plans:

| What | Limit | Counted for each |
|---|---|---|
| Reading and searching | 300 every 10 seconds | address |
| Adding, changing, deleting | 20 every 5 seconds | person |
| Downloading files | 300 every 10 seconds | address |
| Uploading files | 60 a minute | person |
| Live updates | 50 messages every 10 seconds | open app |
| AI, signed in | 20 a minute | person |
| AI, signed out | 5 a minute | address |
| API proxy calls | 60 a minute | person |

Signed-out people are counted by their network address. You, the agent and Studio's own pages are
never limited.

Most apps never need to change them. If yours does, **Manage › Rate limits** lets you change a
limit, add one for a single collection, or go back to the defaults. The most specific limit
applies: one for `messages` before one for any collection. Every change is kept, and
**Roll back to this** brings an earlier set back.

You can also ask the agent: "nobody should post more than 5 comments a minute".
