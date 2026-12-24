---
slug: flet-v-1-2-release-announcement
description: "Build a Fluent dashboard, prepare your Android app for F-Droid, freeze table columns and sign in across platforms."
title: "Flet 1.2: Fluent UI, F-Droid support and cross-platform sign-in"
authors: [feodor, henri]
tags: [releases]
toc_max_heading_level: 2
image: /img/blog/flet-1-2/showcase.png
---

Flet 1.2.0 is here!

When we added [shadcn/ui in Flet 1.1](/blog/flet-v-1-1-release-announcement), we promised more UI choices were on the way. Here's the next one. If you've ever wanted your Python app to look like it belongs on Windows, take a look at this dashboard.

<img src="/img/blog/flet-1-2/showcase.png" className="screenshot" alt="A Fluent dashboard with a navigation pane, a new project form, a calendar and recent activity" />

That's a Flet app. You can [run the dashboard yourself](https://github.com/flet-dev/flet/blob/main/sdk/python/examples/apps/fluent_showcase/main.py), change the accent color and switch between light and dark mode.

There's a lot more in 1.2, especially if you're building an app that people use at their desks and take with them on their phones.

* **[Fluent UI](/blog/flet-v-1-2-release-announcement#fluent-ui)** brings Windows-style controls, themes and icons to Flet.
* **[F-Droid support](/blog/flet-v-1-2-release-announcement#publishing-to-f-droid)** lets F-Droid build your Android app from source, right down to the Python runtime.
* **[Scrolling data tables](/blog/flet-v-1-2-release-announcement#scrolling-tables-with-a-fixed-header)** keep column headings and row labels in view as you explore a wide spreadsheet.
* **[`WebView` on Windows and Linux](/blog/flet-v-1-2-release-announcement#webview-on-windows-and-linux)** completes support for all six Flet platforms.
* **[`WebAuth`](/blog/flet-v-1-2-release-announcement#sign-in-on-desktop-mobile-and-web)** brings browser-based sign-in to desktop, mobile and web apps, including apps running in Pyodide.
* **[`FileStorage`](/blog/flet-v-1-2-release-announcement#files-that-stay-on-the-users-device)** saves files on the user's device, even in the browser.
* **[Embedded apps](/blog/flet-v-1-2-release-announcement#let-an-ai-agent-try-the-app-it-just-built)** can ask their host for help, and the host can inspect and interact with their UI.
* **[`GaugeChart`](/blog/flet-v-1-2-release-announcement#activity-rings-and-speedometers)** draws activity rings, progress gauges and speedometers.
* **[More mobile ad formats](/blog/flet-v-1-2-release-announcement#more-ways-to-monetize-mobile-apps)** include rewarded ads, native ads and adaptive banners.

{/* truncate */}

## How to upgrade

If you're upgrading an existing app, check the [breaking changes](#breaking-changes-and-deprecations) first, especially if you ship on Linux, build Android apps or maintain an extension.

With pip, run

```bash
pip install 'flet[all]' --upgrade
```

With uv, make sure the version constraints in `pyproject.toml` allow Flet 1.2. To upgrade all dependencies, run

```bash
uv sync --upgrade
```

To upgrade just the core Flet packages, run

```bash
uv sync --upgrade-package flet \
  --upgrade-package flet-cli \
  --upgrade-package flet-desktop \
  --upgrade-package flet-web
```

On Linux, if your project uses `flet-desktop-light`, replace `--upgrade-package flet-desktop` with `--upgrade-package flet-desktop-light`. Upgrade the Flet extensions you use to their 1.2 releases too.

## Fluent UI

The new [`flet-fluent-ui` extension](/docs/controls/fluentui) brings Microsoft's Fluent Design to Python. Start with a `NavigationView` for the app's structure, add a `CommandBar` for common actions and use a `TeachingTip` to introduce a feature the first time someone opens a page.

You can also start small. Here's the dashboard's new project form, simplified to a name and a switch. Add the package with `uv add flet-fluent-ui` or `pip install flet-fluent-ui`.

```python
import flet as ft
import flet_fluent_ui as fluent


def main(page: ft.Page):
    page.add(
        fluent.Theme(
            accent_color="#8764B8",
            content=ft.Column(
                [
                    fluent.InfoLabel(
                        "Name", content=fluent.TextBox(value="flet-dashboard")
                    ),
                    fluent.ToggleSwitch(label="Deploy on push", value=True),
                ]
            ),
        )
    )


ft.run(main)
```

Notice the ordinary `ft.Column` inside `fluent.Theme`. You can use the layout controls you already know and apply a Fluent theme to just one part of a page. By default, Fluent controls follow the page's light or dark mode. The extension also comes with [`FluentIcons`](/docs/controls/fluentui/types/fluenticons).

Thanks to [@InesaFitsner](https://github.com/InesaFitsner) for bringing Fluent UI to Flet in [#7145](https://github.com/flet-dev/flet/pull/7145)!

## Publishing to F-Droid

You can now submit your free and open source Flet app to [F-Droid](https://f-droid.org/). The key to making this work was getting Python itself into the build.

Normally, `flet build apk` downloads a copy of Python already compiled for Android. F-Droid builds apps on its own servers and needs to compile that runtime from source. Our new build recipe compiles CPython and the library that connects it to Flutter, then tells `flet build apk` to use those local builds. The recipe uses `flet --version --json` to select the Flutter and `python-build` versions that match your Flet CLI.

Start by checking your dependencies. Pure Python packages are the easiest fit. Packages with native code, such as NumPy or Pillow, need their own Android builds, and proprietary SDKs such as Google Mobile Ads rule out extensions like `flet-ads`.

The [Publishing to F-Droid guide](/docs/publish/android/f-droid) walks you through adapting the recipe for your app, testing it locally with `fdroid build` and submitting it to [`fdroiddata`](https://gitlab.com/fdroid/fdroiddata). It also shows how to set up automatic updates from your Git tags.

Thanks to [@ndonkoHenri](https://github.com/ndonkoHenri) for [bringing F-Droid support to Flet](https://github.com/flet-dev/flet/pull/7207)!

## Scrolling tables with a fixed header

Scroll down a long table and you lose the column headings. Scroll to the right and you lose the name of the item you're looking at. In Flet 1.2, `DataTable` can keep both in sight.

<img src="/img/blog/flet-1-2/scrolling.png" className="screenshot screenshot-70" alt="A stock report scrolled down to product 15 and across to March, with the header row and the product column still in view" />

Set `scroll` to turn on scrolling mode. The table fills the available space and handles scrolling itself. Give it a bounded height, for example with `expand=True` on the page, and set `min_content_width` to let the columns extend beyond a narrow window.

Here's a stock report with a frozen product name and a column for each month. Try resizing the window and scrolling in both directions.

```python
import flet as ft


def main(page: ft.Page):
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    page.add(
        ft.DataTable(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            min_content_width=900,
            fixed_left_columns=1,
            heading_row_color=ft.Colors.SURFACE_CONTAINER_HIGH,
            fixed_columns_color=ft.Colors.SURFACE_CONTAINER_LOW,
            columns=[
                ft.DataColumn(label=ft.Text("Product"), width=180),
                *[ft.DataColumn(label=ft.Text(m), numeric=True) for m in months],
            ],
            rows=[
                ft.DataRow(
                    cells=[
                        ft.DataCell(ft.Text(f"Product {i}")),
                        *[ft.DataCell(ft.Text(str(i * n))) for n in range(1, 7)],
                    ]
                )
                for i in range(1, 101)
            ],
        )
    )


ft.run(main)
```

The frozen column gets its own background from `fixed_columns_color`. You can freeze more top rows with `fixed_top_rows`, give columns a share of the available width with `DataColumn.size`, and customize the height, decoration and tap handler of individual rows. Use `empty` to show a message when a search returns no rows.

If this sounds familiar, the engine behind `DataTable2` is now part of Flet. The old classes still work as wrappers. When you migrate, rename `min_width` to `min_content_width` and `bottom_margin` to `bottom_padding`. See [scrolling mode](/docs/controls/datatable#scrolling-mode), the [migration guide](/docs/updates/breaking-changes/v1-2-0/datatable2-merged-into-datatable) and [#7155](https://github.com/flet-dev/flet/pull/7155).

## WebView on Windows and Linux

One of our [longest-running requests](https://github.com/flet-dev/flet/issues/5934) for [`WebView`](/docs/controls/webview) was support for the two remaining desktop platforms. Windows now uses Edge WebView2 and Linux uses WebKitGTK ([#7124](https://github.com/flet-dev/flet/pull/7124)).

Say your app generates a report as HTML. With `flet-webview` installed, you can preview it right next to the controls that produced it. Enter an order count and click **Preview** to update the report.

```python
import html

import flet as ft
import flet_webview as fwv


def main(page: ft.Page):
    preview = fwv.WebView(expand=True)
    orders = ft.TextField(label="Orders", value="42")

    async def handle_preview(e):
        count = html.escape(orders.value or "")
        await preview.load_html(f"<h1>Daily report</h1><p>Orders: {count}</p>")

    page.add(orders, ft.Button("Preview", on_click=handle_preview), preview)


ft.run(main)
```

If you're displaying a site, changing `url` loads the new address. You can handle a bad URL or certificate error with `on_web_resource_error`.

On the web, methods and events now work with same-origin pages and HTML you supply through `load_html()`. The browser still limits what you can do with another site's content. Embedded web apps and apps with a storage prefix run the content in a sandboxed frame with additional restrictions.

## Sign in on desktop, mobile and web

With [`WebAuth`](/docs/services/webauth), a user can leave your app to sign in with their identity provider and come back to the same window. If you already use `page.login()`, Flet handles the platform-specific part of the round trip for you. Python still manages OAuth state, PKCE and the token exchange.

* On **desktop**, the system browser opens and Flet listens on a free local port for the callback. When sign-in finishes, your app comes back to the front.
* On **Android and iOS**, the system sign-in UI returns to your app through a callback scheme you register at build time.
* On the **web**, a popup returns to a static callback page. This also works when Python runs entirely in the browser with Pyodide. If the browser blocks the popup, Flet offers a "Continue to sign in" button.

If your provider supports OpenID Connect, you can now ask it for its endpoints. Here's how to start sign-in from an async handler using the issuer and client ID from your provider.

```python
from flet.auth import OIDCProvider


async def sign_in(page, issuer, client_id):
    provider = await OIDCProvider.discover(issuer, client_id=client_id)
    await page.login(provider)
```

`page.login()` returns once sign-in has opened. Handle `page.on_login` to find out whether it succeeded, then read the user and token from `page.auth`.

For mobile builds, opt in to the default callback scheme in `pyproject.toml`.

```toml
[tool.flet.web_auth]
callback_scheme = true
```

For an app with bundle ID `com.example.my_app`, register `com.example.my-app.auth://oauth_callback` with the provider. Notice how the underscore becomes a hyphen. You can also supply a custom scheme.

Existing web apps configured with a provider `redirect_url` keep their server callback flow. See the [authentication cookbook](/docs/cookbook/authentication), [#7133](https://github.com/flet-dev/flet/pull/7133) and [#7184](https://github.com/flet-dev/flet/pull/7184) for the details.

Thanks to [@gopalparashar421](https://github.com/gopalparashar421) for bringing `WebAuth` to every Flet platform!

## Files that stay on the user's device

Where do you save a draft when your app runs in a browser? With [`FileStorage`](/docs/services/filestorage), you can use the same code you'd use on desktop or mobile.

```python
import flet as ft


async def main(page: ft.Page):
    storage = ft.FileStorage()
    saved = await storage.read("draft.txt")
    draft = ft.TextField(multiline=True, value=saved.decode() if saved else "")

    async def handle_save(e):
        await storage.write("draft.txt", draft.value.encode())

    page.add(draft, ft.Button("Save draft", on_click=handle_save))


ft.run(main)
```

Save a few lines, close the app and open it again. On desktop and mobile the file lives in the app support directory. On the web it lives in the browser's Origin Private File System (OPFS). If your Python code runs on a server, the file still lives on the client.

Writes are atomic. If two tabs might read and edit the same file, use a named lock around the read, edit and write. On desktop and mobile, locks coordinate callers within a single client process ([#7138](https://github.com/flet-dev/flet/pull/7138)).

We also found that logging was processing large byte transfers one byte at a time. Here's what changed in [a web benchmark with a 16 MB file](https://github.com/flet-dev/flet/pull/7242) after we removed that overhead.

| Operation | Before | After |
| --- | ---: | ---: |
| Write | 2.7 s | 33 ms |
| Read | 1.6 s | 20 ms |

The same change helps other features that move bytes between Python and the client, including image updates, clipboard operations and audio playback.

## Let an AI agent try the app it just built

Imagine you're building an app editor. An AI agent has just added a search box to a product catalog. You'd like it to open the preview, search for "coffee" and check that "Coffee grinder" appears in the results.

If your editor embeds the preview with [`FletApp`](/docs/controls/fletapp), the host can now do that in Python. Call `describe()` to see what's on screen, including control types, keys, labels, values and positions. Pass a list of steps to `act()`, then inspect the result.

Here's what the host could run once the preview is ready, assuming the search field has `key="search"` and submits on Enter.

```python
async def check_search(preview):
    before = await preview.describe()
    assert any(c.get("key") == "search" for c in before["controls"])

    result = await preview.act(
        [
            {
                "action": "enter_text",
                "target": {"key": "search"},
                "text": "coffee",
                "submit": True,
            }
        ]
    )
    assert result["steps"][0]["status"] == "ok"
    after = await preview.describe()
    assert any(c.get("text") == "Coffee grinder" for c in after["controls"])
```

You can also tap a button by its label, drag a slider or scroll through a lazy list until a particular item appears. If a dialog covers a button, the step reports that it's covered. That gives the agent a chance to inspect the dialog and decide what to do next ([#7131](https://github.com/flet-dev/flet/pull/7131), [#7191](https://github.com/flet-dev/flet/pull/7191)).

Communication goes both ways. An embedded app can call `await page.request_host("sign_in")`. The host decides which requests to handle in `FletApp.on_guest_request` and returns the result. By default, no requests are handled. This is especially useful on web, Android and iOS, where the host owns the sign-in callback and an embedded app can't start its own `WebAuth` flow.

For web previews, `FletApp.isolated=True` gives an embedded Pyodide app and its descendants an opaque browser origin. Hosts can also set separate limits for files and preferences. See [host requests](https://github.com/flet-dev/flet/pull/7141) and [web isolation](https://github.com/flet-dev/flet/pull/7139).

## Activity rings and speedometers

A daily step goal, a battery level and a speedometer are all variations on a gauge. The new [`GaugeChart`](/docs/controls/charts/gaugechart) in `flet-charts` lets you build them from rings, ticks, labels, markers and pointers.

<div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-evenly'}}>
  <img src="/img/blog/flet-1-2/activity_rings.png" width="38%" alt="Three concentric activity rings for daily goals" />
  <img src="/img/blog/flet-1-2/speedometer.png" width="46%" alt="A speedometer with colored zones, tick labels and a needle" />
</div>

Here's the idea behind the activity rings. Each ring tracks a percentage of a different goal. Start at twelve o'clock and give each one a full circle to fill.

```python
import flet as ft
import flet_charts as fch

chart = fch.GaugeChart(
    width=260,
    height=260,
    max_value=100,
    start_degree_offset=-90,
    sweep_angle=360,
    default_ring_width=24,
    rings_space=4,
    rings=[
        fch.GaugeProgressRing(
            value=value,
            color=color,
            bgcolor=ft.Colors.with_opacity(0.15, color),
            stroke_cap=ft.StrokeCap.ROUND,
        )
        for value, color in [
            (75, ft.Colors.CYAN),
            (60, ft.Colors.LIGHT_GREEN),
            (85, ft.Colors.PINK),
        ]
    ],
)
```

Add `chart` to the page and use `on_event` to show the value of the ring under the pointer. For a speedometer, use colored zones and a needle instead.

We've also added rounded corners and stacked segments to pie charts, labels on bars and gradient fills for line charts ([#7066](https://github.com/flet-dev/flet/pull/7066)).

## More ways to monetize mobile apps

The [`flet-ads` extension](/docs/controls/ads) now supports rewarded ads, rewarded interstitials, app-open ads, native ads and Google Ad Manager banners and interstitials on Android and iOS. Use `AdPreloader` to prepare an ad ahead of time and `MobileAds` for settings that apply across the app.

For banners, you can let the ad adapt to the available width. Here's an anchored adaptive banner using Google's test ad unit IDs. After [configuring the app](/docs/controls/ads), call this helper from your page layout. Mobile ads run on Android and iOS only.

```python
import flet as ft
import flet_ads as ads


def banner(page: ft.Page):
    test_ids = {
        ft.PagePlatform.ANDROID: "ca-app-pub-3940256099942544/9214589741",
        ft.PagePlatform.IOS: "ca-app-pub-3940256099942544/2435281174",
    }
    return ads.BannerAd(
        unit_id=test_ids[page.platform],
        size=ads.BannerAdSize.ANCHORED_ADAPTIVE,
    )
```

<img src="/img/blog/flet-1-2/banner_ad.png" className="screenshot screenshot-70" alt="Banner ads on Android and iOS" />

If you report ad revenue, check your `on_paid` handler. [`PaidAdEvent.value` now uses the currency's units](https://github.com/flet-dev/flet/pull/7202). Remove any division by 1,000,000.

## More improvements

* **Responsive components.** With [`ft.use_page_size(lambda size: size.width < 600)`](/docs/types/usepagesize), a component re-renders when the window crosses the breakpoint. Dragging the window edge within the same range skips those extra renders and leaves `page.on_resize` free.
* **Keyboards.** Use `KeyboardKey` for logical keys and `PhysicalKeyboardKey` for positions that stay put across keyboard layouts.
* **Mobile layouts.** Open an iOS-style [`CupertinoSheet`](/docs/controls/cupertinosheet) with `page.show_dialog()`. Extend content behind translucent bars with `extend_body_behind_appbar` and `extend_body_behind_bottom_bar`.
* **Text input.** Call `clear()` on a `TextField` or `CupertinoTextField`, even in a declarative app. Call `blur()` to give up focus and dismiss the on-screen keyboard.
* **Video.** Outside the web, [`Video`](/docs/controls/video) can switch audio, video and subtitle tracks, load external audio and select an output device.
* **Disk space.** Try [`flet clean --cache --unused --dry-run`](/docs/cli/flet-clean) to see how much space you could reclaim. Use `--sdks` to inspect SDKs installed by Flet.
* **Build tools.** Flet now bundles Flutter 3.50.4. Python 3.14 builds use CPython 3.14.11 and Pyodide 314.0.8. Browser apps running Python 3.14 [drop support for iOS 18.0 through 18.5](https://github.com/flet-dev/flet/pull/7207).
* **New guides.** Publish a Linux app to the [Snap Store](/docs/publish/linux/snap-store), [distribute a macOS app as an installer package](/docs/publish/macos#distributing), and look up the [Linux system libraries](/docs/reference/linux-system-libraries) each extension needs.

## Notable bug fixes

* Changes made in an event handler [reach the client](https://github.com/flet-dev/flet/pull/7157) even when the handler also opens a dialog, adds a control or removes the control that fired the event.
* Going back between views that share a route [keeps the previous view visible](https://github.com/flet-dev/flet/pull/7221).
* [Dialogs and pickers close](https://github.com/flet-dev/flet/pull/7158) when their controls are hidden or removed.
* A [maximized Windows app](https://github.com/flet-dev/flet/pull/7231) stays maximized when the first page appears. On Linux, [Wayland sessions without XWayland](https://github.com/flet-dev/flet/pull/7175) open the desktop client as expected.
* On macOS, `Window.prevent_close` [also catches quitting](https://github.com/flet-dev/flet/pull/7243) with <kbd>Cmd</kbd>+<kbd>Q</kbd>, the app menu or the Dock.
* The Windows desktop client [starts again](https://github.com/flet-dev/flet/pull/7195) on Windows 10 versions 1709 to 1809, Windows Server 2019 and Windows 10 LTSC 2019, where it failed with "icu.dll was not found".
* **Security.** The Flet client download [rejects a crafted archive](https://github.com/flet-dev/flet/pull/7204) that would write outside its folder through symlinks or hardlinks.

## Breaking changes and deprecations

Here's what to check before shipping your next build.

* **Linux.** The prebuilt client requires glibc 2.31 on x86-64 and 2.35 on ARM64. Local ARM64 builds need glibc 2.34 or newer for the Dart SDK. On Debian 12, Ubuntu 22.04 and newer, install `libwebkit2gtk-4.1-0` for the full client, even if your app never opens a web view. The default light client doesn't need it. Apps bundling `flet-webview` need `libwebkit2gtk-4.1-dev` to build and the runtime library to run. See [Linux requirements](https://github.com/flet-dev/flet/pull/7124).
* **Android builds.** APK and AAB builds need JDK 21. Flet installs Temurin 21 if `JAVA_HOME` doesn't point to a JDK 21. If you maintain a custom template, check the [Gradle changes](https://github.com/flet-dev/flet/pull/7156), including the minimum Android Gradle Plugin 9.1.1 and Kotlin 2.4.10 versions.
* **Mobile sign-in.** Register the callback scheme described [above](#sign-in-on-desktop-mobile-and-web) before rebuilding for Android or iOS.
* **Extension authors.** Mark each Python field that receives updates from Dart with [`Annotated[..., ft.ClientPolicy.WRITABLE]`](/docs/updates/breaking-changes/v1-2-0/client-writable-properties). Otherwise Python ignores those updates.
* **Controls.** `SegmentedButton.selected` is a set after a selection change. Set `height=220` to keep the previous picker height in `CupertinoBottomSheet`. On macOS, `WebView.scroll_to()` and `scroll_by()` raise `FletUnsupportedPlatformException`.

The [1.2 migration guides](/docs/updates/breaking-changes#released-in-flet-120) also cover removed arguments on `DropdownM2` and `ReorderableListView`, deprecated layout properties on `View`, and replacements for `DataTable2`, `Video.on_track_change` and `ResizablePanel.default_size`.

## Thank you, contributors!

Many of the changes in this release came from the community, and nine of you sent your first contribution to Flet. Welcome, and thank you all:

* [@InesaFitsner](https://github.com/InesaFitsner) - the `flet-fluent-ui` extension.
* [@gopalparashar421](https://github.com/gopalparashar421) - `WebAuth`, OIDC discovery and mobile callback schemes. *First contribution!*
* [@obgwew](https://github.com/obgwew) - rewarded, native and app-open ads in `flet-ads`. *First contribution!*
* [@Moeary](https://github.com/Moeary) - audio, video and subtitle tracks in `Video`. *First contribution!*
* [@daniel111509](https://github.com/daniel111509) - extending the body behind the app bar and bottom bar. *First contribution!*
* [@WillyOwl](https://github.com/WillyOwl) - resizing `ResizablePanel` from code and loading Rive without a CDN. *First contribution!*
* [@joaoaracheski](https://github.com/joaoaracheski) - `ColorPicker` and `SlidePicker` updating `color`.
* [@seagrady22](https://github.com/seagrady22) - safer client downloads and the `flet publish` file fix.
* [@theAbdoSabbagh](https://github.com/theAbdoSabbagh) - inline video playback in `WebView` on iOS. *First contribution!*
* [@bl1nch](https://github.com/bl1nch) - arrow-key focus navigation in `TextField`.
* [@cqxbj](https://github.com/cqxbj) - Enter in a `TextField` while an input method is composing. *First contribution!*
* [@ZYZ666-RGB](https://github.com/ZYZ666-RGB) - the `pwa_short_name` fix in `flet publish`. *First contribution!*
* [@lumpenop](https://github.com/lumpenop) - `ResourceWarning` fixes in `flet.testing`. *First contribution!*

Thanks to everyone who contributed code, reported a bug, shared a small app that reproduced it or tried a preview build. You'll find the full list of changes and credits in the [Flet 1.2.0 changelog](https://github.com/flet-dev/flet/blob/main/CHANGELOG.md#120).

It's Christmas Eve, and we've tucked Flet 1.2 under the tree. From all of us on the Flet team, happy holidays! We hope you get some time to put the laptop away and enjoy the company of the people you love. 🎄

And when you're back, we'd love to see what you build with Flet 1.2. What would you put in the dashboard at the top of this post? Share it in [GitHub Discussions](https://github.com/flet-dev/flet/discussions) or on [Discord](https://discord.gg/dzWXP8SHG8).

Happy Flet-ing!
