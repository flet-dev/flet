---
title: "Packaging with flet pack"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

Instructions for packaging a Flet app into a standalone desktop executable
with [`flet pack`](../cli/flet-pack.md) — a lightweight,
[PyInstaller](https://pyinstaller.org/en/stable/)-based alternative to
[`flet build`](../cli/flet-build.md). Users can run the packaged app without
installing a Python interpreter or any modules.

## How it relates to `flet build`

Both commands are supported — they occupy different points on the
speed-vs-control curve:

|                  | `flet pack`                                                 | `flet build`                                                                                                               |
|------------------|-------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------|
| Targets          | Desktop only: Windows, macOS, Linux                         | Desktop, mobile (Android/iOS), and [web](web/index.md)                                                                     |
| Toolchain        | [PyInstaller](https://pyinstaller.org/en/stable/)           | [Flutter SDK](index.md#flutter-sdk) (auto-installed)                                                                       |
| How the app runs | Your Python code alongside the prebuilt Flet desktop client | Flutter-compiled app with Python embedded, running in-process                                                              |
| Python dependencies | Discovered by PyInstaller's static analysis of your imports | Installed in full from your declared [app dependencies](index.md#app-dependencies)                                          |
| Build time       | Fast — no native compilation                                | Slower — a full Flutter build                                                                                              |
| Customization    | Icon and executable/bundle metadata                         | Everything: icons, splash, [build template](index.md#build-template), [signing and store packaging](macos.md#code-signing) |
| Extensions       | Only the [built-in extensions](../extend/built-in-extensions.md) of the prebuilt client | Any, including [your own and third-party ones](../extend/user-extensions.md)                                                |

Reach for `flet pack` when you want a desktop artifact quickly; use
[`flet build`](index.md) when you target mobile or web, need deeper
customization, or use an extension the prebuilt client doesn't include: its
controls show as unknown controls in a packed app, and `flet pack` warns about
each one your app imports.

Like PyInstaller itself, `flet pack` is not a cross-compiler: run it on each
OS you target — [CI](#packaging-in-ci) makes this painless.

## Prerequisites

[PyInstaller](https://pyinstaller.org/en/stable/) powers the packaging and
must be installed first:

```bash
pip install pyinstaller
```

## Packaging

From the directory containing your program, run:

```bash
flet pack your_program.py
```

The packaged app lands in the `dist` folder
([`--distpath`](../cli/flet-pack.md#--distpath) changes that): a single-file executable
on Windows and Linux, or a `.app` bundle on macOS. Pass
[`--onedir`](../cli/flet-pack.md#--onedir) for a one-folder bundle instead of a
single file (macOS always produces a `.app` bundle). Try running it:

<Tabs groupId="os">
<TabItem value="macos" label="macOS">
```bash
open dist/your_program.app
```
</TabItem>
<TabItem value="windows" label="Windows">
```bash
dist\your_program.exe
```
</TabItem>
<TabItem value="linux" label="Linux">
```bash
dist/your_program
```
</TabItem>
</Tabs>

By default the executable or bundle is named after the Python script; change
it with [`--name`](../cli/flet-pack.md#--name):

```bash
flet pack your_program.py --name bundle_name
```

If non-empty `build` or `dist` folders remain from a previous run,
`flet pack` asks before deleting them — pass [`--yes`](../cli/flet-pack.md#--yes) to skip all prompts
(useful in [CI](#packaging-in-ci)).

To distribute, zip the contents of the `dist` folder and hand it to your
users — they don't need Python or Flet installed to run it.

## Custom icon

Set the icon with [`--icon`](../cli/flet-pack.md#--icon):

```bash
flet pack your_program.py --icon your-icon.ico
```

Provide the icon in the target platform's native format: `.ico` on Windows and
`.icns` on macOS. It is applied both to the outer executable and to the embedded
Flet viewer, so the app window, Dock/taskbar entries, and the executable itself
all match.

:::note[Linux works differently]
Linux has nowhere to put an icon inside an executable — the desktop reads it
from an installed desktop entry. Pass a `.png` and `flet pack` writes both the
entry and the icon for you to install; see
[Linux taskbar identity](#linux-taskbar-identity).
:::

## Linux taskbar identity

`flet pack` launches the shared, prebuilt Flet client, so without help every
packed app reaches the taskbar under that binary's name — grouped together and
labelled `flet`. To avoid that, the app is relaunched under its own identity
(see [`FLET_APP_ID`](../reference/environment-variables.md#flet_app_id)):
[`--bundle-id`](../cli/flet-pack.md#--bundle-id) when you pass one, and
otherwise the executable's name.

`--bundle-id` also lets you choose that identity rather than inherit it from
the executable's name, which is worth doing if the executable is named
something a desktop entry should not be keyed on — a versioned `my-app-1.2.3`,
say.

That gives the app its own taskbar group and label. Its **display name and
icon** come from somewhere else: a desktop entry, which the desktop matches to
the window through `StartupWMClass`. `flet pack` writes one next to the
executable — along with the icon, if you passed a `.png` to `--icon`:

```
dist/
  my-app                    the executable
  com.example.my_app.desktop
  com.example.my_app.png    only when --icon is a .png
```

`Name=` comes from [`--product-name`](../cli/flet-pack.md#--product-name)
(falling back to the executable's name) and `Comment=` from
[`--file-description`](../cli/flet-pack.md#--file-description). Nothing is
installed for you, because installing would change your application menu as a
side effect of building. Copy the two files into place yourself and refresh the
caches:

```bash
cp dist/com.example.my_app.desktop ~/.local/share/applications/
update-desktop-database ~/.local/share/applications

# only if you passed --icon with a .png
mkdir -p ~/.local/share/icons/hicolor/256x256/apps
cp dist/com.example.my_app.png ~/.local/share/icons/hicolor/256x256/apps/
gtk-update-icon-cache -f -t ~/.local/share/icons/hicolor
```

:::warning[Moving the executable breaks `Exec=`]
The entry points at wherever `flet pack` built the binary, since that is the
only location known when it is written. If you install the executable
somewhere else — `/opt`, `~/.local/bin` — edit `Exec=` to match:

```bash
sed -i 's|^Exec=.*|Exec="/opt/my-app/my-app"|' ~/.local/share/applications/com.example.my_app.desktop
```
:::

:::tip[Or let `flet build` package it]
[`flet build linux`](linux/index.md) compiles a runner per app, so the identity is
built in rather than applied at launch. Reach for it if you would rather have
packaging handled than assemble it yourself.
:::

## Linux client flavor

On Linux, `flet pack` bundles the [desktop client flavor](../getting-started/installation.md#linux)
selected where you run it: the light one by default, which leaves out the
[`flet-audio`](../services/audio/index.md), [`flet-video`](../controls/video/index.md),
[`flet-rive`](../controls/rive/index.md) and [`flet-webview`](../controls/webview/index.md)
extensions. It reads `desktop_flavor` from the `pyproject.toml` of the folder you run
it from, or [`FLET_DESKTOP_FLAVOR`](../reference/environment-variables.md#flet_desktop_flavor).
`flet pack` warns when your app imports an extension the bundled client leaves out.

The oldest bundled client needs glibc 2.31 on x86-64 or 2.35 on ARM64
([supported distributions](../getting-started/installation.md#linux)) on every
machine the app runs on, and with the full flavor, the client's
[system libraries](../reference/linux-system-libraries.md#full-desktop-client) too.

## Including assets

If your app uses [assets](../cookbook/assets.md), include them with
[`--add-data`](../cli/flet-pack.md#--add-data), in the form `source:destination`:

```bash
flet pack your_program.py --add-data "assets:assets"
```

The option can be repeated to include multiple files or folders.

## Executable and bundle metadata

Details shown by the OS about your app can be customized.

On macOS — the "About" dialog and Dock/Activity Monitor entries of the
bundle:

- [`--product-name`](../cli/flet-pack.md#--product-name) — display name of the bundle.
- [`--product-version`](../cli/flet-pack.md#--product-version) — version shown in the "About" dialog.
- [`--copyright`](../cli/flet-pack.md#--copyright) — copyright notice shown in the "About" dialog.
- [`--bundle-id`](../cli/flet-pack.md#--bundle-id) — unique bundle identifier.

<figure className="doc-screenshot-figure"><img alt="Flet app bundle about" className="doc-screenshot" src="/docs/assets/getting-started/package-desktop/flet-app-bundle-about.png" /></figure>

On Windows — the executable's "Details" properties dialog:

- [`--product-name`](../cli/flet-pack.md#--product-name) — "Product name" field.
- [`--product-version`](../cli/flet-pack.md#--product-version) — "Product version" field.
- [`--file-version`](../cli/flet-pack.md#--file-version) — "File version" field, in `n.n.n.n` format.
- [`--file-description`](../cli/flet-pack.md#--file-description) — "File description" field, also the program's
  display name in Task Manager.
- [`--company-name`](../cli/flet-pack.md#--company-name) — "Company name" field.
- [`--copyright`](../cli/flet-pack.md#--copyright) — "Copyright" field.

Like the icon, the metadata is embedded into both the outer executable and
the Flet viewer inside it.

## More options

- [`--hidden-import`](../cli/flet-pack.md#--hidden-import) — add modules that are imported dynamically and
  therefore missed by PyInstaller's static analysis.
- [`--add-binary`](../cli/flet-pack.md#--add-binary) — bundle additional binary files.
- [`--debug-console`](../cli/flet-pack.md#--debug-console) `1` — keep a console window with Python output open,
  for troubleshooting the packaged app.
- [`--uac-admin`](../cli/flet-pack.md#--uac-admin) — request elevated permissions on start (Windows).
- [`--codesign-identity`](../cli/flet-pack.md#--codesign-identity) — sign the app bundle (macOS).
- [`--pyinstaller-build-args`](../cli/flet-pack.md#--pyinstaller-build-args) — pass any other argument straight through to
  the underlying `pyinstaller` command, one at a time. Attach a value that starts with `-`
  using `=`, e.g. `--pyinstaller-build-args=--clean`.
- `--` — pass everything that follows it straight through to `pyinstaller`, e.g.
  `flet pack main.py -- --clean --noupx`.
- `-v` — show packaging progress and PyInstaller's `INFO` log, or its `DEBUG`
  log with `-vv`. Without it, only warnings and errors are shown.

The full option list is in the [`flet pack` reference](../cli/flet-pack.md).

## Packaging in CI

Since each OS must package its own artifact, a CI matrix produces all three
in one go:

```yaml
name: Pack Flet App

on:
  push:
  workflow_dispatch:

jobs:
  pack:
    name: Pack on ${{ matrix.os }}
    runs-on: ${{ matrix.os }}
    strategy:
      fail-fast: false
      matrix:
        os: [windows-latest, macos-latest, ubuntu-latest]

    steps:
      - name: Checkout repository
        uses: actions/checkout@v6

      - name: Setup Python
        uses: actions/setup-python@v6
        with:
          python-version: "3.14"

      - name: Install dependencies
        run: pip install flet pyinstaller # (1)!

      - name: Pack app
        run: flet pack your_program.py --yes # (2)!

      - name: Upload artifact
        uses: actions/upload-artifact@v7
        with:
          name: your_program-${{ matrix.os }}
          path: dist
```

1. Install your app's own dependencies here as well — for example
   `pip install -r requirements.txt`.
2. [`--yes`](../cli/flet-pack.md#--yes) skips the interactive prompts about deleting previous `build`
   and `dist` folders.

## Troubleshooting

| Symptom                                                     | Cause and fix                                                                                                                                                                                                                                                                                                                                                      |
|-------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `ModuleNotFoundError` inside the packaged app only          | The module is imported dynamically, so PyInstaller's static analysis missed it — repackage with [`--hidden-import`](../cli/flet-pack.md#--hidden-import) `<module>`.                                                                                                                                                                                               |
| The packaged app exits or misbehaves with no visible error  | Repackage with [`--debug-console`](../cli/flet-pack.md#--debug-console) `1` to get a console window showing Python output and tracebacks.                                                                                                                                                                                                                          |
| macOS: `"App" is damaged and can't be opened` on other Macs | Downloaded apps must be signed and notarized for Gatekeeper to run them. Sign the bundle with [`--codesign-identity`](../cli/flet-pack.md#--codesign-identity), then notarize and staple it — the [Notarization](macos.md#notarization) section explains the concepts and commands, which apply to any signed app. `flet build macos` automates this entire chain. |
| Windows: the taskbar keeps showing an old icon              | Windows caches the taskbar icon by the executable's path and doesn't notice when that file is replaced by one with a different icon, for example after repackaging with a new [`--icon`](../cli/flet-pack.md#--icon). Restart Windows, or run the executable from a new folder or under a new name.                                                                |
