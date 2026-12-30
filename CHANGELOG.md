## 1.2.3

### Bug fixes

* `FileStorage` on web: reading a file, or `list()`, `exists()`, `size()` and a write with a quota, no longer fails with `NotReadableError` or `NotFoundError` when another tab or app instance replaces a file at that moment ([#7273](https://github.com/flet-dev/flet/pull/7273)) by @FeodorFitsner.
* `FileStorage` on web works in Safari. Saving a new file failed there with `TypeError: Not enough arguments` ([#7273](https://github.com/flet-dev/flet/pull/7273)) by @FeodorFitsner.
* `page.on_keyboard_event` of an app embedded with `FletApp` no longer reports keys typed into the host app. It gets the keys pressed while the focus is in it, or while nothing has the focus; a click or tap in it gives it the focus ([#7274](https://github.com/flet-dev/flet/pull/7274)) by @FeodorFitsner.
* `flet build apk` and `flet build aab` no longer fail with `Error parsing .../AndroidManifest.xml` when a WebAuth callback scheme is set, with `--web-auth-callback-scheme` or `callback_scheme` in `pyproject.toml` ([#7277](https://github.com/flet-dev/flet/pull/7277)) by @FeodorFitsner.

## 1.2.2

### Bug fixes

* `page.login()` through `/oauth_callback` (a served web app with `provider.redirect_url`) is completed only by the browser that started it. Open the app on the same host as in `redirect_url`: a sign-in started at another address of the app, such as `www.example.com` for `example.com`, is now refused; `localhost` and `127.0.0.1` still work together on your own machine. An app shown in an `<iframe>` on another site can't sign in this way and must be opened in its own tab. A desktop client whose Python runs on another machine asks in the browser before it finishes signing in. All apps that use this sign-in should update ([#7258](https://github.com/flet-dev/flet/pull/7258)) by @FeodorFitsner.
* Fix `use_context()` returning the default value when a child updates after a `@memo` parent skips a render ([#7260](https://github.com/flet-dev/flet/issues/7260), [#7262](https://github.com/flet-dev/flet/pull/7262)) by @jumpersun.

## 1.2.1

### Bug fixes

* Fix a declarative app's page freezing, with no error, when a component raised while re-rendering: the error is now logged and shown, and other components keep updating. Components also re-render parents first, so one its parent is about to remove no longer renders with state it can't use, such as `state.user.email` after a sign-out ([#7254](https://github.com/flet-dev/flet/pull/7254)) by @FeodorFitsner.

## 1.2.0

### Breaking changes

* The prebuilt Linux desktop client now requires glibc 2.31 on x86-64 (Ubuntu 20.04 or Debian 11 and later) and glibc 2.35 on ARM64 (Ubuntu 22.04 or Debian 12 and later). Local ARM64 builds with `flet build linux` require glibc 2.34 or newer to run Flutter 3.50's Dart SDK ([#7156](https://github.com/flet-dev/flet/pull/7156)) by @FeodorFitsner.
* Flutter 3.50 rejects Android Gradle Plugin versions below 9.1.1 and Kotlin below 2.4.10, so a custom build template (`--template` or `[tool.flet.template]`) that pins AGP 8.x or Kotlin 2.3 in `android/settings.gradle.kts` must raise them, and set `android.newDsl=false` and `android.builtInKotlin=false` in `gradle.properties` as the default template does ([#7156](https://github.com/flet-dev/flet/pull/7156)) by @FeodorFitsner.
* `flet build apk` and `flet build aab` need JDK 21: the lint that AGP 9.3 runs on release builds crashes on JDK 17. `flet build` installs Temurin 21 into `~/java` when `JAVA_HOME` doesn't point to a JDK 21 ([#7156](https://github.com/flet-dev/flet/pull/7156)) by @FeodorFitsner.
* Extensions must mark each Python field their Dart widget updates with `Annotated[..., ft.ClientPolicy.WRITABLE]` so the field receives updates from the client. See the [Extensions: properties sent from Dart must be declared](/docs/updates/breaking-changes/v1-2-0/client-writable-properties) guide ([#7146](https://github.com/flet-dev/flet/pull/7146)) by @ndonkoHenri.
* On Debian 12, Ubuntu 22.04 and newer, the `full` flavor of the prebuilt Linux desktop client now needs `libwebkit2gtk-4.1-0` to start, even for apps that don't use `WebView`: install it with `sudo apt install libwebkit2gtk-4.1-0`. The default `light` flavor has no `WebView` and doesn't need it ([#6530](https://github.com/flet-dev/flet/issues/6530), [#7124](https://github.com/flet-dev/flet/pull/7124)) by @ndonkoHenri.
* Linux apps built with `flet build linux` that include `flet-webview` need `libwebkit2gtk-4.1-dev` to build and `libwebkit2gtk-4.1-0` to run, so they no longer run before Debian 12 and Ubuntu 22.04, even when they show a `WebView` only on other platforms ([#6530](https://github.com/flet-dev/flet/issues/6530), [#7124](https://github.com/flet-dev/flet/pull/7124)) by @ndonkoHenri.
* `WebView.scroll_to()` and `WebView.scroll_by()` raise `FletUnsupportedPlatformException` on macOS, which doesn't support them ([#6530](https://github.com/flet-dev/flet/issues/6530), [#7124](https://github.com/flet-dev/flet/pull/7124)) by @ndonkoHenri.
* `CupertinoBottomSheet` no longer gives a `CupertinoPicker`, `CupertinoDatePicker` or `CupertinoTimerPicker` content a default height of 220 and a background: like any other content, a picker is placed on a sheet only when `height`, `padding` or `bgcolor` is set. To keep the previous size, set `height=220`; `height`, `padding` and `bgcolor` set around other content, such as a `CupertinoActionSheet`, now apply too. See the [CupertinoBottomSheet: a picker needs a height](/docs/updates/breaking-changes/v1-2-0/cupertino-bottom-sheet-picker-height) guide ([#7153](https://github.com/flet-dev/flet/pull/7153)) by @ndonkoHenri.
* Sign-in on Android and iOS needs a WebAuth callback scheme, which apps opt in to at build time: `callback_scheme = true` under `[tool.flet.web_auth]` in `pyproject.toml`, or `--web-auth-callback-scheme`, registers `<bundle id>.auth`. Bundle IDs containing `_` are sanitized (`com.example.my_app` becomes `com.example.my-app.auth`), so register the resulting `<scheme>://oauth_callback` URI with your identity provider; invalid configured schemes are rejected during build ([#7133](https://github.com/flet-dev/flet/pull/7133), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @gopalparashar421.
* `SegmentedButton.selected` is a `set[str]`: after the user changes the selection it holds a set, so reading it by index fails. A list still works when creating the button. See the [SegmentedButton: selected property is a set](/docs/updates/breaking-changes/v1-2-0/segmented-button-selected-set) guide ([#7185](https://github.com/flet-dev/flet/pull/7185)) by @ndonkoHenri.
* `DropdownM2` no longer accepts `fit_parent_size` and `text_vertical_align`, which it ignored: they are now properties of `TextField` and `CupertinoTextField` only. See the [DropdownM2: fit_parent_size and text_vertical_align are removed](/docs/updates/breaking-changes/v1-2-0/dropdownm2-text-field-properties) guide ([#6915](https://github.com/flet-dev/flet/issues/6915), [#7211](https://github.com/flet-dev/flet/pull/7211)) by @ndonkoHenri.
* `ReorderableListView` no longer accepts `semantic_child_count`, which it ignored. See the [ReorderableListView: semantic_child_count is removed](/docs/updates/breaking-changes/v1-2-0/reorderable-list-view-semantic-child-count) guide ([#6439](https://github.com/flet-dev/flet/issues/6439), [#7227](https://github.com/flet-dev/flet/pull/7227)) by @ndonkoHenri.
* flet-ads: `PaidAdEvent.value` is the ad's earnings in units of `currency_code` instead of micros, so remove any division by 1,000,000 from `on_paid` handlers ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.

### New features

* flet-ads: add `RewardedAd`, `RewardedInterstitialAd`, `AppOpenAd`, `NativeAd`, `AdPreloader`, the Google Ad Manager controls `AdManagerBannerAd` and `AdManagerInterstitialAd`, and `MobileAds` for settings that apply to all ads ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
* flet-ads: add `BannerAd.size`, with the standard fixed sizes and adaptive ones that fit the available width, and `collapsible` banners. An interstitial ad can load and show the next ad with `load()`, and `on_error` events have the error's `message`, `code` and `domain` ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @obgwew and @ndonkoHenri.
* Add `WebView` support on Windows (Edge WebView2) and Linux (WebKitGTK), and make its methods and events work on web for same-origin pages and HTML loaded with `load_html()` ([#6530](https://github.com/flet-dev/flet/issues/6530), [#5934](https://github.com/flet-dev/flet/issues/5934), [#7124](https://github.com/flet-dev/flet/pull/7124)) by @ndonkoHenri.
* `WebView`: changing `url` loads the new URL, and a page that can't be loaded because of its `url` or a certificate error fires `on_web_resource_error` ([#7124](https://github.com/flet-dev/flet/pull/7124)) by @ndonkoHenri.
* flet-webview: on web, in an app embedded with `FletApp` or on a page that gives the app its own storage space (`window.flet.storagePrefix`), `WebView` pages and HTML loaded with `load_html()` run in a sandboxed frame with an opaque origin, and a `POST` `load_request()` is refused; `javascript:`, `blob:` and `filesystem:` URLs fire `on_web_resource_error`, and `clear_cache()` and `clear_local_storage()` are refused on web ([#7124](https://github.com/flet-dev/flet/pull/7124)) by @FeodorFitsner.
* Add the `flet-fluent-ui` extension with Windows-style Fluent controls, accent color themes, and the `FluentIcons` icon set ([#7145](https://github.com/flet-dev/flet/pull/7145)) by @InesaFitsner.
* An app embedded with `FletApp` can ask its host to do something for it with the new `page.request_host(name, args)`, and the host answers in `FletApp.on_guest_request`: the handler's return value (including `None`) comes back to the app. Returning `ft.HostRequest.UNHANDLED` or omitting the handler declines the request. Raising `ft.HostRequestRefused` refuses it. On failure, the app gets `ft.HostRequestError` with a `kind` (`not_embedded`, `unhandled`, `refused`, `failed`, `timeout`). The host decides on every request by its name; nothing is allowed by default. A handler may take as long as it needs without holding up the host's other events, and an app may have at most 16 requests waiting, of about 64 KB each ([#7141](https://github.com/flet-dev/flet/pull/7141)) by @FeodorFitsner.
* Add `FletApp.isolated` to run an embedded Pyodide app and its descendants with an opaque browser origin. A page can also enable isolation with `window.flet.isolated = true`. Host-proxied downloads omit credentials. Direct worker requests follow the browser’s cross-site cookie rules. Self-hosted runtimes (`--no-cdn`) must allow CORS for `pyodide/*.mjs` ([#7139](https://github.com/flet-dev/flet/pull/7139)) by @FeodorFitsner.
* On web, an app's Python can read its storage prefix from the `FLET_APP_STORAGE_PREFIX` environment variable, set when the app's host gives it one (`FletApp.storage_prefix` or `window.flet.storagePrefix`), so libraries that keep data in the browser themselves keep apps on one origin apart by @FeodorFitsner.
* Add `FletApp.describe()` and `FletApp.act()`, so a host can see and use the app it embeds the way a person would: `describe()` lists the controls on screen (type, `key`, text, value, events, position, and whether a dialog covers them), and `act()` taps them by key, text, tooltip or type, types into text fields (firing `on_change`, and `on_submit` with `submit`), long-presses, taps a point, then waits until the app has reacted. A disabled or covered control fails the step instead of tapping whatever is on top. For previews and galleries, for example an AI agent checking an app it just built ([#7131](https://github.com/flet-dev/flet/pull/7131)) by @FeodorFitsner.
* `FletApp.act()` scrolls and drags: `scroll` moves the largest scrolling area (or a given one) by `dy` or `dx`, or brings a target `to` the middle of the screen, paging a lazy list until the target is built; `drag` presses on a target or a point, moves by `dx`, `dy` and lifts without a fling, for sliders, swipes and reordering. `FletApp.describe()` lists the scrolling areas that have more to show (`scrollables`), with how much content is above and below ([#7191](https://github.com/flet-dev/flet/pull/7191)) by @FeodorFitsner.
* flet-charts: Add `GaugeChart` for progress gauges, activity rings and speedometers, built from progress and zone rings with ticks, labels, markers and needle or circle pointers. See [GaugeChart](https://flet.dev/docs/controls/charts/gaugechart) ([#7066](https://github.com/flet-dev/flet/pull/7066)) by @ndonkoHenri.
* Add `ft.use_page_size()`, a hook that returns the page size and re-renders the component when it changes; `ft.use_page_size(lambda size: size.width < 600)` re-renders only when the selected value changes, for layouts that switch at a breakpoint. Any number of components can use it, and `page.on_resize` stays free for the app ([#7115](https://github.com/flet-dev/flet/pull/7115)) by @FeodorFitsner.
* Add `KeyboardKey`, so keyboard handlers can compare `e.key == ft.KeyboardKey.ARROW_RIGHT` instead of `"Arrow Right"`; comparisons with plain strings keep working ([#7123](https://github.com/flet-dev/flet/pull/7123)) by @ndonkoHenri.
* Add a scrolling mode to `DataTable`: with `scroll` set, the table fills its parent and scrolls itself, with a fixed header row, `fixed_top_rows` and `fixed_left_columns`, columns sized as shares of the table width (`DataColumn.size`, `ft.DataColumnSize`), and per-row `height`, `decoration` and tap events. It is rendered by the `DataTable2` engine, now part of Flet. `DataColumn.width` fixes a column's width in both modes, and `empty` shows a placeholder when the table has no rows. See [Scrolling mode](https://flet.dev/docs/controls/datatable#scrolling-mode) ([#7079](https://github.com/flet-dev/flet/issues/7079), [#7155](https://github.com/flet-dev/flet/pull/7155)) by @FeodorFitsner.
* Add `physical_key` to keyboard events and `PhysicalKeyboardKey`, so games and other position-based controls can read keys by their place on the keyboard, such as WASD that stays in place on AZERTY keyboards ([#7125](https://github.com/flet-dev/flet/pull/7125)) by @ndonkoHenri.
* Add `CupertinoSheet`, an iOS-style sheet shown with `page.show_dialog()` that slides up over the page and closes when dragged down ([#5836](https://github.com/flet-dev/flet/issues/5836), [#7152](https://github.com/flet-dev/flet/pull/7152)) by @ndonkoHenri.
* Add `text_input_action` to `SearchBar`, `Dropdown` and `AutoComplete` to choose the action button of the onscreen keyboard. Pressing Done or `Enter` in an `AutoComplete` selects the highlighted suggestion and removes focus from the field ([#7083](https://github.com/flet-dev/flet/issues/7083), [#7150](https://github.com/flet-dev/flet/pull/7150)) by @ndonkoHenri.
* Add `FileStorage` for persistent files with atomic writes and named locks. Files live in the browser's OPFS on web and under the app support directory on desktop and mobile. Locks coordinate tabs on web and callers within a single client process elsewhere. Embedded apps use their configured storage prefix ([#7138](https://github.com/flet-dev/flet/pull/7138)) by @FeodorFitsner.
* Add `FletApp.file_storage_quota` and `FletApp.shared_preferences_quota`: the most bytes an embedded app may keep in `FileStorage` (default 50 MB) and in `SharedPreferences` (default 1 MB). On web the host and its embedded apps share one `localStorage`, about 5 MB, so the default keeps an embedded app from filling it. Top-level apps have no limit ([#7138](https://github.com/flet-dev/flet/pull/7138)) by @FeodorFitsner.
* Add `TextField.clear()` and `CupertinoTextField.clear()` to empty a field, including in a declarative app, where a field whose `value` is not bound to state can't be changed otherwise ([#5979](https://github.com/flet-dev/flet/issues/5979), [#7149](https://github.com/flet-dev/flet/pull/7149)) by @ndonkoHenri.
* Add `ft.WebAuth` for authorization flows on Android, iOS, web, Windows, Linux and macOS. `page.login()` uses it while Python retains OAuth state, PKCE and token exchange; the web popup uses a static callback page, so standalone `WebAuth` works without server-side OAuth state, including in Pyodide ([#7133](https://github.com/flet-dev/flet/pull/7133)) by @gopalparashar421.
* Add `OIDCProvider.discover()` for OIDC metadata discovery, and `--web-auth-callback-scheme` / `tool.flet.web_auth.callback_scheme` to register a mobile callback scheme at build time: `true` (or the option without a value) for `<bundle id>.auth`, or a scheme of your own. Packaged apps read the registered scheme automatically. Builds that don't opt in, or opt out with `--no-web-auth-callback-scheme` / `callback_scheme = false`, register none and have no WebAuth redirect activity on Android ([#7133](https://github.com/flet-dev/flet/pull/7133), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @gopalparashar421.
* An app embedded with `FletApp` can't use `WebAuth` on the web, Android or iOS, where the host owns the sign-in callback: `WebAuth.start()`, and `page.login()` when it would use WebAuth, raise `FletUnsupportedPlatformException`. It can ask its host to sign in for it with `page.request_host()`. On desktop it signs in through its own loopback port as before ([#7179](https://github.com/flet-dev/flet/pull/7179)) by @FeodorFitsner.
* `flet clean --cache` deletes the files Flet downloads as it builds and runs apps (build cache, desktop clients), and `flet clean --sdks` the Flutter SDKs, JDKs and Android SDK Flet installed, with `--unused` to keep what the installed Flet version uses and `--dry-run` to list them with their sizes first. See [`flet clean`](https://flet.dev/docs/cli/flet-clean) ([#7167](https://github.com/flet-dev/flet/pull/7167)) by @ndonkoHenri.
* Add `extend_body_behind_appbar` and `extend_body_behind_bottom_bar` to `View`, `Page` and `Pagelet`, so the body shows through a translucent app bar, navigation bar or bottom app bar ([#7197](https://github.com/flet-dev/flet/pull/7197)) by @daniel111509.
* `Video` in flet-video can list and switch audio, video and subtitle tracks, load an external audio track and pick the audio output, and reports changes with `on_media_tracks_change`, `on_subtitle_change` and `on_audio_devices_change`; tracks and outputs aren't available on web ([#7219](https://github.com/flet-dev/flet/issues/7219), [#7220](https://github.com/flet-dev/flet/pull/7220), [#7222](https://github.com/flet-dev/flet/pull/7222)) by @Moeary.
* `ResizablePanel.size` in `flet-shadcn-ui` sets a panel's size at any time and is updated when the user drags a divider, and the new `ResizablePanelGroup.on_resize` event reports the sizes after a drag or a double-tap reset ([#7095](https://github.com/flet-dev/flet/issues/7095), [#7196](https://github.com/flet-dev/flet/pull/7196)) by @WillyOwl.
* Add `move_focus_on_up_down_keys` to `TextField` to move focus to the neighbouring control with Arrow Up and Arrow Down, for D-pad and arrow-key navigation ([#7206](https://github.com/flet-dev/flet/pull/7206)) by @bl1nch.

### Improvements

* Speed up large byte transfers by avoiding per-byte logging, including file reads and writes, image updates, clipboard copies, audio playback and streaming events. In a web benchmark, writing 16 MB to `FileStorage` went from 2.7 s to 33 ms and reading it back went from 1.6 s to 20 ms ([#7242](https://github.com/flet-dev/flet/pull/7242)) by @FeodorFitsner.
* Bump the bundled Flutter to [3.50.4](https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3504) (from 3.47.9). Android builds use Gradle 9.5.0, Android Gradle Plugin 9.3.1 and Kotlin 2.4.20, with `android.newDsl=false` and `android.builtInKotlin=false` like Flutter's own app template, and `android.r8.strictFullModeForKeepRules=false` so that `-keep class` rules still keep constructors; all three can be overridden in `[tool.flet.android.gradle_properties]` ([#7156](https://github.com/flet-dev/flet/pull/7156), [#7173](https://github.com/flet-dev/flet/pull/7173)) by @FeodorFitsner and @ndonkoHenri.
* Add `blur()` to `TextField`, `CupertinoTextField`, `SearchBar`, `Dropdown` and `DropdownM2` to remove focus from code, which also hides the on-screen keyboard on mobile ([#6249](https://github.com/flet-dev/flet/issues/6249), [#7148](https://github.com/flet-dev/flet/pull/7148)) by @ndonkoHenri.
* The error raised when code changes a control returned by a component names the control and the property, such as "TextField control is frozen and its `value` cannot be changed", and explains how to update component-owned values ([#7149](https://github.com/flet-dev/flet/pull/7149)) by @ndonkoHenri.
* A `Dropdown` without a `width` fills a non-wrapping `Column` or a `View` with `horizontal_alignment=STRETCH`. It also fills a vertical `ListView` ([#7115](https://github.com/flet-dev/flet/pull/7115)) by @FeodorFitsner.
* flet-charts: Add fl_chart features to the existing charts ([#7066](https://github.com/flet-dev/flet/pull/7066)) by @ndonkoHenri:
  * `PieChart`: `PieChartSection.corner_radius` and stacked `PieChartSection.segments`.
  * `BarChart`: `BarChartRod.label`, and `label`, `label_style` and `gradient` on `BarChartRodStackItem`.
  * `LineChart`: `LineChartData.gradient_area`.
  * Axes: `ChartAxis.label_alignment`.
  * Events: `ChartEventType` values for secondary-button (right-click) taps and long presses.
* Flet's build cache (`~/.flet/cache`, or a `FLET_CACHE_DIR` that Flet creates) gets a `CACHEDIR.TAG`, so backup tools that honor it, such as `tar --exclude-caches`, `borg` and `restic`, skip it ([#7167](https://github.com/flet-dev/flet/pull/7167)) by @ndonkoHenri.
* `CupertinoBottomSheet` places any content on a sheet when `height`, `padding` or `bgcolor` is set, such as a picker under a Cancel/Done toolbar; before, these properties applied only to a picker given directly as `content`. The sheet also stays above the on-screen keyboard and applies changes made while it is open ([#7153](https://github.com/flet-dev/flet/pull/7153)) by @ndonkoHenri.
* On web, `page.login()` preserves the existing server-callback flow when `provider.redirect_url` or legacy callback handlers are configured, or when a custom `authorization` class's `get_authorization_data()` takes no `redirect_url`; otherwise it uses the WebAuth popup, including in Pyodide. Built-in providers no longer require `redirect_url`, and `web_redirect_url` can override the browser-derived same-origin callback URL ([#7133](https://github.com/flet-dev/flet/pull/7133), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @gopalparashar421.
* `page.logout()` makes the next `page.login()` require interactive re-authentication (`prompt=login` and `max_age=0` on the authorize request on every platform, plus an ephemeral WebAuth session on Android and iOS) without mutating a shared `OAuthProvider` ([#7133](https://github.com/flet-dev/flet/pull/7133)) by @gopalparashar421.
* On the web, when the browser blocks the sign-in popup (Safari does, once a click has been to Python and back), WebAuth shows a "Continue to sign in" dialog whose button opens it from a fresh tap, instead of failing with `popup_blocked`. `page.login()`'s server-callback path opens its popup the same way, and reports a cancelled or still-blocked one to `on_login`. A newer `page.login()` or `page.logout()` closes a dialog still waiting ([#7179](https://github.com/flet-dev/flet/pull/7179), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @FeodorFitsner.
* Desktop WebAuth uses a free ephemeral loopback port by default (`loopback_port` pins one), accepts only callbacks matching the redirect URL and expected parameters, and supports cancellation and stable `ft.WebAuthError.code` values. When the sign-in returns, the app window comes back in front of the browser. The browser tab a desktop sign-in returns to shows how it went: `WebAuthSession.finish(html=...)` or `finish(url=...)` answers it after the code exchange, and `page.login()` shows "You're signed in", `complete_page_html`, or "Sign-in didn't finish" ([#7133](https://github.com/flet-dev/flet/pull/7133), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @gopalparashar421.
* Control properties can hold a `set` or `frozenset`, sent to the client as a sorted list; a value the client sends back for a field typed as a set becomes a set ([#7185](https://github.com/flet-dev/flet/pull/7185)) by @ndonkoHenri.
* `flet create --template extension` names the control without the project's `flet-` prefix, such as `CardSwiper` for `flet-card-swiper`, keeps the prefix when the rest doesn't start with a letter, such as `Flet3dViewer` for `flet-3d-viewer`, and prints the commands that build and run the example app ([#7187](https://github.com/flet-dev/flet/pull/7187)) by @ndonkoHenri.
* The "Unknown control" error links to a new [Troubleshooting section](https://flet.dev/docs/troubleshooting#unknown-control) that explains its causes, such as a client built without the control's extension, and how to fix each ([#5168](https://github.com/flet-dev/flet/issues/5168), [#7228](https://github.com/flet-dev/flet/pull/7228)) by @ndonkoHenri.
* `flet --version --json` includes `python_build`, the date of the python-build release whose Python runtimes `flet build` uses ([#7134](https://github.com/flet-dev/flet/issues/7134), [#7207](https://github.com/flet-dev/flet/pull/7207)) by @ndonkoHenri.
* Update python-build to `20261221` and serious_python to `6.2.0`, bringing CPython `3.14.11`, which has many security fixes, and Pyodide `314.0.8` for Python 3.14; Python 3.12 and 3.13 are unchanged. Web apps that run Python 3.14 in the browser no longer support iOS 18.0 to 18.5 ([python-build#50](https://github.com/flet-dev/python-build/pull/50), [serious-python#266](https://github.com/flet-dev/serious-python/pull/266), [#7207](https://github.com/flet-dev/flet/pull/7207)) by @ndonkoHenri, @FeodorFitsner.

### Deprecations

* flet-datatable2 is deprecated: `DataTable2`, `DataColumn2` and `DataRow2` keep working as wrappers that send `ft.DataTable` in scrolling mode, `ft.DataColumn` and `ft.DataRow`, and the package no longer bundles a Flutter extension. `DataTable2.min_width` is `DataTable.min_content_width` and `bottom_margin` is `bottom_padding`. See the [migration guide](https://flet.dev/docs/updates/breaking-changes/v1-2-0/datatable2-merged-into-datatable) ([#7079](https://github.com/flet-dev/flet/issues/7079), [#7155](https://github.com/flet-dev/flet/pull/7155)) by @FeodorFitsner.
* The layout properties `View` inherited from `LayoutControl`, such as `width`, `left`, `align`, `margin` and the transforms, are deprecated: a view always fills its page, so they never had an effect. `View` keeps `on_size_change` and `size_change_interval` ([#6363](https://github.com/flet-dev/flet/issues/6363), [#7088](https://github.com/flet-dev/flet/pull/7088)) by @ndonkoHenri.
* `Video.on_track_change` in flet-video is deprecated in favour of `on_playlist_index_change`, whose event has an `index` field. See the [migration guide](https://flet.dev/docs/updates/breaking-changes/v1-2-0/video-on-track-change) ([#7222](https://github.com/flet-dev/flet/pull/7222)) by @ndonkoHenri.
* `ResizablePanel.default_size` in `flet-shadcn-ui` is deprecated in favor of `size` and will be removed in 1.5.0 ([#7095](https://github.com/flet-dev/flet/issues/7095), [#7196](https://github.com/flet-dev/flet/pull/7196)) by @WillyOwl.

### Bug fixes

* Fix client updates overwriting unsent Python changes to properties such as `page.window.maximized` and `SegmentedButton.selected` ([#6101](https://github.com/flet-dev/flet/issues/6101), [#7231](https://github.com/flet-dev/flet/pull/7231)) by @ndonkoHenri.
* Fix a window maximized at startup on Windows going back to its normal size when the first page appears ([#6101](https://github.com/flet-dev/flet/issues/6101), [#7231](https://github.com/flet-dev/flet/pull/7231)) by @ndonkoHenri.
* Fix a button's `style.text_style`, local or from a theme, dropping the theme's `font_family` and the button's default label style: the style now changes only what it sets, and `TextDecoration.NONE` removes a theme's decoration ([#7203](https://github.com/flet-dev/flet/issues/7203), [#7224](https://github.com/flet-dev/flet/pull/7224)) by @ndonkoHenri.
* Fix `flet build` failing with "could not find package sky_engine" when the Flutter SDK is a fresh git clone, such as F-Droid's, that no `flutter` command has prepared yet ([#7134](https://github.com/flet-dev/flet/issues/7134), [#7207](https://github.com/flet-dev/flet/pull/7207)) by @ndonkoHenri.
* Fix `DataTable` raising `AttributeError: 'Component' object has no attribute 'cells'` when `rows` contains components that return a `DataRow` ([#6160](https://github.com/flet-dev/flet/issues/6160), [#7238](https://github.com/flet-dev/flet/pull/7238)) by @ndonkoHenri.
* Fix the Windows desktop client, and Windows apps built with `flet-notifications`, failing to start with "icu.dll was not found" on Windows 10 1709 to 1809, Windows Server 2019 and Windows 10 LTSC 2019 ([#7193](https://github.com/flet-dev/flet/issues/7193), [#7195](https://github.com/flet-dev/flet/pull/7195)) by @ndonkoHenri.
* Fix `ReorderableListView` ignoring `spacing`, `divider_thickness` and `prototype_item`, and `ListView` failing in a debug client when both `item_extent` and `prototype_item` are set ([#6439](https://github.com/flet-dev/flet/issues/6439), [#7227](https://github.com/flet-dev/flet/pull/7227)) by @ndonkoHenri.
* flet-ads: fix `BannerAd` breaking the page layout without `width` and `height`, being cut off by smaller ones, and requesting a new ad on every rebuild ([#7202](https://github.com/flet-dev/flet/pull/7202)) by @ndonkoHenri.
* Fix Back leaving an app on its loading screen when two views on the stack have the same `route`, as when a tab root's component also serves a child route: popping the top view hid every view with its route, and the view the app showed next stayed hidden. Now only the popped view is hidden, and `ViewPopEvent.view` is the top-most view with the route ([#7221](https://github.com/flet-dev/flet/pull/7221)) by @FeodorFitsner.
* Fix a `Rive` control on the web downloading the Rive engine (`rive_native.js` and `rive_native.wasm`) from cdn.jsdelivr.net, including with `no_cdn=True`: web apps run with `flet run --web`, FastAPI or `flet publish`, and apps built with `flet build web`, now always load it from the app's own server ([#7071](https://github.com/flet-dev/flet/issues/7071)) by @WillyOwl.
* Fix `ft.run()` serving the app in a browser instead of opening the desktop window in a Linux Wayland session without XWayland, where only `WAYLAND_DISPLAY` is set ([#7175](https://github.com/flet-dev/flet/pull/7175)) by @ndonkoHenri.
* Fix an open dialog staying on screen, and no longer closing, when its control is hidden, removed or moved to another view; `AlertDialog`, `CupertinoAlertDialog`, `BottomSheet`, `CupertinoBottomSheet`, `DatePicker`, `TimePicker` and `DateRangePicker` remove their popup with the control and show it again when an open control comes back ([#7158](https://github.com/flet-dev/flet/pull/7158)) by @ndonkoHenri.
* Fix `DatePicker`, `TimePicker` and `DateRangePicker` not closing when `open` is set to `False`, such as with `page.pop_dialog()` ([#7158](https://github.com/flet-dev/flet/pull/7158)) by @ndonkoHenri.
* Fix an event handler's changes not being sent until a later event when the handler also calls a page method that sends its own update, such as `page.show_dialog()`, `page.pop_dialog()` or `page.add()`, calls `page.schedule_update()` before an `await`, removes the control that raised the event, or is a dialog's `on_dismiss` ([#7157](https://github.com/flet-dev/flet/pull/7157)) by @ndonkoHenri.
* Fix `page.pop_views_until()` resetting the calling handler's auto-update: an `.update()` the handler made before the call stopped counting, and `ft.context.disable_auto_update()` in `on_views_pop_until` turned auto-update off for the caller too ([#7157](https://github.com/flet-dev/flet/pull/7157)) by @ndonkoHenri.
* A web session whose last send failed as the browser left (a slow or busy tab closed during heavy updates) is now disconnected, expires after `session_timeout_seconds` and fires `page.on_close`, instead of running forever with no browser attached ([#7151](https://github.com/flet-dev/flet/issues/7151)).
* Fix Enter submitting a `TextField` or `CupertinoTextField` with `shift_enter=True` while an input method (IME) is still composing text, such as pinyin not yet turned into Chinese characters; while it composes, Enter, and the up and down keys with `ignore_up_down_keys=True`, go to the input method ([#7128](https://github.com/flet-dev/flet/pull/7128)) by @cqxbj.
* Fix `flet build apk` and `flet build aab` sometimes failing on a first build with "Unable to determine the current character, it is not a string, number, array, or object" while downloading the Python runtime: update serious_python to `6.1.4` ([flet-dev/serious-python#264](https://github.com/flet-dev/serious-python/pull/264), [#7156](https://github.com/flet-dev/flet/pull/7156)) by @FeodorFitsner.
* Fix a connected client being able to change control state that only Python should set, and to trigger events a real client can't send ([#7146](https://github.com/flet-dev/flet/pull/7146)) by @ndonkoHenri.
* Fix a disabled `Checkbox`, `Switch`, `CupertinoCheckbox` or `CupertinoSwitch` toggling when its `ListTile` with `toggle_inputs=True` is clicked ([#7146](https://github.com/flet-dev/flet/pull/7146)) by @ndonkoHenri.
* Fix `SnackBarAction` showing despite `visible=False` ([#7146](https://github.com/flet-dev/flet/pull/7146)) by @ndonkoHenri.
* Fix `CupertinoAppBar.enable_background_filter_blur=False` being ignored, which left the blur on ([#7197](https://github.com/flet-dev/flet/pull/7197)) by @ndonkoHenri.
* Fix changes made in place to a list or dict inside a list or dict property, such as `data["x"].append(1)`, not reaching the client ([#7185](https://github.com/flet-dev/flet/pull/7185)) by @ndonkoHenri.
* Fix a list a client changes, such as a `SegmentedButton` selection, being sent back to the client as a duplicate on the next update ([#7166](https://github.com/flet-dev/flet/pull/7166)) by @ndonkoHenri.
* Fix an editable `Dropdown` with `autofocus=True` taking focus back right after being unfocused, e.g. by `blur()` or a click outside it on desktop ([#7148](https://github.com/flet-dev/flet/pull/7148)) by @ndonkoHenri.
* Fix a control losing its state when its `badge` is added or removed, such as a `PopupMenuButton` whose `badge` changes in `on_open` never calling `on_cancel` or `on_select` ([#7144](https://github.com/flet-dev/flet/issues/7144), [#7147](https://github.com/flet-dev/flet/pull/7147)) by @ndonkoHenri.
* Fix `flet publish` ignoring `[tool.flet.web].pwa_short_name` for the installed web app’s label. `--app-short-name` takes precedence, and the label defaults to the full app name ([#7140](https://github.com/flet-dev/flet/issues/7140), [#7142](https://github.com/flet-dev/flet/pull/7142)) by @ZYZ666-RGB.
* Fix `View.on_size_change` never firing; it reports the size of the view's body, the area between the app bar and the bottom navigation bar ([#6363](https://github.com/flet-dev/flet/issues/6363), [#7088](https://github.com/flet-dev/flet/pull/7088)) by @ndonkoHenri.
* flet-charts: Fix `MatplotlibChart` and `MatplotlibChartWithToolbar` failing with "Frozen controls cannot be updated" in declarative apps: a chart keeps its zoom and pan when its component renders again, redraws a figure that has changed and switches to another `figure` ([#6155](https://github.com/flet-dev/flet/issues/6155), [#7161](https://github.com/flet-dev/flet/pull/7161)) by @FeodorFitsner.
* Fix custom controls that set their own properties in `build()` failing with "Frozen controls cannot be updated" in declarative apps, and changes to a property such as `margin` of an isolated control not being applied when its component renders again ([#6155](https://github.com/flet-dev/flet/issues/6155), [#7161](https://github.com/flet-dev/flet/pull/7161)) by @FeodorFitsner.
* Fix a component that returns a `TextField` or `CupertinoTextField` with `value=None` as its root control failing with "Frozen controls cannot be updated" when it re-renders after the user has typed, which stopped all further component updates ([#7149](https://github.com/flet-dev/flet/pull/7149)) by @FeodorFitsner.
* Fix `flet clean` deleting a `build` directory that wasn't created by Flet; use `--force` to delete one anyway ([#6856](https://github.com/flet-dev/flet/issues/6856), [#7167](https://github.com/flet-dev/flet/pull/7167)) by @ndonkoHenri.
* flet-color-pickers: `ColorPicker` and `SlidePicker` now update `color` in Python when the user picks a color, like the other pickers do. `ColorPicker` sent it under another name and `SlidePicker` didn't send it, so `color` kept its initial value ([#7163](https://github.com/flet-dev/flet/pull/7163)) by @joaoaracheski.
* Fix a `Chip` without `on_click`, `on_select` or `on_delete` looking disabled ([#7201](https://github.com/flet-dev/flet/pull/7201)) by @ndonkoHenri.
* Fix `Dropdown.hover_color` having no effect ([#7201](https://github.com/flet-dev/flet/pull/7201)) by @ndonkoHenri.
* Restore `page.login()`'s fire-and-forget behavior: it returns after opening sign-in and reports the result through `page.on_login`. A newer login, logout or page close discards stale work; custom `Authorization` classes using the pre-1.2 method signatures remain compatible, and remote-Python desktop clients avoid binding loopback on the wrong machine ([#7133](https://github.com/flet-dev/flet/pull/7133)) by @gopalparashar421.
* Fix `flet build` waiting forever, without showing a prompt, when a command it runs asks for input, and using a full CPU core while a command it streams keeps running after closing its output ([#7178](https://github.com/flet-dev/flet/pull/7178)) by @ndonkoHenri.
* Fix the Windows console staying in the UTF-8 code page after `flet build` is interrupted ([#7178](https://github.com/flet-dev/flet/pull/7178)) by @ndonkoHenri.
* Fix `flet build` failing on every later run after a proxy answered the build template download with a web page, and waiting forever when the template download stops receiving data ([#7178](https://github.com/flet-dev/flet/pull/7178)) by @ndonkoHenri.
* Fix `FilePicker` failing with `ENTITLEMENT_NOT_FOUND` in macOS apps made with `flet pack`, whose desktop client lost its entitlements when re-signed ([#7169](https://github.com/flet-dev/flet/issues/7169), [#7189](https://github.com/flet-dev/flet/pull/7189)) by @ndonkoHenri.
* Fix `flet create --template extension` leaving out the project's `.gitignore`, so git picked up `build/` and `*.egg-info` folders; in a folder that already has a `.gitignore`, `flet create` keeps its rules and adds the template's ([#7187](https://github.com/flet-dev/flet/pull/7187)) by @ndonkoHenri.
* Fix dynamic `CupertinoColors`, such as `SYSTEM_BACKGROUND` and `LABEL`, always painting their light variant in dark mode, and `SYSTEM_GREY2` to `SYSTEM_GREY6` painting as `SYSTEM_GREY` ([#5640](https://github.com/flet-dev/flet/issues/5640), [#7226](https://github.com/flet-dev/flet/pull/7226)) by @ndonkoHenri.
* Fix the Android Back button closing a dialog open over a `View` and also popping that `View` ([#6964](https://github.com/flet-dev/flet/issues/6964), [#7225](https://github.com/flet-dev/flet/pull/7225)) by @ndonkoHenri.
* Fix `Dropdown.height` drawing the field 8px shorter than set above 56, widening it, and squeezing the text, the trailing arrow or a custom `trailing_icon` out of the field below 56. `height` is now the field's height, with helper and error text below it ([#6018](https://github.com/flet-dev/flet/issues/6018), [#6594](https://github.com/flet-dev/flet/issues/6594), [#7200](https://github.com/flet-dev/flet/pull/7200)) by @ndonkoHenri.
* Fix `Dropdown.dense` having no effect on the field's height ([#5047](https://github.com/flet-dev/flet/issues/5047), [#6554](https://github.com/flet-dev/flet/issues/6554), [#7200](https://github.com/flet-dev/flet/pull/7200)) by @ndonkoHenri.
* Fix `Dropdown.menu_width` being ignored when narrower than the field, `Dropdown.menu_height` making a menu with few options that tall when `bgcolor` or `elevation` is set, and a menu with `bgcolor` or `elevation` being narrower than the field on desktop ([#6554](https://github.com/flet-dev/flet/issues/6554), [#7200](https://github.com/flet-dev/flet/pull/7200)) by @ndonkoHenri.
* Fix `ResizablePanel` in `flet-shadcn-ui` ignoring a new `content` set after the panel is shown, and the dividers of a `ResizablePanelGroup` not moving while one of its panels is hidden ([#7095](https://github.com/flet-dev/flet/issues/7095), [#7196](https://github.com/flet-dev/flet/pull/7196)) by @WillyOwl.
* Fix `flet.testing` leaving the socket used to pick a free port and the remote tester's `StreamWriter` open, so tests run with `filterwarnings = ["error"]` failed with `ResourceWarning` ([#7215](https://github.com/flet-dev/flet/issues/7215), [#7218](https://github.com/flet-dev/flet/pull/7218)) by @lumpenop.
* Fix `WebView` opening videos and camera previews marked `playsinline` fullscreen on iOS instead of playing them within the page ([#7143](https://github.com/flet-dev/flet/issues/7143), [#7208](https://github.com/flet-dev/flet/pull/7208)) by @theAbdoSabbagh.
* flet-charts: Fix `MatplotlibChart` failing with `OverflowError` or rendering nothing when its parent leaves its height or width unbounded, e.g. in a scrolling `Column` or a `Row` ([#6295](https://github.com/flet-dev/flet/issues/6295), [#7234](https://github.com/flet-dev/flet/pull/7234)) by @ndonkoHenri.
* Fix `flet publish` leaving out app files and folders whose names start with the name of the assets or `dist` folder, such as `distance.py` or `assets2/` ([#7204](https://github.com/flet-dev/flet/pull/7204)) by @seagrady22.
* Fix the Flet client download letting a crafted archive write outside its folder through symlinks or hardlinks; such an archive is now rejected before anything is extracted ([#7204](https://github.com/flet-dev/flet/pull/7204), [#7233](https://github.com/flet-dev/flet/pull/7233)) by @seagrady22.
* Fix `PopupMenuButton` items changed while the menu is open, for example in `on_open`, showing their new `content`, `disabled`, `checked` or `height` only the next time the menu opens ([#6454](https://github.com/flet-dev/flet/issues/6454), [#7240](https://github.com/flet-dev/flet/pull/7240)) by @ndonkoHenri.
* Fix `Window.prevent_close` failing to intercept quitting a macOS app with <kbd>Cmd</kbd>+<kbd>Q</kbd>, the app menu or the Dock ([#6346](https://github.com/flet-dev/flet/issues/6346), [#7243](https://github.com/flet-dev/flet/pull/7243)) by @ndonkoHenri.
* flet-charts: Fix `PlotlyChart` re-exporting an unchanged figure to SVG on every update, which made unrelated state changes in declarative apps lag by seconds ([#6288](https://github.com/flet-dev/flet/issues/6288), [#7241](https://github.com/flet-dev/flet/pull/7241)) by @ndonkoHenri.
* Fix the QR code printed by `flet run --android` and `flet run --ios` being unscannable in Chinese, Japanese and Korean Windows consoles, and print the link it encodes below it ([#6638](https://github.com/flet-dev/flet/issues/6638), [#7235](https://github.com/flet-dev/flet/pull/7235)) by @ndonkoHenri.
* Fix `Video` rotating the screen to landscape when a portrait video enters fullscreen on Android and iOS, and clearing the orientations set with `page.set_allowed_device_orientations()` when it exits ([#6054](https://github.com/flet-dev/flet/issues/6054), [#7237](https://github.com/flet-dev/flet/pull/7237)) by @ndonkoHenri.
* Fix Linux apps printing a `Failed to read XDG desktop portal settings` critical at startup when the desktop's portal backend lacks an optional appearance setting ([#1134](https://github.com/flet-dev/flet/issues/1134), [#7233](https://github.com/flet-dev/flet/pull/7233)) by @ndonkoHenri.

### Documentation

* Add a [Linux system libraries](https://flet.dev/docs/reference/linux-system-libraries) page listing the packages each extension needs to build and run on Linux, and the ones the full desktop client needs on each distribution ([#6530](https://github.com/flet-dev/flet/issues/6530), [#7124](https://github.com/flet-dev/flet/pull/7124)) by @ndonkoHenri.
* Rewrite the [Create an extension](https://flet.dev/docs/extend/user-extensions) tutorial around a new example, a travel picker that wraps `flutter_card_swiper`, with properties, an event and methods ([#7187](https://github.com/flet-dev/flet/pull/7187)) by @ndonkoHenri.
* Add an installer package (`.pkg`) option to [Distributing](https://flet.dev/docs/publish/macos#distributing) a macOS app: build, sign, notarize and check a package that installs the app into Applications ([#7192](https://github.com/flet-dev/flet/pull/7192)) by @ndonkoHenri.
* Document making a multiline `TextField` fill its parent's height with `fit_parent_size`, with a new example ([#6915](https://github.com/flet-dev/flet/issues/6915), [#7211](https://github.com/flet-dev/flet/pull/7211)) by @ndonkoHenri.
* Add a [Snap Store](https://flet.dev/docs/publish/linux/snap-store) guide for Linux apps: create, test and publish a snap, with the settings that `flet-audio`, `flet-secure-storage`, `flet-video` and `flet-webview` need ([#7213](https://github.com/flet-dev/flet/pull/7213)) by @ndonkoHenri.
* List what [`SecureStorage`](https://flet.dev/docs/services/securestorage#requirements) needs on each platform, such as the keychain setting for macOS apps without a provisioning profile and the permission for biometrics on Android ([#7213](https://github.com/flet-dev/flet/pull/7213)) by @ndonkoHenri.
* Add a [Publishing to F-Droid](https://flet.dev/docs/publish/android/f-droid) page with a build recipe that compiles the Python runtime from source, as F-Droid requires ([#7134](https://github.com/flet-dev/flet/issues/7134), [#7207](https://github.com/flet-dev/flet/pull/7207)) by @ndonkoHenri.

## 1.1.5

### Bug fixes

* Fix `safe_tar_extractall()`, which unpacks the Flet desktop client, letting a crafted archive write outside its folder on Python 3.13 and older, through a `..` name such as `../flet_cache_evil/x` or through a symlink. `is_within_directory()` now compares whole path components, and `safe_tar_extractall()` and `safe_zip_extractall()` extract only into an empty folder. If tar extraction fails, it attempts to remove its own output while preserving caller-created files ([#7204](https://github.com/flet-dev/flet/pull/7204), [#7239](https://github.com/flet-dev/flet/pull/7239)) by @seagrady22.
* Fix `flet publish` leaving out app files and folders whose names start with the name of the assets or `dist` folder, such as `distance.py` or `assets2/` ([#7204](https://github.com/flet-dev/flet/pull/7204), [#7239](https://github.com/flet-dev/flet/pull/7239)) by @seagrady22.

### Documentation

* Clarify in the Async apps guide that an explicit `update()` call must run on the event-loop thread, and show how a worker thread can hand it over with `page.run_task()` ([#7127](https://github.com/flet-dev/flet/pull/7127)) by @daneeller.

## 1.1.4

### Improvements

* Give each app embedded with `FletApp` its own `SharedPreferences` space: its keys go under a prefix set with the new `FletApp.storage_prefix`, by default one derived from its URL, so an embedded app and its host, or two embedded apps, keep separate keys; `get_keys()` and `clear()` only see the embedded app's own. `""` shares the host's keys as before. On web, a page can set the top-level app's prefix with `window.flet.storagePrefix`, and an embedded app's prefix nests under its host's. Data an embedded app saved before this change stays under the old, unprefixed keys ([#7135](https://github.com/flet-dev/flet/pull/7135)) by @FeodorFitsner.
* flet-secure-storage: an app embedded with `FletApp` gets its own `SecureStorage` space too, under the same prefix as its `SharedPreferences`: `get()`, `set()`, `contains_key()` and `remove()` use its own keys, `get_all()` lists only those, without the prefix, and `clear()` removes only those ([#7137](https://github.com/flet-dev/flet/pull/7137)) by @FeodorFitsner.
* On web, don't open `javascript:`, `blob:` or `filesystem:` URLs from `UrlLauncher.launch_url()`, `UrlLauncher.open_window()`, a control's `url` or a `Markdown` link, and don't load them in a `WebView`; a scheme hidden behind leading spaces or tabs (`" java\tscript:"`) is recognized as the browser would. An `open_window()` `title` starting with `_` no longer acts as a browser target such as `_self` ([#7136](https://github.com/flet-dev/flet/pull/7136)) by @FeodorFitsner.
* An app embedded with `FletApp` opens a `_self`, `_parent` or `_top` link in a new tab instead of replacing its host's page, and on web its `WebView` (flet-webview) shows the page in a sandboxed frame, apart from the host's page ([#7136](https://github.com/flet-dev/flet/pull/7136)) by @FeodorFitsner.

## 1.1.3

### Documentation

* flet-notifications: Document how to update a notification after an inline reply on Android, and fix the "Action buttons and replies" example's notification staying stuck with a spinner after a reply ([#7058](https://github.com/flet-dev/flet/discussions/7058), [#7060](https://github.com/flet-dev/flet/pull/7060)) by @ItsRenjiii.
* Document how to show a loading screen while `main()` starts up, and where unhandled exceptions from handlers, tasks and threads end up, in the Async apps guide ([#7100](https://github.com/flet-dev/flet/issues/7100), [#7101](https://github.com/flet-dev/flet/pull/7101)) by @daneeller.

### Improvements

* flet-mcp knows flet-shadcn-ui's Lucide icons: `get_enum("LucideIcons")` and `enum_has_member()` list them, and `find_icon(query, family="lucide")` searches them (a search without a family still returns only Material and Cupertino icons). Its API reference now also covers flet-local-auth, flet-notifications and flet-spinkit ([#7118](https://github.com/flet-dev/flet/pull/7118)) by @FeodorFitsner.
* flet-mcp records what each Flet module exports, the keyword arguments each class takes and each enum's members, introspected from the installed packages, so code checkers can catch `ft.PieChart` (it's `flet_charts.PieChart`), `ft.TextField(helper_text=...)` or `ft.Colors.BLACK45` before the code runs: `ApiStore.module_exports()`, `modules_exporting()`, `init_params()`, `settable_attrs()` and `module_enum_members()`, on the store the MCP server shares through `shared_api_store()` ([#7118](https://github.com/flet-dev/flet/pull/7118)) by @FeodorFitsner.
* Load a `DataTable` of thousands of rows without freezing the app: a table with 100 or more rows of one height builds only the rows near the visible part of the page, so a 3,470-row table loads in one 0.2 s frame instead of a 4 s freeze, and selecting a row no longer freezes the app for a second; set the new `build_rows_on_demand` to `False` to build every row ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* Load a `DataTable2` (`flet-datatable2`) of thousands of rows without freezing the app: a table with 100 or more rows builds only the rows near the visible part of the table, so a 3,470-row table loads in one 0.3 s frame instead of a 2.5 s freeze. `flet-datatable2` now carries its own copy of `data_table_2`'s `DataTable2` to do this, and honors `build_rows_on_demand` too ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* Scroll long pages and tables smoothly: every control used to get its own compositing layer, so a page of thousands of controls, like a `DataTable` with thousands of rows, stuttered on every scroll frame; controls now add a layer only while their `opacity` is between 0 and 1, and a `DataTable` no longer repaints all of its rows as it scrolls ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* Look up icons by name, as with enum members: `ft.Icons["HOME"]`, `ft.CupertinoIcons["ADD"]` and `LucideIcons[...]`, and check a name with `"HOME" in ft.Icons` ([#7114](https://github.com/flet-dev/flet/pull/7114)) by @FeodorFitsner.
* `ft.use_dialog()` raises a `TypeError` for a dialog returned from an `@ft.component` function, or any other control that isn't a dialog, instead of silently never opening it ([#7114](https://github.com/flet-dev/flet/pull/7114)) by @FeodorFitsner.
* Start web apps that use `flet-rive` 1 MB lighter when they don't show a `Rive` control: the Rive engine (`rive_native.wasm`) now loads when the first `Rive` control loads its file, instead of at startup ([#7057](https://github.com/flet-dev/flet/pull/7057)) by @FeodorFitsner.

### Bug fixes

* Fix `DataTable.horizontal_lines` having no effect ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* Fix event handlers and `use_effect` setups that call an async function from a plain function, such as `on_click=lambda: save(item)` or `ft.use_effect(lambda: load(item_id), [item_id])`, silently doing nothing: Flet now awaits the coroutine they return as it would an `async def` handler or setup, and runs a returned generator as a generator handler. A task or future they start is still left to run on its own ([#7117](https://github.com/flet-dev/flet/pull/7117)) by @FeodorFitsner.
* Fix `ft.use_memo()` and `ft.use_effect()` ignoring in-place changes to an observable's list or dict passed as a dependency, such as `state.items.append(x)`: the value is now recomputed and the effect re-run ([#7114](https://github.com/flet-dev/flet/pull/7114)) by @FeodorFitsner.
* Fix SVG images drawing blank when their URL has a query string or fragment, such as a cache-busting `icon.svg?v=2`: `Image` now recognizes an SVG by the URL's path, in any letter case ([#7057](https://github.com/flet-dev/flet/pull/7057)) by @FeodorFitsner.
* Fix `Text` with `spans` ignoring `overflow`: a rich text cut off by `max_lines` now ends in an ellipsis with `overflow=TextOverflow.ELLIPSIS`, as plain text does, instead of being clipped at a word ([#7057](https://github.com/flet-dev/flet/pull/7057)) by @FeodorFitsner.
* Fix mypy inferring `type[Never]` for classes decorated with `@control("Name")`: the overload that takes arguments now accepts only a string `dart_widget_name` ([#7085](https://github.com/flet-dev/flet/issues/7085), [#7087](https://github.com/flet-dev/flet/pull/7087)) by @joaoaracheski.
* Fix type checkers ignoring `dataclasses.field()` arguments such as `init=False` on `@control` and `@value` classes, by declaring `dataclasses.field` as a field specifier ([#6377](https://github.com/flet-dev/flet/issues/6377), [#7084](https://github.com/flet-dev/flet/pull/7084)) by @joaoaracheski.
* Fix macOS apps playing the system alert sound for key presses that no control handles, such as keys handled only by `page.on_keyboard_event` ([#1282](https://github.com/flet-dev/flet/issues/1282), [#7092](https://github.com/flet-dev/flet/pull/7092)) by @ndonkoHenri.
* Fix `page.window.resizable = False` locking the window at 1280×720 instead of the set `width` and `height` on Linux ([#1375](https://github.com/flet-dev/flet/issues/1375), [#7062](https://github.com/flet-dev/flet/pull/7062)) by @ndonkoHenri.
* Fix `page.window.min_width`, `min_height`, `max_width` and `max_height` not limiting the window size on Linux ([#1735](https://github.com/flet-dev/flet/issues/1735), [#7063](https://github.com/flet-dev/flet/pull/7063)) by @ndonkoHenri.
* Fix `page.window` size limits that are cleared by setting them to `None`, or a `max_width` or `max_height` set without the other, being ignored on Windows and Linux ([#7063](https://github.com/flet-dev/flet/pull/7063)) by @ndonkoHenri.
* flet-charts: Fix `BarChart` failing to render when a `BarChartRodStackItem` has no `from_y` or `color`; an item without a color now uses its rod's color ([#7064](https://github.com/flet-dev/flet/pull/7064)) by @ndonkoHenri.
* flet-charts: Fix `LineChart` jumping instead of animating when the points of a data series change ([flet-charts#8](https://github.com/flet-dev/flet-charts/issues/8), [#7064](https://github.com/flet-dev/flet/pull/7064)) by @ndonkoHenri.
* Fix cancelled client method calls keeping their responses in memory for the rest of the session, and client method calls made after the session closed waiting forever instead of failing with "Session closed" ([#7065](https://github.com/flet-dev/flet/pull/7065)) by @remote-controlled-man.
* Fix `flet pack` failing on Windows with `ValueError: binary mode doesn't take an encoding argument`, and leaving a client that signing tools reject, since the desktop client is signed (1.1.0) ([#7067](https://github.com/flet-dev/flet/pull/7067)) by @ndonkoHenri.
* Fix apps packaged with plain `pyinstaller` downloading the Flet desktop client on their first start, or after a rebuild, and failing to build on macOS, and apps made with `flet pack` from a `FLET_VIEW_PATH` that holds the client itself downloading it too ([#7053](https://github.com/flet-dev/flet/issues/7053), [#7068](https://github.com/flet-dev/flet/pull/7068)) by @ndonkoHenri.
* Fix Linux apps made with `flet pack` or `pyinstaller` that run on a newer distro than they were built on downloading the light client instead of using the bundled one, and switching from the full to the light client ([#7068](https://github.com/flet-dev/flet/pull/7068)) by @ndonkoHenri.
* Fix `flet build windows` replacing the images in a supplied `.ico` app icon with ones resampled from its largest image; the file is now copied into the app unchanged, and is used over a `.png` of the same name ([#6007](https://github.com/flet-dev/flet/issues/6007), [#7074](https://github.com/flet-dev/flet/pull/7074)) by @arthur-tacca.
* Fix `ShakeDetector` never calling `on_shake` with its default settings, and missing most shakes because it sampled the accelerometer only every 200 ms; on desktop it now raises `FletUnsupportedPlatformException`, like `Accelerometer` ([#6456](https://github.com/flet-dev/flet/issues/6456), [#7093](https://github.com/flet-dev/flet/pull/7093)) by @ndonkoHenri.
* Fix `@ft.observable` not refreshing the UI after in-place changes such as `+=` on a list field ([#6293](https://github.com/flet-dev/flet/issues/6293), [#7086](https://github.com/flet-dev/flet/pull/7086)) by @joaoaracheski.
* Fix web apps freezing every session while sending a large page update, such as a theme switch on a page with a big `DataTable`: the transport no longer turns each message into debug text when debug logging is off ([#7097](https://github.com/flet-dev/flet/pull/7097)) by @joaoaracheski.
* Fix web apps serving FastAPI's `/docs`, `/redoc` and `/openapi.json`, which took those routes from the app and loaded Swagger UI and ReDoc from a CDN even with `no_cdn=True`: apps made by `flet_web.fastapi.app()` and `flet run --web` no longer register them ([#7111](https://github.com/flet-dev/flet/issues/7111), [#7112](https://github.com/flet-dev/flet/pull/7112)) by @joaoaracheski.
* Fix component state changed from a worker thread, such as by `set_state` in a `page.run_thread()` handler, not reaching the screen until something else woke the app, stopping all later updates of the session when asyncio debug mode is on, and possibly racing a re-render of the component ([#7108](https://github.com/flet-dev/flet/issues/7108), [#7113](https://github.com/flet-dev/flet/pull/7113)) by @joaoaracheski.
* Fix `flet --version --json` printing invalid JSON when `flet-cli` is not installed yet: the on-the-fly install's progress messages now go to stderr ([flet-build-action#2](https://github.com/flet-dev/flet-build-action/issues/2), [#7099](https://github.com/flet-dev/flet/pull/7099)) by @ndonkoHenri.
* Fix changes to a control's `theme`, `dark_theme` or `theme_mode`, such as toggling `Container.theme_mode`, not being applied until its parent was updated ([#7090](https://github.com/flet-dev/flet/pull/7090)) by @ndonkoHenri.
* Fix `Screenshot.capture()` failing with a type error when `pixel_ratio` is a whole number, such as `pixel_ratio=1` ([#7090](https://github.com/flet-dev/flet/pull/7090)) by @ndonkoHenri.
* Fix `animate_size` on `Container` and `Image` and emit `on_animation_end` with `e.data == "size"` when their size animation completes ([#5766](https://github.com/flet-dev/flet/issues/5766), [#7091](https://github.com/flet-dev/flet/pull/7091)) by @ndonkoHenri.
* Report the final size for each frame in `on_size_change` when a control is laid out multiple times in that frame ([#7091](https://github.com/flet-dev/flet/pull/7091)) by @ndonkoHenri.
* Fix controls failing to render when an animation property such as `animate`, `animate_opacity` or `animate_scale` is `False`: `False` now turns that animation off ([#7091](https://github.com/flet-dev/flet/pull/7091)) by @ndonkoHenri.
* Fix controls with a `badge` losing their state when the badge's `label_visible` changes or the badge is replaced, such as an open `PopupMenuButton` never calling `on_cancel` or `on_select` ([#7080](https://github.com/flet-dev/flet/issues/7080), [#7089](https://github.com/flet-dev/flet/pull/7089)) by @ndonkoHenri.
* Fix the `badge` of a control positioned with `left`/`top`/`right`/`bottom` in a `Stack` being drawn away from the control ([#7089](https://github.com/flet-dev/flet/pull/7089)) by @ndonkoHenri.
* Fix a generator `main()` not showing the updates made before a `yield`, such as a splash screen, until the blocking work after it finished ([#7100](https://github.com/flet-dev/flet/issues/7100), [#7106](https://github.com/flet-dev/flet/pull/7106)) by @ndonkoHenri.
* Fix unhandled exceptions in `page.run_thread()` functions and PubSub subscribers not being reported, and in `page.run_task()` tasks being logged under `concurrent.futures` even when awaited; all are now logged on the `flet` logger, a task's only when nothing awaits it ([#7109](https://github.com/flet-dev/flet/issues/7109), [#7110](https://github.com/flet-dev/flet/pull/7110)) by @ndonkoHenri.

## 1.1.2

### Improvements

* Start web apps up to 2 MB lighter: `flet build web` and Flet's built-in web client (`flet run --web`, `flet publish`) leave out the six Lucide weight fonts no Flet icon uses (2.9 MB), and load the fonts of math in `Markdown` (KaTeX) and of `flet-shadcn-ui` (Lucide, Geist) the first time a control needs them, instead of before the first frame ([#7054](https://github.com/flet-dev/flet/pull/7054)) by @FeodorFitsner.

### Bug fixes

* Fix web apps served by Flet (`flet run --web`, FastAPI) logging `AttributeError: 'NoneType' object has no attribute 'after_event'` when the browser reloads or closes the page while `main()` is still running ([#7055](https://github.com/flet-dev/flet/pull/7055)) by @FeodorFitsner.

## 1.1.1

### Improvements

* Start Python 2–3× faster in web apps: they load the standard library Pyodide publishes precompiled to `.pyc`, from the CDN or bundled with `--no-cdn` ([#7051](https://github.com/flet-dev/flet/pull/7051)) by @FeodorFitsner.

### Bug fixes

* Fix images with raw bytes sources rendering blank in Safari ([#7049](https://github.com/flet-dev/flet/pull/7049)) by @FeodorFitsner.
* Fix `page.get_package_info()` failing in web apps with "Cannot use origin without a scheme" ([#7052](https://github.com/flet-dev/flet/pull/7052)) by @FeodorFitsner.
* Fix `flet build web --no-cdn` and `flet publish` downloading Pyodide again on every run for Python 3.13 and 3.14 ([#7051](https://github.com/flet-dev/flet/pull/7051)) by @FeodorFitsner.
* Fix `flet build`, `flet debug` and `flet publish` installing the newest `flet` and Flet extensions instead of the Flet CLI's version when the app's dependencies allow a range such as `flet>=1.0.5`; a requirement that excludes the CLI's version now stops the command ([#6894](https://github.com/flet-dev/flet/issues/6894), [#7047](https://github.com/flet-dev/flet/pull/7047)) by @ndonkoHenri.
* Fix `flet publish` not installing `[tool.flet.web].dependencies` when the app's code is in a subdirectory set by `[tool.flet.app].path` ([#7047](https://github.com/flet-dev/flet/pull/7047)) by @ndonkoHenri.
* Fix `flet build web` apps not loading the fonts of Dart packages, so the icons of `flet-shadcn-ui` drew as empty boxes ([#7050](https://github.com/flet-dev/flet/pull/7050)) by @FeodorFitsner.

## 1.1.0

### Breaking changes

* `flet build macos` names the `.app` bundle after the product name when no artifact name is set (was the project name): Finder, the Dock, Spotlight and the app menu show that name. To keep the previous name, set `[tool.flet.macos] artifact = "<project name>"`. See the [macOS .app named after the product name](/docs/updates/breaking-changes/v1-1-0/macos-app-named-after-product) guide ([#6966](https://github.com/flet-dev/flet/issues/6966)) by @FeodorFitsner.
* Flet's Dart code now takes Material and Cupertino from the `material_ui` and `cupertino_ui` packages instead of the Flutter SDK's `package:flutter/material.dart` and `package:flutter/cupertino.dart`. The Dart code of extensions that uses Material or Cupertino must migrate. See the [Material and Cupertino now come from material_ui and cupertino_ui](/docs/updates/breaking-changes/v1-1-0/material-ui-cupertino-ui) guide ([#6931](https://github.com/flet-dev/flet/pull/6931)) by @ndonkoHenri.
* Themes built from a seed color, including the default theme, now have neutral surfaces: white in light mode and near-black (`#121212`) in dark mode, with neutral greys for containers, outlines and text on surfaces. The seed still drives accent colors. To keep the seed-tinted Material 3 look, set `page.theme = ft.Theme(surfaces=ft.ThemeSurfaces.TONAL)` (and the same for `page.dark_theme`). See [Default theme surfaces are now neutral](https://flet.dev/docs/updates/breaking-changes/v1-1-0/neutral-default-surfaces) ([#6921](https://github.com/flet-dev/flet/issues/6921)) by @FeodorFitsner.
* The default dark splash and loading screen color of web apps is now `#121212` (was `#222222`), to match the new dark theme surface ([#6921](https://github.com/flet-dev/flet/issues/6921)) by @FeodorFitsner.
* Custom [`flet build` templates](/docs/publish#build-template) (`--template`) must read the build's settings from `cookiecutter._options` and the app's `pyproject.toml` from `cookiecutter._pyproject` (were `cookiecutter.options` and `cookiecutter.pyproject`). Cookiecutter passes these private variables to the template unchanged, so numbers keep their types and values aren't rendered as Jinja ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* Custom [`flet build` templates](/docs/publish#build-template) (`--template`) must read the iOS export options from `cookiecutter._options.ios_export_options` (was `cookiecutter.ios_export_options`), otherwise they are left out of `exportOptions.plist` without an error ([#7036](https://github.com/flet-dev/flet/pull/7036)) by @ndonkoHenri.
* `flet build` for macOS and Windows no longer writes a placeholder copyright: without `copyright`, it's generated from `company`, or left empty without one. On macOS, the copyright text is used as written, no longer followed by `. All rights reserved.` ([#7038](https://github.com/flet-dev/flet/pull/7038)) by @ndonkoHenri.
* `flet build windows` now escapes the company and product names itself: remove any `""` or `\\` added by hand to work around the old behavior, otherwise the app looks for its data in a different folder ([#7038](https://github.com/flet-dev/flet/pull/7038)) by @ndonkoHenri.
* The Flet desktop client is no longer built for Debian 10 on ARM64: `flet run` on an ARM64 Linux system with glibc older than 2.31 (Debian 10 and other glibc 2.28 distros) now stops with an error naming the glibc it needs. Debian 10 on x86-64 is still supported by @FeodorFitsner.
* flet-audio: On Android, every `Audio` of an app now plays together by default, where one used to pause the others for good, and other apps' audio gets quieter instead of pausing. Set `context=AudioContext(focus=AudioFocus.GAIN)` on a music player to keep pausing other audio. See the [Android: every Audio now plays together by default](/docs/updates/breaking-changes/v1-1-0/android-audio-focus-default) guide ([#7034](https://github.com/flet-dev/flet/issues/7034), [#7043](https://github.com/flet-dev/flet/pull/7043)) by @ndonkoHenri.

### New features

* Add `Page.get_package_info()`, returning `ft.PackageInfo` with the running app's name, package name, version, build number, build signature, installer store, and install/update times. A `flet build` app gets the `--build-version` and `--build-number` it was built with, so it no longer needs its own copy of the version ([#6950](https://github.com/flet-dev/flet/issues/6950)) by @FeodorFitsner.
* `flet build`: permission bundles can be set per platform with `[tool.flet.<platform>].permissions`, which replaces `[tool.flet].permissions` for that platform (`[]` applies none) by @FeodorFitsner.
* Add `InteractiveViewer.get_scale()`, `get_transform()`, and `on_transform_changed` to expose the effective zoom scale, translation, and transformation matrix, including reliable final-state notifications after consecutive interactions ([#6938](https://github.com/flet-dev/flet/issues/6938), [#6939](https://github.com/flet-dev/flet/pull/6939)) by @ada-koki.
* Add the `RefreshIndicator` control for pull-to-refresh: pulling its scrollable `content` down calls the async `on_refresh` handler and shows a progress indicator until it returns, and `show()` refreshes without a pull, for desktop and web. See [RefreshIndicator](https://flet.dev/docs/controls/refreshindicator) ([#6997](https://github.com/flet-dev/flet/pull/6997)) by @osamalzabidi.
* Add the `flet-shadcn-ui` extension: controls styled after [shadcn/ui](https://ui.shadcn.com), built on the Flutter [`shadcn_ui`](https://pub.dev/packages/shadcn_ui) package, with `Theme` color schemes and the [Lucide](https://lucide.dev) icon set (`LucideIcons`). It includes `Button`, `IconButton`, `Badge`, `Alert`, `Avatar`, `Card`, `Breadcrumb`, `Separator`, `Progress`, `Input`, `Textarea`, `Checkbox`, `Switch`, `Slider`, `RadioGroup`, `Select`, `InputOTP`, `Calendar`, `DatePicker`, `DateRangePicker`, `TimePicker`, `Tabs`, `Accordion`, `ResizablePanelGroup`, `Tooltip`, `Popover`, `ContextMenu`, `Menubar`, `Table`, `Dialog`, `Sheet`, `Toast` and `Sonner`; value controls support `label`, `description` and `error_text` ([#6918](https://github.com/flet-dev/flet/pull/6918)) by @InesaFitsner.
* Add the `flet-notifications` extension: a `Notifications` service that shows, schedules and cancels local notifications on Android, iOS, macOS, Windows, Linux and Web, wrapping the [`flutter_local_notifications`](https://pub.dev/packages/flutter_local_notifications) plugin, with permission requests, Android channels, rich styles, inline-reply actions and typed tap and action handlers ([#6948](https://github.com/flet-dev/flet/issues/6948), [#6999](https://github.com/flet-dev/flet/pull/6999)) by @Nwokike.
* `flet build`: add `[tool.flet.android].res_dir` to bundle the app's own Android resources, such as a notification icon or sound that code looks up by name; they are kept in release builds. See [Resources](/docs/publish/android#resources) ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* `flet build`: extensions can declare build settings, such as Android compile options and Gradle dependencies, in a `flet-extension.toml` file, applied to every app that installs them under the app's own settings. See [Build settings](/docs/extend/user-extensions#build-settings) ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* `flet build`: add `[tool.flet.ios.entitlement]` and `--ios-entitlements` to sign iOS apps with entitlements, such as push notifications, universal links, App Groups or critical alerts. See [Entitlements](/docs/publish/ios#entitlements) ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* `flet build`: add `[[tool.flet.android.activity.intent_filter]]` to add intent filters to the Android app's main activity, such as verified App Links, link paths or share targets; receiver intent filters now accept `<data>` elements and filter attributes too. See [Activity intent filters](/docs/publish/android#activity-intent-filters) ([#6560](https://github.com/flet-dev/flet/issues/6560), [#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* `flet build`: deep links need only a scheme: `[tool.flet.deep_linking]` without `host`, or `--deep-linking-scheme` alone, opens the Android and iOS app from any `myapp://` link. A host without a scheme, or `http`/`https` without a host, now stops the build with an error. See [Deep linking](/docs/publish#deep-linking) ([#6560](https://github.com/flet-dev/flet/issues/6560), [#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* `flet build`: add `[tool.flet.android.queries]` to declare the apps, intents and content providers an Android app looks up, which Android 11+ hides otherwise, for example to open a payment app or check a URL scheme with `UrlLauncher.can_launch_url()`. See [Queries](/docs/publish/android#queries) ([#6560](https://github.com/flet-dev/flet/issues/6560), [#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* `flet build`: add `[tool.flet.android]` settings for the app's [Java compile options](/docs/publish/android#java-compile-options) (`compile_options`), [Gradle dependencies](/docs/publish/android#gradle-dependencies) (`gradle_dependencies`), and manifest [receivers](/docs/publish/android#receivers) (`receiver`) and [services](/docs/publish/android#services) (`service`) ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* Add `text_input_action` to `TextField` and `CupertinoTextField`, with the `TextInputAction` enum, to choose the action button of the onscreen keyboard: `TextInputAction.NEXT` moves focus to the next focusable control, keeping the keyboard open when that is another text field ([#6962](https://github.com/flet-dev/flet/issues/6962), [#7021](https://github.com/flet-dev/flet/pull/7021)) by @ndonkoHenri.
* flet-audio: Add `Audio.context` (`AudioContext`, `AudioFocus`) to configure mobile audio focus and silent mode ([#7034](https://github.com/flet-dev/flet/issues/7034), [#7041](https://github.com/flet-dev/flet/pull/7041), [#7043](https://github.com/flet-dev/flet/pull/7043)) by @BartoszKog and @ndonkoHenri.

### Improvements

* Bump the bundled Flutter to [3.47.8](https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3478) (from 3.44.8). Android builds use Gradle 9.3.1, Android Gradle Plugin 8.13.2 and Kotlin 2.3.21 ([#6916](https://github.com/flet-dev/flet/pull/6916), [#7023](https://github.com/flet-dev/flet/pull/7023)) by @ndonkoHenri.
  **Compatibility:** Desktop apps and the desktop app that `flet run` opens now render with Impeller, Flutter 3.47's default desktop renderer, instead of Skia. Use `flet build --no-impeller` (or `impeller = false` under `[tool.flet]`), `flet run --no-impeller` or the `FLET_NO_IMPELLER` environment variable to render with Skia; see [Renderer](/docs/publish#renderer). Android plugins that still use `jcenter()` or other APIs removed in Gradle 9 no longer build. `flet build` downloads Flutter 3.47.7 on first use.
* The prebuilt Windows desktop client (`flet.exe` and its DLLs) that `flet run` downloads is now code-signed, so it starts with Windows Smart App Control turned on ([#7011](https://github.com/flet-dev/flet/issues/7011)) by @FeodorFitsner.
* Web apps served by Flet, such as with `flet run --web`, send their text and WebAssembly files gzip-compressed to browsers that accept it, so `main.dart.wasm`, `main.dart.js`, CanvasKit and fonts download about 3x smaller ([#6266](https://github.com/flet-dev/flet/issues/6266), [#7026](https://github.com/flet-dev/flet/pull/7026)) by @ndonkoHenri.
* `flet pack` warns about each extension the app imports that the prebuilt Flet client doesn't include, since its controls show as unknown controls in the packed app ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* `flet pack` shows only warnings and errors by default instead of PyInstaller's full log: `-v` shows packaging progress and PyInstaller's `INFO` log, `-vv` its `DEBUG` log ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* `flet build linux` apps install a hidden desktop entry for the current user while they run, so GNOME's dock shows the app's icon and name instead of a generic icon and the app id, on Wayland and on GNOME 46+ under X11. Turn it off with `[tool.flet.linux] desktop_entry = false`. See [App icon](https://flet.dev/docs/publish/linux#app-icon) ([#7001](https://github.com/flet-dev/flet/pull/7001)) by @ndonkoHenri.
* `flet build` always generates app icons and the splash screen. An app without an icon of its own gets them generated from the Flet logo, which `flet-platform-assets` now bundles as `DEFAULT_ICON`, instead of the build template's committed icons. Previews of the icons a build will produce now match the build for every app. The default web icons are the bare logo rather than the logo on a white tile by @FeodorFitsner.
* Add `min_width`, `max_width`, `min_height` and `max_height` to every layout control. They are applied by the client on every layout pass, so a capped, centered column (e.g. `Container(max_width=760)` in a `Column(horizontal_alignment=CENTER)`) stays correct while the window resizes - no more computing widths in Python from `page.width` or `on_size_change`, which always lagged a frame or more behind by @FeodorFitsner.
* Add `ft.MaterialTapTargetSize` with `Switch.material_tap_target_size` and `Theme.material_tap_target_size`: `SHRINK_WRAP` drops Material's 48px minimum tappable area for dense, pointer-driven layouts by @FeodorFitsner.
* `Dropdown.height` now sizes the field itself, down to compact heights such as 32 or 40: the leading icon and trailing arrow no longer force a 48px minimum by @FeodorFitsner.
* Add `PopupMenuButton.border_radius` to round the hover/splash highlight around custom `content` by @FeodorFitsner.
* Add `Theme.input_decoration_theme` (`ft.InputDecorationTheme`) to style every `TextField` and `Dropdown` at once: border, label/hint/helper/error styles, content padding, density and fill. Its `border` takes per-state entries (`DEFAULT`, `HOVERED`, `FOCUSED`, `ERROR`, `DISABLED`); unset states keep the Material default, so a softer resting border still darkens on hover and turns primary on focus. Controls without their own `border` use the theme's by @FeodorFitsner.
* Add `Theme.text_field_theme` (`ft.TextFieldTheme`) with `text_style` for the text being edited in every `TextField` by @FeodorFitsner.
* Add `FletApp.platform_brightness` to preview an embedded app as though its device were in light or dark mode: an app on the `SYSTEM` theme follows it, `page.platform_brightness` reports it and `on_platform_brightness_change` fires by @FeodorFitsner.
* Add `Theme.markdown_theme`: a default `MarkdownStyleSheet` for every `Markdown`, with a control's own `md_style_sheet` applied on top property by property by @FeodorFitsner.
* Add `PopupMenuTheme.border_radius` to set the default hover/splash corner radius of every `PopupMenuButton` by @FeodorFitsner.
* Add `Theme.surfaces` and the `ThemeSurfaces` enum (`NEUTRAL`, `TONAL`) to choose whether surface colors are neutral or tinted with the seed color ([#6921](https://github.com/flet-dev/flet/issues/6921)) by @FeodorFitsner.
* Add `flet test --update-failed-goldens` (`FLET_TEST_GOLDEN=failed`): compares screenshots as usual and overwrites only golden images that are missing or no longer match, so unchanged goldens stay untouched ([#6921](https://github.com/flet-dev/flet/issues/6921)) by @FeodorFitsner.
* Add `bgcolor` to `FletTestApp.take_page_controls_screenshot()`, `assert_control_screenshot()` and `wrap_page_controls_in_screenshot()` to paint an opaque background behind the captured controls instead of a transparent one ([#6918](https://github.com/flet-dev/flet/pull/6918)) by @InesaFitsner.
* Add `--log-format {rich,plain,github}` (`FLET_CLI_LOG_FORMAT`) to `flet build`, `flet debug` and `flet test`. `github` prints plain output plus GitHub Actions workflow commands: a collapsible group per build step and annotations for warnings and errors; `plain` is the same as `--no-rich-output`. See [Log formats](/docs/cli/flet-build#log-formats) ([#6947](https://github.com/flet-dev/flet/issues/6947)) by @FeodorFitsner.
* Install `uvicorn[standard]` with `flet-web` again on Windows on ARM with Python 3.12 or later, now that `httptools` 0.9.0 ships wheels for it; Python 3.10 and 3.11 there keep plain `uvicorn`, because PyYAML has no wheels for them ([#6927](https://github.com/flet-dev/flet/pull/6927)) by @ndonkoHenri.
* Update python-build to `20261027` and serious_python to `6.1.3`, bringing CPython `3.12.16`, `3.13.18` and `3.14.10`, expedited security releases that distrust the compromised eMudhra intermediate CA keys. The bundled Python runtime, its native modules and dart_bridge `1.11.0` are now built for iOS 15 and macOS 12, the same minimums as the build template. Release Windows apps no longer ship Python's debug modules (`*_d.pyd`), about 10 MB each. Native Python extensions such as `pydantic-core` now import in Windows debug builds and on Linux ([#6940](https://github.com/flet-dev/flet/issues/6940), [python-build#46](https://github.com/flet-dev/python-build/pull/46), [python-build#48](https://github.com/flet-dev/python-build/pull/48), [serious-python#256](https://github.com/flet-dev/serious-python/pull/256), [serious-python#257](https://github.com/flet-dev/serious-python/pull/257), [serious-python#259](https://github.com/flet-dev/serious-python/pull/259), [serious-python#260](https://github.com/flet-dev/serious-python/pull/260), [serious-python#261](https://github.com/flet-dev/serious-python/pull/261), [#7019](https://github.com/flet-dev/flet/pull/7019)) by @FeodorFitsner.
* Make the future returned by `page.run_task()` awaitable, so `await page.run_task(handler)` returns the value of `handler` ([#6515](https://github.com/flet-dev/flet/issues/6515), [#7008](https://github.com/flet-dev/flet/pull/7008)) by @ndonkoHenri.

### Bug fixes

* Fix `ResponsiveRow` not resizing its children when their `col` changes ([#6734](https://github.com/flet-dev/flet/issues/6734), [#7027](https://github.com/flet-dev/flet/pull/7027)) by @ndonkoHenri.
* Fix `ResponsiveRow` failing with `spacing=0`, and reject negative `spacing` and `run_spacing` ([#6368](https://github.com/flet-dev/flet/issues/6368), [#7027](https://github.com/flet-dev/flet/pull/7027)) by @ndonkoHenri.
* Fix `Row` and `ResponsiveRow` failing with `vertical_alignment=CrossAxisAlignment.BASELINE` ([#6368](https://github.com/flet-dev/flet/issues/6368), [#7027](https://github.com/flet-dev/flet/pull/7027)) by @ndonkoHenri.
* Fix the full Linux desktop client failing to start after an OS upgrade or a `FLET_LINUX_DISTRO` change, when the client cached for the previous distro was reused ([#5311](https://github.com/flet-dev/flet/issues/5311), [#7030](https://github.com/flet-dev/flet/pull/7030)) by @ndonkoHenri.
* Fix `desktop_flavor` in `pyproject.toml` being ignored when the app is started from another directory with `flet run` or `python` ([#6265](https://github.com/flet-dev/flet/issues/6265), [#7030](https://github.com/flet-dev/flet/pull/7030)) by @ndonkoHenri.
* Fix `flet build windows` stopping with an unclear CMake error when the artifact name contains a character that Windows doesn't allow in file names: it now names the character before building ([#7038](https://github.com/flet-dev/flet/pull/7038)) by @ndonkoHenri.
* Fix `flet build windows` failing when the company, copyright or product name contains `"`, and turning sequences such as `\n` in them into control characters ([#7038](https://github.com/flet-dev/flet/pull/7038)) by @ndonkoHenri.
* Fix `flet build macos` failing with `Scheme Runner is not currently configured for the build action` when the product or artifact name contains `&` ([#7036](https://github.com/flet-dev/flet/pull/7036)) by @ndonkoHenri.
* Fix `flet build` rejecting `--permissions biometric`, although the `biometric` permission bundle works from `pyproject.toml` ([#7036](https://github.com/flet-dev/flet/pull/7036)) by @ndonkoHenri.
* Fix `flet build ipa` failing to export when a `[tool.flet.ios.export_options]` value contains `<`, `>` or `&`, such as `thinning = "<none>"`, and writing numbers as strings ([#7036](https://github.com/flet-dev/flet/pull/7036)) by @ndonkoHenri.
* Fix `flet build` for Android failing when a `[tool.flet.android.meta_data]` value or a `[tool.flet.android.provider]` attribute contains `&`, `<` or `"`, which were written into the manifest unescaped ([#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* Fix `flet build` for Android failing when `[tool.flet.android.manifest_application]` sets `label`, `name`, `icon` or `enableOnBackInvokedCallback`, which wrote the attribute twice instead of replacing Flet's value ([#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* Fix `flet build` failing with no explanation unless run with `-vv` when a step reported its error on stdout, such as a `SyntaxError` in an app file ([#7029](https://github.com/flet-dev/flet/issues/7029), [#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* Fix `flet build` hanging at "Packaging Python app..." on Windows when pip or another command writes more than about 1 KB of warnings or errors or waits for input, and failing when a command prints text that isn't UTF-8 ([#5013](https://github.com/flet-dev/flet/issues/5013), [#5507](https://github.com/flet-dev/flet/issues/5507), [#7031](https://github.com/flet-dev/flet/pull/7031)) by @ndonkoHenri.
* Fix `use_state()` and `use_ref()` type inference for callable initializers in mypy and ty ([#6960](https://github.com/flet-dev/flet/issues/6960), [#7014](https://github.com/flet-dev/flet/pull/7014), [#7023](https://github.com/flet-dev/flet/pull/7023)) by @mmporong.
* Fix `BottomAppBar` cutting its notch away from the floating action button when the bar has a left or top `margin`, including an animated one ([#6986](https://github.com/flet-dev/flet/issues/6986), [#7024](https://github.com/flet-dev/flet/pull/7024)) by @ndonkoHenri.
* Fix `Theme.bottom_appbar_theme` being ignored, so its `bgcolor`, `shape` and other settings never reached `BottomAppBar` ([#7024](https://github.com/flet-dev/flet/pull/7024)) by @ndonkoHenri.
* Fix `flet build` apps showing a blank page when the system suspended them while Python was starting, such as when iOS launches an app in the background for a notification action ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* Fix `flet build` naming a Linux app's icons `None.png` and leaving the iOS frameworks it builds from the app's packages under shared identifiers when no `bundle_id` is set ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* Fix `flet build` writing numbers in `[tool.flet.macos.entitlement]`, `[tool.flet.ios.info]` and `[tool.flet.macos.info]` as strings, producing invalid plists when keys or values contain `&` or `<`, and failing when a `pyproject.toml` value contains `{{` ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* Fix `FilePicker` dialogs failing with a timeout after being open for an hour ([#6999](https://github.com/flet-dev/flet/pull/6999)) by @ndonkoHenri.
* Fix `flet build` and `flet test` failing with "Invalid kernel binary format version" on every run in a project last built with a different Flutter version, such as after upgrading Flet ([#6993](https://github.com/flet-dev/flet/issues/6993), [#7039](https://github.com/flet-dev/flet/pull/7039)) by @ndonkoHenri.
* Fix `flet build` failing on every rebuild after one with changed build options, in apps with Flutter extensions ([#7010](https://github.com/flet-dev/flet/issues/7010), [#7012](https://github.com/flet-dev/flet/pull/7012)) by @ndonkoHenri.
* Fix `flet build` not reinstalling the app's packages after `requirements.txt` is edited or `build/site-packages` is deleted ([#6994](https://github.com/flet-dev/flet/issues/6994), [#6996](https://github.com/flet-dev/flet/pull/6996)) by @ndonkoHenri.
* Fix `flet test` failing when the app under test starts slowly, as on the first run after a build: the test now waits until the app finishes initializing its first page, and fails right away with the Python traceback when the app's Python program fails to start ([#6993](https://github.com/flet-dev/flet/issues/6993), [#6995](https://github.com/flet-dev/flet/pull/6995), [#7023](https://github.com/flet-dev/flet/pull/7023)) by @ndonkoHenri.
* Fix `use_effect()` cleanups being skipped: a cleanup returned by the setup was lost once the component re-rendered, only one ran when `cleanup=` was passed too, and `async` cleanups never ran when a dependency change re-ran the effect. A pending `async` setup is also cancelled on unmount ([#6963](https://github.com/flet-dev/flet/issues/6963), [#6983](https://github.com/flet-dev/flet/pull/6983), [#7005](https://github.com/flet-dev/flet/pull/7005)) by @mangod12.
* iOS apps built with `flet build ipa` no longer fail App Store Connect validation with ITMS-90683 (missing `NSPhotoLibraryUsageDescription` and `NSCameraUsageDescription` purpose strings): the `file_picker` plugin is updated to 13.x, which picks photos with the system photo picker and no longer links DKImagePickerController's camera and photo-library code. `device_info_plus`, `package_info_plus` and `share_plus` move to their next major versions with it (`win32` 6). `FilePicker.save_file()` on desktop now creates the chosen file (empty when no `src_bytes` are given) before returning its path by @FeodorFitsner.
* Fix `Tester.find_by_key()` not finding `Tab` and `PopupMenuItem` controls by their keys ([#6965](https://github.com/flet-dev/flet/issues/6965), [#6976](https://github.com/flet-dev/flet/pull/6976)) by @RezaShamsipour.
* Fix `GestureDetector.on_tap_move` not firing, while preserving tap accessibility and updates to `allowed_devices` ([#6961](https://github.com/flet-dev/flet/issues/6961), [#6982](https://github.com/flet-dev/flet/pull/6982)) by @inchang-ing.
* Honor an explicit platform `app.hide_window_on_start = false` when the global setting is `true`, in both the Dart bootstrap and Windows runner ([#6949](https://github.com/flet-dev/flet/issues/6949), [#6981](https://github.com/flet-dev/flet/pull/6981)) by @LaoChouPro.
* Honor an empty `[tool.flet.<platform>]` value for `artifact`, `org`, `bundle_id`, `icon_background` and `splash` settings in `flet build`, which now clears the global value for that platform instead of being ignored ([#6949](https://github.com/flet-dev/flet/issues/6949), [#7040](https://github.com/flet-dev/flet/pull/7040)) by @AbhayPhalswal.
* Fix a declarative component moved to a structurally different parent (for example a `Column` replaced by a `Row` when a responsive layout switches) being re-rendered as a fresh, never-mounted copy: its state was lost, its mount effects never ran and later state updates were ignored until a page reload, while the old copy stayed in the session index. A moved, already-mounted component now keeps its body ([#6970](https://github.com/flet-dev/flet/issues/6970)) by @FeodorFitsner.
* Fix a client method call (e.g. `FletApp.wait_idle()`) failing with "Concurrent modification during iteration" when the control's widget was rebuilt while the call was in progress by @FeodorFitsner.
* Fix an app freezing - no more events or updates processed - when a client method result (e.g. an embedded `FletApp`'s `wait_idle()`) arrived after its control had been removed: the session raised on it, which ended the connection's receive loop. The result now reaches its caller, and every transport (Pyodide, socket, FastAPI) logs a failing message and keeps receiving instead of stopping by @FeodorFitsner.
* Fix `Markdown` links always being blue and blockquotes light blue regardless of the theme: their defaults now come from the color scheme (`primary` for links, a surface container color for blockquotes) by @FeodorFitsner.
* Fix an embedded `FletApp` without its own `theme_mode` taking the host page's theme mode instead of following the system (now: its platform brightness) by @FeodorFitsner.
* Fix an embedded `FletApp` overwriting the host page's browser tab title on the web whenever the embedded app set `page.title`. An embedded app's title now only reaches the host, through `FletApp.on_title_change` by @FeodorFitsner.
* Fix the session crashing with "Control must be added to the page first" when the client sends an event (e.g. `size_change`) for a control that was just removed from the page; such events are now dropped by @FeodorFitsner.
* Fix `on_size_change` never reporting when Flutter reuses the widget for a different control at the same size (e.g. a new page swapped into the same slot) by @FeodorFitsner.
* Fix a control's subtree (e.g. an embedded `FletApp`, which restarted its app) being rebuilt from scratch when its `opacity` changed between `1.0` and another value, or a `Container`'s `ignore_interactions` was toggled: the wrapping widget was added and removed, changing the widget tree's shape. It is now always present by @FeodorFitsner.
* Fix `auto_scroll` losing the end when content at the end shrank (e.g. a placeholder replaced by something shorter): the position clamping up to the new end counted as the user scrolling up, so the view stopped following what was added next by @FeodorFitsner.
* Fix an embedded `FletApp` taking the keyboard focus away from the host app when it starts or restarts (e.g. out of a text field being typed in); it gets the focus when the user clicks or taps into it by @FeodorFitsner.
* Fix `InteractiveViewer` swallowing taps meant for its content when `pan_enabled` and `scale_enabled` are both off: it no longer installs gesture recognizers it can't use; programmatic zoom/pan still works by @FeodorFitsner.
* An embedded app (`FletApp`) no longer takes its host's Cupertino colors: `CupertinoFilledButton`, `CupertinoButton` and adaptive buttons on iOS/macOS painted with the host app's primary color instead of the embedded app's own. An embedded page now carries a Cupertino theme derived from its own Material theme, as a top-level app does; top-level apps are unchanged by @FeodorFitsner.
* `Button(adaptive=True)` on iOS/macOS now honors `bgcolor`, `color` and the padding of `style`: the Cupertino button it turns into ignored them and painted the theme's primary color by @FeodorFitsner.
* Fix `flet build`, `flet debug` and `flet test` failing for macOS and iOS on Xcode 27, which rejects deployment targets below macOS 12 and iOS 15 ([#6874](https://github.com/flet-dev/flet/issues/6874), [#6914](https://github.com/flet-dev/flet/pull/6914)) by @ndonkoHenri.
  **Compatibility:** Apps built with `flet build` and the macOS desktop client now require macOS 12 or later, and iOS apps require iOS 15 or later. Custom build templates keep building, because Flutter 3.47 raises the deployment targets during the build; apply the same `Podfile` and Xcode project changes to skip that step. See the [macOS 12 and iOS 15 minimum](/docs/updates/breaking-changes/v1-1-0/minimum-macos-12-ios-15) guide.
* Fix iOS apps made with `flet build` and Xcode 27 crashing at launch on iOS 27, which requires the UIScene lifecycle ([#7044](https://github.com/flet-dev/flet/pull/7044)) by @ndonkoHenri.
  **Compatibility:** Custom build templates need the same `AppDelegate.swift` and `Info.plist` changes.
* Fix Flet web apps using the `hash` route URL strategy returning `index.html` with a `200 OK` for unknown paths instead of a `404` ([#2796](https://github.com/flet-dev/flet/issues/2796), [#6954](https://github.com/flet-dev/flet/pull/6954)) by @ndonkoHenri.
* Fix `flet.fastapi.app()` and `ft.run(..., export_asgi_app=True)` failing every request with a `500` error when `route_url_strategy` or `web_renderer` is passed as a string, such as `"hash"` ([#6954](https://github.com/flet-dev/flet/pull/6954)) by @ndonkoHenri.
* Fix `page.login(redirect_to_page=True)` not returning to the page's route with the `hash` route URL strategy or under a `proxy_path` ([#6954](https://github.com/flet-dev/flet/pull/6954)) by @ndonkoHenri.
* flet-audio: Fix `Audio` failing to play when it is created without `src` and `src` is set later ([#6133](https://github.com/flet-dev/flet/issues/6133), [#6956](https://github.com/flet-dev/flet/pull/6956)) by @ndonkoHenri.
* flet-audio: Fix `Audio` ignoring `playback_rate` after `src` changes on web ([#6956](https://github.com/flet-dev/flet/pull/6956)) by @ndonkoHenri.
* flet-audio: Fix `Audio` with `autoplay` starting to play after `pause()` or `release()` when they are called while its source is loading ([#7043](https://github.com/flet-dev/flet/pull/7043)) by @ndonkoHenri.
* flet-audio-recorder: Fix `AudioRecorder.start_recording()` not recording to `output_path` on desktop, Android and iOS, where it returned `False`, failed, wrote no file, or recorded into the assets directory ([#5999](https://github.com/flet-dev/flet/issues/5999), [#6955](https://github.com/flet-dev/flet/pull/6955)) by @ndonkoHenri.
* Fix `flet build` ignoring the common `[tool.flet.deep_linking]` on Android and iOS: it's now the fallback when `[tool.flet.<platform>.deep_linking]` doesn't set a key, as documented ([#6951](https://github.com/flet-dev/flet/issues/6951)) by @FeodorFitsner.
* Fix setting `Window.skip_task_bar` to `True` not hiding the app from the taskbar on Windows ([#6302](https://github.com/flet-dev/flet/issues/6302), [#6946](https://github.com/flet-dev/flet/pull/6946)) by @ndonkoHenri.
* Fix the desktop window flashing endlessly after a `flet run` hot reload ([#6913](https://github.com/flet-dev/flet/issues/6913), [#6945](https://github.com/flet-dev/flet/pull/6945)) by @ndonkoHenri.
* Fix `flet run -r` restarting the app whenever it writes to its working directory or temp directory, which also left `flet run -r --web` pages blank ([#6944](https://github.com/flet-dev/flet/pull/6944)) by @ndonkoHenri.
* Fix `flet run --ignore-dirs` not ignoring directories on Linux when the project is opened through a symlink ([#6944](https://github.com/flet-dev/flet/pull/6944)) by @ndonkoHenri.
* Fix the loading logo of web apps served by `flet run --web` or `flet publish` showing off-center after reloading the page in a mobile browser ([#6051](https://github.com/flet-dev/flet/issues/6051), [#6943](https://github.com/flet-dev/flet/pull/6943)) by @ndonkoHenri.
* Fix `page.query` being empty in `main()` when the app is opened with a query string, e.g. `/?name=Joe`, and percent-encoded values such as `%26` being decoded twice ([#5898](https://github.com/flet-dev/flet/issues/5898), [#6942](https://github.com/flet-dev/flet/pull/6942)) by @ndonkoHenri.
* Fix `TemplateRoute.match()` failing to match a route with a query string or fragment, e.g. `/store?ref=ad` against `/store`, or capturing them in the last parameter ([#5898](https://github.com/flet-dev/flet/issues/5898), [#6942](https://github.com/flet-dev/flet/pull/6942)) by @ndonkoHenri.
* Fix `flet run` ignoring the `FLET_ASSETS_DIR` environment variable and the app's own `ft.run(assets_dir=...)` ([#5631](https://github.com/flet-dev/flet/issues/5631), [#6935](https://github.com/flet-dev/flet/pull/6935)) by @ndonkoHenri.
* Fix `requests.Session` ignoring its `verify` setting in apps built with `flet build` ([#5695](https://github.com/flet-dev/flet/issues/5695), [#6936](https://github.com/flet-dev/flet/pull/6936)) by @ndonkoHenri.
* Fix `ProgressBar.semantics_value` and `ProgressRing.semantics_value` being read with a trailing ".0" by screen readers; they now take strings, such as `"60%"` or `"Step 3 of 5"` ([#7013](https://github.com/flet-dev/flet/pull/7013)) by @ndonkoHenri.

### Documentation

* Group the Reference > Controls section of the docs into Core, Material, Cupertino, Shadcn and Extensions ([#6918](https://github.com/flet-dev/flet/pull/6918)) by @InesaFitsner.
* Document reading query string parameters with `page.query` in the [Navigation and Routing](/docs/cookbook/navigation-and-routing#query-strings) guide, and add a `QueryString` reference page ([#5898](https://github.com/flet-dev/flet/issues/5898), [#6942](https://github.com/flet-dev/flet/pull/6942)) by @ndonkoHenri.
* Add a Distributing section to the Windows publishing guide: an Inno Setup installer script, a zip archive, code signing, and building the installer in GitHub Actions ([#6957](https://github.com/flet-dev/flet/pull/6957)) by @ndonkoHenri.
* Add a Microsoft Store section to the Windows publishing guide: packaging the app as an MSIX, testing it locally and with the Windows App Certification Kit, and submitting it through Partner Center ([#6968](https://github.com/flet-dev/flet/pull/6968)) by @ndonkoHenri.

## 1.0.5

### Bug fixes

* Fix `flet run --web` and other Flet web apps failing to start with FastAPI 0.145 or later, which removed the `openapi_prefix` argument ([#6984](https://github.com/flet-dev/flet/issues/6984), [#6988](https://github.com/flet-dev/flet/pull/6988)) by @FeodorFitsner.

## 1.0.4

### Improvements

* Add `--pwa-short-name` and `[tool.flet.web].pwa_short_name` to `flet build web` to set the `short_name` of the web app manifest: the label shown under the app icon when the PWA is installed, e.g. on the iOS Home Screen. It defaults to the product name ([#6911](https://github.com/flet-dev/flet/pull/6911)) by @FeodorFitsner.
* Warn when a desktop app uses an extension the prebuilt desktop client doesn't include, such as Audio or Video with the light Linux client, instead of only showing unknown controls ([#6121](https://github.com/flet-dev/flet/issues/6121), [#6265](https://github.com/flet-dev/flet/issues/6265), [#7030](https://github.com/flet-dev/flet/pull/7030)) by @ndonkoHenri.
* Show which packages to install when the Linux desktop client can't start because a shared library such as `libmpv.so.2` can't be loaded ([#2823](https://github.com/flet-dev/flet/issues/2823), [#7030](https://github.com/flet-dev/flet/pull/7030)) by @ndonkoHenri.

### Bug fixes

* Fix a web app built with `flet build web` getting its project name, e.g. `my_app`, as its label when installed as a PWA on iOS instead of its product name. The manifest's `short_name`, which iOS shows on the Home Screen, was set to the project name; it now defaults to the product name, like the page title. Product names containing quotes no longer break `manifest.json` ([#6911](https://github.com/flet-dev/flet/pull/6911)) by @FeodorFitsner.
* Fix `flet build`, `flet test` and `flet debug` failing on new projects with a `jni_flutter` "Constant evaluation error" ([#6919](https://github.com/flet-dev/flet/issues/6919), [#6920](https://github.com/flet-dev/flet/pull/6920)) by @ndonkoHenri.
* Fix `flet build windows` on Windows on ARM with an ARM64 Flutter SDK on `PATH` reporting success without copying the app to `build/windows`, and building an ARM64 app that can't load Flet's x64 Python runtime ([#6926](https://github.com/flet-dev/flet/pull/6926)) by @ndonkoHenri.
* Fix a transparent window rendering as a solid black box on Linux ([#1504](https://github.com/flet-dev/flet/issues/1504), [#6923](https://github.com/flet-dev/flet/pull/6923)) by @ndonkoHenri.
* Fix `pip install "flet[all]"` failing without a C++ compiler on Windows on ARM: `flet-web` no longer installs `uvicorn[standard]` there, whose `httptools` has no wheels for it ([#6927](https://github.com/flet-dev/flet/pull/6927)) by @ndonkoHenri.
* Fix `flet run` crashing with `inotify watch limit reached` on Linux; it now warns that the app won't reload on changes and runs it anyway ([#6711](https://github.com/flet-dev/flet/issues/6711), [#6924](https://github.com/flet-dev/flet/pull/6924)) by @ndonkoHenri.
* Fix Flet apps on Windows turning off HDR, or dimming and blanking external monitors, while running; the unused desktop plugins of `screen_brightness` are no longer bundled ([#6629](https://github.com/flet-dev/flet/issues/6629), [#6493](https://github.com/flet-dev/flet/issues/6493), [#6925](https://github.com/flet-dev/flet/pull/6925)) by @ndonkoHenri.

## 1.0.3

### Improvements

* Add `FletApp.wait_idle(idle_ms, timeout_ms)`: a host app can wait until an embedded app has rendered its UI and gone quiet - for example before taking a screenshot of it or reading its output after a restart. It returns `idle`, `error` (the app failed to start or crashed) or `timeout`, and costs nothing unless a call is pending ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Add `TextField.on_paste_files`: pasted files (a screenshot, an image copied from a web page, files copied in the OS file manager) arrive as `name`, `mime_type` and `bytes`, e.g. to attach them to a chat message. On the web it uses the browser's paste event, so it works in every browser, Safari included, with no clipboard permission prompt; on desktop, `Ctrl`/`Cmd`+`V` reports a clipboard image ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.

### Bug fixes

* Fix `Dropdown.expanded_insets` having no effect when `expand` is set ([#6895](https://github.com/flet-dev/flet/issues/6895), [#6896](https://github.com/flet-dev/flet/pull/6896)) by @xsalaices.
* Fix `Tabs` ignoring a new `selected_index` set together with a new `length` - e.g. inserting a tab before the selected one and moving `selected_index` to follow it selected the inserted tab instead ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Fix controls losing their state (a `TextField` its focus and cursor, a list its scroll position) when a sibling before them in a `Column`, `Row` or other multi-child control became visible or hidden: children were matched by position, so the shift rebuilt them. Children are now matched by control id ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Fix `FilePicker.upload()` with several files uploading the wrong file to each URL: after the first upload, each file's `id` pointed at the next picked file, so a file's bytes went to another file's URL and the last file never uploaded (its caller waited forever). Picked files now keep their `id` across `upload()` calls, and files that can't be found report an upload error ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Fix `FletApp.on_error` not firing when the embedded app crashes in `main()` or in an event handler - the error only showed inside the embedded app. The host is now notified, as `on_error` documents ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.

## 1.0.2

### Improvements

* Update serious_python to `5.0.0`. `flet build` now passes each exclude path and cleanup glob to it as a separate option, so paths containing commas are excluded correctly and brace globs such as `**/{tests,docs}` in a `cleanup.app_files` or `cleanup.package_files` list work ([serious-python#253](https://github.com/flet-dev/serious-python/pull/253), [#6890](https://github.com/flet-dev/flet/pull/6890)) by @FeodorFitsner.
* Add `identifier` to `Semantics` so native accessibility tools and widget tests can match a stable ID (Android `resource-id`, iOS `accessibilityIdentifier`, web `flt-semantics-identifier`) instead of visible labels, plus `Tester.find_by_semantics_identifier()` ([#6832](https://github.com/flet-dev/flet/pull/6832)) by @mccre110.
* `flet run` and `ft.run()` now print a warning with the desktop client's path when they use one from a previous `flet build` in `build/<platform>`, so an outdated client that lacks an extension is easy to spot ([#6821](https://github.com/flet-dev/flet/issues/6821), [#6887](https://github.com/flet-dev/flet/pull/6887)) by @ndonkoHenri.
* `flet build` and `flet debug` pass the arguments that follow a `--` separator to Flutter, e.g. `flet build apk -- --obfuscate --split-debug-info=build/symbols`, as an alternative to repeating `--flutter-build-args` ([#6879](https://github.com/flet-dev/flet/pull/6879)) by @ndonkoHenri.
* `flet pack` passes the arguments that follow a `--` separator to PyInstaller, e.g. `flet pack main.py -- --clean`, as an alternative to repeating `--pyinstaller-build-args` ([#6879](https://github.com/flet-dev/flet/pull/6879)) by @ndonkoHenri.
* `flet test` passes the arguments that follow a `--` separator to pytest, e.g. `flet test -k screenshot -- -x --maxfail=1` ([#6879](https://github.com/flet-dev/flet/pull/6879)) by @ndonkoHenri.

### Bug fixes

* Fix the Android SDK auto-installation failing on Windows ([#6522](https://github.com/flet-dev/flet/issues/6522), [#6892](https://github.com/flet-dev/flet/pull/6892)) by @ndonkoHenri.
* Fix `InteractiveViewer` failing to render when `alignment` is set ([#6744](https://github.com/flet-dev/flet/issues/6744), [#6887](https://github.com/flet-dev/flet/pull/6887)) by @ndonkoHenri.
* flet-charts: Fix `ScatterChart` failing to render when a `ScatterChartSpot` has `x_error` or `y_error` set. Error ranges are now set with the new `ChartErrorRange` type and drawn as error bars in the color of their spot ([#6885](https://github.com/flet-dev/flet/pull/6885)) by @ndonkoHenri.
* Fix iOS apps that use `sqlite3` stopping with `Assertion failed: (0), function isBulkReadStatement` when run from Xcode on iOS 18 and later, by turning off Xcode's Thread Performance Checker in the scheme generated by `flet build` ([#5480](https://github.com/flet-dev/flet/issues/5480), [#6882](https://github.com/flet-dev/flet/pull/6882)) by @ndonkoHenri.
* Fix `Button(icon=...)` and other material buttons rendering an error box when `content` is not set. Icon-only buttons now render the icon centered ([#6886](https://github.com/flet-dev/flet/issues/6886), [#6889](https://github.com/flet-dev/flet/pull/6889)) by @FeodorFitsner.
* Fix `flet debug`, `flet build`, `flet test`, `flet emulators` and `flet run` rejecting a positional argument typed after an option on Python 3.10, 3.11, 3.12.0-3.12.6 and 3.13.0 - `flet debug ios --device-id X my_app` failed with `unrecognized arguments: my_app` - by backporting the upstream `argparse` fix (CPython gh-59317). Also, an app path pointing to a file such as `main.py` is now rejected with a clear error instead of crashing on `main.py/build`, and a bad app path fails before the Flutter toolchain is set up ([#6840](https://github.com/flet-dev/flet/issues/6840), [#6875](https://github.com/flet-dev/flet/pull/6875)) by @ndonkoHenri.
* Fix `--android-extract-packages` keeping only the values of its last occurrence when repeated. Like the other list options of `flet build`, repeating it now adds to the list ([#6875](https://github.com/flet-dev/flet/pull/6875)) by @ndonkoHenri.
* Fix `--flutter-build-args` handing a value that starts with `-` to Flet instead of Flutter - `--flutter-build-args --verbose` turned on Flet's own verbose output - and overriding `build_args` from `pyproject.toml` with an empty list. Such an occurrence now fails with a hint to attach the value using `=`, e.g. `--flutter-build-args=--obfuscate` ([#6879](https://github.com/flet-dev/flet/pull/6879)) by @ndonkoHenri.
* Fix `--pyinstaller-build-args` handing a value that starts with `-` to Flet instead of PyInstaller - `--pyinstaller-build-args -y` turned on Flet's own `-y` - or rejecting it as unrecognized. Such an occurrence now fails with a hint to attach the value using `=` or to pass it after `--` ([#6879](https://github.com/flet-dev/flet/pull/6879)) by @ndonkoHenri.
* Fix `flet build` packaging virtual environments, `.git`, `.flet` and other development files into the app. Hidden entries in the app root (a leading `.`, or the hidden attribute on Windows), virtual environments detected by `pyvenv.cfg`, and `__pycache__` directories are now excluded by default, and the build prints what was excluded ([#6839](https://github.com/flet-dev/flet/issues/6839), [#6890](https://github.com/flet-dev/flet/pull/6890)) by @FeodorFitsner.

  **Compatibility:** `.env` and other dot-prefixed files in the app root are no longer packaged. Keep them with `--include .env` or `include = [".env"]` under `[tool.flet.app]`, or turn default exclusions off with `--no-default-excludes` / `default_excludes = false`. Apps built with earlier versions may already contain `.venv` or `.flet`.
* Fix an empty list or table under `[tool.flet.<PLATFORM>]` falling back to the global `[tool.flet]` value. `app.exclude`, `source_packages`, `dev_packages`, `target_arch`, `extract_packages`, `cleanup.app_files`, `cleanup.package_files` and `flutter.build_args` now treat `[]` or `{}` in a platform section as "none for this platform" ([#6890](https://github.com/flet-dev/flet/pull/6890)) by @FeodorFitsner.

### Other changes

* Simplify HTTP request handling in `AuthorizationService` and `GitHubOAuthProvider` using HTTPX client methods and built-in JSON parsing ([#6870](https://github.com/flet-dev/flet/pull/6870)) by @osamalzabidi.

## 1.0.1

### Improvements

* Update python-build to `20260921` and serious_python to `4.7.1`, bringing Pyodide `0.27.8`, `0.29.5`, and `314.0.7` for Python 3.12, 3.13, and 3.14, respectively. CPython versions and wheel platform tags are unchanged ([python-build#42](https://github.com/flet-dev/python-build/pull/42), [serious-python#249](https://github.com/flet-dev/serious-python/pull/249)) by @FeodorFitsner.

### Bug fixes

* Fix macOS crashes during native scientific imports and NumPy operations by increasing the embedded Python worker stack to at least 8 MiB, via serious_python `4.7.1` and dart_bridge `1.10.0` ([serious-python#85](https://github.com/flet-dev/serious-python/issues/85), [dart-bridge#21](https://github.com/flet-dev/dart-bridge/pull/21)) by @AeneasTews.
* Fix service properties and event handlers set in `init()` after `super().init()` being omitted from registration. Services now register after `init()` returns, so handlers are available for events raised during client initialization. Failed registrations also no longer leave invalid entries that break later registrations ([#6736](https://github.com/flet-dev/flet/discussions/6736), [#6858](https://github.com/flet-dev/flet/pull/6858)) by @ndonkoHenri.

  **Compatibility:** `init()` overrides now register even without calling `super().init()`. Use `ft.context.page` inside `init()`; `self.page` and `self.update()` are only available after attachment. Fields set in `init()` now participate in serialization, so keep Python-only state in undeclared attributes or fields with `metadata={"skip": True}`.
* Fix `ListTile` layout and click events inside a `Row` with unbounded width ([#6854](https://github.com/flet-dev/flet/issues/6854), [#6861](https://github.com/flet-dev/flet/pull/6861)) by @FeodorFitsner.
* Fix child components losing click events when passed as control arguments to a component that re-renders ([#6857](https://github.com/flet-dev/flet/issues/6857), [#6859](https://github.com/flet-dev/flet/pull/6859)) by @FeodorFitsner.
* Fix `RawImage.render()` stalling until the acknowledgement timeout in packaged Windows apps by waking the Python event loop when frame acknowledgements arrive ([#6847](https://github.com/flet-dev/flet/issues/6847), [#6860](https://github.com/flet-dev/flet/pull/6860)) by @FeodorFitsner.

## 1.0.0

### New features

* **Client actions: an `action` property that performs gesture-gated work without a round trip to Python.** Browsers only let a page open a file picker, write to the clipboard, show a share sheet or open a new tab while they are still handling the user's click or key press. Sending that click to your Python code and acting on the reply takes longer than the permission lasts, so on iOS Safari those operations were silently ignored while Android and desktop browsers let them through - which made a browser rule look like a Flet bug. `Button`, `Container`, `IconButton`, `ListTile`, `CupertinoButton`, `CupertinoListTile`, `FloatingActionButton`, `OutlinedButton`, `TextButton` and `TextSpan` now accept `action` - a single `ClientAction` or a list of them - which the client performs inside the original gesture, before your `on_click` handler is even notified: `ft.Button("Open", action=ft.OpenUrl("https://flet.dev", target=ft.UrlTarget.BLANK))`. Because an action runs before your code sees the click, its arguments have to be known in advance; to act on a value computed at click time, set it on the control ahead of the click. `url` is unchanged and keeps working exactly as before by @FeodorFitsner.
* **App icon and desktop integration for `flet build linux`.** Linux was the one platform `flet build` shipped without an icon — `flutter_launcher_icons` has no Linux generator, so `assets/icon.png` was silently ignored and built apps ran with a generic icon. The resolved icon (`icon_linux.png`, falling back to `icon.png` or the default Flet icon) is now bundled as `data/app_icon.png` and set as the window icon on startup, which taskbars and window switchers pick up on X11 and XWayland. Because Wayland has no window-icon protocol — desktops resolve icons from an installed desktop entry matching the app id — the bundle also ships a ready-to-install freedesktop tree: `share/applications/<bundle_id>.desktop` (name from `--product`, comment from `--description`, `StartupWMClass` set) plus the icon at `share/icons/hicolor/<size>/apps/<bundle_id>.png`. The entry's application categories default to `Utility` and are configurable with `--linux-categories` or `[tool.flet.linux].categories`, and the runner now sets its program name to the bundle ID (matching upstream Flutter's runner template) so the running app maps to that entry on both Wayland and X11. See the new [App icon](https://flet.dev/docs/publish/linux#app-icon) docs ([#2269](https://github.com/flet-dev/flet/issues/2269), [#6799](https://github.com/flet-dev/flet/pull/6799)) by @ndonkoHenri.
* **macOS code signing, notarization, and Mac App Store builds in `flet build macos`.** Select a distribution lane with `--macos-distribution` (or `[tool.flet.macos.signing].distribution`): `developer-id` signs every bundled binary with your Developer ID certificate — hardened runtime, entitlements, secure timestamp — then notarizes and staples the app for direct distribution, while `app-store` produces a sandboxed app with your provisioning profile embedded, packaged into an installer-signed `.pkg` ready for App Store Connect and TestFlight. Signing identities are auto-discovered from the keychain when not explicitly configured (via CLI options, `pyproject.toml` — including per-lane `[tool.flet.macos.signing.<lane>]` subtables — or environment variables), and the whole configuration is validated before the build starts, so a typo'd identity, expired certificate, or missing store prerequisite fails in seconds instead of after the full build. See the new [Code signing](https://flet.dev/docs/publish/macos#code-signing), [Notarization](https://flet.dev/docs/publish/macos#notarization), and [Mac App Store](https://flet.dev/docs/publish/macos#mac-app-store) docs ([#2347](https://github.com/flet-dev/flet/issues/2347), [#4543](https://github.com/flet-dev/flet/issues/4543), [#6702](https://github.com/flet-dev/flet/pull/6702)) by @ndonkoHenri.
* Add `flet-local-auth` extension with a `LocalAuthentication` service for on-device biometric and credential authentication on Android, iOS, macOS, and Windows via the [`local_auth`](https://pub.dev/packages/local_auth) Flutter plugin. Linux and Web are not supported ([#3192](https://github.com/flet-dev/flet/issues/3192), [#6823](https://github.com/flet-dev/flet/pull/6823)).

### Improvements

* **Built apps no longer segfault on exit, and now terminate immediately without running process teardown.** An app whose Python code was still running when the process ended could crash with `EXC_BAD_ACCESS` - reported by the OS as an application crash even though the app had finished its work. Your Python code runs on its own thread alongside Flutter, and a normal process exit runs `__cxa_finalize` (`DLL_PROCESS_DETACH` on Windows), destroying the C++ statics inside every loaded C extension module while that thread is still executing inside one of them; the reported case died in `matplotlib`'s `ft2font` looking up a pybind11 type-caster map that had just been destructed, but `numpy`, `Pillow` and Flutter's own Skia statics are torn down by the same pass. **Both** exit paths were affected: closing the window on desktop, and `sys.exit()` on every native platform - the latter is the worse of the two, because Flet's `sys.exit` posts the exit code to the Dart side and *returns*, so the interpreter is still fully alive (running on into `Py_Finalize()`) when Dart tears the process down. The desktop runners now `_exit` (`TerminateProcess` on Windows, since `_exit`/`ExitProcess` still run `DLL_PROCESS_DETACH` and would not help), and the `sys.exit` path routes through a new `serious_python_hard_exit` in `dart_bridge` 1.9.0, reached via `serious_python` 4.7.0 with the bundled python-build snapshot re-pinned to [20260908](https://github.com/flet-dev/python-build/releases/tag/20260908) (no CPython or Pyodide versions change). Exit codes are preserved. The trade-off is now a documented contract: **Python `atexit` handlers, `__del__` finalizers and unflushed buffered writes are not guaranteed to run on exit** - persist what matters before exiting rather than relying on shutdown cleanup. `SharedPreferences` writes are unaffected and were verified to survive both paths. See [How a built app terminates](https://flet.dev/docs/publish#how-a-built-app-terminates) by @FeodorFitsner.
* `flet run -v` now turns on the framework's own logging, and `-vv` raises it to debug. The flag was accepted and documented as "enable verbose output", but nothing mapped it to a log level, so every `logger.info` in Flet's web transport — web root, assets directory, session and upload activity — was unreachable and the command printed nothing at all. `flet run` passes the level to the app through the new [`FLET_LOG_LEVEL`](https://flet.dev/docs/reference/environment-variables#flet_log_level) variable; an app that configures logging itself keeps the setup it chose. The web root now also names `FLET_WEB_PATH` when that is where it came from, matching what the desktop client already reports for `FLET_VIEW_PATH`. `flet run` itself now configures logging too, not just the app it starts, so the desktop client resolution — which of `build/<platform>`, `FLET_VIEW_PATH` or the cached client won — is visible as well ([#6835](https://github.com/flet-dev/flet/pull/6835)) by @ndonkoHenri.
* `FLET_WEB_PATH` now works with a `flet build web` output, so an app with third-party extensions can be served by `flet run --web` and `ft.run(export_asgi_app=True)`. Those commands serve the prebuilt web client shipped in the `flet-web` package, whose extension list is fixed when Flet is released — so a third-party control renders as `Unknown control: <Type>` there, however the app was built. Pointing `FLET_WEB_PATH` at a built client should have solved that, but a built page bakes `flet.pyodide = true` into its config and carried no injection point, so it kept trying to start Python in the browser and never connected. The build template now carries the injection marker, and the runtime config states the mode explicitly instead of relying on the page's own default — mirroring `flet run` on desktop, which already prefers a client from a previous `flet build` ([#6835](https://github.com/flet-dev/flet/pull/6835)) by @ndonkoHenri.
* Bulk byte traffic from a web app's `DataChannel`s is no longer structured-cloned on its way to the Python worker. The Dart side has always built a `postMessage` transfer list from the packet's own buffer, but the JavaScript `jsSend` it calls accepted only two parameters, so the third was dropped and every frame was copied. `jsSend` now takes the transfer list and hands it to `postMessage`, making the hand-off zero-copy as intended; each packet is freshly allocated per send and never read back, so detaching the buffer is safe ([#6829](https://github.com/flet-dev/flet/pull/6829)) by @ndonkoHenri.
* `flet build web` no longer compiles and ships a dart2wasm build that the page can never load. Flutter emits that output for the `skwasm` renderer only, while the generated `flutter_bootstrap.js` pins `flutterConfig.renderer` to whatever `web_renderer` resolved to — so under the default `canvaskit` the loader skipped it on every page load, leaving `main.dart.wasm` and `main.dart.mjs` (~7.3 MB) in the output as files nothing requests. `--wasm` is now passed only when the resolved renderer is `auto` or `skwasm`, the two cases where the loader can actually select it; `--no-wasm` and `[tool.flet.web] wasm = false` are unchanged ([#6828](https://github.com/flet-dev/flet/pull/6828)) by @ndonkoHenri.
* **The Flet web client now shows a static loading logo instead of the breathing and zoom animation.** Dynamic websites can still replace it by supplying `icons/loading-animation.png` in the assets directory. The logo disappears on Flutter's first frame; `[tool.flet.boot_screen]` configures the subsequent startup screen ([#6824](https://github.com/flet-dev/flet/pull/6824)) by @FeodorFitsner.
* `flet run --web` no longer logs `assets_dir does not exist: ...` for an app that simply has no assets directory. `assets_dir` defaults to `"assets"` whether or not the app has one, so the resolved path was handed downstream regardless — the desktop view ignored it silently while the web server complained, which is why the same app warned only with `--web`, about a directory the user never asked for. A resolved path that does not exist is now dropped at the source, making both views behave the same. A path set explicitly through `FLET_ASSETS_DIR`, or passed straight to `FletStaticFiles` when mounting on FastAPI, is always deliberate and still reports a missing directory by @FeodorFitsner.
* **New Flet logo, and a fix for Android launcher icons that were silently being clipped.** Every icon in the repo is now derived from a single master by a committed generator (`.github/scripts/generate_brand_assets.py`) instead of being maintained by hand across three pipelines. That surfaced a real defect in what `flet build` shipped: the default `icon.png` framed the mark at 72.9% of the canvas, outside the 66.7% that Android guarantees is visible in an adaptive icon's foreground layer — so **every `flet build apk` produced a launcher icon cropped under circular masks**, and the Android 12 splash, which clips to a circle of the same ratio, lost its edges too. The default is now framed at 60% and both render whole. Two knock-on changes worth knowing about: `flet create` no longer ships `assets/splash_android.png`, because `icon.png` now fits the splash circle on its own and the extra file silently won the fallback chain — replacing only `icon.png` gave you your own launcher icon but kept the Flet logo on the splash; and the default PWA `theme_color` moved from `#0175C2` (Flutter's stock blue, which matched no Flet brand colour) to `#FF005F`, still overridable with `--pwa-theme-color` or `[tool.flet.web].pwa_theme_color` ([#6816](https://github.com/flet-dev/flet/pull/6816)) by @FeodorFitsner.
* **`flet build` generates app icons and splash screens itself, replacing `flutter_launcher_icons` and `flutter_native_splash`.** Both Dart tools are gone from generated projects, along with the two `pubspec.yaml` config blocks that fed them; generation now runs through a new **`flet-platform-assets`** package (Pillow only, no other dependencies), and everything whose content is fixed at render time ships as a template file so the generator writes only pixels. This fixes a splash that was **already broken**, not just a quality gap: cookiecutter re-renders the project with `overwrite_if_exists=True` *after* the Dart tools run, restoring every file the template ships, while the change-detection stamp still recorded the earlier run — so generation was skipped on every later build and the reverted files stayed reverted. The result was that `LaunchImage{,@2x,@3x}.png` stayed 1x1 placeholders and `Contents.json` stayed light-only (the correctly generated `LaunchImageDark*` files were left orphaned, referenced by nothing), and `launch_background.xml` stayed stock white — so **iOS showed no launch image at all and Android below 12 showed a plain white screen**; only Android 12+ worked, because `values-v31/styles.xml` happens to be the one file the template does not ship. Alongside the fix, several long-standing output defects go away: `web/favicon.png` is 32x32 instead of a hardcoded 16x16; macOS icons get Apple's inset squircle and drop shadow instead of a plain full-bleed resize; maskable web icons are opaque and actually differ from the normal ones instead of being byte-identical copies; the Windows `.ico` carries 16/32/48/256 instead of a single 256 entry; `apple-touch-icon-192.png` is generated at last, though `index.html` has always linked to it; the Android 12 splash icon is fitted to the circle the platform crops it to, on the canvas the platform specifies, instead of being passed through for the user to pad by hand; web splash images are always `.png`, so a `.webp` source no longer produces a `<picture>` srcset pointing at files that were never written; and every downscale is done with premultiplied alpha, which removes the dark halo that any logo with soft transparent edges used to pick up. Splash bitmap sizes are unchanged and asserted against a real `flutter_native_splash` build, so existing apps keep the on-screen size they have today by @FeodorFitsner.
* **`flet create` now ships a full-bleed `assets/icon.png`, and `flet build linux` gets the default icon it was missing.** The template icon framed the mark at 60% of its canvas, which spent about 40% of every favicon, Windows `.ico` entry and Linux icon on empty space — those three surfaces apply no mask at all. It is now edge-to-edge, and `flet build` computes the margin iOS, macOS and Android need, so a new app's favicon fills its 32 pixels instead of two thirds of them. The build template also ships a Linux icon theme for the first time: an app that supplies no icon of its own already fell back to the Flet logo on iOS, macOS, Windows, web and Android, but produced a Linux bundle with no icon at all. The Flet client's own Linux icons are framed tight for the same reason by @FeodorFitsner.
* **One `assets/icon.png` now works everywhere: Flet computes each platform's margin instead of asking you to pick one.** No single framing can satisfy every platform - web, Windows and Linux apply no mask and want the artwork edge to edge, while iOS, macOS and Android each mask the edges away and need margin - so an icon padded to survive Android wasted about 40% of every favicon, and a full-bleed one lost 24% of itself to Android's circular mask. Supply a full-bleed `icon.png` and it is used as-is on the unmasked platforms, then shrunk to suit each of the other three: 60% of the canvas for iOS, 68% for macOS (which Flet then insets into the squircle tile, landing at 55%), and for Android to 85% of the launcher's mask radius, measured radially because a circle clips artwork that passes an axis test. The web needs all three cases at once, so its maskable icons are framed to the safe zone the spec defines — a circle 80% of the icon's width — and `apple-touch-icon`, which becomes an iOS home-screen icon, is framed exactly like the native one, while the favicon and the plain `Icon-*.png` keep every pixel because nothing masks them. Framing only ever shrinks, so an icon you already padded is untouched, and it is skipped entirely for an opaque source, which is a finished icon rather than a glyph on a canvas and would otherwise be ringed with background colour. Supplying `icon_ios.png`, `icon_macos.png` or `icon_android.png` opts that platform out completely and uses your file exactly as given. `flet build` also warns when a source is smaller than the largest icon it is about to make — 1024px for iOS and macOS, less elsewhere — since anything below that is enlarged and looks soft, most visibly in an App Store listing by @FeodorFitsner.
* **An installed PWA's launch background now follows your splash colour.** `[tool.flet.web] pwa_background_color` falls through to `[tool.flet.splash] color` instead of defaulting to white on its own. A browser paints the in-page splash from the page, but an installed PWA paints its launch screen from `manifest.json`, so the two were driven by different keys — colouring your splash left a white flash in front of it on the home screen by @FeodorFitsner.
* **`[tool.flet] icon_background` sets the colour behind your icon wherever transparency cannot survive.** `assets/icon.png` is meant to be transparent, but three surfaces reject an alpha channel: iOS, because the App Store checks for one; the macOS tile, which has to be opaque to read as a tile at all; and the maskable web icons, which render with black corners on some Android launchers otherwise. All three were hardcoded to white while Android's equivalent (`adaptive_icon_background`) was configurable, so an app with a dark brand had no way to avoid a white square on Apple platforms. The new key resolves platform-specific over global — `[tool.flet.macos] icon_background` overrides `[tool.flet] icon_background` — matching how the splash colours already resolve, and defaults to white so nothing changes for anyone who does not set it. Android's adaptive-icon background falls through to it as well, so one colour covers every platform; `[tool.flet.android] adaptive_icon_background` still overrides it. An unparsable colour warns and falls back rather than failing the build by @FeodorFitsner.
* **`flet build linux` ships a proper icon theme, and `flet run` on Linux finally has a window icon.** `flutter_launcher_icons` never had a Linux generator — [requested since 2022](https://github.com/fluttercommunity/flutter_launcher_icons/issues/666) — so `flet build linux` installed a single file, often a 1024px image, into `hicolor/256x256/`; a directory that claims one size while holding another is rescaled wrongly by the icon cache, and every small panel size was downscaled from it on the fly. Each of the eight hicolor sizes is now rendered at the size its directory declares. Separately, the Flet client itself (`flet run`) shipped no Linux icon at all and its runner had no icon reference, so it has always shown a generic placeholder; it now carries the same generated icon set and sets its program name to the application id, so desktop environments map the running app to its desktop entry by @FeodorFitsner.
* `FilePicker` gained an `on_result` event, called when files are selected through a `PickFiles` action. A `PickFiles` action opens the dialog on the client before your code sees the click, so the selection cannot be returned to the caller the way `pick_files()` returns it - it arrives here instead. The picked files stay associated with the `FilePicker`, so they can be passed straight to `upload()` by @FeodorFitsner.
* `flet build ipa` now validates the configured provisioning profile before the build starts, instead of letting Xcode fail at the signing step minutes later with "No profile for team 'X' matching 'Y' found" — a message that cannot say what *is* installed. The profile is resolved the same way Xcode's `PROVISIONING_PROFILE_SPECIFIER` does (by name **or** UUID, across both directories Xcode reads), and is additionally checked for expiry, team match, and bundle-id coverage. A name that matches nothing now fails in seconds, listing the installed profiles with their teams and UUIDs so a typo — or a profile that was downloaded but never installed — is immediately obvious ([#5100](https://github.com/flet-dev/flet/issues/5100), [#6796](https://github.com/flet-dev/flet/pull/6796)) by @ndonkoHenri.
* `flet build ipa` now reports the artifact it actually produced. An unsigned build yields only an `.xcarchive`, yet the command announced "Successfully built your .ipa bundle" and pointed at an output directory holding no `.ipa`; it now names the `.xcarchive` and explains that Xcode exports an `.ipa` only for a signed app. A failed export is also caught properly: `flutter build ipa` exits 0 when Xcode's export step fails, and the existing check for it inspected captured output — which is empty whenever `-v` is used, so verbose builds reported the failure as success. The check now looks for the `.ipa` itself ([#6796](https://github.com/flet-dev/flet/pull/6796)) by @ndonkoHenri.
* Web builds and `flet publish` now read the `FLET_WEB_RENDERER`, `FLET_WEB_ROUTE_URL_STRATEGY`, and `FLET_WEB_NO_CDN` environment variables as fallbacks behind the CLI options and `[tool.flet.web]` pyproject keys, matching the `[env: ...]` notation the options already advertised ([#6702](https://github.com/flet-dev/flet/pull/6702)) by @ndonkoHenri.
* `flet build web` and `flet publish` no longer bundle CanvasKit and Pyodide when CDN mode is on (the default), taking a minimal web build from **71 MB to 19 MB**. In CDN mode Flutter loads CanvasKit from `gstatic.com` and Flet points `pyodideUrl` at jsdelivr, so both copies were dead weight the browser never requested — yet `flutter build web` always emits `canvaskit/` (~37 MB), and `ensure_pyodide()` ran unconditionally in both commands, downloading and copying a further ~15 MB. Neither is fetched, so nothing about how a CDN-mode app loads changes; verified with a network log showing the built app pulling `chromium/canvaskit.{js,wasm}` from gstatic and the full Pyodide runtime from jsdelivr, with no request to a local `canvaskit/` or `pyodide/` path. `--no-cdn` (or `[tool.flet.web] cdn = false`) still bundles everything and is unchanged. `flet build` also clears a `pyodide/` left in the reused Flutter project by an earlier `--no-cdn` build, so switching modes doesn't silently keep shipping it by @FeodorFitsner.
* `flet.canvasKitBaseUrl` and `flet.fontFallbackBaseUrl` are now honored whenever they are set, instead of only when `flet.noCdn` is true. Previously `flutter_bootstrap.js` applied both inside `if (flet.noCdn)`, so a host serving its own copy of the runtime — a CDN-restricted network, an air-gapped deployment, or a platform that mirrors the runtime on its own origin — had to also set `noCdn` for the assignment to take effect at all, and assigning the URL alone failed silently by booting off gstatic anyway. Where a runtime asset is fetched from is now independent of what the build bundled: both values default to `null` in CDN mode and are pinned by `flet build`/`patch_index.py` only when bundling by @FeodorFitsner.
* `flet_web.fastapi.app()` now honors the `FLET_ASSETS_DIR` environment variable, as it already did for `FLET_UPLOAD_DIR` and as `ft.run()` does for both, so a deployment can point a mounted app at a different assets directory without editing code ([#6792](https://github.com/flet-dev/flet/pull/6792)) by @ndonkoHenri.
* Bumped `serious_python` to **4.6.0** and re-pinned the bundled python-build snapshot to [20260902](https://github.com/flet-dev/python-build/releases/tag/20260902), moving the bundled Python to **3.12.14 / 3.13.15 / 3.14.7** and Pyodide for 3.14 to **314.0.6**. All three CPython micros are security releases — they fix a quadratic-complexity denial of service in incremental `html.parser.HTMLParser` parsing and the same in `xml.etree.ElementTree` XPath index predicates; 3.12.14 additionally bundles libexpat 2.8.3 for `CVE-2026-72522`, which 3.13.15 and 3.14.7 shipped a week too early to carry. `serious_python` 4.6.0 tracks the same python-build release, keeping `PYTHON_BUILD_RELEASE_DATE` in sync with its `pythonReleaseDate` as the pin requires ([#6810](https://github.com/flet-dev/flet/pull/6810)) by @FeodorFitsner.
* Android host apps now use `FlutterFragmentActivity` and AppCompat `LaunchTheme` / `NormalTheme` so biometric authentication dialogs work on API 24–27. A `biometric` cross-platform permission bundle adds `NSFaceIDUsageDescription` for iOS and macOS builds ([#6823](https://github.com/flet-dev/flet/pull/6823)).

### Breaking changes

* **Splash settings renamed for consistency, and the splash no longer changes size when you replace your icon.** Three keys under `[tool.flet.splash]` describe the Android 12 splash icon and now say so: `icon_bgcolor` becomes `icon_background`, `icon_dark_bgcolor` becomes `icon_dark_background`, and `android_12_fit` becomes `icon_fit`. All three were undocumented, and the former names are still read so existing configuration keeps working. Every key under `[tool.flet.splash]` now also accepts a per-platform override at `[tool.flet.<platform>.splash]`, which previously only the colours did. Separately, when no splash image is supplied the splash falls back to `icon.png` — and since an app icon fills its canvas by design, it was being drawn at full size, which made the splash artwork 67% larger than before. It is now framed for the splash, as it always effectively was when the default icon carried its own padding. An explicit `splash.png` is still used exactly as supplied, and opaque artwork is never resized on either path — including on the Android 12 splash icon, which previously shrank it into the middle of the circle instead of letting its colour bleed past, unlike the equivalent icon rule by @FeodorFitsner.
* **`InputBorder` is a class hierarchy instead of an enum**, so enum-shaped usage no longer works: `InputBorder` is not iterable, its members have no `.value` or `.name`, and `InputBorder.OUTLINE is InputBorder.OUTLINE` is now `False` because each access returns a new instance — compare with `==`. Assigning a border is unaffected; see the deprecations below. Rendering changes as well: a border with no explicit `side` now takes its color and weight from the Material theme per state instead of always painting black, so dark mode and custom themes work; an underline finally honors its `border_radius`; `DropdownM2`'s open menu is shaped by the new `menu_border_radius` rather than by the field's radius; and on `CupertinoTextField`, `NoInputBorder()` now actually removes the border while an outline without a `side` keeps the native iOS one. See the [InputBorder class hierarchy](/docs/updates/breaking-changes/v1-0-0/inputborder-class-hierarchy) guide ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.
* Properties whose Flutter default is a fixed constant now declare that constant rather than `Optional[...] = None`, so reading one returns the value the control actually applies instead of `None`: the eight `Paint` style properties, `RoundedRectangleBorder.radius`, `Button.autofocus`, `Text.no_wrap`, `GridView.clip_behavior`, `Semantics.container`, `ExpansionPanelList.spacing`, `TextField.fit_parent_size`, `Page.show_semantics_debugger`, the three `CupertinoAppBar.automatic*` flags, `Path.Rect.border_radius` and `canvas.Text.max_width`. Rendering is unchanged, and properties a widget resolves at runtime from the theme, the platform or its own state keep `None` ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.
* iOS per-method signing settings in `[tool.flet.ios.export_methods.<method>]` (`provisioning_profile`, `signing_certificate`, `export_options`, `team_id`) now override the flat `[tool.flet.ios]` keys instead of being overridden by them. Previously a per-method value silently lost to the generic one, making the subtables useless whenever a flat key was also set; the flat key is now the shared fallback across methods — the same rule as the macOS `[tool.flet.macos.signing.<lane>]` subtables. See the [iOS per-method signing precedence](/docs/updates/breaking-changes/v1-0-0/ios-per-method-signing-precedence) guide ([#6702](https://github.com/flet-dev/flet/pull/6702)) by @ndonkoHenri.
* Remove `DragTargetEvent.x`, `DragTargetEvent.y`, and `DragTargetEvent.offset` (deprecated in `0.85.0`). Use `DragTargetEvent.local_position` for target-relative coordinates or `DragTargetEvent.global_position` for global coordinates ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `Video.show_controls` (deprecated in `0.85.0`). Set `Video.controls` to `None` to hide controls ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `Video.playlist_add()` and `Video.playlist_remove()` (deprecated in `0.85.0`). Mutate `Video.playlist` directly with list methods such as `append()` and `pop()` ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `FletApp.show_app_startup_screen` and `FletApp.app_startup_screen_message` (deprecated in `0.86.0`). Use `FletApp.boot_screen_options` instead, e.g. `boot_screen_options={'spinner_size': 30}` or `boot_screen_options={'startup_message': '...'}` ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the `--clear-cache` flag of `flet build` and `flet debug` (deprecated in `0.86.0`). Use the `flet clean` command instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `Page.go()` (deprecated in `0.80.0`). Use `Page.push_route()` instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the `Page.url_launcher`, `Page.browser_context_menu`, `Page.shared_preferences`, `Page.clipboard`, and `Page.storage_paths` service accessors (deprecated in `0.80.0`). Instantiate the corresponding service classes directly: `UrlLauncher()`, `BrowserContextMenu()`, `SharedPreferences()`, `Clipboard()`, `StoragePaths()` ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the `ConstrainedControl` base class (deprecated in `0.80.0`). Inherit from `LayoutControl` instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `ElevatedButton` (deprecated in `0.80.0`). Use `Button` instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the deprecated non-underscored `Colors` aliases (`BLACK12`, `BLACK26`, `BLACK38`, `BLACK45`, `BLACK54`, `BLACK87`, `WHITE10`, `WHITE12`, `WHITE24`, `WHITE30`, `WHITE38`, `WHITE54`, `WHITE60`, `WHITE70`). Use the underscored names instead (e.g. `Colors.BLACK_12`) ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `app()` and `app_async()` (deprecated in `0.80.0`). Use `run()` and `run_async()` instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the `target` parameter of `run()` and `run_async()` (deprecated alias for `main`). Pass `main` instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `Page.launch_url()`, `Page.can_launch_url()`, and `Page.close_in_app_web_view()` (deprecated in `0.80.0`). Use `UrlLauncher().launch_url()` / `.can_launch_url()` / `.close_in_app_web_view()` instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the legacy `[tool.flet.app.boot_screen]` / `[tool.flet.app.startup_screen]` build-config fallback. Use `[tool.flet.boot_screen]` with a named screen instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove the Dart empty-string (`""`) widget-state key back-compat mapping. Use `"default"` (or `ControlState.DEFAULT`) instead ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.
* Remove `flet.utils.cleanup_path()`. It existed only to strip rival `flutter`/`dart` directories out of the `PATH` given to Flutter subprocesses, which is the cause of [#5118](https://github.com/flet-dev/flet/issues/5118) and no longer done; it has no remaining callers. ([#6815](https://github.com/flet-dev/flet/pull/6815)) by @ndonkoHenri.

### Deprecations

* `InputBorder.OUTLINE`, `InputBorder.UNDERLINE` and `InputBorder.NONE` are deprecated in favor of `OutlineInputBorder()`, `UnderlineInputBorder()` and `NoInputBorder()`. Each still resolves, returning the equivalent instance, and they are scheduled for removal in `1.3.0`. See the [InputBorder class hierarchy](/docs/updates/breaking-changes/v1-0-0/inputborder-class-hierarchy) guide ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.
* The `border_radius`, `border_width`, `border_color`, `focused_border_width` and `focused_border_color` properties of `TextField`, `Dropdown`, `DropdownM2` and `CupertinoTextField` are deprecated in favor of `border`, which accepts an `InputBorder` or a `ControlState` dictionary. They keep working and are scheduled for removal in `1.3.0`; where both are set, `border` wins. See the [InputBorder class hierarchy](/docs/updates/breaking-changes/v1-0-0/inputborder-class-hierarchy) guide ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.
* `DropdownM2.border_radius` is deprecated in favor of `menu_border_radius` for the open menu, or `border` for the input field. It is scheduled for removal in `1.3.0`. See the [InputBorder class hierarchy](/docs/updates/breaking-changes/v1-0-0/inputborder-class-hierarchy) guide ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.

### Changed

* `DropdownM2` is no longer deprecated and remains a supported control; its `0.84.0` deprecation in favor of `Dropdown` has been reverted ([#6693](https://github.com/flet-dev/flet/pull/6693)) by @ndonkoHenri.

### Bug fixes

* Fix `flet build windows` failing with `PermissionError` when removing previous build output containing read-only files, such as Git pack/index files ([#6808](https://github.com/flet-dev/flet/issues/6808), [#6817](https://github.com/flet-dev/flet/pull/6817)) by @eminsk.
* Fix a `flet build web` app showing a blank page forever when its Python program fails to start. The Pyodide worker reports a startup failure by rejecting the connection, which `FletBackend.connect()` answered by reconnecting — right for a server still coming up, useless here, since the same program fails identically every time. So the app sat on an empty boot screen while a fresh worker re-downloaded the Python runtime every 10 seconds, and the reconnect overwrote the captured error with `"Loading..."` before anything could show it. A transport now raises `FletAppStartupException` for a failure of the app itself, which settles on the error and renders it on the boot screen; an unreachable peer still reconnects as before, keeping its error for the give-up path. Two things that hid the cause are fixed with it: the fatal init error was logged with `console.log` rather than `console.error`, invisible in a console filtered to Errors, and an unguarded `flet_js.send()` surfaced a misleading `TypeError` instead of the Python traceback ([#5876](https://github.com/flet-dev/flet/issues/5876), [#6827](https://github.com/flet-dev/flet/pull/6827)) by @ndonkoHenri.
* Fix a control losing its events after its parent component re-rendered it unchanged: a click or hover on it was silently dropped (`Control with ID … not found`) or, when something still referenced the previous instance, raised `RuntimeError: Control must be added to the page first`. The frozen diff that reconciles a component's output skipped any child in a single-control or list property (`Container.content`, `DataCell.content`, `DataColumn.label`, `DataTable.columns`, ...) that compared equal to the previous render's — and control equality ignores the control id, so that is every rebuilt child with stable handlers (module-level functions, `use_callback`, cached lambdas) or a cached subtree. The new instance was left in the rendered tree with a fresh id and no parent, while the session index kept the old one, whose parent chain died with the old tree; the next event on it - a click, a hover - failed before reaching the handler, and the mounted-control recovery walk could not find it because the live instance carried an id the client had never seen. Such children are now reconciled like any other, which emits no patch operations but migrates the id, stamps the parent and refreshes the index. Per-render lambdas masked this in most apps, since they make every rebuilt control unequal by @davidlawson.
* Fix `flet run --web` crashing with `ModuleNotFoundError: No module named 'flet_desktop'` before the app started. The web branch installed `flet-web`, but the next line imported `flet_desktop` unconditionally - and that is only an optional extra of `flet`, so a plain `pip install flet` or a headless CI image never got past it. `--web`, `--ios` and `--android` all serve the app over the web server and none opens a native window, so they now ensure `flet-web`, and the desktop teardown is imported lazily and runs only when a window was opened. A failure inside the desktop-view thread also no longer leaves the CLI stuck in its wait loop ([#5826](https://github.com/flet-dev/flet/issues/5826), [#6822](https://github.com/flet-dev/flet/pull/6822)) by @ndonkoHenri.
* Fix `ft.use_dialog()` crashing the session's updates scheduler with `IndexError: list assignment index out of range`, which silently stops an app from responding - the scheduler task dies, so every deferred update and effect after it is dropped. After swapping in a re-rendered dialog, the hook realigned the snapshot of what the client last saw by writing at the dialog's *live* list index; but that snapshot only refreshes when a dialog-list update is actually flushed, so entries appended or removed since then shift the two lists relative to each other. A component can render twice within a single scheduler batch - the first render appends the dialog and queues the list update, and before it drains, another update in the same batch diffs a parent whose rebuild re-renders the host - leaving the live list one entry longer than the snapshot. The snapshot entry is now found by identity, and when the dialog has not reached the client yet the queued list update carries it instead of a patch the client would drop as an unknown control ([#6814](https://github.com/flet-dev/flet/pull/6814)) by @FeodorFitsner.
* Fix `UrlTarget.BLANK` not actually opening a new tab per link on the web. Its value was `"blank"` while `SELF`, `PARENT` and `TOP` all carry the leading underscore the HTML spec defines, so the value reached `window.open()` as an ordinary window *name* rather than the reserved `_blank` keyword: the first such link opened a tab called `blank` and every later one reused that same tab instead of opening its own. The `LaunchMode.externalApplication` upgrade that `openWebBrowser()` applies to `_blank` never fired either, so on non-web platforms `BLANK` did not force an external browser as intended. The enum value is now `"_blank"` by @FeodorFitsner.
* Fix `FilePicker.pick_files()` never opening a dialog in a web app on iOS, and `Clipboard.set()`, `Clipboard.set_image()` and the `Share` methods doing nothing there either. A browser opens a file picker, writes to the clipboard or shows a share sheet only while it is handling the user's click or key press, and a service method called from an event handler misses that window entirely: the click travels to Python, the handler runs, and the instruction travels back long after the permission has lapsed. WebKit enforces this and reports nothing, while Chrome and Firefox allow the same calls, so an app worked on Android and on the desktop and silently did nothing on an iPhone or iPad - which made a browser rule look like a Flet bug, and made `FilePicker` in particular look broken since `save_file()` kept working (it clicks a download link, which is not gated). These operations are now available as client actions - `ft.PickFiles`, `ft.CopyToClipboard`, `ft.ShareText`, `ft.OpenUrl` - assigned to a control's `action` property and performed by the client inside the original gesture. `pick_files()` also no longer hangs for its full one-hour timeout when a browser has already reported it will not open the dialog: it raises straight away, pointing at `ft.PickFiles` ([#3710](https://github.com/flet-dev/flet/issues/3710)) by @FeodorFitsner.
* Fix `flet build --description` (and `project.description` / `tool.poetry.description` from `pyproject.toml`) never reaching the built app. The value was passed to the build template under a key no file consumed (`description`) while every template reads `project_description`, so it always rendered as its empty default — a web app's `<meta name="description">` and PWA `manifest.json` description have been silently blank since the option was introduced. Both now receive it, as does the new Linux desktop entry's `Comment=`, and the value is escaped per format, so a description containing quotes, newlines or backslashes can no longer produce an unparsable `pubspec.yaml`/`manifest.json` or a desktop entry the desktop environment discards. The option is now documented under [Description](https://flet.dev/docs/publish#description) ([#2269](https://github.com/flet-dev/flet/issues/2269), [#6799](https://github.com/flet-dev/flet/pull/6799)) by @ndonkoHenri.
* Fix Linux apps packaged with `flet pack` appearing in the taskbar as "flet", grouped together with every other Flet app and unable to carry an icon. `flet pack` runs the shared prebuilt client binary, and the Linux desktop keys a window's identity on its X11 `WM_CLASS` or Wayland `app_id` — both of which GTK derives from the client's `argv[0]`, so every packed app inherited that binary's own name. The client is now launched under the app's own identity instead, taken from the new `FLET_APP_ID` environment variable that the PyInstaller runtime hook sets to `--bundle-id` when one is given and to the executable's name otherwise — so an executable named something a desktop entry should not be keyed on, such as a versioned `my-app-1.2.3`, can be given a stable identity; the binary is unchanged, so this needs no client rebuild and works with clients already cached. A Linux app's display name and icon come from an installed desktop entry rather than from the executable, so `flet pack` now writes one next to the binary — with `StartupWMClass` already matching the app's identity, which is the part that is impossible to guess — plus the icon itself when `--icon` is a `.png`, closing the other half of the report. Neither is installed for you, since that would change your application menu as a side effect of building; [Linux taskbar identity](https://flet.dev/docs/publish/using-pyinstaller#linux-taskbar-identity) shows the two `cp` commands ([#5422](https://github.com/flet-dev/flet/issues/5422), [#6800](https://github.com/flet-dev/flet/pull/6800)) by @ndonkoHenri.
* Fix Windows apps packaged with `flet pack` showing a second taskbar identity named "Flet description", whose right-click entry and pin launch a blank Flet client window instead of the app. Two defects stacked up: the PyInstaller runtime hook carrying the AppUserModelID fix from [#6403](https://github.com/flet-dev/flet/pull/6403) was never bundled into packed apps (its `rthooks.dat` manifest was missing from the `flet-cli` wheel, and PyInstaller skips a missing manifest silently), and a process-level AppUserModelID only fixes taskbar *grouping* anyway — the taskbar name, icon and pin target resolve through the shell's relaunch properties, which were never set, so they fell back to the cached `flet.exe`. The wheel now ships the manifest, and `flet_desktop` stamps `System.AppUserModel.ID`/`RelaunchCommand`/`RelaunchDisplayNameResource`/`RelaunchIconResource` on the client window right after launch (new `flet_desktop.win_taskbar` module, pure ctypes), driven by environment variables the runtime hook sets — and settable manually when packaging by other means, such as Nuitka. Apps started hidden (`AppView.FLET_APP_HIDDEN`) get their taskbar identity as well, and executable paths containing spaces or longer than 128 characters are supported ([#6767](https://github.com/flet-dev/flet/discussions/6767), [#6793](https://github.com/flet-dev/flet/pull/6793)) by @ndonkoHenri.
* Fix `flet pack`-patched desktop clients and the vanilla client shadowing each other through the shared `~/.flet/client/` cache. The cache was keyed by flavor and version only, so a packaged app whose bundled client was patched with a custom icon and metadata could silently run whatever same-version client happened to be cached first — and vice versa. Bundled client archives are now content-fingerprinted and each distinct client gets its own cache directory. Client archives are built deterministically so rebuilds with unchanged content reuse the same cache entry, superseded entries unused for 30 days are garbage-collected (never touching a running app's client), and concurrent first-run extractions of the same archive no longer crash the losing process ([#6793](https://github.com/flet-dev/flet/pull/6793)) by @ndonkoHenri.
* Fix embedded `FletApp` web apps served from a path-prefixed URL never connecting: the embedded session derived its WebSocket path from the **host** document's endpoint configuration — which describes the host app and is shared by every app embedded on the page — so the URL's path prefix was lost before connecting (e.g. `FletApp(url="https://gateway/device1/")` behind a reverse proxy opened `wss://gateway/ws` instead of `wss://gateway/device1/ws`). Embedded apps now derive the endpoint from their own URL, matching what the io implementation already did; root apps are unchanged ([#6794](https://github.com/flet-dev/flet/issues/6794)) by @jmvillalba.
* Fix a Flet web app silently freezing in Safari after navigating away and back in the same tab. Safari restores the page from its back/forward cache with Flutter's frame scheduling broken: clicks still reached Python, the websocket reconnected, and server patches arrived and applied - but scheduled frames never rendered, so the screen stayed at its last painted state while the server kept processing events. The freeze looked intermittent because a restore can paint one synchronous catch-up frame before wedging on the very next update, so another Back/Forward appeared to briefly "fix" it. The page now reloads itself when a WebKit browser restores it from the back/forward cache (`pageshow` with `persisted`); for a hosted app the Flet session lives on the server and survives the reload, so state is preserved. The reload is gated to WebKit - every browser on iOS, Safari on macOS - because other engines restore correctly, and for a `flet build web` (Pyodide) app, whose state lives in the page, an unnecessary reload would destroy it. Applied to both the hosted web client and the `flet build` web template by @FeodorFitsner.
* Fix `flet create --template extension` generating an example app whose `pyproject.toml` cannot be parsed on Windows. The `[tool.flet.dev_packages]` and `[tool.uv.sources]` entries that point back at the extension package interpolated the host's `os.sep` into a TOML basic string, so on Windows they rendered as `"..\.."` and `"..\..\"`: the first is an invalid escape sequence, and in the second the trailing `\"` escapes the closing quote and leaves the string unterminated — the "unbalanced quotes" error reporters hit before they could build or run the generated example. Both paths are now written with forward slashes, which need no escaping in TOML and which `pathlib` and `uv` accept on Windows just as they do elsewhere ([#5507](https://github.com/flet-dev/flet/issues/5507), [#6775](https://github.com/flet-dev/flet/pull/6775)) by @ndonkoHenri.
* Fix `flet publish`'s documented `[tool.flet.web].route_url_strategy` and `FLET_WEB_ROUTE_URL_STRATEGY` fallbacks being unreachable: the `--route-url-strategy` option's argparse default of `"path"` made the CLI value always win. The default now applies at the end of the resolution chain, as in `flet build` ([#6702](https://github.com/flet-dev/flet/pull/6702)) by @ndonkoHenri.
* Fix the generated `macos/Runner/*.entitlements` files being rejected by `codesign` with `AMFIUnserializeXML: syntax error` when used directly for re-signing: the template emitted boolean values as self-closing tags with a space (`<true />`), which Xcode and `plutil` accept but codesign's stricter AMFI plist parser does not. The templates now emit `<true/>`, and `flet build`'s own signing step additionally normalizes any entitlements file through `plistlib` before use, so plist formatting can never break signing ([#6702](https://github.com/flet-dev/flet/pull/6702)) by @ndonkoHenri.
* Fix `CupertinoBottomSheet` painting an opaque rectangular background behind custom content, which obscured rounded corners and transparent padding. Its `Material` wrapper is now transparent while preserving normal text styling ([#4761](https://github.com/flet-dev/flet/issues/4761), [#6780](https://github.com/flet-dev/flet/pull/6780)) by @ndonkoHenri.
* Fix `WebView` failing to open a local page on Android with `net::ERR_ACCESS_DENIED`, so that `WebView(url="file:///…/index.html")` and `load_request("file://…")` now work as they already did on iOS and macOS. Every URL went through `webview_flutter`'s `loadRequest()`, a bare `WebView.loadUrl()` on Android; `loadFile()` is the only entry point that calls `WebSettings.setAllowFileAccess(true)`, which defaults to **false** whenever the app targets API 30 or above — as Flet builds do (`targetSdk 36`). Chromium rendered its "Webpage not available" error page for a file the app had just written itself, making a permissions problem look like a broken path. `file:` URLs are now routed to `loadFile()` via `Uri.toFilePath()`, so percent-encoded paths such as iOS's `Application%20Support` decode correctly and sibling assets (`<script src="lib.js">`, stylesheets, images) resolve. `load_html(base_url="file://…")` maps to `loadDataWithBaseURL`, which does not enable file access either, so it now grants it explicitly first — through `webview_flutter_android`, imported behind a `dart.library.io` conditional so web builds are unaffected. Remote URLs are unchanged ([#4627](https://github.com/flet-dev/flet/issues/4627), [#6787](https://github.com/flet-dev/flet/pull/6787)) by @ndonkoHenri.
* Fix `WebView` being unable to run any JavaScript on Android: `initState` never called `setJavaScriptMode`, and Android's `WebSettings.javaScriptEnabled` defaults to `false` — unlike WKWebView and the web platform — so the same app silently behaved differently depending on the platform it was built for, with no error to point at. `JavaScriptMode.unrestricted` is now applied before the first page load; `set_javascript_mode()` remains the way to change it and can still turn it off ([flet-dev/flet-webview#14](https://github.com/flet-dev/flet-webview/issues/14), [#6787](https://github.com/flet-dev/flet/pull/6787)) by @ndonkoHenri.
* Fix `flet create <dir>` printing `flet test <dir>` as a next step — a command that does not run. `flet test` takes the target platform as its first positional and the app path as its second, so argparse rejected the directory with `invalid choice: '<dir>'`; the hint had been copied from the `flet run <dir>` line just above it, which works only because `flet run` has a single leading positional. The next steps now `cd` into the new project and run `flet run` and `flet test` bare — which is also the only place `flet test` finds `pytest`, since that comes from the generated app's own `flet[test]` dev dependency rather than from `flet-cli`. Paths in commands the CLI suggests are shell-quoted as well, so `flet create '$demo'` no longer prints `cd $demo`, and the `--` separator hint `flet run` offers for an unrecognized argument no longer suggests `flet run my app.py -- --wev`, which would run `my`. `flet test` now also checks that `pytest` is importable up front, instead of after spending minutes provisioning a Flutter test host ([#6786](https://github.com/flet-dev/flet/pull/6786)) by @ndonkoHenri.
* Fix observable subscriptions leaking from components that hold more than one `Observable` in `use_state`: unmounting left listeners attached to those observables, so later changes kept scheduling updates on an already-unmounted component for as long as it stayed reachable. `ComponentOwned` and its subclasses — `Hook`, the concrete hooks, and `ObservableSubscription` — are lifecycle objects tracked in lists and matched by identity with `in`/`list.remove`, but they are dataclasses whose declared fields are `InitVar`s or per-hook payloads, so the generated `__eq__` compared no fields at all (or equal payloads) and made distinct instances compare equal. `Component._detach_observable_subscription` therefore disposed the subscription it was handed but removed a *different* one from `_state.observable_subscriptions`, leaving the disposed instance tracked and the live one untracked — and `_detach_observable_subscriptions()` at unmount then never disposed it. A component with a single observable state was unaffected, because the wrong match and the right match coincide, which is why this only surfaced as a slow leak in apps with several observable states. Every `ComponentOwned` subclass now sets `eq=False` and compares by identity; `@dataclass` regenerates `__eq__` on each class, so the flag is repeated per subclass rather than inherited. As a side effect these objects are hashable again — `@dataclass(eq=True)` had set their `__hash__` to `None` ([#6776](https://github.com/flet-dev/flet/issues/6776), [#6777](https://github.com/flet-dev/flet/pull/6777)) by @chiliec.
* Fix `flet build web --no-cdn` still loading Pyodide from jsdelivr. The web template chose between the bundled runtime and the CDN with `{% if cookiecutter.no_cdn == "True" %}`, but `flet build` passes `no_cdn` through cookiecutter's `extra_context` as a Python `bool`, which Jinja never renders to a string before comparing — `True == "True"` is `False`, so the CDN branch was taken in *both* modes and `--no-cdn` builds downloaded, cached and shipped ~15 MB of Pyodide that the browser then ignored. Only `pyodideUrl` was affected: `flet.noCdn` itself is derived separately, via `"{{ cookiecutter.no_cdn }}".toLowerCase() == "true"`, which does render correctly — which is why CanvasKit and the fallback fonts loaded locally as expected while Pyodide alone went to the CDN, making the failure look like a Pyodide-specific quirk rather than a template bug. The template's other `no_cdn` test (`assets/FontManifest.json`) already used plain truthiness; all conditions now do, and no string comparisons against `"True"` remain by @FeodorFitsner.
* Fix the bundled Pyodide URL being origin-absolute in `--no-cdn` builds, so a sub-path deployment (`flet build web --base-url myapp`) requested `/pyodide/pyodide.mjs` and got a 404 while the file sat at `/myapp/pyodide/pyodide.mjs`. It now renders relative to the configured base URL, as `canvasKitBaseUrl` does. Builds without `--base-url` render exactly the same URL as before by @FeodorFitsner.
* Fix integration tests failing to start when the host Python environment carries IDE configuration: `flutter test` exited with code 79 and "No tests were found" while the `flet_app` fixture failed during setup. `FletTestApp` launched the Flutter test process with the host environment inherited wholesale, and the interpreter embedded in the app under test reads `PYTHONPATH`/`PYTHONHOME` at initialization - so the debugger and `sitecustomize` paths PyCharm injects landed on the packaged app's `sys.path` and killed it before it could connect to `RemoteTester`. Since the failure happened inside the app rather than in the test process, it surfaced only as a Flutter exit code, which made it look like the tests themselves were missing. The Flutter subprocess now gets an explicit environment with `PYTHONPATH`, `PYTHONHOME` and `PYTHONEXECUTABLE` removed and `PYTHONNOUSERSITE=1` set - user site-packages is opt-out, so a host `~/.local/lib/pythonX.Y/site-packages` matching the embedded interpreter's version leaks in the same way. `PATH`, and every `FLET_*` and `SERIOUS_PYTHON_*` variable the native build phase needs, are untouched ([#6747](https://github.com/flet-dev/flet/pull/6747)) by @PythBuster.
* Fix ink ripples and hover highlights not covering the whole `Container` when both `ink=True` and `animate` are set, and its `padding` being applied twice. In that combination `padding` and `alignment` were passed to the outer `AnimatedContainer` *and* to the inner `Container` that wraps the content inside the `InkWell`, so a `padding=10` container was laid out with 20 on each side. The duplicated `alignment` was the more visible half: it made the `Material`/`InkWell` shrink-wrap to the content, so splashes and the hover overlay stopped short of the container's edges while `bgcolor` on the same container still filled it - the two disagreed on where the control ended. Both properties now live only on the inner container, which becomes an `AnimatedContainer` when `animate` is set so that padding and alignment changes still animate; this is what the non-animated ink path already did. Inked, animated containers with padding will render tighter than before - by the padding they declare, instead of double ([#6757](https://github.com/flet-dev/flet/pull/6757)) by @FeodorFitsner.
* Fix `disabled=True` having almost no effect on `Radio` and `CupertinoRadio`: the radio could still be selected and kept its enabled colors; only the label grayed out. Broken since the migration to Flutter's native `RadioGroup` widget ([#5651](https://github.com/flet-dev/flet/pull/5651)), whose API needs an explicit `enabled: false` that Flet never passed. A disabled radio now ignores clicks and renders grayed out (`fill_color`'s `ControlState.DISABLED` value applies too), disabling a whole `RadioGroup` cascades to its radios, and the label grays out with the default text style as well ([#6159](https://github.com/flet-dev/flet/issues/6159), [#6769](https://github.com/flet-dev/flet/pull/6769)) by @ndonkoHenri.
* Fix a mouse wheel tick over an `InteractiveViewer` both zooming it *and* scrolling the enclosing scrollable, so zooming an image inside a scrolling `Column` moved the page out from under the pointer. Flutter's `InteractiveViewer` applies pointer signals directly from its own listener and never claims them through the `PointerSignalResolver`, unlike `Scrollable`, which does - with nothing claiming the event first, the ancestor scrollable handled it as well. The viewer now claims the signals it acts on, so the scrollable ignores them. Signals the viewer does not act on still reach the parent: with `scale_enabled=False`, and - unlike a bare Flutter `InteractiveViewer` - when the transform comes out unchanged because the zoom is already at `min_scale`/`max_scale` or a trackpad pan is clamped at the content boundary, which keeps a fitted, unzoomed image from becoming a region where a trackpad cannot scroll the page at all ([#6755](https://github.com/flet-dev/flet/issues/6755), [#6761](https://github.com/flet-dev/flet/pull/6761)) by @7576457.
* Fix a `yield` in a generator event handler not actually showing the intermediate UI state when the handler blocks right after it - the classic progress pattern (`status.value = "Working..."; yield; time.sleep(2)`) drew nothing until the whole handler had finished, making the `yield` look like it did nothing. A `yield` runs the pending update, but that only *queues* a patch on the connection's send queue: the socket transport's `send_message` is a `put_nowait` drained by a background send loop, and since the handler resumed without ever suspending, the event loop never got the turn it needed to hand that patch to the client. Blocking calls (`time.sleep()`, a synchronous HTTP request, a CPU-bound loop) are exactly what such handlers put after the `yield`, so the update the user asked for arrived only once the work was over. Each generator step - sync and async - now yields to the event loop after its update, so queued patches are flushed before the handler continues. The yield is scoped to the generator boundary, so ordinary handlers gain no new suspension point mid-dispatch; explicit `.update()` calls inside a generator are covered too, not just auto-update ([#6764](https://github.com/flet-dev/flet/pull/6764)) by @PythBuster.
* Fix a relative `assets_dir` being silently ignored when a Flet app is mounted on FastAPI, so a custom `favicon.png` never replaced the default one and the app's own images could not be loaded. `FletStaticFiles` required an absolute path and set `assets_dir` to `None` otherwise, after which every request fell through to the packaged web client - the app started and served normally, it simply behaved as though no assets directory had been configured, which is what made this look like a favicon-specific problem rather than a path one. The only signal was an `assets_dir must be absolute path.` line logged on a logger with no handler attached, so it surfaced as bare text in the middle of uvicorn's own output. This also left the FastAPI mount as the only entry point that rejected a relative path: `ft.run()` and `flet run --web -a` resolve one against the script directory, and `ft.run(export_asgi_app=True)` against the current working directory. Relative paths are now resolved against the current working directory, matching the ASGI export - the other case where a Flet app is served from a server process started externally - and matching `upload_dir` in the same module, which already resolved this way through `os.path.realpath()`. An `assets_dir` that does not exist is still dropped, but now logs a warning naming the **resolved** absolute path instead of an info-level message naming the unresolved one, so it is clear which directory was searched ([#5077](https://github.com/flet-dev/flet/issues/5077), [#6792](https://github.com/flet-dev/flet/pull/6792)) by @ndonkoHenri.
* Fix an intermittent `type 'Null' is not a subtype of type 'Control'` crash while a component re-renders. A component that re-renders is patched to a null body first and receives its new body in a follow-up message, so for the gap between the two it has no body at all - normally invisible, but if the client happens to draw a frame in between, the parent asks for its children and gets a null where a `Control` is required, taking down the widget tree. A component with no body now renders nothing for that frame and appears when its body arrives. The crash was timing-dependent, which is what made it look like flaky CI: it surfaced as a widget exception during route changes that rebuild a view's contents by @FeodorFitsner.
* Fix `Rive` animations failing on iOS in apps built with `flet build ipa` with `Rive failed to load: Invalid argument(s): Failed to lookup symbol 'loadRiveFile': dlsym(RTLD_DEFAULT, loadRiveFile): symbol not found`. `rive_native` compiles its native runtime into the app executable and reaches its entry points at runtime through `dlsym(RTLD_DEFAULT, ...)`, but the Runner target left `STRIP_STYLE` at its default of `all`, and the strip step Xcode runs when archiving removes every non-weak global symbol from the executable — the Rive code was in the binary, only its symbol names were gone, so each lookup failed and every `Rive` control rendered as an error box. It only ever showed up in an `.ipa`: no strip runs for `flutter run --release`, so the same app worked when launched from a development machine and broke in TestFlight or on the App Store. The Runner target's Release and Profile configurations now set `STRIP_STYLE = non-global`, which keeps global symbols and costs only symbol-table size — no code is added to the binary. This is not Rive-specific: any Flutter plugin that statically links FFI entry points and resolves them by name was affected the same way ([#6812](https://github.com/flet-dev/flet/issues/6812)) by @FeodorFitsner.
* Fix `flet build`, `flet debug`, `flet test`, `flet devices` and `flet emulators` failing on the first run with `/usr/bin/env: 'bash': No such file or directory` when a `dart` or `flutter` executable is installed into a system `bin` directory. While provisioning its own Flutter SDK, Flet rebuilt the `PATH` handed to every Flutter subprocess by *deleting* each directory that contained a file named `flutter` or `dart` (or their `.bat`/`.cmd` variants) - not just the SDK's own entry. A `/usr/bin/dart`, as installed by Arch's `extra/dart` and the AUR `flutter-bin` package or by a hand-made symlink, therefore removed `/usr/bin` - and on a merged-`/usr` distribution `/bin` with it, since the check follows symlinks - from the child environment, leaving Flutter's `#!/usr/bin/env bash` launcher script with no shell to run. Even where `bash` survived, losing a system `bin` directory stripped the `git`, `unzip` and `java` that Flutter's own `shared.sh` and the Gradle build require. The managed SDK is now only prepended to `PATH`, never subtracted from it, which is sufficient for it to win: `PATH` lookup is first-match, Flet invokes `flutter`/`dart` by absolute path anyway, and the launcher resolves `FLUTTER_ROOT` from its own script location rather than from `PATH`. The bug reproduced only until the SDK was installed - the next run skipped the provisioning step entirely and worked - which is why it looked intermittent. Fixes [#5118](https://github.com/flet-dev/flet/issues/5118). ([#6815](https://github.com/flet-dev/flet/pull/6815)) by @ndonkoHenri.

### Documentation

* Add a [**Migrating from Flet 0.28 to 1.0** guide](https://docs.flet.dev/updates/migrate-to-1-0), replacing the GitHub issue that migration links previously pointed at. The 0.28 → 1.0 jump spans the whole 0.70 → 0.86 pre-release series, so the guide is organized as eight steps in migration order: dependencies, the `ft.app()` → `ft.run()` entry point, the single-threaded model, services, automatic updates, custom controls without `UserControl`, the renamed APIs, and the 0.86 packaging and storage changes. The largest section covers concurrency: in 0.28 every sync event handler was dispatched onto a thread pool, so blocking code never froze the UI, while in 1.0 handlers run directly on the app's event loop - the reason an otherwise-working migrated app feels unresponsive. It lists the symptoms, maps blocking libraries to their async counterparts, covers `asyncio.to_thread()` / `run_thread()` / `run_in_executor()` for code with no async version, and works through a progress-reporting loop in its broken, `yield`-based and offloaded forms. Also documents two changes that fail silently rather than raising: `SafeArea`'s edge flags became `avoid_intrusions_*` while `left`/`top`/`right`/`bottom` remain as positioning properties, and `Tabs` split into `Tabs`, `TabBar` and `TabBarView` by @FeodorFitsner.
* Rewrite the [**Async apps** cookbook page](https://docs.flet.dev/cookbook/async-apps), which still described the 0.28 behavior ("Flet executes control event handlers in separate threads") and documented `run_task()` under a "Threading" heading without mentioning `run_thread()`. It now covers the single event loop, sync and async handlers, scheduling async work from a lambda, background tasks and their cancellation, the three offloading primitives, CPU-bound work, and a platform matrix for threads, subinterpreters and multiprocessing. Adds a `yield`-for-intermediate-updates section to [Auto-update](https://docs.flet.dev/cookbook/auto-update), and fixes [Client storage](https://docs.flet.dev/cookbook/client-storage) and [Authentication](https://docs.flet.dev/cookbook/authentication), which still used the `page.shared_preferences` accessor removed in 1.0 by @FeodorFitsner.

* The [Icons](https://flet.dev/docs/types/icons) and [CupertinoIcons](https://flet.dev/docs/types/cupertinoicons) reference pages are now searchable galleries that show the actual glyphs, drawn with the same fonts the Flet client renders with. Filter Material icons by style, and click any icon to copy its `ft.Icons.NAME` ([#6838](https://github.com/flet-dev/flet/issues/6838), [#6843](https://github.com/flet-dev/flet/pull/6843)) by @ndonkoHenri.
* Add a [**Subinterpreters** cookbook page](https://docs.flet.dev/cookbook/subinterpreters) on using Python 3.14's [`concurrent.interpreters`](https://docs.python.org/3/library/concurrent.interpreters.html) and [`InterpreterPoolExecutor`](https://docs.python.org/3/library/concurrent.futures.html#interpreterpoolexecutor) for true multi-core CPU parallelism inside a single Flet process — the in-process, mobile-capable counterpart to [Multiprocessing](https://docs.flet.dev/cookbook/multiprocessing), which can't spawn child processes on iOS/Android. Walks through three runnable examples — a parallel pool map, streaming progress over a shared cross-interpreter `Queue`, and a reused long-lived interpreter — with the rules and gotchas for each. Works on desktop and mobile with the bundled Python 3.14; not in static (Pyodide) web builds ([#6782](https://github.com/flet-dev/flet/pull/6782)) by @ndonkoHenri.

## 0.86.5

### Bug fixes

* Fix every `flet_ads` control (`BannerAd`, `InterstitialAd`, `NativeAd`, `ConsentManager`) crashing on construction with `RuntimeError: <Ad>(N) Control must be added to the page first`, which made the package unusable since 0.85. The mobile-only platform guard read `self.page` from `init()`, which runs at construction — before the control is attached to the page — so the parent-chain lookup raised. The guard is back in `before_update()`, a post-mount hook where `self.page` resolves, so ads construct freely and only reject web/desktop at mount time ([#6726](https://github.com/flet-dev/flet/issues/6726), [#6735](https://github.com/flet-dev/flet/pull/6735)) by @ndonkoHenri.

### Improvements

* An Android permission set to `false` is now actively **removed** from the merged manifest instead of merely being left out of the generated one. Gradle's manifest merger folds in the manifest of every Flutter plugin and can also synthesize permissions on its own, and `false` previously had no effect on either — the template only skipped emitting the entry, so a plugin-contributed permission passed straight through with no way to stop it. Concretely: `flet-camera` pulls in `camera_android_camerax`, which declares `WRITE_EXTERNAL_STORAGE` bounded to `maxSdkVersion="28"`, and the merger implies an **unbounded** `READ_EXTERNAL_STORAGE` from it (legacy behaviour — write once implied read). Both then appear in the Play Console despite being absent from `pyproject.toml`, and the unbounded read is exactly the shape Google Play's storage policy objects to. Permissions set to `false` now render as `<uses-permission android:name="…" tools:node="remove" />` (the template's `<manifest>` gained the `tools` namespace), which strips them during the merge; removing a permission nothing declares is a harmless no-op. Verified on Flet Studio: 11 permissions down to 9, both storage entries gone from the built APK ([#6742](https://github.com/flet-dev/flet/pull/6742)) by @FeodorFitsner.

* Bumped `serious_python` to **4.5.1** and re-pinned the bundled python-build snapshot to [20260730](https://github.com/flet-dev/python-build/releases/tag/20260730) (`dart_bridge` 1.7.1). `serious_python` 4.5.1 tracks the same python-build release, keeping `PYTHON_BUILD_RELEASE_DATE` in sync with its `pythonReleaseDate` as the pin requires ([#6742](https://github.com/flet-dev/flet/pull/6742)) by @FeodorFitsner.

* Android ProGuard/R8 rules can now be extended from `pyproject.toml` via `[tool.flet.android].proguard_rules`. The generated project's `android/app/proguard-rules.pro` was a fixed template file, so an app that needed an extra keep rule had no way to add one short of downloading the published build template, patching the file and passing `--template`. This matters for [Pyjnius](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus): `autoclass()` resolves Java classes by name at runtime, and R8 renames anything in the APK that isn't kept — so `autoclass()` on a class bundled by a Flutter plugin or by your own Java/Kotlin fails in release builds. It fails hard: JNI `FindClass` returns null and the process aborts with `JNI DETECTED ERROR IN APPLICATION: obj == null` / `SIGABRT` rather than raising a catchable Python exception, and because R8 only runs in release builds it never reproduces in debug. Android framework classes (`android.os.Build` and friends) live outside the APK and never needed a rule. Rules are *appended* to the defaults, since R8 has no directive that undoes a keep; to remove the defaults instead — in particular `-keepnames class * { *; }`, which keeps every class and member name in the app and costs 2.5 MB of `classes.dex` on Flet Studio (5.9 MB → 3.4 MB, -43%) — set `[tool.flet.android].proguard_default_rules = false`. Dropping the defaults is safe for Pyjnius's `PythonActivity` access, because `serious_python_android` 4.1.0+ ships that keep rule in its own `consumer-rules.pro`. Defaults are unchanged, so existing builds render exactly the same file ([#6741](https://github.com/flet-dev/flet/pull/6741)) by @FeodorFitsner.

* Android Gradle properties can now be configured from `pyproject.toml` via `[tool.flet.android.gradle_properties]`. The generated project's `android/gradle.properties` was previously fixed, so its memory settings — `org.gradle.jvmargs=-Xmx8G` plus a 4 GB metaspace — could not be changed. That is larger than the total RAM of a standard GitHub-hosted runner (measured: 7.8 GB with 3 GB of swap), so release builds, which additionally run Dart AOT once per ABI and R8, could exhaust memory and stall with no error; the only workaround was to download the published build template, patch the file and pass `--template`. Entries in the table override the defaults or add new properties, e.g. `"org.gradle.jvmargs" = "-Xmx3G -XX:MaxMetaspaceSize=1G"` and `"org.gradle.workers.max" = 2`. Defaults are unchanged, so existing builds render exactly the same file ([#6732](https://github.com/flet-dev/flet/issues/6732), [#6733](https://github.com/flet-dev/flet/pull/6733)) by @FeodorFitsner.

## 0.86.4

### Bug fixes

* Fix services registered after an embedded `FletApp` is opened never becoming usable on the host page — calling one failed with `Timeout waiting for invoke method listener for <Service>(id).<method>`. `ServiceRegistry` subclasses `Service`, so it registered *itself* on construction; when an embedded app's page built its own registry while the host page was still the current context, the embedded registry was registered as a service **inside the host's registry**. The client has no binding for a control of type `ServiceRegistry`, so building it threw `Unknown service` inside the host's service loop and aborted it, leaving every service positioned after that entry unbound — permanently, since the entry stays in the list. A registry is the container for services, not a service, so it no longer self-registers; the client-side loop also isolates per-service failures now, so a single unbuildable entry can't stop the rest from binding. Reproduced with a host app embedding a `FletApp` and registering a `Clipboard` afterwards ([#6728](https://github.com/flet-dev/flet/pull/6728)) by @FeodorFitsner.

## 0.86.3

### Improvements

* An embedded `FletApp` can now run over the in-process `dart_bridge` transport instead of a socket. Set `url="dartbridge://"` and the client allocates a native channel, delivers its port through the new `FletApp.on_connect` event, and the host serves that port with a `FletDartBridgeServer` — so a Flet program hosted inside another Flet app (a gallery, a preview) exchanges messages at memcpy speed with no socket file, no TCP port, and no `AF_UNIX` path-length limit (which broke embedded apps on the iOS simulator, where the container path overflows `sun_path`). High-throughput `DataChannel`s used by embedded apps (`RawImage`, `MatplotlibChart`) get their own dedicated bridge too. The transport is opt-in and falls back to the existing URL-scheme channels: on web and desktop dev builds, where `dart_bridge` is unavailable, hosts keep using a socket URL ([#6723](https://github.com/flet-dev/flet/pull/6723)) by @FeodorFitsner.

* `flet run` can now pass custom arguments to your app script: everything after a `--` separator is forwarded to the script instead of being parsed by Flet, and arrives there as `sys.argv[1:]` - e.g. `flet run --web main.py -- --dataset big.csv --verbose`. Previously there was no way to do this: the app was always launched as `python -u <script>` with no extra arguments, so a flag meant for the app was consumed by the CLI's own parser and rejected with `flet: error: unrecognized arguments: --verbose`. The arguments are re-applied on every hot reload and work in all run modes (desktop, `--web`, `--ios`, `--android`, and `-m` module invocations). Arguments that don't look like options can be passed without the separator (`flet run main.py big.csv`), and mistyped Flet options are still reported as errors - now with a hint to use `--` when they were meant for the app. See [Passing arguments to your app](https://flet.dev/docs/getting-started/running-app#passing-arguments-to-your-app) ([#6721](https://github.com/flet-dev/flet/pull/6721)) by @FeodorFitsner.

### Bug fixes

* Fix iOS apps built with `flet build ipa` crashing at startup with `Failed to lookup symbol 'serious_python_run': dlsym(RTLD_DEFAULT, serious_python_run): symbol not found`. `serious_python` shipped `dart_bridge` — which provides the in-process Dart↔Python transport — as a **static** library linked into the app executable. An iOS executable exports nothing to the dynamic symbol table by default and the release build strips local symbols, so the `dlsym` lookups that Dart (`DynamicLibrary.process()`) and Python (`import dart_bridge`) perform at runtime could not resolve. Only release/archive (device) builds under the Swift Package Manager path were affected — debug and simulator builds don't dead-strip, so the failure did not reproduce there, and Android was never affected (its `dart_bridge` is a dynamic `.so`, which exports its symbols). Bumps `serious_python` to **4.4.0**, which ships `dart_bridge` as a dynamic framework — embedded and signed into the app like `Python.xcframework`, with its symbols exported — and re-pins the bundled python-build snapshot to **20260727** (`dart_bridge` **1.5.1 → 1.6.1**, Pyodide 3.14 **314.0.2 → 314.0.3**); the bundled Python versions (**3.12.13 / 3.13.14 / 3.14.6**) are unchanged ([#6723](https://github.com/flet-dev/flet/pull/6723)) by @FeodorFitsner.

* Fix `MatplotlibChart` freezing permanently when its platform view is disposed with a frame in flight — the common trigger is switching to another tab inside the app, which races the frame stream: `DataChannel.send` on a disposed channel silently drops, so the frame's `[0xFF]` frame-applied ack never arrives and `_send_and_wait`'s unbounded await parks `MatplotlibChart._receive_loop` — the sole consumer of the frame queue — for the rest of the session, with no exception raised; remounting opens a fresh channel but the stale ack futures were never resolved, so the chart stayed frozen. `_capture_channel` now resolves all pending ack futures when a new channel is captured (a fresh channel means every pending ack belongs to the disposed one), unparking the producer instantly on remount, and the ack await is bounded by `FRAME_ACK_TIMEOUT` (5s; a healthy ack lands in milliseconds) — on expiry the frame is dropped and its future removed from the ack FIFO so subsequent acks keep resolving the right entries ([#6709](https://github.com/flet-dev/flet/issues/6709), [#6710](https://github.com/flet-dev/flet/pull/6710)) by @ForsakenDurian.
* Fix a system/edge-swipe back gesture exiting the whole host app instead of navigating back when it lands on an embedded `FletApp` (an app rendered inside another Flet app — e.g. a gallery host running example apps in-process). The embedded app's `WidgetsApp` (`MaterialApp`/`CupertinoApp`) ran the default `NavigationNotification` handler, which reported `SystemNavigator.setFrameworkHandlesBack(false)` for a nested app that couldn't pop (typically a single-view example) and swallowed the notification, so the OS finished the whole activity on back and the host never got to report that it could pop. An embedded page now lets that notification bubble to the host (which re-reports `canHandlePop`) and chains a `ChildBackButtonDispatcher` to the host Router, so a system back propagates to the host and pops the view that embeds it ([#6715](https://github.com/flet-dev/flet/pull/6715)) by @FeodorFitsner.
* Fix `page.window.maximized = True` intermittently reverting to unmaximized right after startup on macOS, when set in the same patch as `page.title` (e.g. `page.title = "My App"; page.window.maximized = True` in `main()`) ([#6712](https://github.com/flet-dev/flet/pull/6712)) by @davidlawson.
* Fix `flet build` picking a non-decodable icon/splash image when several files share a base name, producing a machine-dependent `NoDecoderForImageFormatException` from `flutter_launcher_icons`. When an app's `assets` held, say, both `icon.png` and `icon.svg`, `find_platform_image` selected the first match from `glob.glob(...)` — whose order is filesystem-dependent — so the same app could pick `icon.png` on one machine and `icon.svg` on another (SVG is vector and can't be decoded by the raster icon/splash generators), turning a working build into a crash purely based on directory listing order. Candidates are now filtered to formats the generators can actually decode (`.svg` is dropped everywhere; `.icns` stays macOS-only and `.ico` Windows-only) and ranked so a raster image (`.png` first) always wins, making the choice deterministic across machines. When the only supplied image is an SVG (no raster sibling), it's skipped with a build-log warning and the default Flet icon is used instead of crashing ([#6707](https://github.com/flet-dev/flet/pull/6707)) by @FeodorFitsner.
* Fix modal controls (`AlertDialog`, `CupertinoAlertDialog`, `BottomSheet`, `CupertinoBottomSheet`) crashing to a black screen with "setState()/markNeedsBuild() called during build" when they close in the same frame that another route or overlay opens — e.g. dismissing a bottom sheet and showing a `SnackBar` from one handler. The close path popped the route synchronously during `build`, so the exit animation notified a listener that was mid-build. Each modal now tracks its own `ModalRoute` and closes it in a post-frame callback, popping *that* route (never the topmost one); `View`'s confirm-pop pops its own route too, so a modal dismissed in the same tick as a view pop can no longer dismiss the wrong one ([#6714](https://github.com/flet-dev/flet/pull/6714)) by @FeodorFitsner.

## 0.86.2

### Bug fixes

* Fix code edits not taking effect under `flet debug android`: after re-running the command, the app kept executing the previously-unpacked, stale code instead of your changes. `flet debug` rebuilds and reinstalls the same-version APK on each iteration (`flutter run` does an update install that preserves app data), and `serious_python`'s on-device extraction cache — keyed only on `versionName+versionCode` — never saw the version change, so it skipped re-unpacking the new `app.zip`. Bumps `serious_python` to 4.3.4, which folds the APK's `lastUpdateTime` into that cache key so every (re)install re-extracts the current code while ordinary relaunches still hit the cache. `flet build apk` was never affected ([#6682](https://github.com/flet-dev/flet/issues/6682)) by @FeodorFitsner.
* Fix an embedded `FletApp` (an app rendered inside another Flet app — e.g. a preview or gallery host that runs example apps in-process) not refreshing its UI in response to events. Auto-update mode was tracked as `components_mode` on a single process-global `context` singleton, so a host app that rendered via `page.render`/`page.render_views` turned components mode on process-wide and `context.auto_update_enabled()` then returned `False` for the *embedded* app too — any handler that mutated a control without calling `.update()` (the common imperative style, including all `page.services` sensor readings) silently never re-rendered. Event dispatch also ran in a fresh task whose page context var could carry a different session's page, so context-derived state resolved against the wrong session. `components_mode` is now stored per-`Session`, and `Session.dispatch_event` binds the page context to its own session before invoking handlers, so multiple Flet apps sharing one process keep independent update behavior ([#6699](https://github.com/flet-dev/flet/pull/6699)) by @FeodorFitsner.
* Modernize examples for 0.86: replace the removed `TextField.error_text` with `error` (chat tutorial, `mind_queue`, `palette_editor`), and declare the device permissions each sensor example needs to run on-device — `NSMotionUsageDescription` on iOS for the motion/barometer sensors and `android.permission.VIBRATE` for HapticFeedback ([#6699](https://github.com/flet-dev/flet/pull/6699)) by @FeodorFitsner.
* Fix opening a `flet run --ios` / `--android` app URL in a desktop browser: the page loaded but stayed on the boot screen, endlessly retrying a WebSocket connection to `ws://<host>:<port>/ws`. Mobile-mode apps are mounted under a non-root path (e.g. `/counter/main.py`), so the real WebSocket route lives at `/counter/main.py/ws` - but since 1.0 Alpha the FastAPI wrapper always passed the bare default `ws` endpoint name into `FletStaticFiles`, bypassing its mount-path-aware fallback, and `index.html` got patched with `flet.webSocketEndpoint="ws"`, which the web client resolves against the server root. The native iOS/Android client derives the path from the page URL and was unaffected. A relative WebSocket endpoint is now resolved against the app mount path when patching `index.html`, fixing browser access to any Flet web app mounted under a non-root path (`--ios`/`--android`, `flet run --name`, or a `flet_web.fastapi` app mounted at a sub-path) ([#6699](https://github.com/flet-dev/flet/pull/6699)) by @FeodorFitsner.
* Fix web `RawImage` and `MatplotlibChart` animations flooding the console with uncatchable engine exceptions (and breaking the animation) after the browser tab was backgrounded for a while and then refocused. On Flet web the frame producer runs in a Pyodide worker (or on a remote server over a WebSocket) that the browser never throttles, while the client's Flutter frame pipeline is suspended whenever the tab is hidden - so `setState` schedules frames that never paint and the post-frame callbacks that dispose replaced `ui.Image`s never fire. Decoded images and pending disposals then pile up unbounded in the Dart heap and flush into the engine all at once on resume, one exception per queued frame. This is a client-side accumulation independent of transport, so it also affected native windows minimized with an animation running. Fixed in two layers: (1) a shared `FrameStreamVisibility` client-side mixin - used by both `RawImage` and `flet-charts`' `MatplotlibChartCanvas` - stops decoding/uploading and frees replaced images immediately while hidden (keeping only cheap offscreen state up to date, so incremental matplotlib diffs stay correct), then presents just the latest frame on resume; (2) a new `page.wait_until_visible()` gate (driven by `on_app_lifecycle_state_change`, alongside a `page.app_visible` property) that the streaming controls await internally, so producer loops park while hidden instead of rendering frames a suspended client can only discard ([#6691](https://github.com/flet-dev/flet/issues/6691)) by @FeodorFitsner.
* Fix `flet build` / `flet publish` flooding non-interactive logs (CI, cloud build, any piped stdout) with thousands of progress-spinner frames, and fix the `--no-rich-output` flag not actually producing plain output. The CLI's rich `Console` was created with `force_terminal=True` whenever the `FLET_CLI_NO_RICH_OUTPUT` env var was unset, which forces the `Live` status spinner to repaint even when stdout isn't a TTY — so in a pipe every animation frame lands on its own line (e.g. hundreds of `( ●    ) Initializing web build...` lines). And the `--no-rich-output` CLI flag never reached that console at all: it's parsed per-command, after the module-level `console` is already built, so it only suppressed emojis while color and the spinner kept going. Now the console auto-detects the terminal (`force_terminal=None`) — interactive terminals keep the animated spinner while piped output stays quiet — and both `FLET_CLI_NO_RICH_OUTPUT` and `--no-rich-output` (detected from `sys.argv` at import) force fully plain output ([#6704](https://github.com/flet-dev/flet/pull/6704)) by @FeodorFitsner.

### Improvements

* Flutter updated to [3.44.7](https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3447).
* Fix `flet_video.Video` resetting its `volume` (and `pitch`, `playback_rate`, `shuffle_playlist`, `playlist_mode`, `subtitle_track`) to the player's defaults after toggling `visible` off then on — e.g. `volume` jumped back to `100`. Hiding a `Video` disposes its native `media_kit` player and showing it recreates a fresh one at default settings; the "last-applied" tracking now lives with the player (not the persistent control model) and is reset on recreation, so `build()` re-applies every setting to the new player ([#6683](https://github.com/flet-dev/flet/issues/6683), [#6694](https://github.com/flet-dev/flet/pull/6694)) by @ndonkoHenri.
* Fix `SearchBar.on_tap_outside_bar` not firing when the user tapped outside the *open* search view. That case now has a dedicated `SearchBar.on_tap_outside_view` event (fired when tapping outside the open view, e.g. to dismiss it), and `on_tap_outside_bar` is documented to match what it actually does: fire while the bar is focused and the view is closed, like `TextField.on_tap_outside` ([#6593](https://github.com/flet-dev/flet/issues/6593), [#6697](https://github.com/flet-dev/flet/pull/6697)) by @ndonkoHenri.
* Add a `--android-legacy-packaging` flag (and `[tool.flet.android].legacy_packaging` setting) to `flet build apk`/`aab` for opting into legacy Android native-library packaging. By default (modern packaging), native `.so` files are stored uncompressed and page-aligned in the APK and memory-mapped directly at runtime, which typically gives a smaller install and Play Store download but a larger raw `.apk` file. Enabling this option sets `useLegacyPackaging = true` so the `.so` are compressed inside the APK and extracted to disk on install: the raw `.apk` file is smaller (handy when side-loading), at the cost of a larger on-device install and slower native-library loading. The extraction directory is exposed to Python as `ANDROID_NATIVE_LIBRARY_DIR`, which can help custom native-library consumers that require a real filesystem path. See [Native library packaging](https://flet.dev/docs/publish/android#native-library-packaging-modern-vs-legacy) ([#6698](https://github.com/flet-dev/flet/issues/6698), [#6703](https://github.com/flet-dev/flet/pull/6703)) by @FeodorFitsner.

## 0.86.1

### Improvements

* `flet-mcp`'s `get_api` tool now covers **top-level callables** — the app entry point (`run`), reactive hooks (`use_state`, `use_ref`, `use_effect`, …), and decorators (`component`, `memo`, `observable`) — which previously returned `not found` because only classes were indexed. A new `functions` bucket in the API builder extracts each package's re-exported public callables and renders them with a `signature:` line. `get_api` also **resolves enum member lookups inline**: `get_api("Colors", query="RED")` now returns the matching members instead of erroring with a redirect to `search_enum_members`. Both changes remove wasted agent round-trips observed in production usage ([#6680](https://github.com/flet-dev/flet/pull/6680)) by @FeodorFitsner.

### Bug fixes

* Fix `flet build windows` failing on non-UTF-8 system locales (e.g. Simplified-Chinese Windows, code page 936/GBK) with `warning C4819` escalated to `error C2220` while compiling a plugin's Windows sources. A non-ASCII character in a plugin source (e.g. an em dash in a comment) couldn't be decoded under the system code page, and the build template's `/WX` (warnings-as-errors) turned it fatal. The Windows build template now compiles all targets with `/utf-8`, so every plugin — including third-party ones flet doesn't control (e.g. `connectivity_plus`) — reads its sources as UTF-8 regardless of the build machine's code page. Also bumps `serious_python` to 4.3.3, which removes the character from its own plugin at the source ([#6686](https://github.com/flet-dev/flet/issues/6686)) by @FeodorFitsner.
* Fix the cryptic `shutil.ReadError: ... is not a zip file` failure in web apps when the app package download fails. The Pyodide worker piped the `pyfetch(app_package_url)` response straight into `unpack_archive()` without a status check, so any non-2xx response (transient server 500, expired auth 401, deleted app 404) wrote the JSON/HTML error body to a temp file and crashed while unpacking it. The worker now checks `response.ok` and raises a readable `Failed to download app package: HTTP <status> <url> — <body>` error, including the first 200 chars of the error body. Applied to both the Flet web client and the `flet build` template ([#6680](https://github.com/flet-dev/flet/pull/6680)) by @FeodorFitsner.
* Remove unused `BasePage` return type and import from `BaseControl` and `ControlEvent` ([#6606](https://github.com/flet-dev/flet/pull/6606)) by @Iaw4tch.
* Fix `GestureDetector.allowed_devices` crashing with `type 'List<dynamic>' is not a subtype of type 'List<String?>?'` and preventing the control from rendering. Property values are deserialized from JSON as `List<dynamic>`, but the value was read via `get<List<String?>>(...)`, whose reified cast fails because a `List<dynamic>` is not a `List<String?>`. It's now read as `List<dynamic>` and each entry is converted to a string before parsing, restoring `supportedDevices` filtering for Flutter's `GestureDetector` ([#6684](https://github.com/flet-dev/flet/pull/6684)) by @TURBODRIVER.

## 0.86.0

### New features

* Add support for **Python `multiprocessing` in packaged Flet desktop apps** built with `flet build macos`, `flet build windows`, and `flet build linux`. `multiprocessing` APIs such as `Process`, `ProcessPoolExecutor`, the `spawn`/`forkserver` start methods, and the resource tracker now work in packaged desktop apps. Previously, worker processes re-executed `sys.executable`, which pointed to the app binary itself, causing each worker to launch another GUI app instance and hang. Flet desktop runners now detect CPython multiprocessing child command lines before Flutter starts and divert them to a headless embedded Python interpreter via `dart_bridge` 1.5.0+. The Python bootstrap also runs the app module as the real `sys.modules["__main__"]` with `python -m` semantics, so top-level worker functions in `main.py` can be pickled correctly. When using `multiprocessing`, your app must follow normal Python multiprocessing rules: guard `ft.run(...)` with `if __name__ == "__main__":`, define worker functions at module top level, and do not access Flet UI objects from worker processes. See the new [Multiprocessing](https://docs.flet.dev/cookbook/multiprocessing) cookbook page. Mobile platforms remain unsupported because iOS and Android do not allow apps to spawn arbitrary child processes ([#4283](https://github.com/flet-dev/flet/issues/4283), [#6577](https://github.com/flet-dev/flet/pull/6662)) by @ndonkoHenri.
* Multi-version bundled CPython support in `flet build` and `flet publish`. Pick the runtime your app ships with via the new `--python-version` flag (3.12 / 3.13 / 3.14), or let it be derived from `[project].requires-python` in your `pyproject.toml`; defaults to the latest supported stable (currently 3.14). The matching CPython-standalone build, Pyodide release (0.27.7 / 0.29.4 / 314.0.1), and Emscripten wheel platform tag are all resolved from `flet-dev/python-build`'s date-keyed manifest. Adding a future pre-release CPython line (e.g. 3.15 beta) is a one-row append with `prerelease=True` — opt-in only via an explicit `--python-version 3.15` or `requires-python = "==3.15.*"`, never the auto-resolved default. Requires `serious_python` >= 4.0.0, now pinned in the `flet build` template. See the new [Choosing a Python version](https://flet.dev/docs/publish#choosing-a-python-version) docs section ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* Add `ft.DataChannel`: dedicated byte channels for widgets that move bulk binary data (image frames, audio buffers, ML tensors) between Dart and Python, bypassing the MsgPack control protocol. The Dart side opens a channel via `FletBackend.of(context).openDataChannel()` and announces it to Python by firing a `data_channel_open` control event with `{channel_name, channel_id}`; the Python side declares `on_data_channel_open: Optional[ft.EventHandler[ft.DataChannelOpenEvent]]` and captures the channel via `self.get_data_channel(e.channel_id)`. Backed by a dedicated `PythonBridge` per channel in embedded native mode (4–7 GiB/s on M2 Pro) and by the default `ProtocolMuxedDataChannelFactory` in dev / web modes (raw-byte frames muxed over the active Flet protocol transport with a 1-byte type discriminator). Pyodide gets zero-copy outbound sends via `postMessage` Transferable ArrayBuffer. First consumer: `flet-charts` `MatplotlibChartCanvas`, migrated from `_invoke_method` PNG dispatch to a 1-byte-opcode data channel ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* **In-process Python transport (`dart_bridge` FFI).** `package:flet` gains a third protocol transport alongside the UDS / TCP socket servers: it can run Flet's MsgPack protocol over an in-process `dart_bridge` byte channel via a `FletApp(channelBuilder: …)` seam (the `flet` package stays Python-independent — it doesn't depend on `serious_python` or know about `PythonBridge`; the embedder wires the channel). `serious_python` >= 3.0.0 uses this seam to embed the Python interpreter **in-process** instead of talking to it over a localhost socket, and the `flet build` template migrates from sockets to the FFI transport. On Android, where the OS may keep the process alive across a back-button quit and restart only the Dart VM, the transport rebinds to the new VM's `dart_bridge` ports on a session-restart signal (`libdart_bridge` >= 1.3.0) — the Python process and its in-memory state are preserved and the Flet session is rebuilt from `REGISTER_CLIENT` ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* Add `flet clean` command that deletes the `build` directory of a Flet app — the Flutter bootstrap project, cached artifacts, and generated output — in a single step ([#6233](https://github.com/flet-dev/flet/issues/6233), [#6590](https://github.com/flet-dev/flet/pull/6590)) by @ndonkoHenri.
* Add `compression_quality` to `FilePicker.pick_files()` for selecting the image compression quality used by supported platforms ([#6573](https://github.com/flet-dev/flet/pull/6573)) by @ndonkoHenri.
* Add `ConsentManager` to `flet-ads` for gathering user consent (e.g. GDPR/EEA) via Google's User Messaging Platform (UMP) before requesting ads ([#6569](https://github.com/flet-dev/flet/issues/6569), [#6615](https://github.com/flet-dev/flet/pull/6615)) by @ndonkoHenri.
* Add `ft.RawImage`: a high-bandwidth pixel-frame display control for Pillow output, NumPy arrays, camera frames and procedural graphics. Frames stream over a dedicated `ft.DataChannel` instead of the control protocol: raw premultiplied RGBA straight to a GPU texture on local transports (desktop, `flet run`, Pyodide), automatic PNG fallback on remote `flet-web` sessions. The awaitable `render(pil_or_numpy)` / `render_rgba(w, h, bytes)` / `render_encoded(png_jpeg_webp_bytes)` methods resolve when the client has displayed the frame, so a plain `while True: await ri.render(...)` loop self-paces to display speed. Premultiplied-alpha conversion runs in Pillow's C loops with an opaque fast-path; Pillow and NumPy remain optional. The last frame is retained and replayed on remount, mirroring `Image.src`. Ships with five gallery examples (photo viewer, plasma, Pillow paint, Mandelbrot explorer, Game of Life) and a [docs page](https://flet.dev/docs/controls/rawimage) with `RawImage` vs `Image` guidance ([#6674](https://github.com/flet-dev/flet/pull/6674)) by @FeodorFitsner.

### Improvements

* **Swift Package Manager for iOS/macOS builds (on by default).** `flet build` / `flet debug` now integrate the embedded Python runtime via SPM instead of CocoaPods (CocoaPods goes read-only in December 2026). Flet **auto-falls back to CocoaPods** when the app depends on a package that isn't SPM-ready — currently `flet-video` (media_kit) — since Flutter then builds the whole app with CocoaPods. Force CocoaPods for other non-SPM packages with `--no-swift-package-manager` (or `swift_package_manager = false` under `[tool.flet]`). Flet does **not** change Flutter's global SPM configuration; the setting only selects how `serious_python` stages the runtime to match. When SPM is used (it has no `pod install` hook), `flet build` sets `SERIOUS_PYTHON_DARWIN_SPM` so `serious_python`'s `package` step stages the runtime (Python/dart_bridge xcframeworks, the iOS native extensions, and the stdlib/site-packages/app resources) into the plugin's `Package.swift` layout on the host before `flutter build`, and exports the `SP_NATIVE_SET` cache-bust key into the build. Requires the SPM-capable `serious_python` release ([#6608](https://github.com/flet-dev/flet/pull/6608)).
* **Smaller Android apps with no native-packaging config.** `flet build apk`/`aab` consume serious_python's new Android packaging: Python extension modules load **memory-mapped directly from the APK** (no extraction to disk), and pure Python ships in stored asset zips read via `zipimport`, so the standard library is no longer duplicated per ABI. Apps no longer need `useLegacyPackaging` / `keepDebugSymbols` — the `flet build` Android template drops them; just use `minSdk 23+`. New `--android-extract-packages` flag and `[tool.flet.android].extract_packages` ship "path-hungry" packages — those that read bundled data via `__file__` / `pkg_resources` instead of `importlib.resources` — extracted to disk instead of inside the zip (most packages, including `certifi`, are zip-safe and need no entry). Requires `serious_python` with the native-mmap packaging (dart_bridge 1.4.0) ([#6601](https://github.com/flet-dev/flet/pull/6601)).
* Pyodide is no longer pre-baked into the `flet build` template. Each `flet build web` / `flet publish` run downloads the matching `pyodide-core-<version>.tar.bz2` (plus the runtime `micropip` and `packaging` wheels) into a per-version cache at `~/.flet/pyodide/<version>/` and copies the files into the build output. Subsequent builds reuse the cache; the older `0.27.5` bundle previously shipped in the cookiecutter template is gone ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* The supported Python / Pyodide / dart_bridge versions are loaded on demand from `flet-dev/python-build`'s date-keyed `manifest.json` (fetched once and cached under `~/.flet/cache`), the single source of truth shared with `serious_python` — replacing flet's hand-mirrored version table. `flet build` forwards only `SERIOUS_PYTHON_VERSION` and lets `serious_python` derive the full version / build date / dart_bridge version from its own committed snapshot. The module exposes `get_supported_python_versions()` / `get_default_python_version()` (the previous `SUPPORTED_PYTHON_VERSIONS` / `DEFAULT_PYTHON_VERSION` constants are removed) ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* `flet --version` shows just the Flet and Flutter versions; the static `Pyodide: …` line and the global `flet.version.pyodide_version` export are removed (the supported Python / Pyodide set now lives in python-build's manifest, not the CLI output) ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* `flet --version --json` emits a machine-readable document — Flet/Flutter versions and the Linux build dependencies — for CI to read via `jq` instead of importing Flet internals with `python -c`. (The supported Python/Pyodide table is no longer included; it comes from python-build's manifest.) The canonical Linux apt dependency list moved from `flet.utils.linux_deps` (runtime package) to `flet_cli.utils.linux_deps` (build tooling) ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* `client/web/python.js` and the build template's `python.js` no longer hardcode `defaultPyodideUrl`. `patch_index.py` now injects `flet.pyodideUrl` per build (CDN URL by default, or the local `pyodide/pyodide.js` path under `--no-cdn`) so the runtime URL always tracks the resolved Pyodide release ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* Stream-oriented Flet protocol transports (UDS / TCP used by `flet run` dev mode) now use length-prefixed framing instead of streaming `msgpack.Unpacker.feed`. Combined with a new 1-byte type discriminator at the head of every packet (`0x00` = MsgPack control frame, `0x01` = raw DataChannel frame), this unifies framing across all transports (sockets, WebSocket, `dart_bridge` FFI, Pyodide `postMessage`). `StreamingMsgpackDeserializer` is removed from `package:flet`; each inbound packet is one complete MsgPack value, decoded one-shot via `msgpack.deserialize(bytes)` ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* Bump the bundled Flutter to **3.44.2** (from 3.41.7). The Flet client and the `flet build` template migrate to Flutter 3.44's built-in Kotlin (the Android app no longer applies the Kotlin Gradle plugin itself) and Java 17; the client's Gradle wrapper moves to 8.14 ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* **Raw RGBA Matplotlib frames on local transports.** `MatplotlibChart` now skips per-frame diffing and PNG encode/decode when the client runs on the same machine: uncompressed RGBA full frames stream straight from Agg's buffer over the chart's `DataChannel` (new `0x04` opcode) and are displayed with a single `decodeImageFromPixels` + swap on the Dart side. A 1600×1000 @ DPR 2 figure (24 MB/frame) over a local socket goes from 7.4 to 18.7 fps, leaving matplotlib's own render as the dominant per-frame cost; remote WebSocket clients keep the compact PNG full+diff pipeline. The format is auto-selected via the new `Connection.local_data_transport` capability flag (set by the socket, `dart_bridge` and Pyodide transports). Also fixes O(n²) length-prefixed packet reassembly in the Dart socket transport — multi-MB frames arrive in dozens of chunks and previously re-flattened the accumulation buffer on every chunk ([#6673](https://github.com/flet-dev/flet/pull/6673)) by @FeodorFitsner.
* `flet build web` and `flet publish` now default the web renderer to `canvaskit` instead of `auto`. With `auto`, Chromium selects the dart2wasm/skwasm renderer, whose JS↔Dart typed-data boundary costs make byte-streaming Pyodide apps (matplotlib frames, `RawImage`) ~6–7x slower per frame; pass `--renderer auto` or set `[tool.flet.web].renderer` to restore the old behavior. Also fixes `tool.flet.web.renderer` being ignored by `flet publish` (shadowed by an argparse default) ([#6673](https://github.com/flet-dev/flet/pull/6673)) by @FeodorFitsner.
* **Faster mobile cold start: `import flet` is now lazy.** The `flet` package previously executed its full ~270-module public API eagerly on `import flet`; it now resolves public names on first access via a module-level `__getattr__` (PEP 562), so an app loads only the modules it actually uses. On a mid-range Android device this cut `import flet` from ~2.0s to ~0.15s. The eager subsystem clusters that `Page` pulled in (auth, components/hooks, Cupertino controls) are deferred too. Type checkers, IDEs, and `from flet import *` are unaffected ([#6597](https://github.com/flet-dev/flet/pull/6597)) by @FeodorFitsner.

### Breaking changes

* **App files now ship unpacked in a read-only bundle, and the storage directories were reworked** (requires `serious_python` >= 4.0.0, now pinned in the `flet build` template). Your Python sources ship **unpacked inside the app bundle** next to the stdlib/site-packages (no first-launch `app.zip` extraction) on macOS/iOS/Windows/Linux; on Android they ship as a *stored* `app.zip` asset unpacked once on first launch; web is unchanged. The app directory is now **read-only**, so the Python program's **working directory** moved to a writable, app-private data dir. `FLET_APP_STORAGE_DATA` now maps to the OS *application support* dir (a `data` subdir) instead of the user's Documents folder and is the cwd; `FLET_APP_STORAGE_TEMP` now points to the OS temp dir (was the cache dir) and a new `FLET_APP_STORAGE_CACHE` exposes the cache dir. `flet run` sets the dev cwd to a hidden, git-ignored `<project>/.flet/storage/data`. Relative **reads** of bundled files (`open("seed.json")`) must move to `__file__`/`importlib.resources` or `assets/`. See the [app files unpacked / storage dirs](/docs/updates/breaking-changes/v0-86-0/app-files-unpacked-read-only-bundle) guide ([#6608](https://github.com/flet-dev/flet/pull/6608)) by @FeodorFitsner.
* `flet build` and `flet publish` now bundle CPython 3.14 by default (previously 3.12, implicit via the old single-version `serious_python`). Existing apps that depend on native wheels without 3.14 binaries should pin explicitly with `--python-version 3.12` (CLI), `requires-python = ">=3.12,<3.13"` (pyproject), or `SERIOUS_PYTHON_VERSION=3.12` in the build environment ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* Android builds now include only the ABIs the bundled Python supports, sourced per-version from python-build's manifest (`pythons.<short>.android_abis`) rather than hardcoded in flet. As of python-build `20260630`, `armeabi-v7a` (32-bit ARM) is published for **3.12, 3.13 and 3.14**, so all three build it by default; an explicit `--arch <abi>` is validated against the selected Python's supported set and fails with a clear error otherwise ([#6578](https://github.com/flet-dev/flet/pull/6578)) by @ndonkoHenri.
* `flet build` / `flet publish` now **compile your app and packages to `.pyc` by default** (previously off). This removes per-launch bytecode recompilation — a significant cold-start win, especially on mobile where pure Python is imported from a stored zip (`zipimport`) and can't cache bytecode back to disk, so every module would otherwise recompile from source on each launch. The CLI flags gain `--no-compile-app` / `--no-compile-packages` (via `argparse.BooleanOptionalAction`; the existing `--compile-app` / `--compile-packages` still work), and `[tool.flet.compile].app` / `.packages` now default to `true`. Pass `--no-compile-*` or set them to `false` to restore the old behavior (faster iterative builds, or keeping `.py` source in the bundle). Compiled web builds were verified to load in Pyodide (bundled CPython and Pyodide share the same minor version). See the [compile-on-by-default](/docs/updates/breaking-changes/v0-86-0/compile-on-by-default) guide ([#6598](https://github.com/flet-dev/flet/pull/6598)) by @FeodorFitsner.
* Flet protocol wire format on stream-oriented transports (UDS / TCP) is incompatible with pre-0.86 servers and clients. Every packet now starts with a 4-byte little-endian length prefix and a 1-byte type discriminator (`0x00` = MsgPack control frame, `0x01` = raw DataChannel frame). WebSocket / `postMessage` / `dart_bridge` transports keep native message boundaries and only gain the type byte. The Flet CLI dev server and the in-process Python runtime are upgraded in lockstep — running `flet run` with mismatched `flet` versions across CLI and runtime is no longer supported. See the [DataChannel protocol framing upgrade](/docs/updates/breaking-changes/v0-86-0/data-channel-protocol-upgrade) guide. The `MatplotlibChartCanvas` widget transports its full / diff / clear frames via a `DataChannel` rather than `_invoke_method` arguments — visually identical, but custom code that subclassed it and overrode the apply methods may need updating ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.

### Deprecations

* Deprecate the `--clear-cache` flag of `flet build` and `flet debug`; use the new `flet clean` command instead. The flag remains functional but now emits a deprecation warning, and is scheduled for removal in `0.89.0` ([#6233](https://github.com/flet-dev/flet/issues/6233), [#6590](https://github.com/flet-dev/flet/pull/6590)) by @ndonkoHenri.

### Bug fixes

* Fix a debug-mode `'!_dirty': is not true` assertion (`EXCEPTION CAUGHT BY WIDGETS LIBRARY` in `_BootOverlay`) thrown by apps built or debugged from the `flet build` template when the app becomes ready. With the default `boot_screen.fade_out_duration` of 0 the overlay's zero-duration `AnimatedOpacity` completed synchronously, firing `onEnd` — and its `setState` — in the middle of the overlay's own rebuild. The overlay is now removed in a single state update when no fade is configured; non-zero fade durations still animate as before. Debug-mode only: the assertion is compiled out of release builds ([#6666](https://github.com/flet-dev/flet/pull/6666)) by @FeodorFitsner.
* Fix `flet build` failing on Windows when a dependency is pulled in via `[tool.flet.<platform>].dev_packages` (or any local-path install): the rewritten `<pkg> @ file://<path>` URL now uses `Path.as_uri()`, producing the correct `file:///D:/...` three-slash form instead of `file://D:\...`, which pip on Windows parsed as a UNC path and aborted with `OSError: [Errno 2] No such file or directory: '\\\\D:\\a\\...'` ([#6577](https://github.com/flet-dev/flet/pull/6577)) by @FeodorFitsner.
* Fix `flet build web --python-version 3.13` failing to match any Pyodide-built native wheel. The 3.13 row in the Python version registry was set to Pyodide platform tag `pyodide-2025.0-wasm32`, but Pyodide actually publishes 0.29 wheels under `pyemscripten_2025_0_wasm32` (the `pyodide_` → `pyemscripten_` prefix transition happened at 0.28/0.29, not at 314.0). Corrected to `pyemscripten-2025.0-wasm32` so pip's wheel selection picks up the correct tags ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* `flet build` now cleans the build directory when the bundled Python version changes between builds, preventing stale compiled bytecode from the previous version crashing the app at runtime with `ImportError: bad magic number` ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* Fix locating Flet controls by their user-assigned `key` in tests. `ValueKey(control.key)` was constructed as `ValueKey<Object>`, and Flutter's runtimeType-strict `ValueKey.==` never matches that against the `ValueKey<String>` the rendered widget carries — so `find.byKey(Key('foo'))` (flutter_test) and `find_by_key('foo')` (Flet tester) located 0 widgets. The `ValueKey` is now built with the value's concrete type (String → `ValueKey<String>`, int → `ValueKey<int>`, …) on both the Dart and Python sides ([#6601](https://github.com/flet-dev/flet/pull/6601)) by @FeodorFitsner.
* Fix `flet build apk` / `flet build aab` with `--arch` packaging native libraries for *all* Android ABIs instead of only the requested ones. The requested architectures are now forwarded to Flutter as `--target-platform` (so `--split-per-abi` builds only the requested splits), unrequested ABI directories are excluded from the artifact via `packaging.jniLibs.excludes`, Android `--arch` values are validated against the bundled Python's supported ABIs, multiple `--arch` values now correctly reach `serious_python` (comma-joined), and stale artifacts from previous builds are no longer copied into the output directory ([#6567](https://github.com/flet-dev/flet/issues/6567), [#6578](https://github.com/flet-dev/flet/pull/6578)) by @ndonkoHenri.
* Fix repeated `--arch`, `--source-packages` and `--permissions` flags in `flet build` keeping only the values of the last occurrence (`action="extend"` on each) ([#6578](https://github.com/flet-dev/flet/pull/6578)) by @ndonkoHenri.
* Fix `flet build apk` failing at `mergeDebugNativeLibs` with `N files found with path 'lib/<abi>/libc++_shared.so'` when an app combines `serious_python_android` with another Flutter plugin that also bundles the NDK C++ runtime ([#6570](https://github.com/flet-dev/flet/issues/6570), [#6571](https://github.com/flet-dev/flet/pull/6571)) by @ndonkoHenri.
* Specify `handler` signatures in `subscribe` and `subscribe_topic` methods of `PubSubClient` for better type checking ([#6549](https://github.com/flet-dev/flet/pull/6564)) by @Iaw4tch
* Fix `FilePicker.pick_files()` on web for slow network shares or slow machines: pass `cancel_upload_on_window_blur=False` to prevent valid file selections from being reported as cancelled when the browser window loses focus during file picking ([#771](https://github.com/flet-dev/flet/issues/771), [#6573](https://github.com/flet-dev/flet/pull/6573)) by @ndonkoHenri.
* Support `PagePlatform.ANDROID_TV` in `Page.get_device_info()` retrieval ([#6604](https://github.com/flet-dev/flet/pull/6604)) by @bl1nch.
* Fix `ProgressRing.year_2023` being ignored, so the control correctly switches between the latest and 2023 Material Design appearances ([#6614](https://github.com/flet-dev/flet/issues/6614), [#6602](https://github.com/flet-dev/flet/pull/6602)) by @ndonkoHenri.
* `flet build ipa` / `ios` apps that ship ctypes packages with plain `.dylib` shared libraries (e.g. `llama-cpp-python`) now load them on the **iOS simulator** instead of failing at launch with a `dlopen` platform mismatch (`have 'iOS', need 'iOS-simulator'`); the iOS runtime also now bundles the `_multiprocessing` extension (importable, not spawnable). Bumps the pinned bundle to `serious_python` 4.2.1 / python-build `20260701` ([serious_python#223](https://github.com/flet-dev/serious-python/pull/223)) by @ndonkoHenri, @FeodorFitsner.
* Improve performance of checking added/removed controls in Session.patch_control from O(N²) to O(N) ([#6651](https://github.com/flet-dev/flet/pull/6651)) by @davidlawson.
* Fix stateful controls inside `ResponsiveRow` (video players, WebViews, scroll positions) losing their state whenever a window resize crossed a breakpoint and the layout switched between a single row and wrapping ([#6661](https://github.com/flet-dev/flet/issues/6661), [#6663](https://github.com/flet-dev/flet/pull/6663)) by @FeodorFitsner.

### Documentation

* Improve `FilePicker.save_file()` documentation: on desktop, passing `src_bytes` writes those bytes to the selected file ([#6573](https://github.com/flet-dev/flet/pull/6573)) by @ndonkoHenri.

## 0.85.3

### Improvements

* Allow `[tool.flet.android.permission]` values to be TOML inline tables in addition to booleans — each `key = "value"` entry adds an `android:<key>="<value>"` attribute to the generated `<uses-permission>` element, unlocking modifiers like `android:maxSdkVersion` and `android:usesPermissionFlags` that real-world Android permissions (e.g. Bluetooth LE) require. The boolean form and the `--android-permissions` CLI flag are unchanged; a non-empty inline table is always emitted, an empty table (`{}`) is treated as `false`, and invalid value types fail the build with a clear error ([#6550](https://github.com/flet-dev/flet/issues/6550), [#6551](https://github.com/flet-dev/flet/pull/6551)) by @FeodorFitsner.
* Add `[tool.flet.android.provider]` for declaring custom `<provider>` entries in the generated `AndroidManifest.xml`. Each table key is the provider's `android:name`; entries become `android:<key>="<value>"` attributes on the generated element. A reserved `meta_data` sub-table emits nested `<meta-data>` children (scalar values render as `android:value="…"`; inline-table values render as `android:<k>="<v>"` so `android:resource="@xml/…"` works). `false` / `{}` skip the entry; `true` and invalid value types fail the build with a clear error. The built-in `androidx.core.content.FileProvider` block is unchanged ([#6556](https://github.com/flet-dev/flet/issues/6556), [#6559](https://github.com/flet-dev/flet/pull/6559)) by @FeodorFitsner.
* Upgrade the bundled Pyodide runtime in the `flet build web` template from `0.27.5` to `0.27.7` (includes `micropip` `0.9.0`) ([#6549](https://github.com/flet-dev/flet/pull/6549)) by @FeodorFitsner.
* Drop generated `web/canvaskit/` build artifacts (`canvaskit.js`/`.wasm`/`.symbols` and the `chromium/` and `skwasm`/`skwasm_st` variants) from the `flet build web` template — these are produced by the Flutter web build and should not have been committed into the cookiecutter template ([#6549](https://github.com/flet-dev/flet/pull/6549)) by @FeodorFitsner.
* Cache the downloaded `flet-build-template.zip` across builds. The build template is bound to an exact Flet version and is immutable, so on every `flet build` / `flet debug` after the first, the CLI now uses a previously-downloaded zip from `$FLET_CACHE_DIR/build-template/v<flet-version>/` (defaulting to `~/.flet/cache/build-template/v<flet-version>/`) instead of re-fetching it via cookiecutter. The CLI also exports `FLET_CACHE_DIR` into the child Gradle process, so `serious_python_android` >= 1.0.1 lands its Python dist tarballs (`python-android-dart-<py>-<abi>.tar.gz`) in the same cache root by default — fixing the multi-minute "Creating app shell" / `downloadDistArchive_*` delay on every Android debug build. Custom `--template` URLs and the local-dev template path are unchanged ([#6555](https://github.com/flet-dev/flet/discussions/6555), [#6558](https://github.com/flet-dev/flet/pull/6558)) by @FeodorFitsner.
* Bump the bundled build template's `serious_python` dependency from `1.0.0` to `1.0.1` so Android builds pick up the new persistent Python-tarball cache + conditional-GET revalidation introduced in [`serious_python` 1.0.1](https://github.com/flet-dev/serious-python/blob/main/src/serious_python_android/CHANGELOG.md) ([#6558](https://github.com/flet-dev/flet/pull/6558)) by @FeodorFitsner.

### Bug fixes

* Fix `flet.Router`'s default `on_view_pop` navigating to the wrong URL when an `outlet=True` layout sits between two views in `manage_views=True` mode. Popping such a view now targets the previous view entry's resolved URL — skipping outlet layouts and componentless grouping routes — instead of `chain[-2]`, which could equal the current view's URL and strand the page route, making the next navigation to it a no-op ([#6533](https://github.com/flet-dev/flet/pull/6533)) by @FeodorFitsner.
* Fix `flet-audio.Audio.play()`/`seek()` timing out when replaying after playback had completed: under the default `ReleaseMode.RELEASE` the source is freed on completion and is now re-prepared on replay ([#6536](https://github.com/flet-dev/flet/issues/6536), [#6538](https://github.com/flet-dev/flet/pull/6538)) by @ndonkoHenri.
* Fix `ft.run(view=ft.AppView.FLET_APP_HIDDEN)` briefly flashing the native window in the top-left corner during Windows desktop startup. The Windows runner now respects `FLET_HIDE_WINDOW_ON_START` and skips the first-frame `Show()` call so the window stays hidden until `page.window.visible = True`, matching the Linux desktop behavior; the same fix is applied to the `flet build windows` template runner so generated apps behave consistently. On Linux, pre-show window placement actions (`page.window.center()`, `page.window.alignment`) are now deferred until the window first becomes visible to avoid an analogous flash, and the window's `focused` state is preserved when a `prevent_close` handler cancels a close attempt ([#5897](https://github.com/flet-dev/flet/issues/5897), [#5914](https://github.com/flet-dev/flet/issues/5914), [#6527](https://github.com/flet-dev/flet/pull/6527)) by @ihmily.

## 0.85.2

### New features

* Add `Route(modal=True)` to `flet.Router` for fullscreen-dialog modal overlays that don't replace the underlying view stack — closing the modal pops it without rebuilding the views underneath. Two flavours by placement: top-level modals are *global* (the base stack is rebuilt from the Router's last non-modal location), nested-child modals are *local* (the base stack is the chain above the modal in the route tree, so deep-link works from URL alone) ([#6516](https://github.com/flet-dev/flet/pull/6516)) by @FeodorFitsner.
* Add `Route(recursive=True)` to `flet.Router` so a route can match itself as its own descendant — one `View` per consumed URL segment, ideal for tree-shaped URLs of unbounded depth (`/folder/a/b/c` produces a 4-View stack; back-swipe walks one segment at a time). Non-recursive children are tried before self-recursion at every depth, so a specific sibling (e.g. `example/:gp*`) wins over the recursive `:slug` without duplicating it at every level ([#6516](https://github.com/flet-dev/flet/pull/6516)) by @FeodorFitsner.

### Improvements

* `flet.Router`'s default `on_view_pop` now navigates to the matched chain's parent (`chain[-2].resolved_path`) instead of `views[-2].route`, which is robust against apps that share a `View.route` value between sibling tab roots to suppress switch transitions. Apps that install their own `page.on_view_pop` before `page.render_views()` still take precedence. Each sub-chain (base + modal) renders with its own `LocationInfo`, so `is_route_active(...)` inside a base view sees the base URL while a global modal is open over it ([#6516](https://github.com/flet-dev/flet/pull/6516)) by @FeodorFitsner.

### Bug fixes

* Fix cross-tab session contamination on Flet web: opening the same app URL in a duplicated browser tab no longer steals the original tab's output connection via `sessionStorage`-cloned `_flet_session_id`. `REGISTER_CLIENT` now rejects session reuse when the existing session still has a live `connection`, allocating a fresh session for the second tab while preserving legitimate single-tab reconnect after refresh or network blip (where `connection` is already `None`) ([#6512](https://github.com/flet-dev/flet/issues/6512), [#6513](https://github.com/flet-dev/flet/pull/6513)) by @ihmily.

## 0.85.1

### Bug fixes

* Fix `TooltipTheme.decoration` so it applies to controls using `ft.Tooltip(...)` when the tooltip does not explicitly set `decoration` or `bgcolor` ([#6432](https://github.com/flet-dev/flet/issues/6432), [#6482](https://github.com/flet-dev/flet/pull/6482)) by @ndonkoHenri.
* Fix `flet-geolocator.Geolocator` reliability on web and desktop: `get_last_known_position()` no longer crashes with `TypeError: argument after ** must be a mapping, not NoneType` and now returns `Optional[GeolocatorPosition]`; `get_current_position()` no longer hangs forever on web (Dart-side workaround for the upstream [`geolocator_web` 4.1.3](https://pub.dev/packages/geolocator_web) `inMicroseconds`/`inMilliseconds` timeout typo) and uses sensible web defaults (`time_limit: 30s`, `maximum_age: 5m`); the previously-dropped `configuration` argument now actually reaches `getCurrentPosition` on the Dart side; the position stream is gated behind a registered `on_position_change`/`on_error` handler (with cancel-on-update to prevent leaks); and platform exceptions (`LocationServiceDisabledException`, `PermissionDeniedException`, `PermissionDefinitionsNotFoundException`, `PermissionRequestInProgressException`, `PositionUpdateException`, `TimeoutException`) are now translated into actionable error messages and surfaced to Python as `RuntimeError` without the default `Exception:` prefix ([#6487](https://github.com/flet-dev/flet/pull/6487)) by @FeodorFitsner.
* Fix PEP 508 markers on `flet`'s `oauthlib`/`httpx` deps not actually excluding those packages under Pyodide: the `flet build web` package platform has been renamed from `Pyodide` to `Emscripten` to match `platform.system()` inside the Pyodide runtime, and the markers now use `platform_system != 'Emscripten'`, so the exclusion works both via `flet build` and a direct `micropip.install("flet")` in a Pyodide REPL. Requires `serious_python` `>= 1.0.0`, which is now pinned in the `flet build` template ([#6492](https://github.com/flet-dev/flet/pull/6492)) by @FeodorFitsner.

## 0.85.0

### New features

* Add configurable built-in, custom, hidden, and normal/fullscreen-specific controls to `flet-video`; `Video.take_screenshot()` for capturing video frames; and `Video.on_position_change`/`Video.on_duration_change` events ([#6463](https://github.com/flet-dev/flet/pull/6463)) by @ndonkoHenri.
* Add declarative `ft.Router` component for `@ft.component` apps with nested routes, layout routes with outlets, dynamic segments, optional segments, splats, custom regex constraints, data loaders, active link detection, authentication patterns, and `manage_views=True` mode for view-stack navigation with swipe-back gestures and `AppBar` back button on mobile ([#6406](https://github.com/flet-dev/flet/pull/6406)) by @FeodorFitsner.
* Add `ft.use_dialog()` hook for declarative dialog management from within `@ft.component` functions, with frozen-diff reactive updates and automatic open/close lifecycle ([#6335](https://github.com/flet-dev/flet/pull/6335)) by @FeodorFitsner.
* Add `scrollable`, `pin_leading_to_top`, and `pin_trailing_to_bottom` properties to `NavigationRail` for scrollable content with optional pinned leading/trailing controls ([#1923](https://github.com/flet-dev/flet/issues/1923), [#6356](https://github.com/flet-dev/flet/pull/6356)) by @ndonkoHenri.
* Add scroll support to `ResponsiveRow` for responsive layouts whose content exceeds the available height ([#2590](https://github.com/flet-dev/flet/issues/2590), [#6417](https://github.com/flet-dev/flet/pull/6417)) by @ndonkoHenri.
* Add `issues` property to `CodeEditor` (along with `Issue` and `IssueType` types) for displaying code analysis error markers in the gutter, with analysis performed on the Python side ([#6407](https://github.com/flet-dev/flet/pull/6407)) by @FeodorFitsner.
* Add `Page.pop_views_until()` to pop multiple views and return a result to the destination view ([#6326](https://github.com/flet-dev/flet/issues/6326), [#6347](https://github.com/flet-dev/flet/pull/6347)) by @brunobrown.
* Make `NavigationDrawerDestination.label` accept custom controls and add `NavigationDrawerTheme.icon_theme` ([#6379](https://github.com/flet-dev/flet/issues/6379), [#6395](https://github.com/flet-dev/flet/pull/6395)) by @ndonkoHenri.
* Add `local_position` and `global_position` to `DragTargetEvent` for target-relative and global pointer coordinates ([#6387](https://github.com/flet-dev/flet/issues/6387), [#6401](https://github.com/flet-dev/flet/pull/6401)) by @ndonkoHenri.
* Added PCM16 streaming to `AudioRecorder`, including `on_stream` chunks and direct upload support via `AudioRecorderUploadSettings` ([#5858](https://github.com/flet-dev/flet/issues/5858), [#6423](https://github.com/flet-dev/flet/pull/6423)) by @ndonkoHenri.
* Add `Page.theme_animation_style` for customizing the duration and curve of the theme cross-fade between `theme` and `dark_theme` (or disabling it with `AnimationStyle.no_animation()`), exposing Flutter's `MaterialApp.themeAnimationStyle` ([#6476](https://github.com/flet-dev/flet/pull/6476)) by @FeodorFitsner.

### Breaking changes

* Remove deprecated module-level `margin`, `padding`, `border`, and `border_radius` helper functions (`all()`, `symmetric()`, `only()`, `horizontal()`, `vertical()`) in favor of the corresponding `Margin`, `Padding`, `Border`, and `BorderRadius` classmethods ([#6425](https://github.com/flet-dev/flet/pull/6425)) by @ndonkoHenri.

### Deprecations

* Deprecate `DragTargetEvent.x`, `DragTargetEvent.y`, and `DragTargetEvent.offset`; use `local_position` for target-relative coordinates or `global_position` for global coordinates instead. These APIs are scheduled for removal in `0.88.0` ([#6387](https://github.com/flet-dev/flet/issues/6387), [#6401](https://github.com/flet-dev/flet/pull/6401)) by @ndonkoHenri.
* Deprecate `Video.show_controls`; set `Video.controls` to `None` to hide controls. This API is scheduled for removal in `0.88.0` ([#6463](https://github.com/flet-dev/flet/pull/6463)) by @ndonkoHenri.
* Deprecate `Video.playlist_add()` and `Video.playlist_remove()`; mutate `Video.playlist` directly with list methods such as `append()` and `pop()`. These APIs are scheduled for removal in `0.88.0` ([#6463](https://github.com/flet-dev/flet/pull/6463)) by @ndonkoHenri.

### Bug fixes

* Fix control diffing for controls nested inside `@value` dataclass objects so they keep the nearest control parent/page context, and restore optional structured properties that are cleared to `None` and later set again ([#6463](https://github.com/flet-dev/flet/pull/6463)) by @ndonkoHenri.
* Fix `Page` and `View` vertical centering when scrolling is enabled, including hidden scrollbars, so short content remains centered in the viewport ([#6446](https://github.com/flet-dev/flet/issues/6446), [#6450](https://github.com/flet-dev/flet/pull/6450)) by @ndonkoHenri.
* Reduce Linux memory retention when repeatedly removing `flet_video.Video` controls by linking `media_kit` video apps against mimalloc in run and build flows ([#6164](https://github.com/flet-dev/flet/issues/6164), [#6416](https://github.com/flet-dev/flet/pull/6416)) by @ndonkoHenri.
* Fix `flet build` and `flet publish` dependency parsing for `project.dependencies` and Poetry constraints with `<`/`<=`, and add coverage for normalized requirement handling ([#6332](https://github.com/flet-dev/flet/issues/6332), [#6340](https://github.com/flet-dev/flet/pull/6340)) by @td3447.
* Fix `CodeEditor` background not filling the entire area when `expand=True` ([#6407](https://github.com/flet-dev/flet/pull/6407)) by @FeodorFitsner.
* Handle unbounded width in `ResponsiveRow` with an explicit error, treat child controls with `col=0` as hidden, and clarify `Container` expansion behavior when `alignment` is set ([#1951](https://github.com/flet-dev/flet/issues/1951), [#3805](https://github.com/flet-dev/flet/issues/3805), [#5209](https://github.com/flet-dev/flet/issues/5209), [#6354](https://github.com/flet-dev/flet/pull/6354)) by @ndonkoHenri.
* Fix `find_platform_image` selecting incompatible icon formats (e.g. `.icns` on Windows) by ranking glob results per target platform ([#6381](https://github.com/flet-dev/flet/pull/6381)) by @HG-ha.
* Fix `page.window.destroy()` taking several seconds to close Windows desktop apps when `prevent_close` is enabled ([#5459](https://github.com/flet-dev/flet/issues/5459), [#6428](https://github.com/flet-dev/flet/pull/6428)) by @ndonkoHenri.
* Fix `Page.show_drawer()`, `close_drawer()`, and root/top view accessors (`appbar`, `drawer`, `navigation_bar`, `controls`, ...) failing with `TypeError` under `Page.render_views()` by unwrapping component-wrapped views and normalizing single-view returns ([#6413](https://github.com/flet-dev/flet/issues/6413), [#6414](https://github.com/flet-dev/flet/pull/6414)) by @FeodorFitsner.
* Fix `auto_scroll` on scrollable controls silently doing nothing unless `scroll` was also explicitly set ([#6397](https://github.com/flet-dev/flet/issues/6397), [#6404](https://github.com/flet-dev/flet/pull/6404)) by @ndonkoHenri.
* Fix Flet web returning `index.html` with a `200 OK` for missing asset files; requests for paths with a file extension other than `.html` now return a proper `404`, while route-like paths still fall back to `index.html` for SPA routing ([#6425](https://github.com/flet-dev/flet/pull/6425)) by @ndonkoHenri.
* Fix `Lottie` failing to load local asset files on Windows desktop (and unreliably on other desktop platforms), so animations referenced by `src="file.json"` from the app's `assets/` directory now display correctly ([#6386](https://github.com/flet-dev/flet/issues/6386), [#6426](https://github.com/flet-dev/flet/pull/6426)) by @ndonkoHenri.
* Fix `Page.on_resize` and `Page.on_media_change` not firing after mobile orientation changes ([#6457](https://github.com/flet-dev/flet/issues/6457), [#6423](https://github.com/flet-dev/flet/pull/6423)) by @ndonkoHenri.
* Fix `flet pack` desktop packaging so Windows and Linux bundles include the expected client archive, and Windows taskbar pins point to the packed app instead of the cached `flet.exe` ([#5151](https://github.com/flet-dev/flet/issues/5151), [#6403](https://github.com/flet-dev/flet/pull/6403)) by @ndonkoHenri.
* Fix environment variable priority in `flet build` template: inherit from `Platform.environment` and use `putIfAbsent` for FLET_* variables so pre-set system env vars are not overwritten ([#6394](https://github.com/flet-dev/flet/pull/6394)) by @Bahtya.
* Fix `NavigationBarDestination.selected_icon` rendering wrongly when provided as an `Icon` control ([#6460](https://github.com/flet-dev/flet/issues/6460), [#6468](https://github.com/flet-dev/flet/pull/6468)) by @ndonkoHenri.
* Fix 3- and 4-digit hex color shorthand (e.g. `#c00`, `#fc00`) rendering as invisible by expanding them to their full 6/8-digit forms ([#6419](https://github.com/flet-dev/flet/issues/6419), [#6421](https://github.com/flet-dev/flet/pull/6421)) by @ndonkoHenri.
* Fix `LineChartEvent.spots` returning undecoded MessagePack extension values instead of `LineChartEventSpot` objects ([#6443](https://github.com/flet-dev/flet/issues/6443), [#6468](https://github.com/flet-dev/flet/pull/6468)) by @ndonkoHenri.
* Fix `LineChart` (and other charts) silently dropping custom `ChartAxisLabel` entries whose `value` matched a tick only after floating-point rounding (e.g. `0.1`, `0.2`, `0.3`) by switching label lookup to a tolerance-based comparison scaled to the axis interval ([#6445](https://github.com/flet-dev/flet/issues/6445), [#6459](https://github.com/flet-dev/flet/pull/6459)) by @KangZhaoKui.
* Fix absolute-path `src` (e.g. `Image(src="/images/foo.svg")`) breaking on web when the app is mounted at a non-root URL, pass `data:`/`blob:` URIs through the asset resolver unchanged, preserve origin-relative semantics when `assets_dir` is unset, and add a `window.flet.assetsDir` JS-interop bridge so embedding hosts can supply `assets_dir` to the top-level `FletApp` ([#6470](https://github.com/flet-dev/flet/pull/6470)) by @FeodorFitsner.
* Fix unbounded browser memory growth in `MatplotlibChart` on Flutter web (CanvasKit/WASM) during animations by replacing the `Canvas` + `capture()` rendering path with a dedicated `MatplotlibChartCanvas` widget that composites matplotlib diff frames in CPU memory; also fixes Safari async PNG decode (`EncodingError: Loading error.`), a render/`figure.savefig()` race that crashed the toolbar Download, and pan/zoom playback lag from buffered pointer events ([#6473](https://github.com/flet-dev/flet/pull/6473)) by @FeodorFitsner.
* Fix `Duration` fields (and other `int`-typed properties) silently decoding to `0` when given a Python `float` (e.g. `Duration(seconds=2.0)` causing `Page.theme_animation_style` to end instantly) by coercing `double` to `int` in the Dart-side `parseInt` ([#6478](https://github.com/flet-dev/flet/issues/6478), [#6480](https://github.com/flet-dev/flet/pull/6480)) by @FeodorFitsner.

### Documentation

* Improve CrocoDocs API reference rendering with formatted signatures, modern type annotations, and cleaner cross-reference labels for extension packages ([#6442](https://github.com/flet-dev/flet/pull/6442)) by @ndonkoHenri.
* Add `crocodocs watch` command for hot-reload docs development with file-watching, debounced regeneration, and optional child process management ([#6402](https://github.com/flet-dev/flet/pull/6402)) by @ndonkoHenri.

### Other changes

* Add a declarative `ReorderableListView` app example showing add, remove, and reorder flows with stable item identity ([#6374](https://github.com/flet-dev/flet/pull/6374)) by @FeodorFitsner.
* Centralize Linux apt dependencies in `flet.utils.linux_deps` and update CI workflows and publish docs to consume them dynamically ([#6357](https://github.com/flet-dev/flet/issues/6357), [#6383](https://github.com/flet-dev/flet/pull/6383)) by @ndonkoHenri.
* Bump `serious_python` to `0.9.12` in the `flet build` template ([#6461](https://github.com/flet-dev/flet/pull/6461)) by @FeodorFitsner.

## 0.84.0

### Improvements

* Migrate Flet docs from MkDocs to Docusaurus for a more maintainable documentation pipeline ([#6359](https://github.com/flet-dev/flet/pull/6359)) by @FeodorFitsner.
* Migrate examples into standalone projects with metadata, dependencies, and assets to improve discovery and make every sample runnable as-is ([#6281](https://github.com/flet-dev/flet/issues/6281), [#6355](https://github.com/flet-dev/flet/pull/6355)) by @InesaFitsner.

### Bug fixes

* Fix `flet pack` on macOS after the move to GitHub Releases by handling extracted app bundles, matching the cached tarball name, and cleaning up loose frameworks during packaging ([#6358](https://github.com/flet-dev/flet/issues/6358), [#6361](https://github.com/flet-dev/flet/pull/6361)) by @FeodorFitsner.

## 0.83.1

### Bug fixes

* Fix solitaire tutorial and drag examples to use `local_delta.x` and `local_delta.y` instead of removed `delta_x` and `delta_y` ([#6317](https://github.com/flet-dev/flet/issues/6317), [#6344](https://github.com/flet-dev/flet/pull/6344)) by @Krishnachaitanyakc.
* Fix inherited dataclass field validation rules applying to overridden subclass fields and breaking `flet-datatable2` on `0.83.0` ([#6349](https://github.com/flet-dev/flet/issues/6349), [#6350](https://github.com/flet-dev/flet/pull/6350)) by @ndonkoHenri.

## 0.83.0

### New features

* Add customizable scrollbars for scrollable controls and pages ([#5912](https://github.com/flet-dev/flet/issues/5912), [#6282](https://github.com/flet-dev/flet/pull/6282)) by [@ndonkoHenri](https://github.com/ndonkoHenri).
* Add scrolling support and richer change events to `ExpansionPanelList` ([#6294](https://github.com/flet-dev/flet/pull/6294)) by [@ndonkoHenri](https://github.com/ndonkoHenri).
* Expand `SharedPreferences` to support `int`, `float`, `bool`, and `list[str]` values ([#6304](https://github.com/flet-dev/flet/issues/6304), [#6267](https://github.com/flet-dev/flet/pull/6267)) by [@ndonkoHenri](https://github.com/ndonkoHenri).

### Improvements

* Speed up control diffing and nested value tracking with sparse `Prop` updates and `@value` types ([#6098](https://github.com/flet-dev/flet/issues/6098), [#6270](https://github.com/flet-dev/flet/issues/6270), [#6117](https://github.com/flet-dev/flet/issues/6117), [#6296](https://github.com/flet-dev/flet/pull/6296)) by [@FeodorFitsner](https://github.com/FeodorFitsner).
* Consolidate app/build templates into the monorepo and publish pre-release `flet` packages and template artifacts from CI ([#6306](https://github.com/flet-dev/flet/issues/6306), [#6331](https://github.com/flet-dev/flet/pull/6331)) by [@FeodorFitsner](https://github.com/FeodorFitsner).
* Move desktop client binaries from PyPI wheels to GitHub Releases and unify desktop packaging around `flet-desktop` ([#6290](https://github.com/flet-dev/flet/issues/6290), [#6309](https://github.com/flet-dev/flet/pull/6309)) by [@FeodorFitsner](https://github.com/FeodorFitsner).
* Lightweight dataclass validation and deprecation with `Annotated` + auto-added deprecation admonitions in docs ([#6278](https://github.com/flet-dev/flet/pull/6278))  by [@ndonkoHenri](https://github.com/ndonkoHenri).


### Bug fixes

* Align Dart-side default values with Python across core and extension packages ([#6329](https://github.com/flet-dev/flet/issues/6329), [#6330](https://github.com/flet-dev/flet/pull/6330)) by [@FeodorFitsner](https://github.com/FeodorFitsner).
* Skip redundant page auto-updates after handlers call `.update()` explicitly ([#6236](https://github.com/flet-dev/flet/issues/6236), [#6298](https://github.com/flet-dev/flet/pull/6298)) by [@FeodorFitsner](https://github.com/FeodorFitsner).
* Fix `ReorderableListView` reorder event deserialization for start/end callbacks ([#6177](https://github.com/flet-dev/flet/issues/6177), [#6315](https://github.com/flet-dev/flet/pull/6315)) by [@ndonkoHenri](https://github.com/ndonkoHenri).
* Skip loading `micropip` for Pyodide apps that already define dependencies in `pyproject.toml` ([#6259](https://github.com/flet-dev/flet/issues/6259), [#6300](https://github.com/flet-dev/flet/pull/6300)) by [@FeodorFitsner](https://github.com/FeodorFitsner).

## 0.82.2

### Bug fixes

* Lazy-load optional auth dependencies to avoid import-time failures in web/Pyodide startup ([#6258](https://github.com/flet-dev/flet/issues/6258), [#6280](https://github.com/flet-dev/flet/pull/6280)) by [@ndonkoHenri](https://github.com/ndonkoHenri).
* Pin `binaryornot` below `0.5` to fix build-template UTF-8 decode errors ([#6276](https://github.com/flet-dev/flet/issues/6276), [#6279](https://github.com/flet-dev/flet/pull/6279)) by [@ndonkoHenri](https://github.com/ndonkoHenri).

## 0.82.0

### New features

* Add Auth0 `audience` support through OAuth `authorization_params` ([#3775](https://github.com/flet-dev/flet/issues/3775), [#6205](https://github.com/flet-dev/flet/pull/6205)).
* Add `Map.get_camera()`, `MapEventType`, and richer `MapEvent` payloads in `flet-map` ([#6196](https://github.com/flet-dev/flet/issues/6196), [#6208](https://github.com/flet-dev/flet/pull/6208)).

### Improvements

* Refactor ads controls: `InterstitialAd` is now a `Service`, and `BannerAd` is now a `LayoutControl` ([#6194](https://github.com/flet-dev/flet/issues/6194), [#6235](https://github.com/flet-dev/flet/pull/6235)).
* Improve `CodeEditor` with Chinese pinyin input support and aligned gutter rendering ([#6211](https://github.com/flet-dev/flet/issues/6211), [#6243](https://github.com/flet-dev/flet/issues/6243), [#6244](https://github.com/flet-dev/flet/pull/6244)).
* Add the `Trolli` app declarative example rewrite ([#6242](https://github.com/flet-dev/flet/pull/6242)).

### Bug fixes

* Fix disabled-state handling across `Tabs`, `TabBar`, `Tab`, and `TabBarView` ([#6220](https://github.com/flet-dev/flet/issues/6220), [#6224](https://github.com/flet-dev/flet/pull/6224)).
* Fix a `WebView` null-check crash (`Null check operator used on a null value`) ([#6238](https://github.com/flet-dev/flet/pull/6238)).

### Other changes

* Pin internal Flet package dependencies across all Flet packages ([#6222](https://github.com/flet-dev/flet/issues/6222), [#6247](https://github.com/flet-dev/flet/pull/6247)).
* Update Flutter to 3.41.4 and refresh dependencies ([#6245](https://github.com/flet-dev/flet/issues/6245)).

## 0.81.0

### New features

* Add `Camera` control ([#6190](https://github.com/flet-dev/flet/issues/6190)).
* Add `CodeEditor` control ([#6162](https://github.com/flet-dev/flet/issues/6162)).
* Add `PageView` control ([#6158](https://github.com/flet-dev/flet/issues/6158)).
* Add color picker controls based on `flutter_colorpicker` ([#6109](https://github.com/flet-dev/flet/issues/6109)).
* Add Matrix4-based `LayoutControl.transform` and `RotatedBox` control ([#6198](https://github.com/flet-dev/flet/issues/6198)).
* Add `LayoutControl.on_size_change` event for size-aware layouts ([#6099](https://github.com/flet-dev/flet/issues/6099)).
* Add `Hero` animations ([#6157](https://github.com/flet-dev/flet/issues/6157)).
* Add clipboard image/file set and get APIs ([#6141](https://github.com/flet-dev/flet/issues/6141)).
* Add web `FilePicker` `with_data` support for file content ([#6199](https://github.com/flet-dev/flet/issues/6199)).
* Add platform locale info and locale change events ([#6191](https://github.com/flet-dev/flet/issues/6191)).
* Add `ignore_up_down_keys` to `TextField` and `CupertinoTextField` ([#6183](https://github.com/flet-dev/flet/issues/6183)).
* Add `flet build --artifact` and iOS simulator build targets ([#6074](https://github.com/flet-dev/flet/issues/6074), [#6188](https://github.com/flet-dev/flet/issues/6188)).

### Improvements

* Optimize `object_patch` memory churn ([#6204](https://github.com/flet-dev/flet/issues/6204)).
* Skip component migrate/diff when function signatures differ ([#6181](https://github.com/flet-dev/flet/issues/6181)).

### Bug fixes

* Fix memory leaks in Flet web app ([#6186](https://github.com/flet-dev/flet/issues/6186)).
* Fix desktop window frameless/titlebar update sync and progress bar clearing ([#6114](https://github.com/flet-dev/flet/issues/6114)).
* Fix first-time button `style` patching and clear stale style state ([#6119](https://github.com/flet-dev/flet/issues/6119)).
* Fix map layer rebuilds on marker updates ([#6113](https://github.com/flet-dev/flet/issues/6113)).
* Fix `AlertDialog` and `CupertinoAlertDialog` barrier color updates ([#6097](https://github.com/flet-dev/flet/issues/6097)).
* Fix `ControlEvent` runtime type hints ([#6102](https://github.com/flet-dev/flet/issues/6102)).

### Other changes

* Bump Flutter to 3.41.2.
* Register MIME types for `.mjs` and `.wasm` ([#6140](https://github.com/flet-dev/flet/issues/6140)).

## 0.80.5

* Fix memory leak in Flet web apps ([#6089](https://github.com/flet-dev/flet/issues/6089)).
* feat: add LaTeX support in `ft.Markdown` ([#6069](https://github.com/flet-dev/flet/issues/6069)).
* Avoid `FletApp` control messing with root app routing ([#6086](https://github.com/flet-dev/flet/issues/6086)).
* Include material and cupertino icon data in PyInstaller hook ([#6072](https://github.com/flet-dev/flet/issues/6072)).

## 0.80.4

* fix: Enable TextButton style and full-width Dropdown ([#6048](https://github.com/flet-dev/flet/issues/6048)).
* flet-video: add mpv_properties to VideoConfiguration ([#6041](https://github.com/flet-dev/flet/issues/6041)).
* Refactor `Icons` and `CupertinoIcons` proxies for member caching and iteration ([#6055](https://github.com/flet-dev/flet/issues/6055)).
* Flutter 3.38.7.

## 0.80.3

* Lazy loading of icons, theme for faster app startup ([#6043](https://github.com/flet-dev/flet/issues/6043)).
* feat: add `locale` prop to `CupertinoDatePicker`, `DatePicker`, `DateRangePicker`, `TimePicker` ([#6030](https://github.com/flet-dev/flet/issues/6030)).
* Allow installing Flet packages in runtime with uv ([#6037](https://github.com/flet-dev/flet/issues/6037)).
* Python wheels for Ubuntu 20.04-24.04 ([#6035](https://github.com/flet-dev/flet/issues/6035)).
* Disable Rive in desktop client light ([#6032](https://github.com/flet-dev/flet/issues/6032)).
* Fix desktop light package versioning ([#6031](https://github.com/flet-dev/flet/issues/6031)).
* Rive 0.14.0 ([#6025](https://github.com/flet-dev/flet/issues/6025)).
* fix: Convert `datetime` instances to UTC while passing over the wire ([#6023](https://github.com/flet-dev/flet/issues/6023)).
* feat(flet-charts): Allow `badge_position` and `title_position` of `PieChartSection` accept values >= `1.0` ([#6024](https://github.com/flet-dev/flet/issues/6024)).
* Add position details to `GestureDetector.on_tap` event ([#6016](https://github.com/flet-dev/flet/issues/6016)).
* Fix Android platform check to exclude web ([#6013](https://github.com/flet-dev/flet/issues/6013)).

## 0.80.2

* OAuth fixes and updated examples ([#5996](https://github.com/flet-dev/flet/issues/5996)).
* Examples cleanup ([#5997](https://github.com/flet-dev/flet/issues/5997)).
* Fix wrong `LinearGradient` alignment defaults + allow multiple use of `--exclude` option in `flet build` ([#5986](https://github.com/flet-dev/flet/issues/5986)).
* Update TypeVar definition for covariant typing in Ref class ([#5994](https://github.com/flet-dev/flet/issues/5994)).
* feat: add `on_long_press` and `on_hover` events to `IconButton` ([#5984](https://github.com/flet-dev/flet/issues/5984)).
* replace all `asyncio.iscoroutinefunction` with `inspect.iscoroutinefunction` ([#5928](https://github.com/flet-dev/flet/issues/5928)).
* Fix: Control with ID xxx is not registered for `flet_permission_handler` when using Python 3.14 ([#5896](https://github.com/flet-dev/flet/issues/5896)).


## 0.80.1

* Fix `flet publish` to sub-directories, Icons Browser and other Gallery examples updated [#5964](https://github.com/flet-dev/flet/pull/5964).

## 0.80.0

* **Flet 1.0 Beta Release** – [Read the announcement](https://flet.dev/blog/flet-1-0-beta)

## 0.70.0

* **Flet 1.0 Alpha Released** – [Read the announcement](https://flet.dev/blog/introducing-flet-1-0-alpha)
* **New:** Declarative and reactive programming style, alongside imperative
* **New:** Automatic page updates after event handler completion
* **New:** Service controls for non-visual functionality
* **New:** WebAssembly support for running web apps in the browser
* **New:** Offline mode support for web apps
* **New:** Ability to embed Flet web apps into multiple HTML elements on a page
* **New:** Modern, future-proof architecture:
  * Controls in Python are now defined as plain dataclasses
  * Unified diffing algorithm supports both imperative and declarative styles
  * Refactored Flutter layer using inherited widgets and `Provider`
* Added a Shimmer control for building skeleton loaders and animated placeholders.
* Added `FletApp.appErrorMessage` template to customize loading screen errors.
* See the list of [breaking changes](https://github.com/flet-dev/flet/issues/5238)

## 0.28.3

* New: Multiple subscribers can subscribe to a published topic by `send_all_on_topic` ([#5303](https://github.com/flet-dev/flet/issues/5303))
* Fixed: Local Images Not Rendering in Android App using Flet 0.27.6 ([#5198](https://github.com/flet-dev/flet/issues/5198))
* Fixed: FilePicker.save_file() opens blank gray screen in APK build (works fine in VS) ([#5301](https://github.com/flet-dev/flet/issues/5301))
* Fixed: Routing / Navigation broken since flet 0.28.2 ([#5302](https://github.com/flet-dev/flet/issues/5302))

## 0.28.2

* Fixed missing imports in `__init__.py` ([#5292](https://github.com/flet-dev/flet/pull/5292)).
* Fixed: GestureDetector should have at least one event handler defined ([#5293](https://github.com/flet-dev/flet/pull/5293)).

## 0.28.0

* feat(cli): `flet -V` as alternative to `flet --version` ([#4791](https://github.com/flet-dev/flet/pull/4791))
* New Features and Flutter 3.29 ([#4891](https://github.com/flet-dev/flet/issues/4891))
* Fixed: `Dropdown.expand` has no effect ([#5042](https://github.com/flet-dev/flet/pull/5042))
* feat: expose events (`on_double_tap`, `on_pan_start`) in `WindowDragArea` ([#5043](https://github.com/flet-dev/flet/pull/5043))
* feat: custom `ReorderableListView` drag handle listeners ([#5051](https://github.com/flet-dev/flet/pull/5051))
* Fixed: `LineChartDataPoint.tooltip` not properly rendered ([#5105](https://github.com/flet-dev/flet/pull/5105))
* Fixed: broken code in `Page.__on_authorize_async` ([#5154](https://github.com/flet-dev/flet/pull/5154))
* Remove Flet v0.25 deprecations ([#5155](https://github.com/flet-dev/flet/pull/5155))
* Prevent platform back button from popping a route with pop confirmation event ([#5280](https://github.com/flet-dev/flet/issues/5280))
* Fixed: SearchBar does not handle capitalization correctly ([#5014](https://github.com/flet-dev/flet/issues/5014))
* Fixed: `FilePicker` upload fails if original filename is modified ([#5037](https://github.com/flet-dev/flet/issues/5037))

## 0.27.6

* Fix `flet build`: allow dependencies with commas ([#5033](https://github.com/flet-dev/flet/issues/5033))
* Show app startup screen by default ([#5036](https://github.com/flet-dev/flet/issues/5036))
* fix: `Textfield` cursor position changes when modifying field content in `on_change` ([#5019](https://github.com/flet-dev/flet/issues/5019))
* Remove deprecated `Control.update_async()` method ([#5005](https://github.com/flet-dev/flet/issues/5005))
* fix: incorrect positioning of non-FAB controls assigned to page.floating_action_button ([#5049](https://github.com/flet-dev/flet/issues/5049))

## 0.27.5

* Added `FletApp.showAppStartupScreen` and `FletApp.appStartupScreenMessage` properties.
* Added `tool.flet.splash.icon_bgcolor` and `tool.flet.splash.icon_dark_bgcolor` settings for Android splash screen icon image.
* Added `tool.flet.app.boot_screen` and `tool.flet.app.startup_screen` settings for customizing Flet app "loading" screens.
* feat: `Dropdown.menu_width` property ([#5007](https://github.com/flet-dev/flet/issues/5007))
* PBKDF2 iteration count increased to 600,000 ([#5023](https://github.com/flet-dev/flet/issues/5023))

## 0.27.4

* Fix: do not remove `flutter-packages` on re-build if `dev_packages` configured.

## 0.27.3

* Fixes to make `flet build` work in CI environment ([#4993](https://github.com/flet-dev/flet/issues/4993))

## 0.27.2

* Error on second flet build run "Because {app} depends on flet_{package} from path which doesn't exist" ([#4955](https://github.com/flet-dev/flet/issues/4955))
* Editable packages in pyproject.toml to install from a path by flet build command ([#4963](https://github.com/flet-dev/flet/issues/4963))
* Setting Android manifest `<application>` element properties in `pyproject.toml` ([#4977](https://github.com/flet-dev/flet/issues/4977))
* Fixed regression: Added back `Control.build()` method.

## 0.27.1

* Fixed: binary file operations should not specify encoding.

## 0.27.0

* `DropdownMenu` control ([#1088](https://github.com/flet-dev/flet/issues/1088))
* feat: `ReorderableListView` Control ([#4865](https://github.com/flet-dev/flet/pull/4865))
* Remove v0.24.0 deprecations [#4932](https://github.com/flet-dev/flet/pull/4932))
* Implement `Container.dark_theme` property ([#4857](https://github.com/flet-dev/flet/issues/4857))
* Upgrade to Pyodide 0.27 for `httpx` Support ([#4840](https://github.com/flet-dev/flet/issues/4840))
* Remove `CupertinoCheckbox.inactive_color` in favor of `fill_color` ([#4837](https://github.com/flet-dev/flet/issues/4837))
* `flet build`: use Provisioning Profile to sign iOS app archive (`.ipa`), deprecate `--team` option ([#4869](https://github.com/flet-dev/flet/issues/4869))
* feat: `flet doctor` CLI command ([#4803](https://github.com/flet-dev/flet/pull/4803))
* feat: implement button themes (for `ElevatedButton`, `OutlinedButton`, `TextButton`, `FilledButton`, `IconButton `) ([#4872](https://github.com/flet-dev/flet/pull/4872))
* `ControlEvent.data` should be of type `Optional[str]` and default to `None` ([#4786](https://github.com/flet-dev/flet/issues/4786))
* `flet build`: add `--source-packages` to allow installing certain Python packages from source distros ([#4762](https://github.com/flet-dev/flet/issues/4762))
* disable markup for flet-cli stdout logs ([#4796](https://github.com/flet-dev/flet/pull/4796))
* Fixed: Disable rich's Markup for stdout logs ([#4795](https://github.com/flet-dev/flet/issues/4795))
* Fixed: Setting `SearchBar.bar_border_side` isn't visually honoured ([#4767](https://github.com/flet-dev/flet/issues/4767))
* Fixed: Dropdown: Long options cause the down-arrow to overflow ([#4838](https://github.com/flet-dev/flet/issues/4838))
* Fixed: CupertinoSlider initialisation does not allow values less then zero/greater then 1 ([#4853](https://github.com/flet-dev/flet/issues/4853))
* Fixed: Same code shows different appearance in Flet APP/Web/PC local. ([#4855](https://github.com/flet-dev/flet/issues/4855))
* Fixed: Transforming scale renders a grey screen ([#4759](https://github.com/flet-dev/flet/issues/4759))
* Fixed: UnicodeDecodeError when using accented characters in manifest.json ([#4713](https://github.com/flet-dev/flet/issues/4713))
* Fixed: Implement `SearchBar.blur()` to programmatically unfocus the bar ([#4827](https://github.com/flet-dev/flet/issues/4827))

## 0.26.0

* Flutter extensions: `flet_*` packages moved to separate repositories ([#4721](https://github.com/flet-dev/flet/pull/4721))
* Automatic installation of Flutter, JDK and Android SDK ([#4721](https://github.com/flet-dev/flet/pull/4721))
* Migrated to Flutter 3.27.0 ([#4593](https://github.com/flet-dev/flet/pull/4593))
* New control properties, Flutter 3.27 fixes ([#4703](https://github.com/flet-dev/flet/pull/4703))
* Optional on-demand creation of `ListView.controls` ([#3931](https://github.com/flet-dev/flet/issues/3931))
* Reset `InteractiveViewer` transformations ([#4391](https://github.com/flet-dev/flet/issues/4391))
* Passthrough of mouse events from main window to other applications ([#1438](https://github.com/flet-dev/flet/issues/1438))
* Remove v0.26.0-related deprecations ([#4456](https://github.com/flet-dev/flet/issues/4456))
* Implemented `Window.ignore_mouse_events` ([#4465](https://github.com/flet-dev/flet/pull/4465))
* Adding Google/Android TV platform support ([#4581](https://github.com/flet-dev/flet/pull/4581))
* Remove `Optional[]` from predefined typing `*Value`s ([#4702](https://github.com/flet-dev/flet/pull/4702))
* Throttle `InteractiveViewer` update events ([#4704](https://github.com/flet-dev/flet/pull/4704))
* Fixed: Update project_dependencies.py ([#4459](https://github.com/flet-dev/flet/pull/4459))
* Fixed: `SafeArea` object has no attribute `_SafeArea__minimum` ([#4500](https://github.com/flet-dev/flet/pull/4500))
* Fixed: Tooltip corruption in `Segment` and `BarChartRod` on `update()` ([#4525](https://github.com/flet-dev/flet/pull/4525))
* Fixed: Setting `CheckBox.border_side.stroke_align` to an Enum fails ([#4526](https://github.com/flet-dev/flet/pull/4526))
* Fixed: `ControlState` should be resolved based on user-defined order ([#4556](https://github.com/flet-dev/flet/pull/4556))
* Fixed: broken `Dismissible.dismiss_direction` ([#4557](https://github.com/flet-dev/flet/pull/4557))
* Fixed: Fix Rive not updating ([#4582](https://github.com/flet-dev/flet/pull/4582))
* Fixed: `DatePicker` regression with first and last dates ([#4661](https://github.com/flet-dev/flet/pull/4661))
* `flet build` command: Copy `flutter-packages`, support for platform-specific dependencies ([#4667](https://github.com/flet-dev/flet/pull/4667))
* Fixed: `CupertinoBottomSheet` applies a red color and yellow underline to `Text`  content ([#4673](https://github.com/flet-dev/flet/pull/4673))
* Fixed: setting `ButtonTheme` displays a grey screen ([#4731](https://github.com/flet-dev/flet/pull/4731))
* Fixed: `Textfield` input border color considers user-specified `border_color` property ([#4735](https://github.com/flet-dev/flet/pull/4735))
* Fixed: make `Tooltip.message` a required parameter ([#4736](https://github.com/flet-dev/flet/pull/4736))

## 0.25.2

### Bug fixes

* Fix `flet publish` creates broken website if no `requirements.txt` or `pyproject.toml` found ([#4493](https://github.com/flet-dev/flet/pull/4493)).
* Fix PyInstaller hook to avoid download Flet app bundle on first run ([#4549](https://github.com/flet-dev/flet/pull/4549)).
* Support `git`, `path`, `url` Poetry-style dependencies in `pyproject.toml` ([#4554](https://github.com/flet-dev/flet/pull/4554)).
* Fixed broken `Map.center_on()` and default animations ([#4519](https://github.com/flet-dev/flet/pull/4519)).
* Fixed Tooltip corruption in `Segment` and `BarChartRod` on `update()` ([#4525](https://github.com/flet-dev/flet/pull/4525)).
* Fixed Setting `CheckBox.border_side.stroke_align` to an Enum fails ([#4526](https://github.com/flet-dev/flet/pull/4526)).
* Fixed `ControlState should` be resolved based on user-defined order ([#4556](https://github.com/flet-dev/flet/pull/4556)).
* Fixed broken `Dismissible.dismiss_direction` ([#4557](https://github.com/flet-dev/flet/pull/4557)).

## 0.25.1

### Changes

* Added InteractiveViewer programmatic transformations ([#4451](https://github.com/flet-dev/flet/pull/4451)).

### Bug fixes

* Fixed `flet build` creates bundle but running it gives `ImportError: No module named main` error ([#4444](https://github.com/flet-dev/flet/pull/4444)).
* Fixed hook-flet with wrong import module ([#4447](https://github.com/flet-dev/flet/pull/4447)).
* Fixed "flutter/runtime/dart_vm_initializer.cc" error on Linux ([#4443](https://github.com/flet-dev/flet/pull/4443)).

## 0.25.0

### New controls

* Mobile Ads (`Banner` and `Interstitial`) ([details and example](https://github.com/flet-dev/flet/pull/3288)).
* `Button` control ([#4265](https://github.com/flet-dev/flet/pull/4265)) - which is just an alias for `ElevatedButton` control.

### Breaking changes

* Refactor `Badge` Control to a Dataclass; added new `badge` property to all controls ([#4077](https://github.com/flet-dev/flet/pull/4077)).

### Other changes

* Added `{value_length}`, `{max_length}`, and `{symbols_left}` placeholders to `TextField.counter_text` ([#4403](https://github.com/flet-dev/flet/pull/4403)).
* Added `--skip-flutter-doctor` to build cli command ([#4388](https://github.com/flet-dev/flet/pull/4388)).
* `WebView` enhancements ([#4018](https://github.com/flet-dev/flet/pull/4018)).
* `Map` control enhancements ([#3994](https://github.com/flet-dev/flet/pull/3994)).
* Exposed more `Theme` props ([#4278](https://github.com/flet-dev/flet/pull/4278), [#4278](https://github.com/flet-dev/flet/pull/4278)).
* Exposed more properties in multiple Controls ([#4105](https://github.com/flet-dev/flet/pull/4105))
* Added `__contains__` methods in container-alike Controls ([#4374](https://github.com/flet-dev/flet/pull/4374)).
* Added a custom `Markdown` code theme ([#4343](https://github.com/flet-dev/flet/pull/4343)).
* Added `barrier_color` prop to dialogs ([#4236](https://github.com/flet-dev/flet/pull/4236)).
* Merged `icon` and `icon_content` props into `icon: str | Control` ([#4305](https://github.com/flet-dev/flet/pull/4305)).
* Migrated `colors` and `icons` variables to Enums ([#4180](https://github.com/flet-dev/flet/pull/4180)).
* TextField: `suffix_icon`, `prefix_icon` and `icon` can be `Control` or `str` ([#4173](https://github.com/flet-dev/flet/pull/4173)).
* Added `--pyinstaller-build-args` to `flet pack` CLI command ([#4187](https://github.com/flet-dev/flet/pull/4187)).
* Made SearchBar's view height adjustable; added new properties ([#4039](https://github.com/flet-dev/flet/pull/4039)).
* Bumped Rive version and fixed Linux app build template for `rive_common`.

### Bug fixes

* Fixed `Icon` rotation ([#4384](https://github.com/flet-dev/flet/pull/4384)).
* Fixed regression in `Markdown.code_theme` when using `MarkdownCodeTheme` enum ([#4373](https://github.com/flet-dev/flet/pull/4373)).
* Fixed `Segment` and `NavigationBarDestination` accept only string tooltips ([#4326](https://github.com/flet-dev/flet/pull/4326)).
* Display informative message when `date` has wrong format ([#4019](https://github.com/flet-dev/flet/pull/4019)).
* Fixed `MapConfiguration.interaction_configuration` is not honoured ([#3976](https://github.com/flet-dev/flet/pull/3976)).
* Fixed `Video.jump_to()` fails with negative indexes ([#4294](https://github.com/flet-dev/flet/pull/4294)).
* Fixed condition in `AppBar.tooltip_opacity` ([#4280](https://github.com/flet-dev/flet/pull/4280)).
* Fixed wrong type (asyncio.Future -> concurrent.futures.Future) and handle `CancelledError` ([#4268](https://github.com/flet-dev/flet/pull/4268)).
* Fixed clicking on `CupertinoContextMenuAction` doesn't close context menu ([#3948](https://github.com/flet-dev/flet/pull/3948)).
* Fixed dropdown `max_menu_height` ([#3974](https://github.com/flet-dev/flet/pull/3974)).
* Fixed prevent button style from being modified in `before_update()` ([#4181](https://github.com/flet-dev/flet/pull/4181)).
* Fixed disabling filled buttons is not visually respected ([#4090](https://github.com/flet-dev/flet/pull/4090)).
* when `label` is set, use `MainAxisSize.min` for the `Row` ([#3998](https://github.com/flet-dev/flet/pull/3998)).
* Fixed `NavigationBarDestination.disabled` has no visual effect ([#4073](https://github.com/flet-dev/flet/pull/4073)).
* Fixed autofill in `CupertinoTextField` ([#4103](https://github.com/flet-dev/flet/pull/4103)).
* Linechart: `jsonDecode` tooltip before displaying ([#4069](https://github.com/flet-dev/flet/pull/4069)).
* Fixed button's `bgcolor`, `color` and `elevation` ([#4126](https://github.com/flet-dev/flet/pull/4126)).
* Fixed scrolling issues on Windows ([#4145](https://github.com/flet-dev/flet/pull/4145)).
* Skip running flutter doctor on windows if `no_rich_output` is `True` ([#4108](https://github.com/flet-dev/flet/pull/4108)).
* Fixed `TextField` freezes on Linux Mint #4422](https://github.com/flet-dev/flet/pull/4422)).

## 0.24.1

* FIXED: `Tooltip` displays wrong message when used with `IconButton`, `FloatingActionButton` and `PopupMenuButton` ([#3922](https://github.com/flet-dev/flet/issues/3922))
* FIXED: `Image.src.base64` ([#3919](https://github.com/flet-dev/flet/issues/3919))

## 0.24.0

* NEW: `Placeholder` Control ([#3646](https://github.com/flet-dev/flet/issues/3646))
* NEW: `InteractiveViewer` Control ([#3645](https://github.com/flet-dev/flet/issues/3645))
* NEW: Adding Background/Foreground Services to GeoLocator UPDATE ([#3803](https://github.com/flet-dev/flet/issues/3803))
* NEW: `Container.ignore_interactions` property ([#3639](https://github.com/flet-dev/flet/issues/3639))
* NEW: Add `rtl` prop to more controls ([#3641](https://github.com/flet-dev/flet/issues/3641))
* NEW: `TextField.counter` property ([#3676](https://github.com/flet-dev/flet/issues/3676))
* NEW: window.icon: make the usage of relative paths possible ([#3825](https://github.com/flet-dev/flet/issues/3825))
* NEW: Add event to `flet_video` to know what song is playing ([#3772](https://github.com/flet-dev/flet/issues/3772))
* NEW: adds `floating_action_button_theme` property to `Theme` ([#3771](https://github.com/flet-dev/flet/issues/3771))
* NEW: Added `on_completed` event to `flet_video` ([#3758](https://github.com/flet-dev/flet/issues/3758))
* NEW: Add `focus`, `on_focus`, `on_blur` to `SearchBar` ([#3417](https://github.com/flet-dev/flet/issues/3417), [#3752](https://github.com/flet-dev/flet/issues/3752))
* NEW: `--no-rich-output` flag to prevent rich output ([#3708](https://github.com/flet-dev/flet/issues/3708))
* CHANGED: make `Tooltip` a dataclass which can be used in `Control.tooltip` ([#3837](https://github.com/flet-dev/flet/issues/3837))
* CHANGED: wrap `View`s into a background container ([#3820](https://github.com/flet-dev/flet/issues/3820))
* FIXED: export BottomSheetTheme ([#3858](https://github.com/flet-dev/flet/issues/3858))
* FIXED: setting SearchBar.value to an empty string is not respected ([#3872](https://github.com/flet-dev/flet/issues/3872))
* FIXED: add full-screen events to WindowEventType ([#3857](https://github.com/flet-dev/flet/issues/3857))
* FIXED: snackbar margin ([#3856](https://github.com/flet-dev/flet/issues/3856))
* FIXED: not error on inputfield when errorText is empty ([#3855](https://github.com/flet-dev/flet/issues/3855))
* FIXED: `flet.map` is not available after building app ([#3845](https://github.com/flet-dev/flet/issues/3845))
* FIXED: `InputFilter` clears `TextField` when an invalid character is entered ([#3779](https://github.com/flet-dev/flet/issues/3779))
* FIXED: `Dropdown.alignment` not respected ([#3737](https://github.com/flet-dev/flet/issues/3737))
* FIXED: scrolling issues in `CupertinoPicker` ([#3678](https://github.com/flet-dev/flet/issues/3678))
* FIXED: scrolling controls are not able to scroll due to wrong super class call ([#3702](https://github.com/flet-dev/flet/issues/3702))
* FIXED: Dismissible ([#3690](https://github.com/flet-dev/flet/issues/3690))
* FIXED: `PieChartEvent.type` on web ([#3611](https://github.com/flet-dev/flet/issues/3611))
* FIXED: `Switch.width` and `height` properties ([#3670](https://github.com/flet-dev/flet/issues/3670))
* FIXED: parsing issues in `TextStyle` and `*Event` classes ([#3551](https://github.com/flet-dev/flet/issues/3551))
* FIXED: issues with `*Button`s ([#3582](https://github.com/flet-dev/flet/issues/3582))
* Handle Multiple Trailing Controls in `CupertinoAppBar` ([#3603](https://github.com/flet-dev/flet/issues/3603))
* Event: implement str and repr magic methods ([#3601](https://github.com/flet-dev/flet/issues/3601))
* CHORE: remove handler-subscription and enhance event typing ([#3808](https://github.com/flet-dev/flet/issues/3808))
* CHORE: improve type hint for OptionalEventCallable ([#3659](https://github.com/flet-dev/flet/issues/3659))
* CHORE: Using `Sequence` instead of `list` ([#3661](https://github.com/flet-dev/flet/issues/3661))
* CHORE: Bump Flutter packages ([#3719](https://github.com/flet-dev/flet/issues/3719))
* CHORE: Cleanup ([#3640](https://github.com/flet-dev/flet/issues/3640))

## 0.23.2

* CHANGED: Enhance Typing of Event Handlers ([#3523](https://github.com/flet-dev/flet/issues/3523))
* CHANGED: Delete Page.window.on_resize | deprecate Page.on_resize in favor of Page.on_resized ([#3516](https://github.com/flet-dev/flet/issues/3516))
* CHANGED: View is not opened on tap ([#3513](https://github.com/flet-dev/flet/issues/3513))
* FIXED: `Slider.value` defaults to `min` ([#3503](https://github.com/flet-dev/flet/issues/3503))
* FIXED: add "hide" and "show" to WindowEventType enum ([#3505](https://github.com/flet-dev/flet/issues/3505))
* FIXED: TypeError raised for isinstance check with Union in before_update method ([#3499](https://github.com/flet-dev/flet/issues/3499))
* FIXED: Corrected `isinstance` check in `SnackBar.before_update` to use a tuple of types instead of Union, resolving TypeError: "Subscripted generics cannot be used with class and instance checks".
* FIXED: `Page.open()` breaking after multiple calls.
* FIXED: Typo in on_resized setter decorator

## 0.23.1

* FIX: Fix parseFloatingActionButtonLocation() to work on desktop ([#3496](https://github.com/flet-dev/flet/issues/3496))
* FIX: Flet 0.23 crashes on Ubuntu 22.04 ([#3495](https://github.com/flet-dev/flet/issues/3495))
* FIX: View.floating_action_button_location: conditionally use _set_attr.
* FIX: Import `ParamSpec` from `typing` for Python >3.10.
* FIX: replace `len(list(filter(...)))` by `any(...)`.
* FIX: Make window and browser_context_menu private, and expose respective getters.

## 0.23.0

* NEW: `PermissionHandler` control ([#3276](https://github.com/flet-dev/flet/issues/3276))
* NEW: `Map` control ([#3093](https://github.com/flet-dev/flet/issues/3093))
* NEW: `Geolocator control` ([#3179](https://github.com/flet-dev/flet/issues/3179))
* NEW: `AutoFillGroup` Control ([#3047](https://github.com/flet-dev/flet/issues/3047))
* NEW: Migrated to Flutter 3.22 ([#3396](https://github.com/flet-dev/flet/issues/3396))
* NEW: An ability to access PubSubHub from outside Flet app ([#3446](https://github.com/flet-dev/flet/issues/3446))
* NEW: `TextStyle` props: `overflow`, `word_spacing`, `baseline` ([#3435](https://github.com/flet-dev/flet/issues/3435))
* NEW: Enable/disable browser context menu ([#3434](https://github.com/flet-dev/flet/issues/3434))
* NEW: `Container.color_filter` property ([#3392](https://github.com/flet-dev/flet/issues/3392))
* NEW: `dropdown.Option.text_style` property ([#3293](https://github.com/flet-dev/flet/issues/3293))
* NEW: `dropdown.Option.content` property ([#3456](https://github.com/flet-dev/flet/issues/3456))
* NEW: `Video.configuration` property ([#3074](https://github.com/flet-dev/flet/issues/3074))
* NEW: Enable Impeller on Android and macOS ([#3458](https://github.com/flet-dev/flet/issues/3458))
* NEW: AutoComplete: add selected_index read-only property ([#3298](https://github.com/flet-dev/flet/issues/3298))
* NEW: Renamed `NavigationDestination` to `NavigationBarDestination` ([#3172](https://github.com/flet-dev/flet/issues/3172))
* CHANGED: Prettify "build" command cli output ([#3407](https://github.com/flet-dev/flet/issues/3407))
* CHANGED: Set colorScheme.primary as defaultSideColor ([#3421](https://github.com/flet-dev/flet/issues/3421))
* CHANGED: feat(map): add missing py-events, better typing ([#3464](https://github.com/flet-dev/flet/issues/3464))
* CHORE: Refactor `numbers.dart` utils ([#3263](https://github.com/flet-dev/flet/issues/3263))
* CHORE: Global Code Refactoring/Clean-up ([#3186](https://github.com/flet-dev/flet/issues/3186))
* CHORE: Cleanup ([#3406](https://github.com/flet-dev/flet/issues/3406))
* CHORE: Error handling enhancements ([#3175](https://github.com/flet-dev/flet/issues/3175))
* CHORE: Improve type hint for run_task and run_thread ([#3459](https://github.com/flet-dev/flet/issues/3459))
* CHORE: Move `page.window_*` and `page.browser_context_menu_*` properties to `Window` and `BrowserContextMenu` classes ([#3463](https://github.com/flet-dev/flet/issues/3463))
* FIX: `Container.on_tap_down` not called when `on_click` is not provided ([#3442](https://github.com/flet-dev/flet/issues/3442))
* FIX: SnackBar bug #3311 ([#3313](https://github.com/flet-dev/flet/issues/3313))

## 0.22.1

* `AutoComplete` control ([#3003](https://github.com/flet-dev/flet/issues/3003))
* Added `--exclude` option to `flet build` command ([#3125](https://github.com/flet-dev/flet/issues/3125))
* `CupertinoTimePicker.alignment` property ([#3036](https://github.com/flet-dev/flet/issues/3036))
* Bump `file_picker` dependency to 8.0.3.
* Fix latest flet-build-template version in development mode ([#3021](https://github.com/flet-dev/flet/issues/3021))
* Fix `flet --version` command for source checkout.
* LineChart: fix regression ([#3033](https://github.com/flet-dev/flet/issues/3033))
* Fixed: OAuth expiry of token will hang fastapi server ([#3150](https://github.com/flet-dev/flet/issues/3150))
* Fixed: Disabled the dropwown, but the color isnot gray ([#2989](https://github.com/flet-dev/flet/issues/2989))
* Fixed: `pubspec.yaml` for adding custom Flutter packages requires `dependency_overrides` ([#3187](https://github.com/flet-dev/flet/issues/3187))
* Fixed `disabled` dropdown ([#3183](https://github.com/flet-dev/flet/issues/3183))
* Fixed default value for scrollbar thickness ([#3147](https://github.com/flet-dev/flet/issues/3147))
* Fixed: autoreload, restrict eventhandler from restart on open ([#3098](https://github.com/flet-dev/flet/issues/3098))
* Fixed ([#3035](https://github.com/flet-dev/flet/issues/3035)) switch Flutter RichText to Text.rich ([#3066](https://github.com/flet-dev/flet/issues/3066))
* Fixed: Markdown code block is not selectable ([#1753](https://github.com/flet-dev/flet/issues/1753))

## 0.22.0

* Controls enhancement (see [#2882](https://github.com/flet-dev/flet/issues/2882) for details).
* `Theme` Enhancement ([#2955](https://github.com/flet-dev/flet/issues/2955)).
* `Rive` Control ([#2841](https://github.com/flet-dev/flet/issues/2841)).
* `Control.parent` property ([#2906](https://github.com/flet-dev/flet/issues/2906)).
* `Container.on_tap_down` event.
* Add `upload_endpoint_path` into `flet.fastapi.app` ([#2954](https://github.com/flet-dev/flet/issues/2954)).
* Add checkbox border side state ([#2973](https://github.com/flet-dev/flet/issues/2973)).
* Global context for session ([#2934](https://github.com/flet-dev/flet/issues/2934)).
* Fix silent error in `page.run_task` ([#2959](https://github.com/flet-dev/flet/issues/2959)).
* Web: patch html title with app_name ([#2909](https://github.com/flet-dev/flet/issues/2909)).
* `Container`: fix triggered both `on_click` and `on_long_press` events ([#2914](https://github.com/flet-dev/flet/issues/2914)).

## 0.21.2

* Add `--android-adaptive-icon-background` to `flet build` command.
* Fix for mobile Safari: Store session ID in SessionStorage instead of window.name.
* Fix `_FletSocketServer__receive_loop_task` error on Linux.
* Replace deprecated (in Python 3.12) `datetime.utcnow()` with `datetime.now(timezone.utc)`.
* Fix a call to `self.__executor.shutdown` for Python 3.8.
* Add client IP and user agent to a session ID.
* Generate crypto-strong strings across the framework.

## 0.21.1

* Python dependencies bumped and loosen.
* Fixed: "No supported WebSocket library detected." when running web app with Flet 0.21.0 ([#2818](https://github.com/flet-dev/flet/issues/2818)).
* Fix `EventHandler`: do not call it when converter returned `None`.

## 0.21.0

* FastAPI instead of built-in Fletd server. Mixed async/sync apps. ([#2700](https://github.com/flet-dev/flet/issues/2700)).
* `CupertinoActivityIndicator` Control ([#2762](https://github.com/flet-dev/flet/issues/2762)).
* `Lottie`Control and `Video` v2 ([#2673](https://github.com/flet-dev/flet/issues/2673)).
* `CupertinoActionSheet` and `CupertinoActionSheetAction` controls ([#2763](https://github.com/flet-dev/flet/issues/2763)).
* `CupertinoSlidingSegmentedButton` and `CupertinoSegmentedButton` controls ([#2767](https://github.com/flet-dev/flet/issues/2767)).
* `CupertinoTimerPicker` and `CupertinorPicker` Controls ([#2743](https://github.com/flet-dev/flet/issues/2743)).
* `CupertinoContextMenu` and `CupertinoContextMenuAction` controls ([#2772](https://github.com/flet-dev/flet/issues/2772)).
* `CupertinoDatePicker` Control ([#2795](https://github.com/flet-dev/flet/issues/2795)).
* `Page.on_app_lifecycle_state_change` event ([#2800](https://github.com/flet-dev/flet/issues/2800)).
* More `Semantics` properties and `SemanticsService` control ([#2731](https://github.com/flet-dev/flet/issues/2731)).
* Fix container.dart for issue #2628 ([#2701](https://github.com/flet-dev/flet/issues/2701)).(#2701)
* Adaptive fixes ([#2720](https://github.com/flet-dev/flet/issues/2720)).
* `label_style` property for `Checkbox`, `Switch`, and `Radio` ([#2730](https://github.com/flet-dev/flet/issues/2730)).
* Additional properties ([#2736](https://github.com/flet-dev/flet/issues/2736)).
* Reorder `__init__` ([#2724](https://github.com/flet-dev/flet/issues/2724)).

## 0.20.2
* Move `system_overlay_style` from `AppBar` to `Theme` ([#2667](https://github.com/flet-dev/flet/issues/2667)).
* `flet build` command checks minimal Flutter SDK version.
* Buttons turn to `CupertinoDialogAction` controls inside adaptive dialogs.
* `FletApp` control takes control create factories from a parent app.

## 0.20.1

* Migrated to Flutter 3.19
* Fixed scrolling behavior changes in scrollable controls.
* Remove `Page.design` and replace with `Page.adaptive` ([#2650](https://github.com/flet-dev/flet/issues/2650)).
* Rename `Control.on_update` to `Control.before_update` ([#2642](https://github.com/flet-dev/flet/issues/2642)).

## 0.20.0

* `AppBar.system_overlay_style` property ([#2615](https://github.com/flet-dev/flet/issues/2615)).
* New `CupertinoButton` props: `filled`, `style.bgcolor`, `style.padding`, `text`, `icon`, `icon_color`.
* Added `NavigationBar.border` property which is used in adaptive mode only.
* `Page.design` and `Pagelet.design` properties to force Material, Cupertino or Adaptive design language on entire app ([#2607](https://github.com/flet-dev/flet/issues/2607)).
* `Page.media` property with the data about obstructed spaces on the device ([#2613](https://github.com/flet-dev/flet/issues/2613)).
* Adaptive buttons ([#2591](https://github.com/flet-dev/flet/issues/2591)).
* `Control.on_update()` method for better custom controls.
* `--include-packages` option and support for `pubspec.yaml` for custom Flutter packages plus API for adding custom Flutter packages.
* Add `rtl` property to multiple controls ([#2582](https://github.com/flet-dev/flet/issues/2582)).
* Fix: Material icon is shown instead of Cupertino icon if its name is thesame ([#2581](https://github.com/flet-dev/flet/issues/2581)).
* `TextStyle.letter_spacing`property ([#2574](https://github.com/flet-dev/flet/issues/2574)).
* `Audio`, `AudioRecorder`, `Video` and `WebView` controls moved into separate Flutter packages ([#2579](https://github.com/flet-dev/flet/issues/2579)).
* Introduced `Control.on_update()` overridable method ([#2578](https://github.com/flet-dev/flet/issues/2578)).
* New `AlertDialog` properties: `icon`, `bgcolor`, `elevation`.
* `expand_loose` property for Control and all controls that have `expand` property ([#2561](https://github.com/flet-dev/flet/issues/2561)).
* Pyodide v0.25.0.
* `flet create` command to show verbose output ([#2544](https://github.com/flet-dev/flet/issues/2544)).
* `AudioRecorder` control ([#2494](https://github.com/flet-dev/flet/issues/2494)).
* Bugfix: `flet pack --distpath` deletes `dist` directory ([#2500](https://github.com/flet-dev/flet/issues/2500)).
* Added recursive `adaptive` property to all container-alike controls.
* `TextField.text_vertical_align` property ([#2496](https://github.com/flet-dev/flet/issues/2496)).
* `CupertinoButton` Control ([#2495](https://github.com/flet-dev/flet/issues/2495)).
* `CupertinoListTile` control ([#2487](https://github.com/flet-dev/flet/issues/2487)).
* Support for custom Flutter controls ([#2482](https://github.com/flet-dev/flet/issues/2482)).
* `Pagelet` control ([#2469](https://github.com/flet-dev/flet/issues/2469)).
* Add `AppBar.adaptive` ([#2458](https://github.com/flet-dev/flet/issues/2458)).
* Cupertino Icons and Colors ([#2433](https://github.com/flet-dev/flet/issues/2433)).
* `CupertinoTextfield` control ([#2417](https://github.com/flet-dev/flet/issues/2417)).
* `FloatingActionButtonLocation` offset ([#2411](https://github.com/flet-dev/flet/issues/2411)).

## 0.19.0

* `flet build` to apply Python SSL fix when packaging for iOS and Android ([#2349](https://github.com/flet-dev/flet/issues/2349)).
* Upgrade Android Gradle in flet `build app` template ([#2350](https://github.com/flet-dev/flet/issues/2350)).
* `flet build -vv` should run pip install with verbose output ([#2351](https://github.com/flet-dev/flet/issues/2351)).
* Add Python output/logging to troubleshoot empty screens on startup of built app ([#2352](https://github.com/flet-dev/flet/issues/2352)).
* `flet build` should raise an error when trying to package an app with native modules for iOS or Android ([#2356](https://github.com/flet-dev/flet/issues/2356)).
* `flet build` to add timestamp (hash) asset with Flet Python app to re-extract when code changes ([#2289](https://github.com/flet-dev/flet/issues/2289)).
* Handle/bypass `if __name__ == "__main__"` check on Android.
* Support reading dependencies from `pyproject.toml`.
* `flet build` to fix `--base-url` with surrounding slashes ([#2369](https://github.com/flet-dev/flet/issues/2369)).
* `CupertinoAlertDialog`, `CupertinoDialogAction`, adaptive property for `AlertDialog` ([#2365](https://github.com/flet-dev/flet/issues/2365)).
* `Dismissible.confirmDismiss` prop ([#2359](https://github.com/flet-dev/flet/issues/2359)).
* `ListView.reverse` and `GridView.reverse` props ([#2335](https://github.com/flet-dev/flet/issues/2335)).
* `Text.style` type Deprecation warning ([#2286](https://github.com/flet-dev/flet/issues/2286)).
* Add `LineChartData.prevent_curve_over_shooting` and `LineChartData.prevent_curve_over_shooting_threshold` props ([#2354](https://github.com/flet-dev/flet/issues/2354)).
* `flet build` to add checks to allow certain build commands according to "build_on" platform ([#2343](https://github.com/flet-dev/flet/issues/2343)).
* Fixed: `flet build` gives "OSError: [WinError 193] %1 is not a valid Win32 application" for some users ([#2318](https://github.com/flet-dev/flet/issues/2318)).
* Fixed: PubSub is not shared between pages in the same FastAPI app ([#2368](https://github.com/flet-dev/flet/issues/2368)).
* Fixed: check for `DISPLAY` instead of `XDG_CURRENT_DESKTOP` to check if linux machine is GUIless or not ([#2373](https://github.com/flet-dev/flet/issues/2373)).

## 0.18.0

* `flet build` command to package Flet app for any platform ([docs](https://flet.dev/docs/guides/python/packaging-app-for-distribution)).
* Added TextStyle for the Text control ([#2270](https://github.com/flet-dev/flet/issues/2270)).
* Refactor code, add Enum deprecation utils ([#2259](https://github.com/flet-dev/flet/issues/2259)).
* `CupertinoAppBar` control ([#2278](https://github.com/flet-dev/flet/issues/2278)).
* Fix AlertDialog content updating ([#2277](https://github.com/flet-dev/flet/issues/2277)).
* Fix FLET_VIEW_PATH ignored on linux ([#2244](https://github.com/flet-dev/flet/issues/2244)).
* `MenuBar`, `SubMenuButton` and `MenuItemButton` controls ([#2252](https://github.com/flet-dev/flet/issues/2252)).
* convert 'key' to a super parameter ([#2258](https://github.com/flet-dev/flet/issues/2258)).

## 0.17.0

* `SearchBar` control ([#2212](https://github.com/flet-dev/flet/issues/2212)).
* `CupertinoNavigationBar` control ([#2241](https://github.com/flet-dev/flet/issues/2241)).

## 0.16.0

* `CupertinoSlider` control and `Slider.adaptive` ([#2224](https://github.com/flet-dev/flet/issues/2224)).
* `CupertinoRadio` control and `Radio.adaptive` ([#2225](https://github.com/flet-dev/flet/issues/2225)).
* Fix `NavigationBar.label_behavior` ([#2229](https://github.com/flet-dev/flet/issues/2229)).
* `CupertinoSwitch` control ([docs](https://flet.dev/docs/controls/cupertinoswitch)).
* Disable fade-in effect on Flet app start.
* Tab alignment bug fix ([#2208](https://github.com/flet-dev/flet/issues/2208)).
* Tab visibility ([#2213](https://github.com/flet-dev/flet/issues/2213)).
* Dark window title for Windows ([#2204](https://github.com/flet-dev/flet/issues/2204)).
* Fix `ValueError` on web page resize ([#1564](https://github.com/flet-dev/flet/issues/1564)).

## 0.15.0

* `ExpansionPanel` and `ExpansionPanelList` controls ([docs](https://flet.dev/docs/controls/expansionpanel)).
* `CupertinoCheckBox` control, adaptive `CheckBox` ([docs](https://flet.dev/docs/controls/cupertinocheckbox)).
* Additional control props ([#2182](https://github.com/flet-dev/flet/issues/2182)):
  * `Card.shape`.
  * `NavigationDestination.tooltip`.
  * `NavigationRail`: `elevation`, `indicator_color`, `indicator_shape`.
  * `BottomSheet`: `bgcolor`, `elevation`.
* Added `Dropdown.Option.visible` property.
* Fix AlertDialog broken content when testing in Flet app ([#2192](https://github.com/flet-dev/flet/issues/2192)).

## 0.14.0

* `SelectionArea` control ([docs](https://flet.dev/docs/controls/selectionarea)).
* `SegmentedButton` control ([docs](https://flet.dev/docs/controls/segmentedbutton)).
* `ExpansionTile` control ([docs](https://flet.dev/docs/controls/expansiontile)).
* `BottomAppBar` control ([docs](https://flet.dev/docs/controls/bottomappbar)).
* Add console as a build argument ([#2146](https://github.com/flet-dev/flet/issues/2146)).
* `--uac-admin` flag added to `flet pack` command ([#2149](https://github.com/flet-dev/flet/issues/2149)).
* Bump Flutter dependencies.

## 0.13.0

* `Dismissible` Control ([#2124](https://github.com/flet-dev/flet/issues/2124)).
* `TimePicker` control ([#2129](https://github.com/flet-dev/flet/issues/2129)).
* Fixed: verify `value` limits ([#2121](https://github.com/flet-dev/flet/issues/2121)).
* Added `thumb_icon` to `Switch` ([#2116](https://github.com/flet-dev/flet/issues/2116)).
* Feature: `TextField` Input validation ([#2101](https://github.com/flet-dev/flet/issues/2101)).

## 0.12.2

* Flutter 3.16.0
* Added ´__repr__´ to `Control` class ([#2091](https://github.com/flet-dev/flet/issues/2091)).
* Added ´skip_route_change_event´ to ´page.go_async´ ([#2092](https://github.com/flet-dev/flet/issues/2092)).

## 0.12.1

* Ability to expand `BottomSheet` to the top of the screen with `BottomSheet.is_scroll_controlled` property ([#2087](https://github.com/flet-dev/flet/issues/2087)).
* `BottomSheet.maintain_bottom_view_insets_padding` to avoid obstructing controls with on-screen keyboard ([#2010](https://github.com/flet-dev/flet/issues/2010)).
* Fixed: `NavigationDrawer` disappears when you move the window and is not opening again ([#2062](https://github.com/flet-dev/flet/issues/2062)).
* Fixed: alert dialog doesn't close ([#2011](https://github.com/flet-dev/flet/issues/2011)).
* Fixed: Resizing app's window with an opened BottomSheet triggers new addition to Overlay ([#2075](https://github.com/flet-dev/flet/issues/2075)).
* Fixed: on_window_event isnt handled after page navigation ([#2081](https://github.com/flet-dev/flet/issues/2081)).
* Fixed: Routing is not working in 0.12.0 ([#2082](https://github.com/flet-dev/flet/issues/2082)).
* Fixed: routing regression.
* Fixed: Multiple dialogs (AlertDialog) will create a ghost dialog ([#1670](https://github.com/flet-dev/flet/issues/1670)).

## 0.12.0

* `NavigationDrawer` control ([docs](https://flet.dev/docs/controls/navigationdrawer)).
* `Badge` control ([docs](https://flet.dev/docs/controls/badge)).
* `RangeSlider` control ([docs](https://flet.dev/docs/controls/rangeslider)).
* `WebView` control ([docs](https://flet.dev/docs/controls/webview)).
* `Cookiecutter` replaces `Copier` ([#2014](https://github.com/flet-dev/flet/issues/2014)).
* `page.go()`: ability to skip route change event ([#2039](https://github.com/flet-dev/flet/issues/2039)).
* Fixed: Two `Datepicker` Opening Issue ([#2025](https://github.com/flet-dev/flet/issues/2025)).
* Fixed: Using Audio and FilePicker at the same time, when click on the FilePicker, the audio automatically replays ([#1807](https://github.com/flet-dev/flet/issues/1807)).
* Fixed: Audio issue while Route Changing ([#1236](https://github.com/flet-dev/flet/issues/1236)).
* Fixed: Snackbar cause Audio stop playing ([#1772](https://github.com/flet-dev/flet/issues/1772)).
* Fixed: `scroll_to()` with zero duration does nothing ([#1659](https://github.com/flet-dev/flet/issues/1659)).
* Fixed: cannot get height and width for page ([#1960](https://github.com/flet-dev/flet/issues/1960)).
* Fixed: Put it the right version of flet ([#1997](https://github.com/flet-dev/flet/issues/1997)).
* Fixed: `Chip.selected` property type changed to bool ([#2048](https://github.com/flet-dev/flet/issues/2048)).
* Fixed: Unreliable detection of SVG images ([#2053](https://github.com/flet-dev/flet/issues/2053)).

## 0.11.0

* `DatePicker` control ([docs](https://flet.dev/docs/controls/datepicker)).
* `Chip` control ([docs](https://flet.dev/docs/controls/chip)).
* Pyodide v0.24.1.
* Python 3.12 support.
* Added `AlertDialog.inset_padding` property ([#1899](https://github.com/flet-dev/flet/issues/1899).
* Embedded mode to work with [`serious_python`](https://pub.dev/packages/serious_python).

## 0.10.3

* Add proxy_path parameter to flet_fastapi.app() ([#1882](https://github.com/flet-dev/flet/issues/1882)).
* Fix `flet create` crashes with an empty project name.

## 0.10.2

* Wrapped --codesign-identity & --add-binary for flet pack ([#1789](https://github.com/flet-dev/flet/issues/1789)).
* Fix incomplete code blocks in `flet_core/page.py`.
* Fix disabled color of FilledButtons.
* Add `AppView` and `WebRenderer` enums to flet-pyodide.
* Pyodide v0.24.0.

## 0.10.1

* Fix Cavas.Text drawing ([#1783](https://github.com/flet-dev/flet/issues/1783))
* Use alternative method to determine user computer's IP ([#1733](https://github.com/flet-dev/flet/issues/1733))

## 0.10.0

* Hosting Flet web apps in FastAPI ([docs](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet-fastapi/README.md)).
* Migrated to Flutter 3.13.1.
* Pydantic 2.0 support (Copier upgraded to 8.2.0).
* BREAKING: `DataTable.data_row_height` replaced with `DataTable.data_row_min_height` and `DataTable.data_row_max_height`.

## 0.9.0

* Added `--android` option to `flet run` command.
* Added `page.debug` property ([#1649](https://github.com/flet-dev/flet/issues/1649))
* Added `page.platform_brightness` property and `page.platform_brightness_change` event ([#1630](https://github.com/flet-dev/flet/issues/1630))
* Store session ID in `html.window.name` ([#1629](https://github.com/flet-dev/flet/issues/1629))
* Do not assign random port on Windows with `--ios` flag ([#1620](https://github.com/flet-dev/flet/issues/1620))

## 0.8.4

* Bumping version as PyPi was out of space.

## 0.8.3

* Fixed: FilePicker crash the flet.app() after open directory dialog and choose one directory ([#1572](https://github.com/flet-dev/flet/issues/1572))

## 0.8.2

* Fix `flet pack` command on macOS ([#1580](https://github.com/flet-dev/flet/issues/1580))
* Fixed: Assets dir and manifest does not work ([#1573](https://github.com/flet-dev/flet/issues/1573))
* Fixed: Flet CLI crashes if `git` is not installed ([#1581](https://github.com/flet-dev/flet/issues/1581))

## 0.8.1

* Fix `auth` and `PubSub` imports in `page.py` and `connection.py`.
* Fix broken `flet pack` command.

## 0.8.0

* 📱🎉 **iOS support** - build standalone iOS apps in Python:
  * [Flet](https://apps.apple.com/app/flet/id1624979699) app in App Store to test Flet projects on iOS devices.
  * New `--ios` switch for `flet run` command to test Flet app on your iOS device.
  * [Testing on iOS guide](https://flet.dev/docs/guides/python/testing-on-ios).
  * [serious_python](https://pub.dev/packages/serious_python) Flutter package to add Python support to a Flutter app.
  * [An example of Flutter app](https://github.com/flet-dev/serious-python/tree/main/example/flet_example) combining [serious_python](https://pub.dev/packages/serious_python) package, [flet](https://pub.dev/packages/flet) package and your Python program into a ready iOS app.
* Part of `flet` package logic moved to a new `flet-runtime` package. `flet` package depends on `flet-runtime`. The new `flet-embed` package introduced depending on `flet-runtime` - to run Python apps embedded into Flutter apps.
* Less annoying re-connecting logic and loading page for mobile Flet apps.
* Enum parameters for `ft.app()`s `view: ft.AppView` and `web_renderer: ft.WebRenderer` parameters (string values are still supported for backward compatibility), for example:

```python
ft.app(main, view=ft.AppView.WEB_BROWSER, web_renderer=ft.WebRenderer.HTML)
```

* Flet packages `version` is centralized in `flet_core.version`.
* 💥 **Breaking change:** OAuth providers must be imported from `flet.auth.providers` module, for example:

```python
from flet.auth.providers import GitHubOAuthProvider
```

* Added `Image.error_content` property - fallback content if image cannot be loaded.
* New `BottomSheet` properties: `dismissible`, `enable_drag`, `show_drag_handle`, `use_safe_area` ([#1468](https://github.com/flet-dev/flet/issues/1468)).
* `ListTile.toggle_inputs` property - clicking on a list tile should toggle the state of `Radio`, `Checkbox` or `Switch` inside the tile.
* New `page` methods for showing/closing overlays: `page.open_banner()`, `page.close_banner()`, `page.open_dialog()`, `page.close_dialog()`, `page.open_bottom_sheet()`, `page.close_bottom_sheet()`.
* New `FletApp` properties: `reconnect_interval_ms`, `reconnect_timeout_ms`, `on_error`.
* New `TextField` properties: `autocorrect`, `enable_suggestions`, `smart_dashes_type`, `smart_quotes_type`.
* New `SafeArea` control.
* New `SnackBar` properties: `behavior`, `dismiss_direction`, `show_close_icon`, `close_icon_color`, `margin`, `padding`, `width`, `elevation`.
* New `View.fullscreen_dialog` property.
* `ft.app()` assumes `assets_dir="assets"` by default.
* New `PaintSweepGradient.rotation` property.

## 0.7.4

* Added `use_color_emoji` to `ft.app()` in `flet-pyodide` ([#1416](https://github.com/flet-dev/flet/issues/1416)).

## 0.7.3

* Fix missing `FLET_APP_WEB` declaration in `flet-pyodide`.

## 0.7.2

* Fix: Route change by url is not working if `page.theme` specified ([#1406](https://github.com/flet-dev/flet/issues/1406)).
* Rollback flutter_svg to 1.1.6 to fix regressions in Plotly charts ([#1402](https://github.com/flet-dev/flet/issues/1402)).
* Force web server in desktop mode with `ft.app(view=ft.FLET_APP_WEB)`.

## 0.7.1

* `ButtonStyle` with `shape` or `side` params failed in flet 0.7.0 ([#1390](https://github.com/flet-dev/flet/issues/1390)).

## 0.7.0

* Programmatically [control scroll position](https://flet.dev/blog/scrolling-controls-and-theming#controlling-scroll-position) and subscribe to [scrolling notifications](https://flet.dev/blog/scrolling-controls-and-theming#receiving-scroll-notifications) in Page, View, Column, Row, ListView and GridView controls.
* [Material color scheme customization](https://flet.dev/blog/scrolling-controls-and-theming#color-scheme-customization)
* [Text theming](https://flet.dev/blog/scrolling-controls-and-theming#text-theming)
* [Scrollbars theming](https://flet.dev/blog/scrolling-controls-and-theming#scrollbar-theme)
* [Tabs theming](https://flet.dev/blog/scrolling-controls-and-theming#styling-tabs-control)
* [Nested page themes](https://flet.dev/blog/scrolling-controls-and-theming#nested-page-themes)
* Flutter upgraded to 3.10 with Dart 3.0 required. CanvasKit WASM size reduced from 2.8 to 1.5 MB.
* Bumped Flutter dependencies: window_manager 0.3.0 → 0.3.2, flutter_markdown 0.6.13 → 0.6.14, markdown 6.0.1 → 7.0.0, file_picker 5.2.5 → 5.3.0, flutter_svg 1.1.6 → 2.0.5, shake 2.1.0 → 2.2.0, fl_chart 0.61.0 → 0.62.0.
* Color emoji support in web apps with "canvaskit" renderer ([docs](https://flet.dev/docs/guides/python/publishing-static-website#color-emojis)).
* Add CLI option -m to run as module ([#1389](https://github.com/flet-dev/flet/issues/1389)).
* Selectable rich text control ([#1386](https://github.com/flet-dev/flet/issues/1386)).

## 0.6.2

* Fix `SnackBar` (and other controls) exit animation.
* Fix `Text` default style color.

## 0.6.1

* Fix regression in `AlertDialog` and `BottomSheet` controls ([#1344](https://github.com/flet-dev/flet/issues/1344))

## 0.6.0

* `Canvas` control ([docs](https://flet.dev/docs/controls/canvas)).
* Rich text support in [`Text` control](https://flet.dev/docs/controls/text#spans).
* Added `url` and `url_target` to controls with `on_click` event ([#1337](https://github.com/flet-dev/flet/pull/1337))
* Auto-follow links in `Markdown` ([docs](https://flet.dev/docs/controls/markdown#auto_follow_links)).
* Capturing web client info: IP and user agent ([#1302](https://github.com/flet-dev/flet/pull/1302))
* Fix: Make non-visual controls working with routing ([#1333](https://github.com/flet-dev/flet/pull/1333))
* Fix: Update `page.route` if typed in the URL ([#1289](https://github.com/flet-dev/flet/pull/1289))

## 0.5.2

* Fix: Dispose controls only on session closed event
* Fix "There is no current event loop" error in auth module

## 0.5.1

* Fix `page` reference in `will_unmount` method.

## 0.5.0

* Fixed: Memory usage continues to increase. ([#1223](https://github.com/flet-dev/flet/issues/1223))
* Fixed: possible memory leak ([#969](https://github.com/flet-dev/flet/issues/969))
* Color values can contain opacity, e.g. `color=red,0.5` or `ft.colors.with_opacity(0.5, "red")`
* 1st class Flet charts based on fl_chart package ([#1255](https://github.com/flet-dev/flet/issues/1255))
* Pyodide 0.23
* Use named loggers in Python ([#1157](https://github.com/flet-dev/flet/issues/1157))
* Fix Contribution guide as PDM is no longer used ([#1124](https://github.com/flet-dev/flet/issues/1124))
* Added focus() method, focus and blur events to Elevated, Outlined, Text and Icon buttons ([#1079](https://github.com/flet-dev/flet/issues/1079))
* New Card props: color, shadow_color, surface_tint_color ([#1078](https://github.com/flet-dev/flet/issues/1078))
* Added WindowDragArea.maximizable property ([#1077](https://github.com/flet-dev/flet/issues/1077))
* Added Container.blur and Container.shadow properties ([#1076](https://github.com/flet-dev/flet/issues/1076))
* Add template for Q&A discussions ([#1070](https://github.com/flet-dev/flet/issues/1070))

## 0.4.2

* Fix reading versioninfo for PyInstaller 5.8.0
* Fix `Dropdown.disable` property

## 0.4.1

* Slider.round to round slider value on a label
* Fix page.client_storage.get_keys() timeout
* Fix encode() import in PyInstaller integration
* Fix "ConnectionAbortedError" error on Windows
* Consistent licensing across the code - Apache 2.0
* Fix assets loading in a sub-directory app ([#1019](https://github.com/flet-dev/flet/issues/1019))
* Add --distpath option to flet pack and flet publish commands ([#1018](https://github.com/flet-dev/flet/issues/1018))
* Updating manifest.json when using flet publish ([#1014](https://github.com/flet-dev/flet/issues/1014))
* Fix "Address already in use" error on flet run hot reload ([#1007](https://github.com/flet-dev/flet/issues/1007))
* Force Python sub-process to run with UTF-8 encoding ([#1002](https://github.com/flet-dev/flet/issues/1002))
* Fix: View with content crashes in some routing scenarios ([#1001](https://github.com/flet-dev/flet/issues/1001))

## 0.4.0

* Changed re-connection logic to make hot reload work ([#971](https://github.com/flet-dev/flet/issues/971))
* Pyodide publishing fixes and improvements ([#953](https://github.com/flet-dev/flet/issues/953))
* feat: Add PaddingValue to __init__.py ([#936](https://github.com/flet-dev/flet/issues/936))
* Standalone Flet web apps with Pyodide ([#913](https://github.com/flet-dev/flet/issues/913))
* modified `tooltip` attribute from `prefer*` to `preferred*` ([#909](https://github.com/flet-dev/flet/issues/909))
* Fix unicode encoding in `FletTcpSocketServerProtocol`
* Fix relative assets path in desktop app
* PDM changed to Poetry
* Add `--hidden-import` option to `flet pack` command
* Add transparency to matplotlib ([#889](https://github.com/flet-dev/flet/issues/889))
* Replace Fletd server for desktop apps with a light-weight Python shim ([#838](https://github.com/flet-dev/flet/issues/838))
* add default values in Border dataclass ([#883](https://github.com/flet-dev/flet/issues/883))
* Fix for issue in control.py when checking add command ([#835](https://github.com/flet-dev/flet/issues/835))
* Fix async pubsub ([#868](https://github.com/flet-dev/flet/issues/868))
* add: Border, BorderSide, Scale Offset, Rotate to `__init__.py` ([#866](https://github.com/flet-dev/flet/issues/866))
* Loading images from a local file ([#817](https://github.com/flet-dev/flet/issues/817))
* Asyncio support ([#799](https://github.com/flet-dev/flet/issues/799))
* Set filled=True when setting bgcolor in TextField ([#807](https://github.com/flet-dev/flet/issues/807))
* Page transition without animation ([#809](https://github.com/flet-dev/flet/issues/809))

## 0.3.2

* Fix `flet pack` command on Windows and macOS ([#795](https://github.com/flet-dev/flet/issues/795))

## 0.3.1

* Fixed Flutter package CHANGELOG and README.

## 0.3.0

* `flet pack` CLI to create app bundles with custom icons and metadata ([#770](https://github.com/flet-dev/flet/issues/770))
* Control comments ([#681](https://github.com/flet-dev/flet/issues/681))
* Fix MaterialState error in ButtonStyle ([#689](https://github.com/flet-dev/flet/issues/689))
* Flet CLI moved into separate module ([#679](https://github.com/flet-dev/flet/issues/679))
* Added BorderRadius to `__init__.py` ([#691](https://github.com/flet-dev/flet/issues/691))
* Added dense property to TextField and Dropdown controls ([#696](https://github.com/flet-dev/flet/issues/696))
* Correctly handle control replacement ([#710](https://github.com/flet-dev/flet/issues/710))
* Fix "replace" when moving children in the collection ([#711](https://github.com/flet-dev/flet/issues/711))
* Remove hard-coded colors in Markdown default code theme ([#731](https://github.com/flet-dev/flet/issues/731))
* Authorization should allow to override, such as request_token() methods ([#776](https://github.com/flet-dev/flet/issues/776))

## 0.2.4

* Use correct Flet viewer path when installed from a source package ([#675](https://github.com/flet-dev/flet/issues/675))
* add `ControlEvent` to `__init__.py` ([#657](https://github.com/flet-dev/flet/issues/657))
* fix: handle a few corner cases ([#503](https://github.com/flet-dev/flet/issues/503))

## 0.2.2

* Make `Control.offset` work without animation enabled ([#632](https://github.com/flet-dev/flet/issues/632))
* Added `Dropdown.alignment` property ([#630](https://github.com/flet-dev/flet/issues/630))
* Remove beartype runtime check for all `value` properties
* Fix `page.scroll` to allow None and strings
* Literals to Enums ([#626](https://github.com/flet-dev/flet/issues/626))
* `gapless_playback` is `True` by default for base64 images
* Ability to change border shape of FAB control ([#621](https://github.com/flet-dev/flet/issues/621))
* Added Slider's `on_change_start` and `on_change_end` events ([#620](https://github.com/flet-dev/flet/issues/620))
* DataTable control: 1-to-1 mapping to Flutter ([#583](https://github.com/flet-dev/flet/issues/583))
* Implemented `page.can_launch_url()` ([#582](https://github.com/flet-dev/flet/issues/582))
* Update project changelog from very beginning ([#581](https://github.com/flet-dev/flet/issues/581))
* Publish pre releases to pypi.org ([#579](https://github.com/flet-dev/flet/issues/579))
* Theming Slider control ([#573](https://github.com/flet-dev/flet/issues/573))

## 0.1.65

* Fixed: Floating Action Button now showing on top left ([#567](https://github.com/flet-dev/flet/issues/567))

## 0.1.64

* Using variable fonts ([#21](https://github.com/flet-dev/flet/issues/21))
* Old flet client app versions do not launch on Mac ([#161](https://github.com/flet-dev/flet/issues/161))
* NavigationBar control ([#193](https://github.com/flet-dev/flet/issues/193))
* `ResponsiveRow` control ([#227](https://github.com/flet-dev/flet/issues/227))
* Add code syntax highlighter to markdown ([#294](https://github.com/flet-dev/flet/issues/294))
* feature: add mouse scroll wheel event ([#354](https://github.com/flet-dev/flet/issues/354))
* Tooltip class ([#367](https://github.com/flet-dev/flet/issues/367))
* BottomSheet control ([#483](https://github.com/flet-dev/flet/issues/483))
* Fixed: Calling `update()` inside `Control.did_mount()` causes deadlock ([#489](https://github.com/flet-dev/flet/issues/489))
* Add `page.window_maximizable` ([#494](https://github.com/flet-dev/flet/issues/494))
* Add an ability to change font family of `TextField` ([#511](https://github.com/flet-dev/flet/issues/511))
* Feature: Theming Switch and Checkbox component ([#523](https://github.com/flet-dev/flet/issues/523))
* Change shape of AlertDialog ([#537](https://github.com/flet-dev/flet/issues/537))
* Fixed: Saving and retrieving a string value from client storage adds quotation marks ([#545](https://github.com/flet-dev/flet/issues/545))

## 0.1.63

* Matplotlib and Plotly Charts ([#509](https://github.com/flet-dev/flet/issues/509))
* make control a cooperative object ([#490](https://github.com/flet-dev/flet/issues/490))

## 0.1.62

* GestureDetector and other fixes ([#459](https://github.com/flet-dev/flet/issues/459))
* removed all problems except dart:html problem because it needs material html kind of thing ([#461](https://github.com/flet-dev/flet/issues/461))
* fix: ensure correct version is fetched in dev mode ([#443](https://github.com/flet-dev/flet/issues/443))
* Fix controls setter for empty list input ([#454](https://github.com/flet-dev/flet/issues/454))
* make ink=True behavior consistent with ink=False ([#427](https://github.com/flet-dev/flet/issues/427))

## 0.1.61

* Audio control ([#425](https://github.com/flet-dev/flet/issues/425))

## 0.1.60

* Authentication ([#335](https://github.com/flet-dev/flet/issues/335))
* Fix Flutter/Dart warnings ([#401](https://github.com/flet-dev/flet/issues/401), [#369](https://github.com/flet-dev/flet/issues/369), [#372](https://github.com/flet-dev/flet/issues/372))

## 0.1.59

* Fixes for Gallery ([#351](https://github.com/flet-dev/flet/issues/351))
* add data prop to PopupMenuItem [#327](https://github.com/flet-dev/flet/issues/327)

## 0.1.58

* Client storage ([#288](https://github.com/flet-dev/flet/issues/288))

## 0.1.57

* Container fixes ([#275](https://github.com/flet-dev/flet/pull/275))
* add error fix for those working with a source package ([#272](https://github.com/flet-dev/flet/pull/272))

## 0.1.56

* Windows: Clear FilePicker state before opening the dialog as it's blocking
* Reconnect with sessionID on desktop/mobile

## 0.1.55

* FilePicker and uploads ([#258](https://github.com/flet-dev/flet/pull/258))

## 0.1.54

Fix ElevatedButton regression ([9540beb](https://github.com/flet-dev/flet/commit/9540beb259b6d84d36a31da6799bad390861999d))

## [0.1.53](https://github.com/flet-dev/flet/releases/tag/v0.1.53)

* Desktop Flet app can be started with a hidden window
* New `page` properties to control window appearance and behavior
* New `Stack` properties
* Hot reload
* Platform details (`page.web`, `page.platform`)
* Customisable route transitions

## 0.1.52

* `RouteChangeEvent`, `ViewPopEvent`

## 0.1.51

* Fix container click event data object ([#198](https://github.com/flet-dev/flet/pull/198))
* Fix #196 bgcolor has no effect if FAB has a custom content ([#196](https://github.com/flet-dev/flet/pull/196))

## 0.1.50

* Linux ARM64 support for Flet runner app ([#189](https://github.com/flet-dev/flet/pull/189))
* Bugfix: Image control attribute src_base64 accepts str now ([#187](https://github.com/flet-dev/flet/pull/187))
* `ContainerTapEventData`
* Accessibility fixes ([#179](https://github.com/flet-dev/flet/pull/179))
* Fix button style updates

## 0.1.49

* Fix #173 - ValueError: mutable default ([#173](https://github.com/flet-dev/flet/pull/173))

## 0.1.48

* Fix container blend mode

## 0.1.47

* Remove `SnackBar.elevation`
* Implicit animations and AnimatedSwitcher control ([#162](https://github.com/flet-dev/flet/pull/162))
* Markdown and ShaderMask controls ([#160](https://github.com/flet-dev/flet/pull/160))
* Add slugify to utils ([#154](https://github.com/flet-dev/flet/pull/154))

## [0.1.46](https://github.com/flet-dev/flet/releases/tag/v0.1.46)

* New `Container` properties.
* New `ElevatedButton`, `OutlinedButton`, `TextButton` properties.
* New `IconButton` properties.
* New `ListTile` properties.
* New `Theme` properties.
* `hidden` value for `Column`, `Page`, `View`, `Row` and `View` controls - to enable scrolling but hide a scrollbar.
* New `TextField` and `Dropdown` properties.
* New `TextField` properties
* Fixed https://github.com/flet-dev/flet/issues/138 page.width and page.height are 0 on the first page load
* Fixed https://github.com/flet-dev/flet/issues/77 Allow partial theme updates
* Fixed https://github.com/flet-dev/flet/issues/140 Container on_click callback breaks containers without explicit size
* Fixed https://github.com/flet-dev/flet/issues/30 Assertion "lookup_hash_table" fails on ToDo App example
* Flutter SDK switched to `beta` channel.
* Fixed https://github.com/flet-dev/flet/issues/98 Changing app host/IP binding

## 0.1.43

* Switching between "hash" and "path" routing URL strategy ([#110](https://github.com/flet-dev/flet/pull/110))

## 0.1.42

* Navigation and Routing ([#95](https://github.com/flet-dev/flet/pull/95))

## 0.1.41

* Fix draggable.content_when_dragging

## 0.1.40

* Drag and Drop (https://github.com/flet-dev/flet/issues/62)
* Any control can be positioned absolutely inside Stack (https://github.com/flet-dev/flet/issues/60)
* Clickable Container (https://github.com/flet-dev/flet/issues/59)
* Added `page.pwa` property to detect if an app is running as PWA (https://github.com/flet-dev/flet/issues/58)

## 0.1.39

* Fix `UserControl._build()` call (https://github.com/flet-dev/flet/issues/52)

## 0.1.38

* Window Manager fix for Linux (https://github.com/flet-dev/flet/issues/44)

## 0.1.37

* Controlling application window (https://github.com/flet-dev/flet/issues/39)

## 0.1.36

* Page events allow multiple subscribers (https://github.com/flet-dev/flet/issues/38)
* page.rtl to control text directionality (https://github.com/flet-dev/flet/issues/37)

## 0.1.35

* Fix web_renderer arg
* Default webrenderer is canvaskit

## 0.1.34

* support "assets" dir for "onefile" PyInstaller
* Try packaging bin as data
* PyInstaller integration (https://github.com/flet-dev/flet/issues/34)

## 0.1.33

* Update control itself when isolated (https://github.com/flet-dev/flet/issues/31)

## 0.1.32

* Linux runner (https://github.com/flet-dev/flet/issues/29)

## 0.1.31

* User control (https://github.com/flet-dev/flet/issues/26)

## 0.1.30

* Upgraded to Flutter 3.0.2 (https://github.com/flet-dev/flet/issues/23)
* Custom fonts (https://github.com/flet-dev/flet/issues/22)

## 0.1.29

* PubSub (https://github.com/flet-dev/flet/issues/19)

## 0.1.28

* Support for Python 3.7 (https://github.com/flet-dev/flet/issues/16)
* Update logo-inkscape.svg
* Add executables to artifacts again
* Upload Fletd archives only, without binaries
* Fix links in Python SDK README (https://github.com/flet-dev/flet/issues/15)

## 0.1.27

* Fixed #10 (https://github.com/flet-dev/flet/issues/14)
* Row, Column and ListView spacing and scrolling improvements (https://github.com/flet-dev/flet/issues/13)
* Installing specific versions of Fletd and Flet apps for Python source distro (https://github.com/flet-dev/flet/issues/12)
* focus() method for TextField and Dropdown controls (https://github.com/flet-dev/flet/issues/11)

## 0.1.26

* Upload Flet client app to GitHub releases
* .focus() method for TextField and Dropdown
* Update fletd name to get download working (https://github.com/flet-dev/flet/issues/7)

## 0.1.25

* Sprint 1 (https://github.com/flet-dev/flet/pull/6)

## 0.1.24

* Fix expand for TextField and Dropdown

## 0.1.23

* app_store_connect_api_key with base64 key
* index.html with loading animation
* Upgrade Flutter 3.0.1
* Update AndroidManifest.xml
* Build to client's "build" folder
* Update Fastlane
* Building and publishing iOS Flutter app on AppVeyor

## 0.1.22

* TextField and Dropdown unlim size fix
* Python samples cleanup
* Merge pull request #5 from flet-dev/s1-ios
* Config flutter
* Fix FLET_PACKAGE_VERSION
* Fix iOS building for PR builds
* Restore complete yaml

## 0.1.20

* Row python examples
* More control examples
* Text max_lines

## 0.1.19

* Fix setting clipboard

## 0.1.18

* ListTile
* Card control
* Slight protocol optimization
* Control._set_attr_json
* Tabs selected_index
* Check collection controls for visibility
* NavigationRail selected_index
* NavigationRail control
* AppBar, NavigationRail - Python

## 0.1.17

* PopupMenuButton control
* Dividers example
* Filled buttons, dividers
* Filled elevated button
* Upgraded to Flutter 3.0
* Progress indicator samples
* Fix page size parsing
* page.content -> page.controls
* Expand can be True
* FAB
* bgColor for ImageButton
* CircleAvatar control added
* PWA icons all good
* Temp remove icons
* Large logo on an icon
* Icons updated
* Exponential reconnection logic, PWA icons
* Re-connecting flow

## 0.1.16

* Use canvaskit even on mobile for now
* Upgrade to Flutter 2.10.5
* Multiline textboxes done right

## 0.1.14

* Create a separate package for Alpine

## 0.1.13

* Add package for Alpine distro

## 0.1.12

* More general wheel package tags for Linux

## 0.1.11

* Icon browser done
* autofocus, on_focus, on_blur to Python classes
* Default Flet color theme
* autofocus, focus, blur to all form controls
* Remove tooltip from iconbutton
* ignoreChange sometimes
* Update container.dart
* Clipboard
* Make tooltip delay longer
* Tooltip property added to all visible controls
* Icons browser with outlined buttons

## 0.1.10

* GridView child_aspect_ratio
* Dynamic lazy building ListView and GridView controls
* Alignment parsing fixed

## 0.1.7

* App icons changed for web, windows and macos

## 0.1.5

* Open Flet client on Windows and MacOS only

## 0.1.4

* mkdir server/server/content
