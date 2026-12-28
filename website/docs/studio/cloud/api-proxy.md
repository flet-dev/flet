---
title: "API proxy"
---

# API proxy

Weather, maps, translation, payments: most services give you a secret key. If you put that key
in your app's code, anyone who has the app can copy it and use it at your expense.

With an API proxy, your app calls the service through Cloud, which adds the key on the
way. The key never reaches the app, its code or its users.

:::note[Creator plan]
API proxies are part of the Creator plan. See [Plans](../publishing/index.md#plans).
:::

## Add a proxy

Ask the agent, and it sets the proxy up and writes the code:

```text
Show the weather from OpenWeather for the city I type.
```

Then enter the key yourself, under **Keys** in **Manage › API proxy**. **Don't paste it into the
chat.** Keys are kept encrypted, and nobody can see one again, not even you or the agent. To
change one, enter it again.

To add a proxy by hand, choose **Add a proxy** on the same page:

- **Name your app calls**, such as `weather`, and the **service address**.
- **Paths your app may call.** List the ones it needs, such as `/weather`. **Every path** lets
  the app do anything the key allows.
- **Where the key goes:** a bearer token, a header, a query parameter, or a user and password.
- **Who may call it:** signed-in people, or anyone.
- **Calls a day**, from everyone together. It's needed when anyone may call.

In your code:

```python
weather = project.proxy("weather")
response = await weather.get("/weather", params={"q": "Oslo", "units": "metric"})
```

## Development and production

Each has its own proxies and its own keys, so you can use a service's test key in development.
Enter production's keys before you publish.

## Good to know

- Proxies make `GET` and `POST` requests, with bodies up to 10 MB, and wait up to 30 seconds for
  an answer.
- A call costs 1 credit per 1,000. What the service charges is between you and the service.
- Every change is kept, and **Roll back to this** brings an earlier setup back. Keys stay as they
  are.
