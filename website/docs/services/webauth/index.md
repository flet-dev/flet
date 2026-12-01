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
[`OAuthProvider`](../../types/auth/oauthprovider.md)).

On **Android**, authenticate always uses Chrome
[Auth Tab](https://developer.chrome.com/docs/android/custom-tabs/guide-auth-tab)
via `AuthTabIntent` (pins Chrome when installed). With **Chrome 137+**, a slim
Auth Tab captures `<scheme>://oauth_callback` and returns to the app automatically.
On older Chrome, Auth Tab falls back to a Custom Tab per Chrome’s docs — update
Chrome for the best experience. The OAuth redirect URI
(`<scheme>://oauth_callback`) is still required with the IdP; Auth Tab does not need
a manifest intent-filter for that capture. On **iOS**, it uses
`ASWebAuthenticationSession`. On **web**, it opens a popup and the static
`/web_auth_callback.html` page posts the full callback URL over
`BroadcastChannel('flet_web_auth')` (no server OAuth state). On
**Windows/Linux/macOS**, Python binds a loopback listener and opens the system
browser; the redirect is `http://127.0.0.1:8550/oauth_callback` by default
(override with `loopback_port`).

## Platform Support

| Platform  | Windows | macOS | Linux | iOS | Android | Web |
|-----------|---------|-------|-------|-----|---------|-----|
| Supported | ✅       | ✅     | ✅     | ✅   | ✅       | ✅   |

## Usage

`WebAuth` ships in core `flet` — no extra package.

```python
# Mobile
session = await ft.WebAuth().start(callback_scheme="com.example.myapp.auth")
# session.redirect_url == "com.example.myapp.auth://oauth_callback"

# Web (no scheme; app-origin static callback page)
session = await ft.WebAuth().start()
# session.redirect_url == "https://your.app/web_auth_callback.html"

# Windows / Linux / macOS (Python loopback; default port 8550)
session = await ft.WebAuth().start()  # or loopback_port=8765
# session.redirect_url == "http://127.0.0.1:8550/oauth_callback"

callback_url = await session.authenticate(auth_url, ephemeral=False)
```

Or use [`page.login`](../../cookbook/authentication.md) (web/desktop need no
`callback_scheme`; mobile passes `callback_scheme=...`; desktop may pass
`loopback_port=...`).

### Build callback scheme

`flet build` / `flet debug` auto-registers a default Android callback scheme
of **`<bundle id>.auth`** (separate from
[`deep_linking`](../../publish/index.md#deep-linking)).

Override when needed:

```toml
[tool.flet.web_auth]
callback_scheme = "com.example.myapp.auth"
```

```bash
flet build apk --web-auth-callback-scheme com.example.myapp.auth
```

Pass the **same** scheme to `page.login(callback_scheme=...)` or
`WebAuth().start(callback_scheme=...)`. Register
`<scheme>://oauth_callback` with your IdP.

See [Publishing — WebAuth callback scheme](../../publish/index.md#webauth-callback-scheme).

PKCE and `state` are generated in Python for the mobile path. Web-only
`page.login` parameters (`on_open_authorization_url`, `complete_page_html`,
`redirect_to_page`) are ignored on mobile.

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
`/web_auth_callback.html` page. Desktop (Windows/Linux/macOS) loopback defaults
to `http://127.0.0.1:8550/oauth_callback`. Legacy same-tab `page.login` on web
still uses `/oauth_callback`.

<Image src="/docs/assets/services/webauth/auth0-urls-callbacks.png" width="85%" caption="Allowed Callback / Logout URLs on the URLs tab" />

### 4. Configure the Flet app

```text
AUTH0_DOMAIN=your-tenant.us.auth0.com
AUTH0_CLIENT_ID=your-native-app-client-id
WEBAUTH_CALLBACK_SCHEME=com.example.myapp.auth
```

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
