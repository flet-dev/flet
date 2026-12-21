---
title: "Troubleshooting"
---

Common errors in Flet apps, what causes them and how to fix them.

## "Unknown control" error \{#unknown-control}

A red `Unknown control: <Type>` box in place of a control means that the app's client doesn't
include the Flutter part of that control. Find your case below:

- **The control comes from a third-party extension, or your own:** Run
  [`flet debug`](cli/flet-debug.md) to build and launch your app with the extension. On desktop,
  you can also run [`flet build <platform>`](cli/flet-build.md) followed by
  [`flet run`](cli/flet-run.md) from the project directory: `flet run` uses the client in
  `build/<platform>`. `flet debug` doesn't save its client there, so a later `flet run` shows the
  error again.
- **The app runs in a browser with `flet run --web`:** The web client bundled with Flet only
  includes its [built-in extensions](extend/built-in-extensions.md). Run `flet debug web`, or
  build a web client with `flet build web` and point
  [`FLET_WEB_PATH`](reference/environment-variables.md#flet_web_path) at it.
- **The app runs on Linux:** The default **light** client omits [`Video`][flet_video.Video],
  [`WebView`][flet_webview.WebView] and [`Rive`][flet_rive.Rive]. Switch to the
  [full desktop client](getting-started/installation.md#linux) if its build for your system
  includes the control. All full builds include `Video`. `WebView` is available in the Debian 12+
  and Ubuntu 22.04+ builds, and `Rive` only in the Ubuntu 24.04 x86-64 build.
- **A packaged app uses a prerelease of `flet`:** Its client can be older than the Python package.
  See [Prerelease compatibility](publish/index.md#prerelease-compatibility).
- **You're writing the extension:** Check that the control's name in
  [`@ft.control`][flet.control] matches the `case` in the extension's `createWidget()`, and the
  other [names that must match](extend/structure.md#names-that-must-match).
