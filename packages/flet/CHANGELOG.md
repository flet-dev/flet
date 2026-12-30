## 1.2.3

* `FileStorage` on web: reading a file, or `list()`, `exists()`, `size()` and a write with a quota, no longer fails with `NotReadableError` or `NotFoundError` when another tab or app instance replaces a file at that moment ([#7273](https://github.com/flet-dev/flet/pull/7273)).
* `FileStorage` on web works in Safari. Saving a new file failed there with `TypeError: Not enough arguments` ([#7273](https://github.com/flet-dev/flet/pull/7273)).
* `page.on_keyboard_event` of an app embedded with `FletApp` no longer reports keys typed into the host app. It gets the keys pressed while the focus is in it, or while nothing has the focus; a click or tap in it gives it the focus ([#7274](https://github.com/flet-dev/flet/pull/7274)).
* Add `EmbeddedFletApp`, which shows a Flet app inside a Flutter app that isn't a Flet app itself, and `EmbeddedFletAppController` (`waitIdle`, `describe`, `act`). The app's errors, Python output, route, title, window actions and `page.request_host()` requests come as callbacks; throwing an `UnsupportedError` or `HostRequestRefused` from `onRequest` gives the app an `unhandled` or `refused` error. `storagePrefix` and `isolated` are required, and the storage limits of an embedded app apply. `FletAppControl` is built on the same view; `FletBackend` and `FletApp` take a `FletAppHost`, and `FletBackend.isEmbedded` is true for an app with one ([#7275](https://github.com/flet-dev/flet/pull/7275)).

## 1.2.2

_No changes in the `flet` Dart package; version bumped for release coordination with the Python-side change to sign-in through `/oauth_callback` ([#7258](https://github.com/flet-dev/flet/pull/7258))._

## 1.2.1

_No changes in the `flet` Dart package; version bumped for release coordination with the Python-side fix that keeps a declarative app's page updating after a component raises while re-rendering ([#7254](https://github.com/flet-dev/flet/pull/7254))._

## 1.2.0

* `DataTableControl` shows an error instead of the table when a visible row has more or fewer visible cells than there are visible columns, as a row a component returns is not checked by Python ([#6160](https://github.com/flet-dev/flet/issues/6160), [#7238](https://github.com/flet-dev/flet/pull/7238)) by @ndonkoHenri.
* `Control.invokeMethod()` logs arguments once for all listeners. Extensions can use `debugLog(() => ...)` to defer formatting until `debugLogPayloads` is enabled and `logValue()` to show nested `Uint8List` buffers as `<N bytes>`. Payload logging defaults to off in release builds and can be enabled with `--debug` in packaged apps ([#7242](https://github.com/flet-dev/flet/pull/7242)) by @FeodorFitsner.
* `PageControl` tracks views popped by Back, the system back or a swipe by control id rather than route, so popping one of two views with the same route hides only that one, and a view shown again under that route isn't hidden; a second view with a route already on the stack gets its own page key ([#7221](https://github.com/flet-dev/flet/pull/7221)) by @FeodorFitsner.
* Added `DialogRouteOwner`: a `State` mixin for dialog controls that shows a dialog's route with `showDialogRoute()`, closes exactly that route with `closeDialogRoute()`, and removes it when the state is disposed, builds a new control, or its page is removed (a popped view); if the control is still open, the removed route reports nothing and `_open` is reset so the next state shows it again. A route still closing when the dialog is opened again doesn't report its dismissal, and a picker closed without a result keeps the control's value. `AlertDialog`, `CupertinoAlertDialog`, `BottomSheet`, `CupertinoBottomSheet`, `DatePicker`, `TimePicker` and `DateRangePicker` use it; the pickers are now stateful and close when `open` becomes `false` ([#7158](https://github.com/flet-dev/flet/pull/7158)) by @ndonkoHenri.
* `SearchBar`, `Dropdown` and `AutoComplete` pass `text_input_action` to their text fields; `AutoComplete` handles the action in `onSubmitted` only, so Flutter's default focus handling applies to every action ([#7083](https://github.com/flet-dev/flet/issues/7083), [#7150](https://github.com/flet-dev/flet/pull/7150)) by @ndonkoHenri.
* `DataTableControl` renders a table with `scroll` set with `DataTable2`, copied from data_table_2 3.0.0 into `lib/src/controls/data_table_2/` (moved from flet-datatable2, not exported). `DataTable2.scrollbarThickness` sets both scroll bars' thickness, so `ScrollMode.HIDDEN` hides them, and the null-aware list elements are spelled out for the package's Dart 3.0 floor. `DataColumn.width` sets `columnWidth` (in every chunk of a lazy table), and `empty` shows under the header of a table with no rows ([#7079](https://github.com/flet-dev/flet/issues/7079), [#7155](https://github.com/flet-dev/flet/pull/7155)) by @FeodorFitsner.
* Add `FletExtension.wrapApp(context, child)` so extensions can provide themes and localizations above the navigator, including for dialogs and popups ([#7145](https://github.com/flet-dev/flet/pull/7145)) by @InesaFitsner.
* Flutter updated to [3.50.4](https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3504) ([#7156](https://github.com/flet-dev/flet/pull/7156)).
* Python ignores a property sent by `Control.updateProperties()` unless the Python field is marked with `Annotated[..., ft.ClientPolicy.WRITABLE]` ([#7146](https://github.com/flet-dev/flet/pull/7146)) by @ndonkoHenri.
* `FletBackend.requestHost()` sends an embedded app's request (`Page` method `request_host`) to its host as a `guest_request` event of the host's `FletApp` control, and `completeHostRequest()` completes it with the host's answer (`FletApp` method `reply_guest_request`). Pending requests live in `HostRequests`: ids unique in the process, so an answer for an earlier run of the app is dropped, an optional timeout, at most 16 pending and about 64 KB of args (`approximateSize()`). A request fails at once with `not_embedded` outside an embedded app, and with `unhandled` when the host's `FletApp` has no `on_guest_request` or the app closes ([#7141](https://github.com/flet-dev/flet/pull/7141)) by @FeodorFitsner.
* Add `FletBackend.isolated` for Pyodide workers. Embedded backends inherit an isolated parent’s setting, and top-level backends default to `window.flet.isolated`. The host fetches approved downloads without credentials or redirects. Direct worker requests follow browser CORS and cookie rules ([#7139](https://github.com/flet-dev/flet/pull/7139)) by @FeodorFitsner.
* Add `AppDriver`, which lists the `ControlWidget`s on screen under an element (skipping offstage routes, clipped to scrolling viewports, `covered` by a hit test at their centre) and runs steps against them: taps and long presses as synthetic `PointerEvent`s through `GestureBinding.handlePointerEvent`, text through `EditableTextState.userUpdateTextEditingValue`, and points in the element's coordinates. `FletAppControl` serves it as the `describe` and `act` methods, `act` followed by `FletBackend.waitIdle(requireUpdate: false)`, which counts a quiet period without any update as idle ([#7131](https://github.com/flet-dev/flet/pull/7131)) by @FeodorFitsner.
* `AppDriver.act()` runs `scroll` steps through the `ScrollPosition` of a `ScrollableState` (`animateTo` by `dy`/`dx`, inverted for a reversed axis; `to` a target: `Scrollable.ensureVisible(alignment: 0.5)` unless it already shows whole, after paging the area with `jumpTo` until a `SliverMultiBoxAdaptorElement` has built it) and `drag` steps as a pointer down, 18 moves over 300 ms, a 120 ms pause and up, the end clamped inside the app. The target search can include controls a scrolling area built but doesn't show. `describe()` adds `scrollables`: each `Scrollable` on screen with more content, its owning control (text fields excluded), axis, visible rect and extents before and after ([#7191](https://github.com/flet-dev/flet/pull/7191)) by @FeodorFitsner.
* `FileStorageService` (`"FileStorage"`): the file work runs in `FileStorageSpace`, which validates names (`fileStorageSegments()`), keeps each app in `flet/<fileStorageFolder(storagePrefix)>/`, serializes quota checks with writes across clients and scopes locks to the app, releasing them on dispose. Backends: OPFS on web (staged file creation, Web Locks), a folder under the app support directory elsewhere (temp file + rename, in-process locks). `FletBackend` gains `fileStorageQuota` and `sharedPreferencesQuota` (embedded defaults 50 MB and 1 MB, top-level unlimited), passed from `FletApp`/`FletAppControl` (`file_storage_quota`, `shared_preferences_quota`); `invokeSharedPreferencesMethod(quota:)` refuses a `set` past it ([#7138](https://github.com/flet-dev/flet/pull/7138)) by @FeodorFitsner.
* Register `packages/flet` as an Android/iOS Flutter plugin and add WebAuth platform integration: Android Auth Tab with Custom Tabs fallback, iOS `ASWebAuthenticationSession`, and web popup + `BroadcastChannel`. `flet build` supplies the Android redirect activity and registered callback scheme when the app opts in to one; other Android hosts do not get the Custom Tabs redirect fallback unless they provide the activity. On Android, cancelling a sign-in, or its timeout, closes its tab and returns to the app ([#7133](https://github.com/flet-dev/flet/pull/7133), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @gopalparashar421.
* WebAuth on the web: when the browser blocks the sign-in popup, a "Continue to sign in" dialog opens it from a fresh tap, in `authenticate` and in `open_popup` (`page.login()`'s server-callback path). A newer `open_popup` call, or `cancel`, closes a dialog still waiting. `FletBackend.pageNavigatorKey` gives services the page's navigator ([#7179](https://github.com/flet-dev/flet/pull/7179), [#7184](https://github.com/flet-dev/flet/pull/7184)) by @FeodorFitsner.
* `WebAuthService` refuses every method for an embedded backend (`isEmbedded`) on every platform, not only on web: `authenticate` and the redirect/scheme lookups return `unsupported_platform`, and `cancel` does nothing, so an embedded app can't use its host's callback scheme or cancel the host's native session on Android and iOS ([#7179](https://github.com/flet-dev/flet/pull/7179)) by @FeodorFitsner.
* `ErrorControl` takes an optional `url`, a page that explains the error, linked by "Learn more" under the description, and is only as tall as its content ([#5168](https://github.com/flet-dev/flet/issues/5168), [#7228](https://github.com/flet-dev/flet/pull/7228)) by @ndonkoHenri.
* Add `setAllowedDeviceOrientations()` and the `allowedDeviceOrientations` and `allowedDeviceOrientationsRevision` getters: the page's `set_allowed_device_orientations` method records the orientations it applies, so an extension that changes the preferred orientations for a while, like `flet-video` in fullscreen, can restore them ([#6054](https://github.com/flet-dev/flet/issues/6054), [#7237](https://github.com/flet-dev/flet/pull/7237)) by @ndonkoHenri.

## 1.1.5

_No changes in the `flet` Dart package; version bumped for release coordination with the Python-side fix that keeps `safe_tar_extractall()` and `safe_zip_extractall()` inside the destination folder ([#7204](https://github.com/flet-dev/flet/pull/7204), [#7239](https://github.com/flet-dev/flet/pull/7239))._

## 1.1.4

* `openWebBrowser()` and `openWindow()` return whether they opened the URL: on web they refuse a URL whose scheme is in `blockedWebUrlSchemes` (`javascript`, `blob`, `filesystem`), read by `webUrlScheme()` the way a browser reads it; `isOpenableWebUrl()` is the check. `openWebBrowser(embedded: true)` turns a `_self`/`_parent`/`_top` target into `_blank` (`launchTarget()`), and every caller (`UrlLauncherService`, `runControlActions()`, text spans, `Markdown` links) passes `control.backend.isEmbedded`, a new public getter on `FletBackend`. `openWindow()` prefixes a window name starting with `_` with `flet` (`popupWindowName()`) ([#7136](https://github.com/flet-dev/flet/pull/7136)) by @FeodorFitsner.
* `FletBackend.storagePrefix`: the key prefix `SharedPreferencesService` applies to every method (`set`, `get`, `contains_key`, `remove`; `get_keys` lists keys without it; `clear` removes only keys under it, never `prefs.clear()`). A top-level backend takes it from `FletApp.storagePrefix`, else `window.flet.storagePrefix` on web (`getStoragePrefix()`), else empty. An embedded backend nests its prefix under its parent's; `FletAppControl` passes the `storage_prefix` property, or `fletapp.<FNV-1a hash>.` of the app's `url` (else `assets_dir`) when unset. Added `FletBackend.resolveStoragePrefix()` and `defaultEmbeddedStoragePrefix()` ([#7135](https://github.com/flet-dev/flet/pull/7135)) by @FeodorFitsner.

## 1.1.3

* `parseAnimation(false)` returns `null`. When the caller supplies a default animation, it returns a zero-duration animation with the default curve ([#7091](https://github.com/flet-dev/flet/pull/7091)) by @ndonkoHenri.
* `LayoutControl` and `BaseControl` wrap a control in `_ControlOpacity` instead of `Opacity`: it keeps the always-present wrapper (stable tree shape) but adds no layer at opacity 1.0 or 0.0 and pushes an `OpacityLayer` only in between. Flutter's `RenderOpacity` is a repaint boundary with its own `OpacityLayer` at any opacity above 0, so every control had its own layer, and on web a page of thousands of controls spent each frame walking them ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* `DataTableControl` renders a table of 100 or more rows of one fixed height lazily (`_LazyDataTable`): the rows go into `DataTable`s of 10 rows each, with their heading row clipped off, under a header `DataTable`, and only the chunks near the nearest vertical `Scrollable`'s viewport are built, so the table still scrolls with its parent. The tables share column widths through a `TableColumnWidth` that keeps each column's widest measured cell; an offstage table seeds them with each column's widest texts, picked by summing per-character advances, so a long value far down sizes its column before it shows. Each table keeps its own measurement, so a chunk that is no longer built keeps sizing its columns until its rows change; a chunk's hidden heading row, the header's stand-in rows and the offstage table take no keyboard focus or taps; cell content in built rows rebuilds only itself. Smaller tables, rows of varying height, rows that mix selectable and not, and `build_rows_on_demand=False` still use one `DataTable` ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* `DataTableControl` paints the table behind a `RepaintBoundary`, so a scrolling parent moves its recorded picture instead of repainting every row each frame, and reads `horizontal_lines` (it read `horizontal_lLines`, so the lines never showed) ([#7076](https://github.com/flet-dev/flet/pull/7076)) by @FeodorFitsner.
* Add `isSvgSource(src, {isUrl})`: whether an image source names an SVG, by its path in any letter case, ignoring a URL's query and fragment. `Image` uses it for files and URLs, so `icon.svg?v=2` is drawn as SVG instead of blank ([#7057](https://github.com/flet-dev/flet/pull/7057)) by @FeodorFitsner.
* `Text` with `spans` passes `overflow` to `Text.rich`, which reads it from its own style, not the span's, so `TextOverflow.ELLIPSIS` showed no ellipsis ([#7057](https://github.com/flet-dev/flet/pull/7057)) by @FeodorFitsner.

## 1.1.2

* Add `loadDeferredFonts(package)` (`DeferredFonts`): in a web app, loads the fonts of a Dart package that `flet build web` moved from `FontManifest.json` to `DeferredFontManifest.json`, once, with `FontLoader`; a failed load is retried by a later call after 5 s, doubling up to 5 min; a no-op elsewhere and when the package's fonts are in `FontManifest.json`. `Markdown` calls it for `flutter_math_fork` before drawing math ([#7054](https://github.com/flet-dev/flet/pull/7054)) by @FeodorFitsner.

## 1.1.1

* Normalize byte views into independent buffers for Safari image decoding. `ResolvedAssetSource` reuses the normalized buffer for the same immutable source across rebuilds, preserving image and Lottie cache keys; direct `convertToUint8List()` calls, including clipboard writes, read the current input ([#7049](https://github.com/flet-dev/flet/pull/7049)) by @FeodorFitsner.
* Pass `package_info_plus` the web app's absolute base URL, so `get_package_info` finds `version.json` instead of throwing for a path-only `assetBase`; a web app without `version.json` gets empty values ([#7052](https://github.com/flet-dev/flet/pull/7052)) by @FeodorFitsner.
## 1.1.0

* Flutter updated to [3.47.9](https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3479).
* `BottomAppBarControl` shifts its notch by the bar's margin, following an `animate_margin` animation frame by frame, also for a notch shape from `BottomAppBarTheme`. `parseTheme()` reads the bottom app bar theme from `bottom_appbar_theme` and its color from `bgcolor`, the keys the Python `Theme` sends ([#6986](https://github.com/flet-dev/flet/issues/6986), [#7024](https://github.com/flet-dev/flet/pull/7024)) by @ndonkoHenri.
* Update `file_picker` to 13.x (federated; iOS picks media with `PHPickerViewController`, dropping DKImagePickerController, whose camera and photo-library references made App Store Connect demand purpose strings). `FilePickerService` uses `pickFile()`/`pickFiles()`, reads bytes and uploads through `PlatformFile.readAsBytes()`/`readAsByteStream()`, passes `lockParentWindow` through `WindowsOptions`/`LinuxOptions` and `cancel_upload_on_window_blur` through `file_picker_web`'s `FilePickerWebOptions` (imported only on web). `saveFile()` always writes the file, so desktop saves without `src_bytes` create it empty. Bump `device_info_plus` to ^13.3.0, `package_info_plus` to ^10.2.2 and `share_plus` to ^13.3.1 (`win32` 6, required by file_picker 13's Windows implementation) by @FeodorFitsner.
* Apply `min_width`/`max_width`/`min_height`/`max_height` to every `LayoutControl` as a `ConstrainedBox` around the control (outside any fixed size). A control that implements one of these names itself lists it in `skip_properties` (`ListTile.min_height`, `NavigationRail.min_width`) by @FeodorFitsner.
* Pass `material_tap_target_size` to `Switch` and `ThemeData` (`parseMaterialTapTargetSize()`) by @FeodorFitsner.
* Map `Dropdown` `height` to the `DropdownMenu`'s `InputDecorationTheme`: field `constraints` plus `prefixIconConstraints`/`suffixIconConstraints`, so the field can be shorter than 48px by @FeodorFitsner.
* Pass `PopupMenuButton` `border_radius` to the `InkWell` around custom `content` by @FeodorFitsner.
* `SizeChangeObserver` reports the current size once when its widget is reused for a different control (`didUpdateWidget`); previously it only reported size changes, so the new control never heard its size by @FeodorFitsner.
* `InteractiveViewer` with `pan_enabled`, `scale_enabled` and `trackpad_scroll_causes_scale` all off builds the same clip/transform/unbounded layout without the `InteractiveViewer` widget, whose scale recognizer swallowed taps on the content by @FeodorFitsner.
* Parse `input_decoration_theme` into `ThemeData.inputDecorationTheme`; its `border` becomes a `WidgetStateInputBorder` that falls back to the Material 3 side for each unset state. `parseFormFieldBorders()` leaves the border slots empty when a control has no `border` and the theme has one, and `filled`/`dense` stay unset unless given, so the theme applies. `Dropdown` derives its `inputDecorationTheme` from the app's instead of replacing it by @FeodorFitsner.
* Add a `TextFieldTheme` theme extension (`text_field_theme.text_style`), merged under a `TextField`'s own style by @FeodorFitsner.
* Fix `SystemUiOverlayStyleTheme.==` throwing a type error when compared with another theme extension by @FeodorFitsner.
* An embedded page passes `title: null` to its `MaterialApp`/`CupertinoApp`, so on the web `WidgetsApp` doesn't install a `Title` widget that overwrote the host page's `document.title`; the title still goes to the host through `EmbeddedAppScope.onTitleChanged` by @FeodorFitsner.
* `FletApp` applies `platform_brightness` to the embedded app's `MediaQuery`, which its `PageMedia` reports as the platform brightness by @FeodorFitsner.
* An embedded page no longer inherits its host's theme mode through `PageContext`; an unset `theme_mode` means system by @FeodorFitsner.
* `Markdown` always builds its style sheet from the theme: a `MarkdownTheme` extension (`markdown_theme`) underneath the control's `md_style_sheet`; link and blockquote defaults use the color scheme instead of `Colors.blue` by @FeodorFitsner.
* `PopupMenuButton` falls back to a `PopupMenuButtonTheme` extension (`popup_menu_theme.border_radius`) for its ink radius by @FeodorFitsner.
* `Control.invokeMethod` iterates a snapshot of its listeners, so a listener added or removed while an awaited call is in progress no longer throws `ConcurrentModificationError` by @FeodorFitsner.
* Fix `View` throwing `Bad state: No element` when it rebuilds while the page's `views` list is empty (e.g. the route matches no view); it is treated as the root and top view instead by @FeodorFitsner.
* Controls are always wrapped in `Opacity` (`1.0` when unset) and `Container` always in `IgnorePointer`, so toggling `opacity` or `ignore_interactions` no longer changes the widget tree's shape and remounts the subtree by @FeodorFitsner.
* Auto-scroll treats a position within its threshold of the end as pinned before checking whether pixels decreased, so a position clamped by content shrinking at the end no longer unpins it by @FeodorFitsner.
* An embedded page builds its `Navigator` with `requestFocus: false`, so pushing its routes doesn't move the focus out of the host app by @FeodorFitsner.
* `PageControl` wraps an embedded page's app in a `CupertinoTheme` derived from the page's own Material theme (top-level pages are unchanged). Flutter's `Theme` reuses an ambient `CupertinoTheme` when one exists above it instead of deriving one from its `ThemeData`, so an embedded page's Cupertino widgets took the host app's colors by @FeodorFitsner.
* `CupertinoButtonControl` falls back to the `ButtonStyle` in `internals["style"]` - what an adaptive Material `Button` sends - for background, foreground and padding when `bgcolor`/`color`/`padding` are absent by @FeodorFitsner.
* **Breaking:** `parseTheme()` now builds themes from a seed with neutral surfaces by default (`#ffffff` / `#121212` and a neutral grey ramp for surface containers, `onSurface`, `outline` and inverse surfaces); the seed still drives accent colors. A theme's `surfaces: "tonal"` restores the seed-tinted Material 3 surfaces. Adds the `ThemeSurfaces` enum, `parseThemeSurfaces()` and `neutralizeSurfaces()` ([#6921](https://github.com/flet-dev/flet/issues/6921)) by @FeodorFitsner.
* Import Material and Cupertino from the `material_ui` and `cupertino_ui` packages instead of `package:flutter/material.dart` and `package:flutter/cupertino.dart`. Helpers that take or return Material or Cupertino types, such as `parseColor()`, `parseTextStyle()` and `parseButtonStyle()`, now use those packages' types, and `flet.dart` no longer re-exports `Icons` and `CupertinoIcons`. Requires Flutter 3.47 or later.
* Add `markdownStyleSheetFromTheme()`, which builds the default `MarkdownStyleSheet` from a `material_ui` theme. `MarkdownStyleSheet.fromTheme()` from `flutter_markdown_plus` only accepts the Flutter SDK's `ThemeData`.
* Add `text_input_action` to `TextField` and `CupertinoTextField`, with `parseTextInputAction()` and `Control.getTextInputAction()` to parse Flutter's `TextInputAction` ([#6962](https://github.com/flet-dev/flet/issues/6962), [#7021](https://github.com/flet-dev/flet/pull/7021)) by @ndonkoHenri.
* Fix `FletBackend` running two competing reconnects when a connection reports its disconnect twice, such as a socket reset after a `flet run` hot reload ([#6913](https://github.com/flet-dev/flet/issues/6913), [#6945](https://github.com/flet-dev/flet/pull/6945)) by @ndonkoHenri.

## 1.0.5

_No changes in the `flet` Dart package; version bumped for release coordination with the fix for Flet web apps failing to start with FastAPI 0.145 or later ([#6984](https://github.com/flet-dev/flet/issues/6984), [#6988](https://github.com/flet-dev/flet/pull/6988))._

## 1.0.4

* Depend on `screen_brightness_platform_interface`, `screen_brightness_android` and `screen_brightness_ios` instead of `screen_brightness`, and drive `ScreenBrightnessService` through `ScreenBrightnessPlatform.instance`: apps embedding `flet` no longer register the Windows, macOS and OHOS `screen_brightness` plugins, whose Windows one talks to monitors over DDC/CI while the app runs ([#6629](https://github.com/flet-dev/flet/issues/6629), [#6493](https://github.com/flet-dev/flet/issues/6493), [#6925](https://github.com/flet-dev/flet/pull/6925)) by @ndonkoHenri.

## 1.0.3

* Add `FletBackend.waitIdle()` for embedded backends: completes with `idle` once the app has rendered and gone quiet, `error` if it crashes or fails to start, or `timeout`. `FletApp` gains `onBackendCreated` to reach the embedded backend, and the `FletApp` control answers a `wait_idle` method call. A crash in an embedded backend is now also reported to the host's `errorsHandler` ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Add a `paste_files` event to `TextField`: while a field with a handler is focused, files pasted into it are read from the browser's `paste` event on the web (`listenPastedFiles()`), or from the clipboard image on `Ctrl`/`Cmd`+`V` on desktop, and sent as `name`, `mime_type` and `bytes` ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Key each child `ControlWidget` built by `Control.buildWidgets()` with a new `ControlIdKey(control.id)`, so Flutter matches children by identity instead of position: a sibling inserted before a control, or one whose visibility changes, no longer rebuilds it and resets its state ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Fix `TabsControl` recreating its `TabController` at the old index when `length` and `selected_index` change in the same update ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.
* Fix `FilePickerService` uploading picked files to the wrong URLs: picked files are kept by their selection id across `upload` calls, and each file is claimed before any upload starts (`takeUploadTargets()`). A file that can't be found reports an upload error ([#6901](https://github.com/flet-dev/flet/pull/6901)) by @FeodorFitsner.

## 1.0.2

* Pass `Semantics.identifier` through to Flutter's `Semantics` widget and add `Tester.findBySemanticsIdentifier()` so tests can match nodes by native accessibility identifier ([#6832](https://github.com/flet-dev/flet/pull/6832)) by @mccre110.
* Fix `Button`, `FilledButton`, `FilledTonalButton`, `OutlinedButton` and `TextButton` rendering an error box when `icon` is set without `content`. `ButtonControl` now uses the `.icon(...)` constructors only when both `icon` and `content` are provided; otherwise it builds the plain button with whichever one is set as its child, so icon-only buttons render the icon centered ([#6886](https://github.com/flet-dev/flet/issues/6886), [#6889](https://github.com/flet-dev/flet/pull/6889)) by @FeodorFitsner.

## 1.0.1

_No changes in the `flet` Dart package; version bumped for release coordination with the Python-side fix for child components losing click events after wrapper re-renders ([#6857](https://github.com/flet-dev/flet/issues/6857), [#6859](https://github.com/flet-dev/flet/pull/6859))._

## 1.0.0

* Add `runClientActions()` and `runControlActions()` in `utils/client_actions.dart`, which perform a control's `url` and `action` properties on the client, synchronously, from inside the gesture callback that triggered them. `runClientActions()` resolves each action's target service through `FletBackend.controlsIndex` and calls `Control.invokeMethod()` on it without awaiting, because browsers grant gesture-gated APIs - opening a file picker, writing to the clipboard, `navigator.share`, `window.open` - only while user activation is live, and activation does not survive an async gap. The new `Control.hasInvokeMethodListeners` getter guards that path: `Control.invokeMethod()` waits for a listener when the target service is not mounted yet, and awaiting that wait would silently consume the gesture, so an unresolvable action is skipped and logged instead. A new `Control.hasControlActions` extension getter reports whether a control has anything to run, for controls that only install a tap handler when something is wired to them. `openWebBrowser()` is no longer called directly by `Button`, `Container`, `IconButton`, `ListTile`, `CupertinoListTile`, `CupertinoButton` and `FloatingActionButton`, which now dispatch through `runControlActions()`; `parseTextSpans()` and `parseInlineSpan()` take an optional trailing `BuildContext` so a `TextSpan` can carry actions too.
* Client actions add `"_from_gesture": true` to the arguments they invoke a service method with, so a service can tell the two entry points apart. `FilePickerService` uses it to emit a `result` event only for the gesture path - a gesture-triggered pick has no caller to return to - and to skip the new `isGestureGatedDialogBlocked()` check, added to `utils/platform_utils_web.dart` and its non-web counterpart. That check reports `true` only for an Apple/WebKit browser whose `navigator.userActivation` says no activation is live, so a `pick_files()` call that cannot possibly open a dialog fails immediately instead of waiting out its timeout; Chrome and Firefox permit programmatic file input clicks outside a gesture and are never reported as blocked.
* Replace the `FormFieldInputBorder` enum and its `parseFormFieldInputBorder()` / `Control.getFormFieldInputBorder()` helpers with `parseInputBorder()`, which builds an `InputBorder` from a serialized border object. `parseFormFieldBorders()` maps a control's `border` property — a single border or a map of control states — onto the `InputDecoration` border slots, including `errorBorder`, `focusedErrorBorder` and `disabledBorder`, and `parseFormFieldBoxBorder()` translates the same property for controls decorated with a `BoxDecoration` instead ([#6773](https://github.com/flet-dev/flet/pull/6773)) by @ndonkoHenri.
* `_onPatchControl` now reports a `PATCH_CONTROL` whose target id is missing from `controlsIndex` instead of silently discarding it. A dropped patch means the client and server have diverged and the screen is stale from that point on; previously nothing was logged anywhere, making the resulting "app stopped responding" impossible to diagnose. Uses `print` rather than `debugPrint`, which `main.dart` nulls in release builds - exactly where the message needs to be visible.
* `FletJS.canvasKitBaseUrl` is now `String?`. `flutter_bootstrap.js` applies `flet.canvasKitBaseUrl` and `flet.fontFallbackBaseUrl` whenever they are set rather than only when `flet.noCdn` is true, and both default to `null` in CDN mode — so a host serving its own copy of the runtime can point them anywhere without also claiming a no-CDN build. The getter has no readers in this package; the annotation now matches the value it can carry.
* Fix `Container` applying its `padding` twice, and confining ink/hover effects to the size of its content, when `ink` is enabled together with `animate`. `padding` and `alignment` were passed both to the outer `AnimatedContainer` and to the inner `Container` under the `InkWell`, so the effective padding doubled; the duplicated `alignment` also made the `Material`/`InkWell` shrink-wrap to the content, so splashes and the hover overlay no longer reached the container's edges even though `bgcolor` filled it. Both properties now live only on the inner container - an `AnimatedContainer` when `animate` is set, so they still animate - matching the non-animated ink path.

## 0.86.5

_No changes in the `flet` Dart package; version bumped for release coordination with configurable Android `gradle.properties` on the Python side ([#6733](https://github.com/flet-dev/flet/pull/6733))._

## 0.86.4

* Isolate per-service failures when building the page's service registry. `ServiceBinding` throws `Unknown service` for a control type no extension can build, and that exception escaping `ServiceRegistry._onServicesUpdated()` aborted the whole loop, so every service after the offending entry was silently never bound and later `invokeMethod` calls on them hung until they timed out. Each binding is now built independently and a failure is logged and skipped. Also rebuilds the registry when the `_services` control instance is replaced (not just when its uid changes), matching how the `window` service tracks its control by identity.

## 0.86.3

* Fix a system/edge-swipe back gesture exiting the whole host app instead of navigating back when it lands on an embedded `FletApp` (an app rendered inside another Flet app — e.g. a gallery host running example apps in-process). The embedded app's `WidgetsApp` (`MaterialApp`/`CupertinoApp`) ran the default `NavigationNotification` handler, which reported `SystemNavigator.setFrameworkHandlesBack(false)` for a nested app that couldn't pop (typically a single-view example) and swallowed the notification, so the OS finished the whole activity on back and the host never got to report that it could pop. An embedded page now lets that notification bubble to the host (which re-reports `canHandlePop`) and chains a `ChildBackButtonDispatcher` to the host Router, so a system back propagates to the host and pops the view that embeds it.
* Fix modal controls (`AlertDialog`, `CupertinoAlertDialog`, `BottomSheet`, `CupertinoBottomSheet`) throwing "setState()/markNeedsBuild() called during build" and blanking the screen when closed in the same frame another route/overlay opens (e.g. a `SnackBar`). Each modal now tracks its own `ModalRoute` and closes it via a post-frame `closeModalRoute()` that pops that specific route; `View`'s confirm-pop pops its own route too, removing the wrong-route race between a dismissing modal and a view pop.

## 0.86.2

* Flutter updated to [3.44.7](https://github.com/flutter/flutter/blob/stable/CHANGELOG.md#3447).

## 0.86.1

_No changes in the `flet` Dart package; version bumped for release coordination with the web client's readable app-package download errors ([#6680](https://github.com/flet-dev/flet/pull/6680))._

## 0.86.0

_No changes in the `flet` Dart package; version bumped for release coordination with the multi-version bundled CPython support on the Python side ([#6577](https://github.com/flet-dev/flet/pull/6577))._

## 0.85.3

### Bug fixes

* Defer pre-show window placement on Linux (`centerWindow()`, `setWindowAlignment()`) until the window first becomes visible, so `page.window.center()` / `page.window.alignment` set before `page.window.visible = True` no longer flash the window during startup. Also preserve the `focused` state when a `prevent_close` handler cancels a close attempt ([#5897](https://github.com/flet-dev/flet/issues/5897), [#5914](https://github.com/flet-dev/flet/issues/5914), [#6527](https://github.com/flet-dev/flet/pull/6527)) by @ihmily.

## 0.85.2

_No changes in the `flet` Dart package; version bumped for release coordination with `flet.Router` enhancements on the Python side (modal/recursive route flags, chain-based default pop)._

## 0.85.1

_No changes in the `flet` Dart package; version bumped for release coordination with `flet-geolocator` fixes on the Python side._

## 0.85.0

### New features

* Add `parseControlWidget()` and `parseControlWidgets()` utilities for converting Flet controls in protocol values to Flutter widgets ([#6463](https://github.com/flet-dev/flet/pull/6463)) by @ndonkoHenri.

### Bug fixes

* Preserve viewport minimum constraints for short scrollable `View`, `Column`, and `Row` content so main-axis alignment still applies ([#6446](https://github.com/flet-dev/flet/issues/6446), [#6450](https://github.com/flet-dev/flet/pull/6450)) by @ndonkoHenri.
* Handle unbounded width in `ResponsiveRow` with an explicit error and treat child controls with `col=0` as hidden at the current breakpoint ([#1951](https://github.com/flet-dev/flet/issues/1951), [#3805](https://github.com/flet-dev/flet/issues/3805), [#6354](https://github.com/flet-dev/flet/pull/6354)) by @ndonkoHenri.
* Fix `page.window.destroy()` taking several seconds to close Windows desktop apps when `prevent_close` is enabled ([#5459](https://github.com/flet-dev/flet/issues/5459), [#6428](https://github.com/flet-dev/flet/pull/6428)) by @ndonkoHenri.
* Fix `flet pack` desktop packaging so Windows and Linux bundles include the expected client archive, and Windows taskbar pins point to the packed app instead of the cached `flet.exe` ([#5151](https://github.com/flet-dev/flet/issues/5151), [#6403](https://github.com/flet-dev/flet/pull/6403)) by @ndonkoHenri.
* Resolve absolute-path `src` (e.g. `Image(src="/images/foo.svg")`) against `assets_dir` on web so embedded apps mounted at non-root URLs load assets correctly, pass `data:`/`blob:` URIs through unchanged, preserve origin-relative semantics when `assets_dir` is unset, and add a `window.flet.assetsDir` JS-interop bridge so embedding hosts can supply `assets_dir` to the top-level `FletApp` ([#6470](https://github.com/flet-dev/flet/pull/6470)) by @FeodorFitsner.
* Coerce `double` to `int` in `parseInt` so float values passed into `int`-typed protocol fields (e.g. `Duration(seconds: 2.0)`) decode correctly instead of falling back to the default ([#6478](https://github.com/flet-dev/flet/issues/6478), [#6480](https://github.com/flet-dev/flet/pull/6480)) by @FeodorFitsner.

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

### Improvements

* Refactor ads controls: `InterstitialAd` is now a `Service`, and `BannerAd` is now a `LayoutControl` ([#6194](https://github.com/flet-dev/flet/issues/6194), [#6235](https://github.com/flet-dev/flet/pull/6235)).
* Improve `CodeEditor` with Chinese pinyin input support and aligned gutter rendering ([#6211](https://github.com/flet-dev/flet/issues/6211), [#6243](https://github.com/flet-dev/flet/issues/6243), [#6244](https://github.com/flet-dev/flet/pull/6244)).

### Bug fixes

* Fix disabled-state handling across `Tabs`, `TabBar`, `Tab`, and `TabBarView` ([#6220](https://github.com/flet-dev/flet/issues/6220), [#6224](https://github.com/flet-dev/flet/pull/6224)).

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

* feat: add `locale` prop to `CupertinoDatePicker`, `DatePicker`, `DateRangePicker`, `TimePicker` ([#6030](https://github.com/flet-dev/flet/issues/6030)).
* Rive 0.14.0 ([#6025](https://github.com/flet-dev/flet/issues/6025)).
* feat(flet-charts): Allow `badge_position` and `title_position` of `PieChartSection` accept values >= `1.0` ([#6024](https://github.com/flet-dev/flet/issues/6024)).
* Add position details to `GestureDetector.on_tap` event ([#6016](https://github.com/flet-dev/flet/issues/6016)).
* Fix Android platform check to exclude web ([#6013](https://github.com/flet-dev/flet/issues/6013)).
* feat: `parseEnum` utility function.

## 0.80.3

* Add position details to `GestureDetector.on_tap` event ([#6016](https://github.com/flet-dev/flet/issues/6016)).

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
