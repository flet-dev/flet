---
class_name: "flet.WebAuth"
title: "WebAuth"
---

import {ClassAll, CodeExample, Image} from '@site/src/components/crocodocs';

Protocol-agnostic service that opens a system sign-in page and returns the
redirect callback URL. Used by [`page.login`](../../cookbook/authentication.md)
on Android, iOS, web, Windows, Linux, and macOS.

`WebAuth` knows nothing about OAuth. URL building, CSRF `state`, PKCE, and
token exchange stay in Python (`AuthorizationService` /
[`OAuthProvider`](../../types/auth/oauthprovider/index.md)).

On **Android**, authenticate uses Chrome
[Auth Tab](https://developer.chrome.com/docs/android/custom-tabs/guide-auth-tab)
via `AuthTabIntent` when Auth Tab is available, without pinning any browser
package. With **Chrome 137+**, a slim Auth Tab captures
`<scheme>://oauth_callback` and returns to the app automatically. When Auth
Tab is not available, the intent falls back to a Custom Tab in the user's
default browser, and the redirect returns through the app's redirect activity,
which brings the app back to the foreground. The OAuth redirect URI
(`<scheme>://oauth_callback`) is still required with the IdP; Auth Tab does not need
a manifest intent-filter for that capture. On **iOS**, it uses
`ASWebAuthenticationSession`. On **web**, it opens a popup and the static
`/web_auth_callback.html` page posts the full callback URL over
`BroadcastChannel('flet_web_auth')` (no server OAuth state). On
**Windows/Linux/macOS**, Python binds a loopback listener and opens the system
browser; the redirect is `http://127.0.0.1:<port>/oauth_callback` on a free
ephemeral port by default (pin a fixed port with `loopback_port` when the
provider requires a pre-registered port, e.g. Auth0).

## Platform Support

| Platform  | Windows | macOS | Linux | iOS | Android | Web |
|-----------|---------|-------|-------|-----|---------|-----|
| Supported | ✅       | ✅     | ✅     | ✅   | ✅       | ✅   |

## Usage

`WebAuth` ships in core `flet` — no extra package.

```python
# Mobile (built with `flet build` after opting in to a callback scheme: the
# registered scheme is read back automatically; pass callback_scheme=... only
# for apps that registered none)
session = await ft.WebAuth().start()
# session.redirect_url == "com.example.myapp.auth://oauth_callback"

# Web (no scheme; app-origin static callback page)
session = await ft.WebAuth().start()
# session.redirect_url == "https://your.app/web_auth_callback.html"

# Windows / Linux / macOS (Python loopback; free ephemeral port by default)
session = await ft.WebAuth().start()  # or loopback_port=8550 to pin a port
# session.redirect_url == "http://127.0.0.1:<port>/oauth_callback"

callback_url = await session.authenticate(auth_url, ephemeral=False)
# ... exchange the code, then show the outcome in the desktop browser tab:
await session.finish(html="<h1>You're signed in</h1>")
```

Or use [`page.login`](../../cookbook/authentication.md) (web/desktop need no
`callback_scheme`; on mobile it uses the scheme registered at build time;
desktop may pass `loopback_port=...`).

### What the desktop browser shows

On Windows, Linux and macOS the sign-in happens in the user's own browser,
and once it comes back to the loopback listener its tab stays open: the app
can't close it. `authenticate()` returns as soon as the callback arrives,
while the browser keeps waiting for an answer, so the tab can show how the
sign-in actually went, once the app has exchanged the code:

```python
callback_url = await session.authenticate(auth_url, expect={"state": state})
try:
    token = await exchange(callback_url)
except Exception:
    await session.finish(html="<h1>Sign-in didn't finish</h1>")
    raise
await session.finish(url="https://your.app/signed-in")  # or html=...
```

`finish()` takes a page (`html=`) or an absolute `http(s)` URL to send the
browser to (`url=`). Only the first call counts. Without one, the browser
gets a neutral "You can close this window and return to the app." page
after 30 seconds, or at once when the session is cancelled. On web and
mobile `finish()` does nothing: the popup or sign-in sheet closes itself,
and the app shows the result.

### Safari and blocked popups

Browsers let a page open a popup only while they are handling the user's
click, and Safari doesn't wait for a click to go through Python and come back.
So on the web the sign-in popup that `authenticate()` or
[`page.login()`](../../cookbook/authentication.md) opens from a click handler
is blocked there.

When that happens, Flet shows a small "Continue to sign in" dialog over the
app. Its **Continue** button opens the popup from that tap, which the browser
allows; **Cancel** ends the sign-in with `cancelled`. It costs the user one
more tap, only when the popup was blocked, and needs no change to the app. It
works the same for `page.login()`'s server-callback path (a served web app
with `provider.redirect_url` set): there, a cancelled or still-blocked popup
is reported to `page.on_login` as `cancelled` or `popup_blocked`.

