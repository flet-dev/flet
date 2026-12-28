---
title: "Costs and limits"
---

# Costs and limits

Cloud is paid in [credits](../publishing/index.md#plans), the same ones the agent and builds
use: your plan's monthly credits first, then credit packs ($20 for 10,000). There is no
separate bill, and nothing to pay for an app nobody uses, apart from the data it keeps.

## Prices

| | Credits |
|---|---|
| Documents read | 300 per million |
| Documents written or deleted | 13,000 per million |
| Database storage | 400 per GB a month |
| File storage | 30 per GB a month |
| File uploads | 11,000 per million |
| File downloads | 1,600 per million |
| Data transfer | free |
| Thumbnails | 1 each, once per size |
| Active users | 160 per 1,000 a month |
| Sign-in emails | 700 per 1,000 |
| Live update messages | 1,000 per million |
| API proxy calls | 1,000 per million |
| [AI](ai.md) | by model: about 0.5 for a message on **fast**, 10 on **smart**, 130 for an image |

A document sent to somebody by a live update counts as a read. Looking at your data in
**Manage** is free; the preview and the agent's work on your data are charged like any other
use.

## What an app costs

These are worked examples at the prices above, not measured averages:

| App | In a month | Credits |
|---|---|---|
| **Hobby app**, 3 users | 30,000 reads, 3,000 writes, 100 MB of photos, 10 sign-in emails | about 70 |
| **Community app**, 200 users | 2 million reads, 40,000 writes, 2 GB of files, 100,000 downloads, 300 sign-in emails | about 1,650 |
| **AI chat app**, 100 users | 2,000 messages on the fast model, 20 images, and its database | about 3,700 |

What usually costs most:

- **Writes.** Save when something changed, not on every key press.
- **Sign-in emails.** Google and GitHub sign-in send none, and people stay signed in.
- **AI images and the smart model.** Both can be turned off in **Manage › AI**.

## See what your app uses

**Manage › Usage** shows this month's credits so far, where the month is heading, credits
day by day, and what each part of your app used. A day ends at midnight UTC, and its use is
charged soon after.

## Limits

On Explorer, each app with Cloud has monthly limits that suit a hobby app. Using less than
the limit still costs credits.

| Per app | Explorer | Creator, development | Creator, production |
|---|---|---|---|
| Documents read a month | 50,000 | 200,000 | — |
| Written and deleted a month | 5,000 | 10,000 | — |
| Database | 50 MB | 50 MB | 10 GB |
| Files | 500 MB | 200 MB | 5 GB |
| Sign-in emails a month | 100 | — | — |
| Active users a month | 100 | — | — |
| Apps with Cloud | 2 | every app | every app |

At a limit, only that part stops:

- **Reads or writes:** reading or saving stops until the limit resets.
- **Database or files:** saving more stops until something is deleted. Deleting always works.
- **Sign-in emails:** codes and links stop; passwords, Google and GitHub still work.
- **Active users:** new people can't sign in this month; this month's users carry on.

You get an email when an app nears a limit and when it reaches one. Monthly limits start
again with your monthly credits. You, as the app's owner, don't count as an active user.

## When you run out of credits

Your app's users don't know about your credits, so an app slows down in steps instead of
stopping at once:

1. **Before you run out,** you get an email when credits are low, and another if an app
   suddenly spends far more than usual.
2. **At zero,** AI stops. Everything else keeps working for up to **3 days**, and what your
   apps use is added to what you owe: up to 250 credits on Explorer, 1,500 on Creator.
   Development backends become read-only at once.
3. **Then your apps are read-only.** People can still read and sign in with a password,
   Google or GitHub. Nothing new is saved, and no emails are sent.
4. **After 30 days** they are suspended: nothing works for their users. Their data is kept.

Buy credits, or wait for your monthly ones, and your apps are back within a minute, from any of
these steps. What you owe is paid first. **Manage** shows where an app is and when the next step
comes.

On Explorer, cloud apps are also paused when you haven't opened Studio for 60 days. You get an
email at 45 days, and **Resume cloud apps** brings them back.

## Moving to Explorer from Creator

Cloud stays on for 2 apps, and the others are paused with their data kept. Turn Cloud off for
one app to bring another back. Development backends are paused, and deleted after 30 days unless
you're back on Creator by then. API proxies stop.
