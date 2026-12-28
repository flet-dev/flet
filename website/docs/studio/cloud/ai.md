---
title: "AI in your app"
---

# AI in your app

Your app can chat, summarize, sort and tag text, read images and make new ones. There's no
API key to get, and none in your app's code. Each use is paid from your credits.

This is AI for your app's users. For the agent that writes your app, see
[AI agent](../agent/index.md).

## Turn it on

Ask the agent for an app that uses AI, and its card has **Turn on Cloud and AI**. Or turn on
**Use AI in this app** in **Manage › AI**.

```text
Add a button that sums up the note in three bullet points.
```

In your own code:

```python
reply = await project.ai.chat("Suggest a dinner with eggs and spinach")
page.add(ft.Text(reply.text))
```

`project.ai.stream(...)` shows a reply as it's written, and `project.ai.image(...)` makes a
picture.

## Models and prices

Your app asks for a model by name. Studio picks what runs it, and may move it to a newer one, so
your app doesn't have to change. **Manage › AI** shows what each one runs on.

| Model | For | A typical use |
|---|---|---|
| `fast` | chat, summaries, sorting, short answers | about 0.5 credits a message |
| `smart` | harder questions, long documents, reading images | about 10 credits a message |
| `image` | making images | 130 credits an image |

A typical message is about 1,000 tokens in and 300 out, a page or so of text and a short reply.
Long chats cost more, since each message sends the conversation again.

## Keep costs down

Everyone who uses your app spends your credits, so **Manage › AI** has limits:

- **Per person, each day:** 300 credits to begin with. Change it to suit your app.
- **This app, each month:** no limit to begin with. Set one before you share an app widely.
- **Models:** turn off the ones your app doesn't need.
- **Signed-out people can use it:** off to begin with. Leave it off unless the app really needs
  it, since anyone with the app's address could then use AI at your expense.

At a limit, AI stops for that person or the app until it resets, and everything else keeps
working. The limits cover development and production together.

When you're [out of credits](costs.md#when-you-run-out-of-credits), AI stops first.

## Good to know

- AI can be wrong. Say so in your app where it matters, and don't rely on it for medical, legal
  or financial advice.
- What your users type is sent to OpenAI to get the reply. Tell them in your privacy policy.
