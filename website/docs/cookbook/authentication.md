---
title: "Authentication"
---

import {Image} from '@site/src/components/crocodocs';

You can implement user authentication ("Login with X" buttons) in your Flet app using
3rd-party identity providers such as GitHub, Google, Azure, Auth0, LinkedIn and others.

Identity provider must support [OAuth 2.0 Authorization Code Flow](https://auth0.com/docs/get-started/authentication-and-authorization-flow/authorization-code-flow) to retrieve API access token.

Built-in Flet login with credentials and user management is planned for future releases.
If you have a requirement to create and manage user accounts in your app you can implement it
by your own or use [Auth0](https://auth0.com/user-management) identity provider which provides
a generous free tier.

Flet authentication features:

* **Web:** core [`WebAuth`](../services/webauth/index.md) (popup + `/web_auth_callback.html` BroadcastChannel); Python owns PKCE, state, and token exchange.
* **Android/iOS:** core [`WebAuth`](../services/webauth/index.md) for native sign-in UI + redirect capture; Python owns PKCE, state, and token exchange.
* **Windows/Linux/macOS:** core [`WebAuth`](../services/webauth/index.md) system browser + Python loopback (`http://127.0.0.1:<free port>/oauth_callback` by default); optional fixed `loopback_port`.
* Using multiple authentication providers in one app.
* Built-in OAuth providers with automatic user details fetching:
  * GitHub
  * Azure
  * Google
  * Auth0
* Optional groups fetching.
* Automatic token refresh.
* Login with a saved token ("Remember me").
* Custom OAuth providers.

## Login process overview

### Web (WebAuth)

* Configure OAuth provider (built-in or generic) with Client ID / secret as needed.
  Register the app-origin callback (`https://your-host/web_auth_callback.html`) with the IdP.
  `provider.redirect_url` is optional: omit it for the WebAuth path (the session
  supplies the redirect). On a served web app, setting `provider.redirect_url`
  instead selects the server-callback path below, exactly as before. In Pyodide
  apps WebAuth is always used and a set `redirect_url` is ignored (with a warning).
* In Pyodide apps, the token and user-info requests run in the browser. The
  provider must allow cross-origin requests (CORS) from the app's origin, and
  a `client_secret` would be visible to anyone using the app: use a public
  client with PKCE and no secret (for Auth0, a **Single Page Application**).
  Providers whose token endpoint doesn't allow CORS, such as GitHub, can't be
  used from a Pyodide app.
* Call `await page.login(provider)` — Flet opens a popup via [`WebAuth`](../services/webauth/index.md).
  `page.login` returns as soon as the sign-in page opens; the result arrives
  via `page.on_login`.
* **Safari** blocks a popup opened after the click has been to Python and
  back, which is what `page.login()` from `on_click` does. Flet then shows a
  "Continue to sign in" dialog whose button opens it from a fresh tap. The
  server-callback path below gets the same dialog.
* User signs in at the IdP; the provider redirects to `/web_auth_callback.html`.
* The static callback page posts the full URL over BroadcastChannel; Flet exchanges the
  code for a token and calls `page.on_login`.
* For same-tab / custom completion, pass `on_open_authorization_url`,
  `complete_page_html`, or `redirect_to_page` (server-callback path via
  `/oauth_callback`; served web apps only — in Pyodide apps they raise
  `ValueError`, as there is no server).
* Flet app can retrieve API token with `await page.auth.get_token()` and user details from `page.auth.user`.

### Android / iOS (WebAuth)

* Pack the app with `flet build apk` / `ipa`.
* Opt in to a callback scheme with `callback_scheme = true` under
  `[tool.flet.web_auth]` in `pyproject.toml`, which registers `<bundle id>.auth`
  (sanitized, e.g. `com.example.my_app` → `com.example.my-app.auth`), or set a
  scheme of your own there or with `--web-auth-callback-scheme`. Check the
  `WebAuth callback scheme: …` line in `flet build` output, and register
  `<scheme>://oauth_callback` with the IdP. The packaged app reads the
  registered scheme automatically — do not pass it in code. Without the
  opt-in, `page.login()` raises `ValueError` on Android and iOS.
* For Auth0, create a **Native** (public) app and use PKCE with empty
  `client_secret`. Register callback URIs on the Auth0 **URLs** tab —
  see [WebAuth — Auth0 native](../services/webauth/index.md#auth0-native-pkce-on-android--ios).
* Ship IdP config via `.env` + `python-dotenv` if you like; package the file with
  `include = [".env"]` or `flet build apk --include .env` (dotfiles are excluded
  by default — [Publishing](../publish/index.md#default-exclusions)).
* Call `page.login(provider)` — Flet uses core
  [`WebAuth`](../services/webauth/index.md) for the browser + redirect; Python
  builds the authorize URL (PKCE + state) and exchanges the code.
  (`callback_scheme=...` is only for builds that registered no scheme, and
  must match the registered scheme when one exists.)
* For arbitrary OIDC issuers only, bootstrap endpoints with
  `OIDCProvider.discover(issuer)` (redirect still comes from the WebAuth
  session). Prefer presets like `Auth0OAuthProvider` when endpoints are known.
* `on_open_authorization_url`, `complete_page_html`, and `redirect_to_page` are
  ignored on mobile.
* See [WebAuth](../services/webauth/index.md) for build and API details.

### Windows / Linux / macOS (WebAuth)

* No custom URI scheme or pyproject registration — pure runtime loopback.
* Call `await page.login(provider)`. The loopback port is a free ephemeral
  port by default; providers that require a pre-registered redirect port
  (e.g. Auth0) need an explicit fixed port: call
  `page.login(provider, loopback_port=8550)` and register
  `http://127.0.0.1:8550/oauth_callback` with the IdP.
* Flet opens the system browser; Python captures the redirect on loopback and
  exchanges the code (same PKCE / state path as mobile/web).
* The browser tab stays open once the sign-in comes back, so it is told how
  the sign-in went: "You're signed in", or "Sign-in didn't finish" if the
  provider refused or the code couldn't be exchanged. Pass
  `complete_page_html` to show your own page on success.
* `on_open_authorization_url` replaces how the browser is opened.
  `redirect_to_page` has no effect on desktop.
* With Python on another machine than the desktop client, the loopback
  can't work, so `page.login()` uses the server-callback path instead.

## Configuring OAuth provider

Flet has the following built-in OAuth providers:

* GitHub
* Azure
* Google
* Auth0

Additionally, you can configure a generic OAuth provider and provide authorization, token and user info endpoints.

In this guide we will configure Flet login page with GitHub account.

To integrate Flet authentication with GitHub a new [GitHub OAuth app](https://github.com/settings/developers) should be registered first (**Profile settings** → **Developer settings** → **OAuth Apps**).

**Authorization callback URL** should match the platform you run on:

```
{application-url}/web_auth_callback.html   # web (WebAuth)
{application-url}/oauth_callback           # web server callback (provider.redirect_url set)
http://127.0.0.1/oauth_callback            # desktop loopback
```

GitHub accepts a loopback redirect on any port, so desktop apps can keep the
default free port. Providers that need the exact port registered (Auth0, for
one) need `loopback_port=` in `page.login()`.

The example below sets `redirect_url`, which keeps a served web app on the
server-callback path, so register `{application-url}/oauth_callback` for it.
Leave `redirect_url` out to use WebAuth instead, and register
`/web_auth_callback.html`.

<Image src="assets/cookbook/authentication/github-new-oauth-app.png" alt="GitHub new OAuth app" width="55%" />

On OAuth app details page click "Generate a new client secret" button.
Copy "Client ID" and "Client secret" values to a safe place - you'll need them in a Flet app.

<Image src="assets/cookbook/authentication/github-oauth-app-details.png" alt="GitHub OAuth app details" width="55%" />

## Sign in with OAuth provider

Authentication calls are asynchronous. Use them in `async def` event handlers or
an async `main()`; the shorter snippets below assume this async context.

```python
import os

import flet as ft
from flet.auth.providers import GitHubOAuthProvider

GITHUB_CLIENT_ID = os.getenv("GITHUB_CLIENT_ID")
assert GITHUB_CLIENT_ID, "set GITHUB_CLIENT_ID environment variable"
GITHUB_CLIENT_SECRET = os.getenv("GITHUB_CLIENT_SECRET")
assert GITHUB_CLIENT_SECRET, "set GITHUB_CLIENT_SECRET environment variable"

def main(page: ft.Page):
    provider = GitHubOAuthProvider(
        client_id=GITHUB_CLIENT_ID,
        client_secret=GITHUB_CLIENT_SECRET,
        redirect_url="http://localhost:8550/oauth_callback",
    )

    async def login_click(e):
        await page.login(provider)

    async def on_login(e):
        if e.error:
            print("Login error:", e.error)
            return
        token = await page.auth.get_token()
        print("Access token:", token.access_token)
        print("User ID:", page.auth.user.id)

    page.on_login = on_login
    page.add(ft.Button("Login with GitHub", on_click=login_click))

ft.run(main, port=8550, view=ft.AppView.WEB_BROWSER)
```

:::danger[Caution]
Notice, we are fetching OAuth app client ID and client secret from an environment variables.
Do not embed any secrets into source code to avoid accidental exposure to a public!
:::

Before running the app set the secret environment variables in a command line:

```
$ export GITHUB_CLIENT_ID="<client_id>"
$ export GITHUB_CLIENT_SECRET="<client_secret>"
```

Run the program and click "Login with GitHub" button. GitHub authorize app page will be opened in:

* **Desktop** app - a new browser window or tab.
* **Web** app - a new popup window (make sure popup blocker is off).
* **Mobile** app - an in-app web browser.

<Image src="assets/cookbook/authentication/github-oauth-authorize.png" alt="GitHub OAuth authorize" width="55%" />

### Redirect URL

We used `http://localhost:8550/oauth_callback` as a redirect URL while registering GitHub OAuth app.
Notice it has a fixed port `8550`. To run your Flet app on a fixed port use `port` argument in the `ft.run()` call:

```python
ft.run(main, port=8550)
```

Open the app on the same host as in `redirect_url`: only the browser that started a
sign-in can complete it, and it shows that with a cookie. If the app is also available at
another address, such as `www.example.com` next to `example.com`, redirect one to the other.
On your own machine, `localhost` and `127.0.0.1` both work.

An app shown inside another site's page (in an `<iframe>`) can't sign in this way: browsers
don't keep the app's cookie there. Offer a link that opens the app in its own tab.

A desktop client whose Python runs on another machine opens the system browser, which asks
whether to finish signing in before it returns to the app.

### Scope

Most of OAuth providers allows applications to request one or more scopes to limit application's access to a
user's account.

Built-in Flet providers, by default, request scopes to access user profile, but you can request additional scopes in login method, like `public_repo` in the example above:

```python
await page.login(
    provider,
    scope=["public_repo"]
)
```

`page.login()` method has a number of arguments to control authentication process:

* `fetch_user` (bool) - whether to fetch user details into `page.auth.user`. Default is `True`.
* `fetch_groups` (bool) - whether to fetch user groups into `page.auth.user.groups`. Default is `False`.
* `scope` - a list of scopes to request.
* `saved_token` - a JSON snapshot of the OAuth token to restore authorization from. Retrieve the token with `await page.auth.get_token()`, serialize it with `token.to_json()`, then encrypt and save it in [client storage](../cookbook/client-storage.md). See below.
* `on_open_authorization_url` - a callback to open a browser with authorization URL. See below.
* `complete_page_html` - a custom HTML contents of "You've been successfully authenticated. Close this page now" page.
* `redirect_to_page` (bool) - used with Flet web app only when authorization page is opened in the same browser tab.

Awaiting `page.login()` returns an authorization object. The default implementation provides:

* **`get_token()`** - an async method that returns the OAuth token, refreshing it when needed. See below.
* **`user`** - user details with a mandatory `id` field and other fields specific to OAuth provider.
* **`provider`** - an instance of OAuth provider used for authorization.

A reference to the last authorization is saved in `page.auth` property.

If your app allows authorizations with multiple OAuth providers you can save authorizations in a session,
for example:

```python
page.session["github_auth"] = await page.login(github_provider)
page.session["google_auth"] = await page.login(google_provider)
```

### Checking authentication results

Upon successful or failed authorization `page.on_login` event handler is called.

Event handler argument `e` is an instance of `LoginEvent` class with the following properties:

* `error` (str) - OAuth error.
* `error_description` (str) - OAuth error description.

Authorization was successful if `error` is an empty string.

You can use this event handler to toggle signed in/out UI, for example:

```python
import os

import flet as ft
from flet.auth.providers import GitHubOAuthProvider

def main(page: ft.Page):
    provider = GitHubOAuthProvider(
        client_id=os.getenv("GITHUB_CLIENT_ID"),
        client_secret=os.getenv("GITHUB_CLIENT_SECRET"),
        redirect_url="http://localhost:8550/oauth_callback",
    )

    async def login_button_click(e):
        await page.login(provider, scope=["public_repo"])

    def on_login(e: ft.LoginEvent):
        if not e.error:
            toggle_login_buttons()

    def logout_button_click(e):
        page.logout()

    def on_logout(e):
        toggle_login_buttons()

    def toggle_login_buttons():
        login_button.visible = page.auth is None
        logout_button.visible = page.auth is not None
        page.update()

    login_button = ft.Button("Login with GitHub", on_click=login_button_click)
    logout_button = ft.Button("Logout", on_click=logout_button_click)
    toggle_login_buttons()

    page.on_login = on_login
    page.on_logout = on_logout

    page.add(login_button, logout_button)

ft.run(main, port=8550, view=ft.AppView.WEB_BROWSER)
```

## Accessing user details

If `page.login()` method is called with `fetch_user=True` (default) a user profile will
be assigned to `page.auth.user`.

All built-in OAuth providers implement `user.id` property - unique user identifier - which value depends
on the provider (a number, Guid or email) and can be used in your app as a user key.

The rest of user profile properties depends on provider and can be accessed with an indexer.
For example, to print some properties of GitHub user:

```python
print("Name:", page.auth.user["name"])
print("Login:", page.auth.user["login"])
print("Email:", page.auth.user["email"])
```

## Using OAuth token

After successful authorization, retrieve the OAuth token with
`token = await page.auth.get_token()`. The token has the following properties:

* `access_token` - access token used as an authorization token in API request headers.
* `scope` - token's scope.
* `token_type` - access token type, e.g. `Bearer`.
* `expires_in` - optional number of seconds until the token expires.
* `expires_at` - optional time (`time.time()` + `expires_in`) when the token expires.
* `refresh_token` - optional refresh token used to obtain a new access token.

Use `token.access_token` to call the provider's API. For example, this async
handler lists the user's GitHub repositories without blocking the app's event loop:

```python
import asyncio
import requests

async def list_repositories(e):
    token = await page.auth.get_token()
    headers = {"Authorization": f"Bearer {token.access_token}"}
    response = await asyncio.to_thread(
        requests.get, "https://api.github.com/user/repos", headers=headers, timeout=30
    )
    response.raise_for_status()
    for repo in response.json():
        print(repo["full_name"])
```

:::note
Call `await page.auth.get_token()` before each API operation so Flet can refresh
an expired token. Keeping a token from an earlier operation and reusing its
`access_token` later bypasses that refresh check.
:::

## Saving and restoring an auth token

To implement persistent login ("Remember me" checkbox on login page) you can save auth token in a [client storage](../cookbook/client-storage.md) and use it to login next time a user opens your Flet app.

To serialize auth token to JSON:

```python
token = await page.auth.get_token()
jt = token.to_json()
```

:::caution
Encrypt sensitive data before sending it to a client storage.
:::

Flet includes utility methods for encrypting text data using symmetric algorithm (where the same key is used for encryption and decryption). They use [Fernet](https://github.com/fernet/spec/blob/master/Spec.md) implementation from [cryptography](https://pypi.org/project/cryptography/) package, which is AES 128 with some additional hardening, plus PBKDF2 to derive encryption key from a user passphrase.

To encrypt JSON token:

```python
import os
from flet.security import encrypt, decrypt

secret_key = os.getenv("MY_APP_SECRET_KEY")
# returns base64-encoded string
ejt = encrypt(jt, secret_key)
```

:::caution
Notice, we are fetching a secret key (aka passphrase, password, etc.) from an environment variable.
Do not embed any secrets into source code to avoid accidental exposure to a public!
:::

Before running the app set the secret in a command line:

```
$ export MY_APP_SECRET_KEY="<secret>"
```

Now, encrypted value can be stored in a client storage:

```python
prefs = ft.SharedPreferences()

await prefs.set("myapp.auth_token", ejt)
```

Next time a user opens the app you can read encrypted token from a client storage and, if it exists,
decrypt it and use in `page.login()` method:

```python
ejt = await prefs.get("myapp.auth_token")
if ejt:
    jt = decrypt(ejt, secret_key)
    await page.login(provider, saved_token=jt)
```

[See complete app example](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/authentication/github_repos_browser/main.py).

## Signing out

Calling `page.logout()` resets `page.auth` and triggers `page.on_logout`.

It also marks the next interactive `page.login` so the IdP browser session
cannot silently sign the user back in: on every platform, the authorize
request carries `prompt=login` and `max_age=0`, and on Android and iOS the
WebAuth session is also ephemeral where supported.

Clear any tokens you persisted yourself (for example SharedPreferences) in the
logout handler:

```python
async def logout_button_click(e):
    await prefs.remove(AUTH_TOKEN_KEY)
    page.logout()
```

[See complete app example](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/authentication/github_repos_browser/main.py).

## Customizing authorization flow

By default, OAuth authorization flow is happening in either new browser window/tab (desktop app), browser popup window (web) or in-app web view (mobile).

Upon completion of the **server-callback** web authorization flow a user is redirected to Flet's OAuth callback page (`/oauth_callback`) which tries to close a browser window/tab with JavaScript and provides user with instructions to close the window manually if JavaScript close didn't work. The default WebAuth web path uses the static `/web_auth_callback.html` page instead and does not take `complete_page_html`.

This section is applicable to Flet desktop and web apps only as in-app web view in mobile apps can be closed by Flet without relying on JavaScript.

You can customize the contents of the server-callback "Authorization complete" page in `page.login()` method, for example:

```python
complete_page_html = """
<!DOCTYPE html>
<html>
  <head>
    <title>Signed in to MyApp</title>
  </head>
<body>
  <script type="text/javascript">
      window.close();
  </script>
  <p>You've been successfully signed in! You can close this tab or window now.</p>
</body>
</html>
"""

await page.login(
    provider,
    complete_page_html=complete_page_html,
)
```

You can also change web app to open provider's authorization page in the same tab which might be more familiar to your users and save them from dealing with popup blockers:

```python
await page.login(
    provider,
    on_open_authorization_url=lambda url: ft.UrlLauncher().launch_url(url, web_only_window_name="_self"),
    redirect_to_page=True
)
```

To open flow in a new tab (notice `_self` replaced with `_blank`):

```python
await page.login(
    provider,
    on_open_authorization_url=lambda url: ft.UrlLauncher().launch_url(url, web_only_window_name="_blank")
)
```

## Configuring a custom OAuth provider

You can configure any OAuth-compatible authentication provider in your app with `flet.auth.oauth_provider.OAuthProvider` class.

Following the instructions in [LinkedIn Authorization Code Flow guide](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow?context=linkedin%2Fcontext&tabs=HTTPS) we are able
to get all required parameters to configure LinkedIn OAuth provider to allow users of your Flet app to login
with their LinkedIn accounts:

```python {9-16}
import os

import flet
from flet import Button, Page
from flet.auth import OAuthProvider

def main(page: Page):
    provider = OAuthProvider(
        client_id=os.getenv("LINKEDIN_CLIENT_ID"),
        client_secret=os.getenv("LINKEDIN_CLIENT_SECRET"),
        authorization_endpoint="https://www.linkedin.com/oauth/v2/authorization",
        token_endpoint="https://www.linkedin.com/oauth/v2/accessToken",
        user_endpoint="https://api.linkedin.com/v2/me",
        user_scopes=["r_liteprofile", "r_emailaddress"],
        user_id_fn=lambda u: u["id"],
        redirect_url="http://localhost:8550/oauth_callback",
    )

    async def login_click(e):
        await page.login(provider)

    async def on_login(e):
        if e.error:
            raise RuntimeError(e.error)
        print("User ID:", page.auth.user.id)
        token = await page.auth.get_token()
        print("Access token:", token.access_token)

    page.on_login = on_login
    page.add(Button("Login with LinkedIn", on_click=login_click))

flet.run(main, port=8550, view=flet.AppView.WEB_BROWSER)
```

Mandatory provider settings:

* `client_id`
* `client_secret`
* `authorization_endpoint`
* `token_endpoint`
* `redirect_url`

Similar to other examples client ID and client secret are fetched from environment variables.