On Android, iOS and desktop nothing is blocked.

### Web redirect URL

On web, WebAuth owns redirect resolution: by default the redirect URL is
`<your app's origin + base path>/web_auth_callback.html`, derived in the
browser so served and Pyodide apps — including apps published under a
sub-path — work without configuration. Pass
`web_redirect_url="https://your.app/custom_callback.html"` (to
`WebAuth().start()` or `page.login()`) to use your own same-origin page;
that page must post the full callback URL to
`BroadcastChannel('flet_web_auth')`. A cross-origin `web_redirect_url`
fails immediately: `start()`, and `page.login()`, raise `WebAuthError` with
code `invalid_redirect_url`. WebAuth never reads `provider.redirect_url`; on
served web apps, setting it selects the server-callback `page.login` path
instead (see [Authentication](../../cookbook/authentication.md)).

Hosts with "clean URLs" (Cloudflare, Vercel, Netlify, …) may serve
`/web_auth_callback.html` as `/web_auth_callback`; the callback is accepted
either way.

An app [embedded](../../controls/fletapp.md) in another Flet app can't use
`WebAuth` on the web, Android or iOS: the host owns the sign-in callback
(on the web its origin, popup and callback channel; on Android and iOS its
callback scheme), so `start()` raises `FletUnsupportedPlatformException`
and the host must handle authentication. An embedded app can ask its host
to sign in for it with [`page.request_host()`][flet.Page.request_host], if
the host handles such a request. On desktop, an embedded app signs in
through its own loopback port as usual.

### Matching and errors

Pass `expect={"state": "..."}` to `session.authenticate(...)` to accept
only callbacks carrying those exact query/fragment parameters (scheme,
host, port, and path must also match `session.redirect_url`; the path with
or without `.html` and a trailing slash, and `:443`/`:80` the same as no
port).
On web, on desktop, and on Android's redirect activity (which other apps
can send URLs to), a non-matching callback is ignored and the wait
continues. The iOS sign-in sheet and Android's Auth Tab end with the
redirect they reach, so there a non-matching one fails with
`invalid_callback`. `page.login` always passes its OAuth `state` this way.
Failures raise `flet.WebAuthError` with a stable `code` so apps can branch
on the failure kind: `cancelled`, `timeout`, `popup_blocked`, `no_browser`,
`invalid_url`, `invalid_redirect_url`, `concurrent_authenticate`,
`already_used`, `invalid_callback` and `authenticate_failed`, and, less
often, `unsupported_platform`, `callback_scheme_unavailable`,
`invalid_arguments`, and on Android `null_activity` and
`auth_tab_unavailable`.
`await session.cancel()` ends this session's pending wait with code
`cancelled` and releases the desktop loopback port. On web and mobile it
cancels the sign-in only while this session's `authenticate()` is waiting,
so cancelling an unused or finished session leaves another's alone. A
session that is cancelled before `authenticate()` fails it with
`cancelled`.

### Build callback scheme

