---
title: "Environment Variables"
---

:::tip[Setting boolean values]
To set a boolean `True`, use one of the following string values: `"true"`, `"1"` or `"yes"`.
Any other value will be interpreted as `False`.
:::

### `APPLE_API_ISSUER`

Issuer ID of an App Store Connect API key. Together with `APPLE_API_KEY`
and `APPLE_API_KEY_ID`, passes Apple notary-service
[credentials](../publish/macos.md#credentials) inline to `flet build` —
best for CI; a configured notary profile takes precedence.

### `APPLE_API_KEY`

Path to an App Store Connect API private key (`.p8`) file. See
[`APPLE_API_ISSUER`](#apple_api_issuer).

### `APPLE_API_KEY_ID`

Key ID of an App Store Connect API key. See
[`APPLE_API_ISSUER`](#apple_api_issuer).

### `FLET_ANDROID_SIGNING_KEY_ALIAS`

Android signing key alias used by
[`flet build`](../publish/android/index.md#key-alias) for Android app signing.

It is used only when a [keystore](../publish/android/index.md#key-store) is configured.

### `FLET_ANDROID_SIGNING_KEY_PASSWORD`

Android signing key password used by
[`flet build`](../publish/android/index.md#key-password) for Android app signing.

If [`FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD`](#flet_android_signing_key_store_password) is set
but this variable is not, the keystore password is reused as the key password.

### `FLET_ANDROID_SIGNING_KEY_STORE`

Path to the Android upload keystore (`.jks`) used by [`flet build`](../publish/android/index.md#key-store)
for Android app signing.

### `FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD`

Android signing keystore password used by
[`flet build`](../publish/android/index.md#key-store-password) for Android app signing.

If [`FLET_ANDROID_SIGNING_KEY_PASSWORD`](#flet_android_signing_key_password) is set
but this variable is not, the key password is reused as the keystore password.

### `FLET_APP_CONSOLE`

The path to the application's console log file (`console.log`) in the cache storage directory
([`FLET_APP_STORAGE_CACHE`](#flet_app_storage_cache)).

Its value is set in production mode.

:::info
In a running Flet app, the equivalent of this environment variable is
[`StoragePaths.get_console_log_filename()`][flet.StoragePaths.get_console_log_filename].
:::

### `FLET_APP_ID`

The identity that the Linux desktop uses to group and label the app's window: the X11
`WM_CLASS` and the Wayland `app_id`. Without it every packed app inherits the
shared client binary's name and appears as `flet`.

Set it to the same string as the `StartupWMClass` key of the app's desktop
entry so the desktop can match the window to the entry and take the app's name
and icon from it — see
[Linux taskbar identity](../publish/using-pyinstaller.md#linux-taskbar-identity).

Linux desktop apps only; set automatically by [`flet pack`](../cli/flet-pack.md)
to [`--bundle-id`](../cli/flet-pack.md#--bundle-id) when given, and otherwise to
the executable's name.

### `FLET_APP_RELAUNCH_COMMAND`

Command Windows uses to relaunch the app from a pinned taskbar icon
([System.AppUserModel.RelaunchCommand](https://learn.microsoft.com/en-us/windows/win32/properties/props-system-appusermodel-relaunchcommand)),
stamped on the desktop client window. Defaults to the quoted path from
[`FLET_APP_USER_MODEL_ID`](#flet_app_user_model_id) when that is the path of an existing file.

Windows desktop apps only; set automatically by [`flet pack`](../cli/flet-pack.md) —
see [`FLET_APP_USER_MODEL_ID`](#flet_app_user_model_id).

### `FLET_APP_RELAUNCH_DISPLAY_NAME`

Display name Windows shows for the app in the taskbar context menu and for pins
([System.AppUserModel.RelaunchDisplayNameResource](https://learn.microsoft.com/en-us/windows/win32/properties/props-system-appusermodel-relaunchdisplaynameresource)).
Defaults to the executable name from [`FLET_APP_USER_MODEL_ID`](#flet_app_user_model_id).

Windows desktop apps only; set automatically by [`flet pack`](../cli/flet-pack.md) —
see [`FLET_APP_USER_MODEL_ID`](#flet_app_user_model_id).

### `FLET_APP_RELAUNCH_ICON`

Icon resource Windows uses for the taskbar button and pins
([System.AppUserModel.RelaunchIconResource](https://learn.microsoft.com/en-us/windows/win32/properties/props-system-appusermodel-relaunchiconresource)),
e.g. `C:\path\to\app.exe,0`. Defaults to the first icon of the executable from
[`FLET_APP_USER_MODEL_ID`](#flet_app_user_model_id).

Windows desktop apps only; set automatically by [`flet pack`](../cli/flet-pack.md) —
see [`FLET_APP_USER_MODEL_ID`](#flet_app_user_model_id).

### `FLET_APP_STORAGE_CACHE`

A directory for **regenerable** cached data. The OS may purge it under storage pressure (and the
platform "clear cache" action wipes it), so only store things you can rebuild. Pre-created and
app-private; it maps to the platform's *caches* directory (`%LOCALAPPDATA%\<company>\<product>` on
Windows, `~/Library/Caches/<bundle-id>` on macOS, `~/.cache/<app-id>` on Linux, the app cache dir on
iOS/Android). In `flet run` it is `<project>/.flet/storage/cache`.

:::info
In a running Flet app, the equivalent of this environment variable is
[`StoragePaths.get_application_cache_directory()`][flet.StoragePaths.get_application_cache_directory].
:::

### `FLET_APP_STORAGE_DATA`

A directory for **durable** application data — databases, state, config — that is preserved between
app updates, backed up by the OS, and never auto-deleted. It is pre-created, app-private, and its
location depends on the platform (it maps to the platform's *application support* directory:
`%APPDATA%\<company>\<product>\data` on Windows, `~/Library/Application Support/<bundle-id>/data` on
macOS, `~/.local/share/<app-id>/data` on Linux, the app-sandboxed support dir on iOS/Android).

In production this directory is also the Python program's **current working directory**, so relative
file writes (e.g. `open("app.db", "w")`, `sqlite3.connect("app.db")`) land here. In `flet run` (dev
mode) it is `<project>/.flet/storage/data`.

:::info
In a running Flet app, this maps to a `data` subdirectory of
[`StoragePaths.get_application_support_directory()`][flet.StoragePaths.get_application_support_directory].
:::

### `FLET_APP_STORAGE_PREFIX`

Set on web only, for an app running in Pyodide whose host gives it its own part of the browser's
storage: the effective prefix of an app embedded with
[`FletApp`][flet.FletApp] (its [`storage_prefix`][flet.FletApp.storage_prefix], or the default
derived from its URL), or a page's `window.flet.storagePrefix`. Not set when the prefix is empty.

[`SharedPreferences`][flet.SharedPreferences] and [`FileStorage`][flet.FileStorage] already keep
the app inside that part, so apps rarely need it. It is for libraries that keep data in the
browser themselves, so that two apps on one origin keep apart. It comes from Flet's own start
options, not from the arguments a host passes to the app, so a host's arguments can't set it.

### `FLET_APP_STORAGE_TEMP`

A directory for **throwaway** temporary files — the OS temporary directory (`getTemporaryDirectory()`).
It is the most volatile of the three and may be cleared between launches, so don't rely on its contents
persisting. (On Android it resolves to the same directory as
[`FLET_APP_STORAGE_CACHE`](#flet_app_storage_cache).) In `flet run` it is `<project>/.flet/storage/temp`,
and Python's `tempfile` is pointed here too (via `TMPDIR`). Equivalent to Python's
`tempfile.gettempdir()`.

:::info
In a running Flet app, the equivalent of this environment variable is
[`StoragePaths.get_temporary_directory()`][flet.StoragePaths.get_temporary_directory].
:::

### `FLET_APP_USER_MODEL_ID`

Windows [AppUserModelID](https://learn.microsoft.com/en-us/windows/win32/shell/appids)
used by the desktop client process for taskbar grouping and pinning.

Windows desktop apps only — read by the desktop client launcher (`flet-desktop`);
it has no effect on web or mobile apps.

For apps packaged with [`flet pack`](../cli/flet-pack.md), this value is set automatically
to the packaged executable's path, so the taskbar associates the client window with
the packaged app instead of the cached Flet client executable. It is also stamped on
the client window together with the [`FLET_APP_RELAUNCH_*`](#flet_app_relaunch_command)
properties, which make the taskbar name, icon and pins resolve to the packaged app.

When packaging by other means (for example Nuitka), set this variable yourself —
before the app starts or at the very top of your `main.py` — to get the same behavior.

### `FLET_ASSETS_DIR`

Absolute path to the app's assets directory. When it is set, it takes precedence over the
`assets_dir` argument of [`ft.run()`][flet.run].

Where it is set:

- In apps built with [`flet build`](../publish/index.md) (except `web`), it points to the
  bundled assets at runtime.
- [`flet run`](../cli/flet-run.md) sets it for your app only when you pass `--assets` or set
  `FLET_ASSETS_DIR` yourself. Otherwise your app uses its own
  [`ft.run(assets_dir=...)`][flet.run], `"assets"` next to your script by default. So with
  `flet run` the order is `--assets`, then `FLET_ASSETS_DIR`, then `ft.run(assets_dir=...)`,
  then `"assets"`.
- When you start the script with `python`, it is set only if you set it.

Use it when your code needs a filesystem path to bundled files (for example, JSON configs,
databases, or model files). As it is often unset in local runs, use a fallback:

```python
import os
from pathlib import Path
import flet as ft

default_assets_dir = Path(__file__).parent / "assets"
assets_dir = Path(os.environ.get("FLET_ASSETS_DIR", str(default_assets_dir))).resolve()

def main(page: ft.Page):
	...

ft.run(main, assets_dir="assets")
```

For control properties like [`Image.src`](../controls/image.md#flet.Image.src), continue using paths relative
to the `ft.run(assets_dir=...)`, as described in the [assets cookbook](../cookbook/assets.md).

### `FLET_CLI_LOG_FORMAT`

Output format of `flet build`, `flet debug`, `flet test`, `flet devices` and
`flet emulators`: `rich`, `plain` or `github`.
Same as the `--log-format` option, which takes precedence. See
[`flet build`](../cli/flet-build.md#log-formats).

Defaults to `"github"` when `GITHUB_ACTIONS=true`, otherwise `"rich"`.

### `FLET_CLI_NO_RICH_OUTPUT`

Whether to disable rich output in the console. Selects `plain` unless
`--log-format` or `FLET_CLI_LOG_FORMAT` explicitly selects `plain` or `github`.

Defaults to `"false"`.

### `FLET_CLI_SKIP_FLUTTER_DOCTOR`

Whether to skip running `flutter doctor` when a build fails.

Defaults to `False`.

### `FLET_DESKTOP_FLAVOR`

Flavor of the Flet desktop client on Linux: `full` or `light`. See
[Linux](../getting-started/installation.md#linux) for what each includes. It
is read when a desktop app starts the Flet client, and by
[`flet pack`](../publish/using-pyinstaller.md#linux-client-flavor) to choose
the client it bundles. It wins over `desktop_flavor` in the `[tool.flet]` table
of the `pyproject.toml` in the current folder, or else of the nearest one at or above
the app's script, so an app started from another folder uses its own setting.

Apps packaged with `flet pack` use their bundled client's flavor unless this
variable overrides it; nearby `pyproject.toml` files are ignored.

Defaults to `light`.

### `FLET_FORCE_WEB_SERVER`

Set to `true` to force running app as a web app. Automatically set on headless Linux hosts.

### `FLET_HIDE_WINDOW_ON_START`

Set to `true` to start app with the main window hidden.

Defaults to `False`.

### `FLET_LINUX_DISTRO`

Linux build of the Flet desktop client to download, for example `debian12`. It must be
one of the builds below for the system's architecture, and is used instead of the build
Flet picks from the system's glibc version: the newest one the system can run.

| Build | Needs glibc | Architectures | [Full flavor](#flet_desktop_flavor) loads |
|---|---|---|---|
| `ubuntu20.04` | 2.31 | x86-64 | `libmpv.so.1` |
| `ubuntu22.04` | 2.35 | x86-64, ARM64 | `libmpv.so.1`, `libwebkit2gtk-4.1.so.0` |
| `debian12` | 2.36 | x86-64, ARM64 | `libmpv.so.2`, `libwebkit2gtk-4.1.so.0` |
| `ubuntu24.04` | 2.39 | x86-64, ARM64 | `libmpv.so.2`, `libwebkit2gtk-4.1.so.0` |

Set it when the picked build expects a different `libmpv` than the system ships,
or when Flet can't detect the glibc version. The selected build must still be
compatible with the system's glibc and architecture. For example, `debian12`
requires glibc 2.36 and cannot run on Rocky Linux or AlmaLinux 9 (glibc 2.34);
see [Linux system libraries](linux-system-libraries.md#full-desktop-client) for local build guidance.

Each build is cached in its own folder in `~/.flet/client`, so after an OS upgrade or a
change of this variable, Flet downloads the matching build instead of reusing the
previous one.

### `FLET_LOG_LEVEL`

Log level to apply when the app starts, e.g. `"info"` or `"debug"`. See
[Logging](../cookbook/logging.md).

[`flet run`](../cli/flet-run.md) sets it for the app it starts: `-v` for `"info"`,
`-vv` for `"debug"`. An app that configures logging itself keeps the setup it chose,
so this only takes effect when the app leaves logging alone.

### `FLET_MACOS_INSTALLER_IDENTITY`

Installer certificate ("3rd Party Mac Developer Installer" /
"Mac Installer Distribution" name or SHA-1 fingerprint)
[used](../publish/macos.md#mac-app-store) by `flet build` to sign the
installer `.pkg` of a Mac App Store build. When not configured, the only
installer certificate in the keychain is auto-discovered.

### `FLET_MACOS_NOTARY_PROFILE`

Name of the `notarytool` keychain profile (created with
`xcrun notarytool store-credentials`) [used](../publish/macos.md#notarization) by
`flet build` to authenticate with the Apple notary service when notarizing a macOS app.

Alternatively, set the `APPLE_API_KEY` (path to the `.p8` file),
`APPLE_API_KEY_ID`, and `APPLE_API_ISSUER` environment variables to pass an
App Store Connect API key inline; a configured profile takes
[precedence](../publish/macos.md#credentials) over them.

### `FLET_MACOS_PROVISIONING_PROFILE`

Path to the Mac App Store provisioning profile (`.provisionprofile`)
[embedded](../publish/macos.md#mac-app-store) by `flet build` into App Store
builds at `Contents/embedded.provisionprofile`.

### `FLET_MACOS_SIGNING_IDENTITY`

Code-signing identity [used](../publish/macos.md#code-signing) by `flet build`
to sign the macOS app bundle: a "Developer ID Application" (direct
distribution) or "Apple Distribution" (App Store) certificate name, its
SHA-1 fingerprint, or `-` for ad-hoc signing.

When not configured (here, via the CLI, or in `pyproject.toml`), a plain
build keeps its default ad-hoc signature, while notarizing and App Store
builds auto-discover the certificate of the type they require when the
keychain holds exactly one.

### `FLET_MAX_UPLOAD_SIZE`

Maximum allowed size (in bytes) of uploaded files.

Default is unlimited.

### `FLET_NO_IMPELLER`

Set to `true` to render a desktop app (macOS, Windows or Linux) with Skia
instead of Impeller, Flutter's default renderer. It is read when the app
starts, by the desktop app that [`flet run`](../cli/flet-run.md) opens and by
apps built with [`flet build`](../publish/index.md#renderer).
[`flet run --no-impeller`](../cli/flet-run.md#--no-impeller) sets it.

Defaults to `False`.

### `FLET_OAUTH_CALLBACK_HANDLER_ENDPOINT`

Custom path for OAuth handler.

Defaults to `"/oauth_callback"`.

### `FLET_OAUTH_STATE_TIMEOUT`

Maximum allowed time (in seconds) to complete OAuth web flow.

Defaults to `600`.

### `FLET_PLATFORM`

The platform on which the application is running.
Its value is one of the following: `"android"`, `"ios"`, `"linux"`, `"macos"`, `"windows"` or `"fuchsia"`.

### `FLET_SECRET_KEY`

A secret key to sign temporary upload URLs.

### `FLET_SERVER_IP`

IP address to listen web app on, e.g. `"127.0.0.1"`.

Defaults to `0.0.0.0` - bound to all server IPs.

### `FLET_SERVER_PORT`

TCP port to run app on.

`8000` if the program is running on a Linux server or [`FLET_FORCE_WEB_SERVER`](#flet_force_web_server) is set; otherwise
random port.

### `FLET_SERVER_UDS_PATH`

The Unix Domain Socket (UDS) path for the Flet server. It enables inter-process communication on Unix-based systems, with its value being a socket file path in the format `flet_<pid>.sock`.

### `FLET_SESSION_TIMEOUT`

Session lifetime in seconds.

Defaults to `3600`.

### `FLET_TEST_APP_BINARY`

Path to the executable of a Flutter app built with the integration test as its entry point, for
[integration tests](../getting-started/integration-testing.md) run with `pytest`. Each app start
launches it, in a few seconds, instead of `flutter test`, which builds the app again every time.
Rebuild it after changing Dart code.

Used only when the tests run on the desktop of this computer, and not by
[`flet test`](../cli/flet-test.md). Overrides `app_binary` of
[`FletTestApp`][flet.testing.FletTestApp].

### `FLET_TEST_DEVICE`

The device to run [integration tests](../getting-started/integration-testing.md) on, as listed by
`flutter devices`: an emulator, a simulator or a connected phone. [`flet test`](../cli/flet-test.md)
sets it from `--device-id`.

Defaults to the desktop of this computer.

### `FLET_TEST_DISABLE_FVM`

Set to `true` to run Flutter directly in [integration tests](../getting-started/integration-testing.md),
instead of through `fvm`. [`flet test`](../cli/flet-test.md) sets it, since it runs a Flutter SDK it
installed itself.

### `FLET_TEST_GOLDEN`

Set to `true` to write the screenshots of [integration tests](../getting-started/integration-testing.md)
as the new golden (expected) screenshots, instead of comparing them.

Set to `failed` to compare as usual and write only the goldens that are missing, below the
similarity threshold (see
[`FLET_TEST_SCREENSHOTS_SIMILARITY_THRESHOLD`](#flet_test_screenshots_similarity_threshold)) or
changed in color. The goldens that match stay as they are.

[`flet test`](../cli/flet-test.md) sets it to `true` with `--update-goldens`, and to `failed` with
`--update-failed-goldens`.

### `FLET_TEST_PLATFORM`

The platform that [integration tests](../getting-started/integration-testing.md) run on: `macos`,
`windows`, `linux`, `android` or `ios`. Golden screenshots are kept per platform, in the
`golden/<platform>` folder next to the tests. [`flet test`](../cli/flet-test.md) sets it from its
platform argument.

Defaults to the OS of this computer.

### `FLET_TEST_SCREENSHOTS_PIXEL_RATIO`

The device pixel ratio of the screenshots that [integration tests](../getting-started/integration-testing.md)
take.

Defaults to `2.0`.

### `FLET_TEST_SCREENSHOTS_SIMILARITY_THRESHOLD`

The minimum similarity, in percent, between a screenshot and its golden for an
[integration test](../getting-started/integration-testing.md) to pass.

Defaults to `99.0`.

### `FLET_TEST_START_TIMEOUT`

Seconds to wait for the app of an [integration test](../getting-started/integration-testing.md) to
connect before the test fails. `0` turns the limit off.

Defaults to `60` with [`FLET_TEST_APP_BINARY`](#flet_test_app_binary), and to no limit otherwise,
since `flutter test` builds the app before it starts.

### `FLET_TEST_USE_HTTP`

Set to `true` to connect the app of an [integration test](../getting-started/integration-testing.md)
to Python over HTTP, instead of TCP. Use it when the tests load assets that an emulator, a simulator
or a phone can't reach over TCP.

### `FLET_UPLOAD_DIR`

Absolute path to app "upload" directory.

### `FLET_UPLOAD_HANDLER_ENDPOINT`

Custom path for upload handler.

Defaults to `"/upload"`.

### `FLET_VIEW_PATH`

Path to a directory holding a Flet desktop client to use instead of the one Flet
downloads: `Flet.app` on macOS, `flet.exe` on Windows, `flet` on Linux.

[`flet run`](../cli/flet-run.md) looks for a client from a previous
[`flet build`](../cli/flet-build.md) in `build/<platform>` first, falls back to this
variable, and uses the cached client last. [`flet pack`](../cli/flet-pack.md) reads it
to choose the client it bundles.

### `FLET_WEB_APP_PATH`

A URL path after domain name to host web app under, e.g. `"/apps/myapp"`.

Defaults to `"/"` - host app in the root.

### `FLET_WEB_NO_CDN`

Set to `true` to avoid loading CanvasKit, Pyodide, and fonts from CDNs. The Rive engine that `Rive` controls need is always loaded from the app's own server.

### `FLET_WEB_PATH`

Path to a directory holding a Flet web client to serve instead of the one bundled with
the `flet-web` package. Read by [`flet run --web`](../cli/flet-run.md),
[`flet publish`](../cli/flet-publish.md), and an app started with
`ft.run(export_asgi_app=True)`.

Point it at a [`flet build web`](../cli/flet-build.md) output to serve a client that
includes your app's extensions. Extension Dart code is compiled into the client at build
time, so the bundled client — built when Flet is released — renders a third-party control
as `Unknown control: <Type>` no matter how the app was built.

### `FLET_WEB_RENDERER`

Web rendering mode: `"canvaskit"` (default), `"skwasm"` or `"auto"`.

### `FLET_WEB_ROUTE_URL_STRATEGY`

The URL strategy of the web application. Its value can be either `"path"` (default) or `"hash"`.

### `FLET_WEB_USE_COLOR_EMOJI`

Set to `True`, `true` or `1` to load web font with colorful emojis.

### `FLET_WEBSOCKET_HANDLER_ENDPOINT`

Custom path for WebSocket handler.

Defaults to `"/ws"`.
