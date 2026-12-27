---
title: "Cloud"
---

# Cloud

Give your app a backend without running a server. Turn Cloud on for an app, and it gets:

- **[A database](database.md)** shared by everyone who uses the app, on every device.
  Screens can update by themselves when somebody else changes the data.
- **[Sign-in](users-and-sign-in.md)** with an email code, a password, Google or GitHub, and
  a list of the people who signed up.
- **[File storage](storage.md)** for photos, documents and recordings.
- **[AI](ai.md)**: replies, summaries, reading and making images.
- **[An API proxy](api-proxy.md)** (Creator plan), so your app can call other services
  without putting their keys in its code.

There are no accounts to create elsewhere, no API keys to copy, and nothing to host. You pay
for what the app uses, in the same [credits](costs.md) as the agent and builds.

Apps that keep their data on one device don't need Cloud. See
[Local data](local-data.md).

## Turn Cloud on

**With the agent.** Describe an app that needs it:

```text
Build a shared shopping list. My family signs in by email,
and everyone sees changes live.
```

The agent shows a card with **Turn on Cloud**. Nothing is turned on, and nothing costs
credits, until you click it. The agent then sets up the collections, writes the rules that
say who may see and change what, and builds the screens.

**By hand.** Open the app, then **Manage › General**, and choose **Enable Cloud** on the
Cloud card. Any Cloud page in **Manage**, such as **Database** or **Users**, has the
same button.

You need some credits to turn Cloud on. On Explorer, Cloud can be on for 2 apps at a time.

You are your app's first user, and its admin. The preview starts signed in as you, so
you can try your app, admin screens included, right away. See
[Preview your app as you, or signed out](users-and-sign-in.md#preview-your-app-as-you-or-signed-out).

## Use it from your code

Cloud apps use the `fletbase-sdk` package, which works on desktop, mobile and the web. The
agent adds it for you. In your own code:

```python
import fletbase

project = fletbase.project()   # reads fletbase.json, which Studio writes
tasks = project.database.collection("tasks")

await tasks.add({"title": "Buy milk", "done": False})
```

Studio adds a `fletbase.json` file to the app wherever it runs or goes: the preview, builds,
the downloaded .zip and a connected [GitHub](../github.md) repository. It says which backend the
app talks to. You won't see it among your app's files, because the preview's copy can point to a
different backend than the others. It holds no secrets, so it can be public. Don't edit it:
Studio writes it again.

## Development and production

On **Creator**, each app has two separate backends:

| | Used by | Data |
|---|---|---|
| **Development** | the preview and the agent | yours to experiment with |
| **Production** | **View app** and the apps you publish | your users' |

The switch in **Manage**'s side menu says which one the Cloud pages show.

When you and the agent change collections, rules, indexes or sign-in methods, they change
in development. Copy them to production with **Promote to production**, in **Manage ›
General**. You see what will change before anything does. Data and users are never copied.

:::tip
Promote before you publish. An app that uses a collection production doesn't have yet will
fail for your users, although it works in the preview.
:::

On **Explorer** there is one backend, **production**, which the preview, the agent and your
published app all use. Treat its data as real: people who sign up in the preview are real
users of your app.

## Changes the agent asks about

Some changes can break an app people use, or lose data. For these, the agent stops and
shows a card with **Approve** and **Decline**:

- changing the rules of a collection that's in use;
- deleting a collection;
- building an index that blocks writes while it's built.

The card shows what changes and says whether it's for development or production.

## Copies of an app

When you copy an app that uses Cloud, the copy starts with Cloud off. Turn it on, and Studio
sets up the same collections and rules, without the original's data or users.

## Turn Cloud off

**Turn off and delete data**, in **Manage › General**, deletes the app's cloud data, users and
files, in development and production. Deleting the app does the same. The app's code stays as
it is, but its calls to Cloud stop working. **This can't be undone.** What the app already used
is still charged.

## Where the data lives

Cloud runs on Cloudflare's network, and requests to AI models go to OpenAI. See the
[Privacy Policy](../privacy-policy.md).

The people who use your app are your users: you decide what the app collects about them, and
you may need a privacy policy of your own. App stores ask for one.