An app that signs in on Android or iOS opts in to a callback scheme, separate
from [`deep_linking`](../../publish/index.md#deep-linking):

```toml
[tool.flet.web_auth]
callback_scheme = true
```

`true` registers **`<bundle id>.auth`** (the bundle id sanitized into a valid URI
scheme, e.g. `com.example.my_app` → `com.example.my-app.auth`). A string
registers a scheme of your own, and `flet build` / `flet debug` take the same
choice on the command line:

```toml
[tool.flet.web_auth]
callback_scheme = "com.example.myapp.auth"
```

```bash
flet build apk --web-auth-callback-scheme com.example.myapp.auth
```

`flet build` writes the scheme into the packaged app (Android manifest
meta-data, iOS `FletWebAuthCallbackScheme` Info.plist key), and the app reads it
back at runtime, so it does **not** pass it in code: `WebAuth().start()` and
`page.login(provider)` just work. Without the opt-in, they raise `ValueError` on
Android and iOS.

A configured scheme must be a valid URI scheme (letters, digits, `+`, `-`, `.`,
starting with a letter — underscores are not allowed) and is rejected at build
time otherwise. Register `<scheme>://oauth_callback` with
your IdP. Passing `callback_scheme=...` in code is only needed for builds
that registered no scheme, and must match the registered scheme when one
exists (a mismatch fails at `start()`).

:::note
Android hosts that embed the `flet` Flutter package without `flet build` do
not get the redirect activity/intent-filter, so they have the Auth Tab path
only (no Custom Tab fallback).
:::

See [Publishing — WebAuth callback scheme](../../publish/index.md#webauth-callback-scheme).

PKCE and `state` are generated in Python for every WebAuth path (web,
mobile, and desktop). The `page.login` parameters
`on_open_authorization_url`, `complete_page_html`, and `redirect_to_page`
select the server-callback path on served web apps (and raise `ValueError`
in Pyodide apps, which have no server). On desktop, the custom opener
opens the browser, `complete_page_html` is the page the browser shows once
the sign-in succeeded (a failed one shows "Sign-in didn't finish"), and
`redirect_to_page` has no effect. All three are ignored on mobile.

## Auth0 native (PKCE) on Android / iOS

Use an Auth0 **Native** application (public client). Do **not** put a
client secret in a packaged APK/IPA.

### 1. Create a Native application

In Auth0: **Applications → Create Application**. Choose **Native**, then
**Create**.

<Image src="/docs/assets/services/webauth/auth0-create-native.png" width="85%" caption="Create a Native Auth0 application" />

### 2. Copy Domain and Client ID

Open the app **Settings** tab. Copy **Domain** and **Client ID** into your
app env. Leave the client secret unused.

<Image src="/docs/assets/services/webauth/auth0-settings-credentials.png" width="85%" caption="Domain and Client ID on the Settings tab" />

### 3. Register callback URLs (URLs tab)

Open the **URLs** tab. Add the same URI to **Allowed Callback URLs** and
**Allowed Logout URLs**. It must match `session.redirect_url`.

Examples:

```text
com.example.myapp.auth://oauth_callback
http://127.0.0.1:8550/web_auth_callback.html
http://127.0.0.1:8550/oauth_callback
```

Mobile uses `<callback_scheme>://oauth_callback`. Web uses the static
`/web_auth_callback.html` page. Desktop (Windows/Linux/macOS) loopback uses a
free ephemeral port by default, so register
`http://127.0.0.1:8550/oauth_callback` only together with an explicit
`loopback_port=8550` (as in the example below). The server-callback
`page.login` path on web still uses `/oauth_callback`.

<Image src="/docs/assets/services/webauth/auth0-urls-callbacks.png" width="85%" caption="Allowed Callback / Logout URLs on the URLs tab" />

### 4. Configure the Flet app

```text
AUTH0_DOMAIN=your-tenant.us.auth0.com
AUTH0_CLIENT_ID=your-native-app-client-id
```

The callback scheme isn't set here: the app opts in with `callback_scheme`
under `[tool.flet.web_auth]` in its `pyproject.toml`, and the packaged app uses
the scheme `flet build` registered (see
[Build callback scheme](#build-callback-scheme)).

Prefer [`Auth0OAuthProvider`](../../types/auth/auth0oauthprovider.md) for
Auth0 (fixed endpoints). Use
[`OIDCProvider.discover`](../../types/auth/oidcprovider.md) only when you
have an OIDC issuer discovery URL and no preset.

Package `.env` with `include` or `--include` if you use one (dotfiles are
excluded by default — [Publishing](../../publish/index.md#default-exclusions)).

Packaged example: `sdk/python/examples/apps/webauth`.

<CodeExample path="services/webauth/main.py" language="python" />

## Description

<ClassAll name="flet.WebAuth" separateSignature={true} />
