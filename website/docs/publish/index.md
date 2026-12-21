---
title: "Publishing a Flet app"
---

import CrossPlatformPermissions from '@site/.crocodocs/cross-platform-permissions.mdx';
import PythonVersions from '@site/.crocodocs/python-versions.mdx';
import {Image} from '@site/src/components/crocodocs';
import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

# Publishing a Flet app

Flet CLI provides the [`flet build`](../cli/flet-build.md) command to package a
Flet app into a standalone executable or installable package for distribution.

:::info[Alternative: flet pack]
For desktop targets, a PyInstaller-based route is also supported —
see [`flet pack`](using-pyinstaller.md).
:::

## Prerequisites

### Platform matrix

Use the following matrix to determine on which OS `flet build` can be run in order to target each platform:

| Run on | [apk/aab](./android/index.md) | [ipa/ios-simulator](./ios.md) | [macos](./macos.md) | [linux](./linux/index.md) | [windows](./windows.md) | [web](./web/index.md) |
|--------|---------|-------------------|-------|-------|---------|-----|
| macOS  | ✅      | ✅                | ✅    |       |         | ✅  |
| Windows| ✅      |                   |       | ✅ (WSL) | ✅   | ✅  |
| Linux  | ✅      |                   |       | ✅    |         | ✅  |



### Flutter SDK

[Flutter](https://flutter.dev) is required to build Flet apps for any platform.

If the minimum required version of the Flutter SDK is not already
available in the system `PATH`, it will be automatically downloaded
and installed (in the `$HOME/flutter/{version}` directory) during
the first build process.

:::tip[Tip]
The recommended (minimum required) Flutter SDK version
depends on the Flet version installed or in use.

It can be viewed by running one of the following commands:

```bash
flet --version
```
```bash
uv run python -c "import flet.version; print(flet.version.flutter_version)"
```

or the below Python code snippet:

```python
import flet.version
print(flet.version.flutter_version)
```
:::

## Project structure

The `flet build` command assumes the following minimal Flet project structure:

```tree
README.md
pyproject.toml # (1)!
src
    assets # (2)!
        icon.svg
    main.py # (3)!
```

1. Serves as the main configuration file for your application.
    It includes metadata, dependencies, and build settings.
    At a minimum, the `dependencies` section should specify `flet` package.

:::note[Example]
    Below is an example of a `pyproject.toml` file:
    ```toml title="pyproject.toml"
    [project]
    name = "example"
    version = "0.1.0"
    description = "An Example."
    readme = "README.md"
    requires-python = ">=3.14"
    authors = [{ name = "Me", email = "me@example.com" }]
    dependencies = [
      "flet"
    ]

    [tool.flet]
    org = "com.mycompany"
    product = "My App"
    company = "My Company"
    copyright = "Copyright (C) 2025 by My Company"

    [tool.flet.app]
    path = "src"
    ```
:::

2. An optional directory that contains application assets
    (images, sound, text, and other files required by your app) as well as images
    used for package [icons](#icons) and [splash screens](#splash-screen).
3. The main [entry point](#entry-point) of your Flet app. It usually contains the call to `ft.run()`.

:::tip[Tip]
To quickly set up a project with the correct structure, use the [`flet create`](../cli/flet-create.md) command:

```bash
flet create <project-name>
```

Where `<project-name>` is the name for your project directory.
:::

:::note[Using `requirements.txt` instead of `pyproject.toml`]
Instead of a `pyproject.toml` file, you can also use a `requirements.txt` file to specify dependencies.

In this case, two things to keep in mind:

- if both files are present, `flet build` will ignore `requirements.txt`.
- don't use `pip freeze > requirements.txt` to generate this file or fill it with dependencies,
  as it may include packages incompatible with the target platform. Instead, hand-pick and include
  only the direct dependencies required by your app, including `flet`.
:::

## Choosing a Python version

`flet build` and `flet publish` bundle a specific Python release into your app.
Supported versions and the matching CPython / Pyodide artifacts:

<PythonVersions />

The version is resolved in this order:

1. **`--python-version X.Y`** — explicit override. Must match a supported short
   version (e.g. `flet build apk --python-version 3.13`).
2. **`[project].requires-python`** in `pyproject.toml` — parsed as a PEP 440
   specifier; the **highest** supported short version that satisfies it wins.
   `requires-python = ">=3.13,<3.14"` resolves to 3.13;
   `requires-python = ">=3.13"` resolves to 3.14.
3. **Default** — the version marked `default` in the table above.

If neither the CLI flag nor `requires-python` selects a supported version
(e.g. `requires-python = ">=3.20"`), the build fails with a clear error
listing the versions you can choose from.

For web builds (`flet build web` / `flet publish`), the matching Pyodide
runtime is downloaded into the build output and cached under
`~/.flet/cache/pyodide/<version>/` on first use, so subsequent builds reuse it
([`flet clean --cache`](../cli/flet-clean.md#--cache) deletes it). The
older `0.27.5` bundle that used to ship inside the build template has been
removed in favour of this per-build, versioned download.

:::note[Pre-release Python (3.15 etc.)]
To bundle a pre-release Python, name it explicitly — `--python-version 3.15`
or `requires-python = "==3.15.*"`. There is **no separate `--pre` flag** for
this. The `--pre` flag on [`flet publish`](../cli/flet-publish.md) is a
different, unrelated option for allowing **micropip** to install pre-release
Python *packages* at runtime.
:::

## How it works

When you run `flet build <target_platform>`, the pipeline is:

1. Create a Flutter project in `{flet_app_directory}/build/flutter` from the [template](#template-source).
   The Flutter app embeds your packaged Python app in its assets and uses `flet` and
   [`serious_python`](https://pub.dev/packages/serious_python) to run the app and render the UI.
   The project is cached and reused across builds for rapid iterations;
   run [`flet clean`](../cli/flet-clean.md) to delete the `build` directory and force a rebuild.
2. Copy custom [icons](#icons) and [splash images](#splash-screen) from `assets` into the
   Flutter project, then generate:
     - Icons for all platforms via [`flutter_launcher_icons`](https://pub.dev/packages/flutter_launcher_icons).
     - Splash screens for web, iOS, and Android via [`flutter_native_splash`](https://pub.dev/packages/flutter_native_splash).
3. Package the Python app using `serious_python package`:
      - Install app dependencies from [pypi.org](https://pypi.org) and
         [pypi.flet.dev](https://pypi.flet.dev) for the selected platform, as configured in
         [App dependencies](#app-dependencies) and [Source packages](#source-packages).
     - If [configured](#compilation-and-cleanup), compile `.py` files to `.pyc`.
     - Add all project files, except those [excluded](#excluding-files-and-directories), to the app asset.
4. Run [`flutter build`](https://docs.flutter.dev/deployment) to produce the
   executable or installable package.
5. Copy build outputs from Step 4 into the [output directory](#output-directory).

## How a built app terminates

A built Flet app terminates **immediately**. Python `atexit` handlers, `__del__` finalizers,
C++ static destructors, and buffered writes that have not yet reached the operating system
are **not** guaranteed to run. Persist anything that matters before you exit, rather than
relying on cleanup at shutdown.

This applies both when the user closes the app (desktop) and when your code calls
`sys.exit()` (every platform).

The reason is that your Python code runs on its own thread alongside Flutter. A normal
process exit runs the teardown of every loaded library - including the C extension modules
imported by packages like `matplotlib`, `numpy` and `Pillow` - while that thread may still
be executing inside one of them. The result was a segfault on exit, reported as a crash by
the operating system even though the app had finished its work. Skipping the teardown
removes the failure entirely, at the cost of the guarantees above.

If you need cleanup to run, do it explicitly before exiting. When your own code ends the
app, finish your work first:

```python
async def quit(e):
    await save_my_state()   # finish your own work first
    sys.exit(0)
```

On desktop the user can also close the window, which the operating system initiates - your
code is never asked. To get a chance to run first, intercept the close signal with
[`Window.prevent_close`][flet.Window.prevent_close] and destroy the window yourself once
you are done:

```python
import flet as ft


async def main(page: ft.Page):
    async def handle_window_event(e: ft.WindowEvent):
        if e.type == ft.WindowEventType.CLOSE:
            await save_my_state()          # runs before the process goes away
            await page.window.destroy()

    page.window.prevent_close = True
    page.window.on_event = handle_window_event
```

Without `prevent_close`, the window close goes straight through to process termination and
nothing of yours runs. Keep the handler quick: it holds up the app's exit, and the OS may
lose patience with an app that takes too long to quit.

## Configuration options

:::note[Placeholders]
Throughout this documentation, the following placeholders are used:

- [`<target_platform>`](../cli/flet-build.md#target_platform) - one of: `apk`, `aab`, `ipa`, `ios-simulator`, `web`, `macos`, `windows`, `linux`.
- `<PLATFORM>` - the config namespace under `[tool.flet.<PLATFORM>]`; one of: `android` (for `apk` and `aab` targets), `ios` (for `ipa` and `ios-simulator` targets), `web`, `macos`, `windows`, `linux`.
- [`<python_app_path>`](../cli/flet-build.md#python_app_path) - the path passed to `flet build` (defaults to the current directory).
- `<flet_app_directory>` - the resolved project root for `<python_app_path>`; `pyproject.toml` and `requirements.txt` are read from here.
- `<flet_version>` - the version of Flet in use. You can check with `flet --version` or
  `uv run python -c "import flet; print(flet.__version__)"`.
:::

:::note[Platform-specific overrides]
When a setting can be set both under `[tool.flet]` and under `[tool.flet.<PLATFORM>]`,
the platform value wins whenever it is present, including `false` and empty strings. For
example, `hide_window_on_start = false` under `[tool.flet.macos.app]` shows the app at
startup on macOS even when `[tool.flet.app]` hides it, and `org = ""` under
`[tool.flet.ios]` drops the global `org` on iOS, so the default applies.

For list and table settings (such as `app.exclude`, `app.include`, `source_packages`,
`dev_packages`, `target_arch`, `cleanup.app_files`, `cleanup.package_files` and
`flutter.build_args`), an empty value clears the global one for that platform:

```toml
[tool.flet]
source_packages = ["docopt"]

[tool.flet.ios]
source_packages = []    # no source builds on iOS
```
:::

:::note[Understanding `pyproject.toml` structure]
Flet loads `pyproject.toml` as a nested dictionary and looks up settings using
dot-separated paths (for example, `tool.flet.web.base_url`).

The two forms below are equivalent and resolve to the same key-value pair:

- **Form 1** (will be used/preferred throughout this documentation)
    ```toml
    [tool.flet.section]
    key = "value"
    ```

- **Form 2**
    ```toml
    [tool.flet]
    section.key = "value"
    ```

But they are different or should not be confused with the
below ("quoted keys" are literals and do not create nesting):

```toml
[tool.flet]
"section.key" = "value"
```
:::

### App path

Defines the root directory of your Python app within `<python_app_path>`.
Flet looks for the [entry point](#entry-point), the `assets` directory, and
[exclude paths](#excluding-files-and-directories) relative to this directory.

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.app].path`
2. `<python_app_path>`

`path` is resolved relative to `<python_app_path>`.

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.app]
path = "src"
```
</TabItem>
</Tabs>

### Entry point

This is the Python module that starts your app and contains the call to
`flet.run()` or `flet.render()`. Flet uses the module *stem* and looks for
`<module>.py` in your [app path](#app-path).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--module-name`](../cli/flet-build.md#--module-name)
2. `[tool.flet.app].module`
3. `"main"` (entry file `main.py`)

Its value can either be `<module>` or `<module>.py`; both resolve to the same Python module.

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --module-name app.py
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.app]
module = "app.py"
```
</TabItem>
</Tabs>

### Project name

The project name is the base identifier for [bundle IDs](#bundle-id) and other internal
names. The source value is normalized to a safe identifier: lowercased, punctuation
and spaces removed or collapsed, and hyphens converted to underscores (for example,
`My App` or `my-app` becomes `my_app`).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--project`](../cli/flet-build.md#--project)
2. `[project].name`
3. project/app directory name

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --project my_app
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[project]
name = "my_app"
```
</TabItem>
</Tabs>

### Product name

The display (user-facing) name shown in window titles, launcher labels, and about dialogs.

It does **not** control the on-disk executable or bundle name. Use the
[artifact name](#artifact-name) for artifact naming.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--product`](../cli/flet-build.md#--product)
2. `[tool.flet].product`
3. [`--project`](../cli/flet-build.md#--project)
4. `[project].name`
5. project/app directory name

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --product "My Awesome App"
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
product = "My Awesome App"
```
</TabItem>
</Tabs>

### Artifact name

The on-disk name for executables and/or app bundles. For example, on Windows it
determines the name of the `.exe` file, and on macOS it sets the name of the `.app` bundle.

It does **not** affect [bundle ID](#bundle-id)s or package identifiers.

It can contain spaces or accents, but keep file system restrictions in mind on
your target platforms. On Windows, it names the `.exe` file, so it can't contain
any of `< > : " / \ | ? *`, and `flet build` stops with an error if it does.

On macOS the `.app` name is what users see: Finder, Launchpad, Spotlight and the
Dock show it, and so do the app menu, "About …" and "Quit …". That's why it
defaults to the [product name](#product-name) there, while executables on other
platforms default to the project name. A file-like common value with a macOS
override gives both:

```toml
[tool.flet]
artifact = "acme_notes"   # acme_notes.exe, Linux binary

[tool.flet.macos]
artifact = "Acme Notes"   # Acme Notes.app
```

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--artifact`](../cli/flet-build.md#--artifact)
2. `[tool.flet.<PLATFORM>].artifact`
3. `[tool.flet].artifact`
4. macOS only: the [product name](#product-name), with `/` and `:` replaced by `-`
5. [`--project`](../cli/flet-build.md#--project)
6. `[project].name`
7. project/app directory name

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --artifact "My Awesome App"
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
artifact = "My Awesome App"
```
</TabItem>
</Tabs>

### Organization name

:::note[Platform support]
[Android](android/index.md), [iOS](ios.md),
[macOS](macos.md), and [Linux](linux/index.md) only.
:::

The organization name in reverse domain name notation, typically in the form
`com.mycompany`. It is used as the prefix for the [bundle ID](#bundle-id) and
for package identifiers on mobile and desktop targets.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--org`](../cli/flet-build.md#--org)
2. `[tool.flet.<PLATFORM>].org`
3. `[tool.flet].org`
4. `"com.flet"`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --org com.mycompany
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]     # or [tool.flet.<PLATFORM>]
org = "com.mycompany"
```
</TabItem>
</Tabs>

### Bundle ID

:::note[Platform support]
[Android](android/index.md), [iOS](ios.md),
[macOS](macos.md), and [Linux](linux/index.md) only.
:::

The bundle ID for the application, typically in the form `"com.mycompany.my_app"`.

If not explicitly specified, it is derived from the [organization name](#organization-name)
and the [project name](#project-name) used by the build template.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--bundle-id`](../cli/flet-build.md#--bundle-id)
2. `[tool.flet.<PLATFORM>].bundle_id`
3. `[tool.flet].bundle_id`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --bundle-id com.mycompany.my_app
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet] # or [tool.flet.<PLATFORM>]
bundle_id = "com.mycompany.my_app"
```
</TabItem>
</Tabs>

### Description

:::note[Platform support]
[Web](web/static-website/index.md#flet-build-web) and [Linux](linux/index.md) only.
:::

A short description of the application. On web builds it becomes the
`<meta name="description">` tag and the PWA manifest's `description`; on Linux
it becomes the [`Comment`](https://specifications.freedesktop.org/desktop-entry/latest/recognized-keys.html#key-comment) of the generated
[desktop entry](linux/index.md#app-icon), shown as a tooltip in application menus. Other platforms have no equivalent
field and ignore it.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--description`](../cli/flet-build.md#--description)
2. `[project].description`
3. `[tool.poetry].description`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --description "Tracks your daily habits."
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[project]
description = "Tracks your daily habits."
```
</TabItem>
</Tabs>

### Company Name

:::note[Platform support]
[Windows](windows.md) and [macOS](macos.md) only.
:::

The company name displayed in about app dialogs and metadata (notably on desktop builds).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--company`](../cli/flet-build.md#--company)
2. `[tool.flet].company`
3. Build template default (see [Template Source](#template-source))

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --company "My Company Inc."
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
company = "My Company Inc."
```
</TabItem>
</Tabs>

### Copyright

:::note[Platform support]
[Windows](windows.md) and [macOS](macos.md) only.
:::

Copyright text displayed in about app dialogs and metadata.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--copyright`](../cli/flet-build.md#--copyright)
2. `[tool.flet].copyright`
3. `Copyright © <year of the build> <company>`, if a [company name](#company-name) is set
4. Empty

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --copyright "Copyright © 2026 My Company Inc."
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
copyright = "Copyright © 2026 My Company Inc."
```
</TabItem>
</Tabs>

### Versioning

#### Build Number

An integer identifier used internally to distinguish one build from another.

Each new build must have a unique, incrementing number;
higher numbers indicate more recent builds.

##### Resolution order

Its value is determined in the following order of precedence:

1. [`--build-number`](../cli/flet-build.md#--build-number)
2. `[tool.flet].build_number`
3. Otherwise, the build number from the generated `pubspec.yaml`
   (see [Template Source](#template-source)) will be used.

##### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --build-number 1
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
build_number = 1
```
</TabItem>
</Tabs>

#### Build Version

A user‑facing version string in `x.y.z` format.
Increment this for each new release to differentiate it from previous versions.

##### Resolution order

Its value is determined in the following order of precedence:

1. [`--build-version`](../cli/flet-build.md#--build-version)
2. `[project].version`
3. `[tool.poetry].version`
4. Otherwise, the build version from the generated `pubspec.yaml`
   (see [Template Source](#template-source)) will be used.

##### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --build-version 1.0.0
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[project]
version = "1.0.0"
```
</TabItem>
</Tabs>

#### Reading the version at runtime

The build version and build number are embedded in the built app, so it can
read them with [`Page.get_package_info()`](../controls/page.md#flet.Page.get_package_info)
instead of keeping its own copy of the version:

```python
info = await page.get_package_info()
print(info.version, info.build_number)  # 1.0.0 1
```

See [`PackageInfo`](../types/packageinfo.md) for the other metadata it returns and
for what it describes when the app is not packaged with `flet build`.

### Output directory

The directory where the build output is saved.
If the directory already exists, it is deleted and recreated on each build.

For web builds, the app's `assets` directory is copied into the output directory.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--output`](../cli/flet-build.md#--output) (or `-o`)
2. `<python_app_path>/build/<target_platform>`

#### Example

<Tabs groupId="flet-build">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --output <path-to-output-dir>
```
</TabItem>
</Tabs>

### App dependencies

These are the Python packages that your Flet app depends on to function correctly.

#### Resolution order

Its value is determined in the following order of precedence:

- `[tool.poetry].dependencies` if present; otherwise `[project].dependencies` (PEP 621).
- If `[tool.flet.<PLATFORM>].dependencies` is set (where `<PLATFORM>` corresponds to `<target_platform>`), its values are appended to the list above.
- If the result of all above is empty and `requirements.txt` exists in `<python_app_path>`, it is used.
- If the result of all the above is empty, `flet==<flet_version>` is used.

To use a local development version of a dependency during builds, configure
`[tool.flet].dev_packages` or `[tool.flet.<PLATFORM>].dev_packages` with a
package name to path mapping.

If your app uses Flet extensions (third-party packages), list them in your
Python dependencies so they are packaged with the app. Examples of extensions
can be found in [Built-in extensions](../extend/built-in-extensions.md).

#### Flet version

Your app runs in a Flet client of the same version as the Flet CLI that builds it,
so `flet` and the extensions released with it, such as `flet-charts`, are installed
at that version: a range like `flet>=1.0` is narrowed to it. The command stops if a
requirement excludes that version. Change the requirement, or use a Flet CLI version
that it allows.

The versions are left as declared if `flet` itself comes from a local path or a URL,
for example through `dev_packages`. Files that use `--hash` are only checked, so list
the CLI's version in them.

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[project]
dependencies = [
    "flet",
    "requests",
    "flet-extension1",
    "flet-extension2 @ git+https://github.com/account/flet-extension2.git",   # git repo
    "flet-extension3 @ file:///path/to/flet-extension3",  # local package
]

[tool.flet.<PLATFORM>]  # will be used/appended only if <PLATFORM> corresponds to <target_platform>
dependencies = [
    "dep1",
    "dep2",
]
```
</TabItem>
</Tabs>

### Source packages

:::note[Platform support]
[Android](android/index.md), [iOS](ios.md), and [Web](web/static-website/index.md#flet-build-web) only.
:::

By default, packaging for mobile and web only installs binary wheels. Use source packages
to allow specific dependencies to be installed from [source distributions (sdists)](https://pydevtools.com/handbook/reference/sdist/).

This can be useful for installing - pure Python - dependencies that do not have pre-built wheels for the
target platform or an all-platform wheel (`*-py3-none-any.whl`), but instead provide a source distribution (`*.tar.gz`).

For more information on pure vs non-pure Python packages, see our
[blog post](https://flet.dev/blog/flet-packaging-update#pure-python-packages) on the topic.

:::warning[Pure-Python packages only]
A source package is built for your computer, not for the target platform. If it contains native
code (C, C++ or Rust), the build fails, or the compiled code can't load in your app. This includes
packages where the native code is an optional speedup.

Such a package needs a wheel built for the target platform: see the
[packages available for Android and iOS](../reference/binary-packages-android-ios.md), or
[the options for web](web/static-website/index.md#sdist-only-dependencies). Don't list it in
`source_packages`, which builds it from source even when that wheel exists.
:::

On desktop targets, source installs are already allowed, so this setting is mainly useful for
[Android](android/index.md), [iOS](ios.md), and [Web](web/static-website/index.md#flet-build-web)
(`flet build web` only — [not `flet publish`](web/static-website/index.md#sdist-only-dependencies)).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--source-packages`](../cli/flet-build.md#--source-packages)
2. `[tool.flet.<PLATFORM>].source_packages`
3. `[tool.flet].source_packages`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --source-packages package1 package2
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
source_packages = ["package1", "package2"]
```
</TabItem>
</Tabs>

### Icons

For most apps, you only need one image. Save it as `icon.svg` or `icon.png` in your
app's `assets` directory (`src/assets/icon.svg` in the [project structure](#project-structure)
above). When you run `flet build`, Flet generates the icons needed for your target
platform.

For the best results, use:

- A **square SVG canvas**, such as `viewBox="0 0 24 24"`, or a **1024 × 1024
  pixel PNG**, large enough for every supported platform.
- A **transparent background**, so Flet can add the background each platform needs.
- Artwork that **fills the canvas**, without extra margins. Flet adds space around
  it where needed; margins in the source can make small icons look too small.

Here is how the same transparent image looks across platforms:

<div className="icon-grid">

| Web, Windows, Linux | iOS | macOS | Android | Maskable web icon |
|:--:|:--:|:--:|:--:|:--:|
| <Image src="/img/docs/icons/result-unmasked.png" alt="Artwork filling the icon" /> | <Image src="/img/docs/icons/result-ios.png" alt="Artwork inset on an iOS icon" /> | <Image src="/img/docs/icons/result-macos.png" alt="Artwork on a macOS tile with a shadow" /> | <Image src="/img/docs/icons/result-android.png" alt="Artwork inside a circular Android icon" /> | <Image src="/img/docs/icons/result-maskable.png" alt="Artwork inside a maskable web icon's safe area" /> |
| Original margins | Added margins and background | Rounded tile and shadow | Space for the launcher's shape | Space for the launcher's shape |

</div>

A *maskable* web icon is used when a browser installs your app and the launcher
applies its own icon shape, such as a circle or rounded square.

If you do not supply an icon, Flet generates the icons from the Flet logo in the
same way.

#### Background colour

To put your transparent artwork on a colour other than white, set
`icon_background` in `pyproject.toml`:

```toml
[tool.flet]
icon_background = "#1a1a2e"
```

Flet uses this colour for iOS icons, the macOS tile, Android's adaptive icon
background, and the web's maskable and Apple touch icons. Favicons, regular web
icons, Windows icons, and Linux icons keep their transparency.

You can override the colour for one platform:

```toml
[tool.flet.macos]
icon_background = "#000000"
```

On Android, an explicit
[`adaptive_icon_background`](android/index.md#adaptive-icon-background) takes precedence
over `icon_background`. To show the background colour, keep your source artwork
transparent; a fully opaque image covers it.

#### What a padded or opaque source does

Flet adjusts the space around transparent artwork in your shared icon to suit each
platform. This is called *framing*. It can shrink the artwork within its canvas,
but does not enlarge it to remove existing margins.

The examples below show why a transparent image without extra padding is a good
starting point:

<div className="icon-grid">

| | Your source | Web, Windows, Linux | iOS | Android |
|---|:--:|:--:|:--:|:--:|
| **No extra padding** | <Image src="/img/docs/icons/source-full-bleed.png" alt="Transparent source with artwork filling the canvas" /> | <Image src="/img/docs/icons/result-unmasked.png" alt="Artwork filling the icon" /> | <Image src="/img/docs/icons/result-ios.png" alt="Artwork fitted for iOS" /> | <Image src="/img/docs/icons/result-android.png" alt="Artwork fitted for Android" /> |
| **Padded** | <Image src="/img/docs/icons/source-padded.png" alt="Source with extra transparent margins" /> | <Image src="/img/docs/icons/padded-web.png" alt="Small icon retaining the source margins" /> | <Image src="/img/docs/icons/padded-ios.png" alt="Padded artwork fitted for iOS" /> | <Image src="/img/docs/icons/padded-android.png" alt="Padded artwork fitted for Android" /> |
| **Opaque** | <Image src="/img/docs/icons/source-opaque.png" alt="Source with its own solid background" /> | <Image src="/img/docs/icons/opaque-web.png" alt="Artwork and background filling a square icon" /> | <Image src="/img/docs/icons/opaque-ios.png" alt="Artwork and background with rounded iOS corners" /> | <Image src="/img/docs/icons/opaque-android.png" alt="Artwork and background cropped to an Android circle" /> |

</div>

With **padded artwork**, the existing margins remain on web, Windows, and Linux.
Flet adds more space on other platforms only if needed. If your artwork is
already smaller than the target framing, it stays that small.

With **opaque artwork** (an image with no transparency), Flet preserves your
composition, including its background. The platform can still hide the edges
when it applies its icon shape, so keep logos and text near the centre. Use this
approach when you want your design's own background to reach the edges.

#### Image sizes and formats

A 1024 × 1024 raster image covers the largest icons Flet generates. Larger images work
too. Smaller images may look blurry when enlarged; `flet build` warns if your
source is smaller than the largest icon needed for the target platform.

SVG does not need a pixel resolution: a square `viewBox="0 0 24 24"` works as
well as `viewBox="0 0 1024 1024"`. Flet renders it in memory at 2048 × 2048
pixels before generating platform icons. A rectangular SVG keeps its aspect
ratio, with its longest side rendered at 2048 pixels. Generated raster files
stay in the build directory; your assets can contain just `icon.svg`.

Use self-contained SVG artwork with vector paths. Embed any raster images;
their original resolution still limits their quality. Convert text to paths
for consistent results across build hosts. SVG rendering supports static
artwork, including gradients; browser features such as scripts, animation,
and HTML inside `foreignObject` are not supported. Malformed SVG input stops
the build with an error naming the source file.

Flet also accepts `.webp`, `.jpg`, `.jpeg`, `.gif`, `.bmp`, `.tif`, and `.tiff`.
If several files have the same base name, existing raster formats take
precedence over SVG: PNG first, then WebP, JPEG, GIF, BMP, TIFF, compatible ICO
or ICNS, then SVG. Remove the raster sibling to use the SVG source.

A non-square image is centred on a square canvas without stretching or cropping
the source. The extra space is filled with `icon_background` for opaque outputs
and left transparent elsewhere:

<div className="icon-grid">

| Your 1024 × 600 source | iOS, opaque web icons, macOS tile | Favicon, regular web icons, Windows, Linux, Android foreground |
|:--:|:--:|:--:|
| <Image src="/img/docs/icons/rect-source.png" alt="A wide source image" /> | <Image src="/img/docs/icons/rect-opaque-target.png" alt="Extra space filled with the background colour" /> | <Image src="/img/docs/icons/rect-alpha-target.png" alt="Extra space left transparent" /> |

</div>

The background is shown dark here to make the fill visible. On Android, the
separate background layer shows through the transparent space. Flet warns about
non-square sources; use a square image if you want to choose the margins yourself.

#### Making an icon for one platform

To use different artwork or control the margins for one platform, add a file
with that platform's name to `assets`, such as `icon_macos.svg` or
`icon_macos.png`. It takes precedence over the shared `icon.svg` or `icon.png`
for that platform; other platforms still use the shared icon.

**Platform-specific files keep the margins you supply.** Flet still generates the
required image sizes and applies platform treatments, such as removing
transparency on iOS or adding the macOS tile, but it does not automatically fit
your artwork inside the platform's visible area.

<div className="icon-grid icon-grid--pair">

| `icon.png`: Flet adds margins | `icon_macos.png`: you choose the margins |
|:--:|:--:|
| <Image src="/img/docs/icons/framing-derived.png" alt="Shared artwork fitted inside the macOS tile" /> | <Image src="/img/docs/icons/framing-explicit.png" alt="Platform-specific artwork filling the macOS tile" /> |

</div>

Use these sizes and framing guidelines when preparing your own files. The
percentages match Flet's automatic framing for transparent artwork:

| File | Recommended size | Artwork placement |
|---|---|---|
| `icon_ios.png` | 1024 × 1024 | Within the central **60%** of the canvas width and height. |
| `icon_macos.png` | 1024 × 1024 | Within the central **68%** of the canvas width and height, before Flet places it on the tile. |
| `icon_android.png` | 1024 × 1024 | Inside a centred circle with a diameter of about **57%** of the canvas width. |
| `icon_web.png` | 1024 × 1024 | Inside a centred circle with a diameter of **80%** of the canvas width for maskable icons. |
| `icon_windows.png` or `icon_windows.ico` | 256 × 256 or larger | Can fill the canvas. |
| `icon_linux.png` | 512 × 512 or larger | Can fill the canvas. |

On Windows, a `.png` is scaled to each icon size the app needs. A `.ico` is used
as it is: every image it contains goes into the app unchanged, so each size can
have its own artwork, such as a simplified design for the smallest ones. When
both exist, the `.ico` is used for Windows. A `.ico` that can't be read in full is
replaced by the default Flet icon, and one whose largest image is smaller than
256 × 256 is used as it is; both print a warning.

For the circular areas, keep the entire logo inside the circle, including its
corners. A logo that fits a square of the same width can still extend outside it.

On Android, use transparency to let `icon_background` show through. An opaque
`icon_android.png` is also supported, but its own background covers that colour.

On web, `icon_web.png` supplies all six icons, including maskable and Apple touch
icons. Flet warns if transparent artwork extends outside the maskable safe area.
To give these icons different margins, [replace them individually](#replacing-a-web-icon-directly).

#### Replacing a web icon directly

To replace just one web icon, put a PNG at the matching path inside `assets`.
For example, `assets/favicon.png` changes the browser tab icon. These files
replace the generated icons as-is, without resizing or adding margins.

| Path inside `assets` | Used for | Display shape |
|---|---|---|
| `favicon.png` | Browser tab | No mask |
| `icons/Icon-192.png`, `icons/Icon-512.png` | Installed app, splash, task switcher | No mask |
| `icons/Icon-maskable-192.png`, `icons/Icon-maskable-512.png` | Launchers that use maskable icons | Chosen by the launcher |
| `icons/apple-touch-icon-192.png` | iOS "Add to Home Screen" | Rounded corners |

Use the pixel size in the filename where one is given. For maskable icons, use
an opaque background and keep important artwork inside the
[safe area](https://www.w3.org/TR/appmanifest/#icon-masks): a centred circle with
a diameter of **80%** of the image width.

<div className="icon-grid icon-grid--pair">

| Artwork inside the safe area | Artwork at risk of being cropped |
|:--:|:--:|
| <Image src="/img/docs/icons/maskable-fitted.png" alt="Artwork inside the maskable safe area" /> | <Image src="/img/docs/icons/maskable-cropped.png" alt="Artwork extending outside the maskable safe area" /> |

</div>

The faded area outside the circle may be hidden by the launcher's shape.

### Splash screen

:::note[Platform support]
[Android](android/index.md), [iOS](ios.md), and
[Web](web/static-website/index.md#flet-build-web) only.
:::

The splash screen shows your app's artwork on a background colour while the app
starts. By default, Flet uses `icon.svg` or `icon.png` from your app's `assets` directory, or
the default Flet icon if you have not supplied one.

To use different artwork, save it as `splash.svg` or `splash.png` in `assets`
(`src/assets/splash.png` in the [project structure](#project-structure) above).
A square PNG with a transparent background is a good starting point. Flet centres
the artwork on the screen and generates the image sizes needed for your target
platform when you run `flet build`.

#### Splash background colors

Set the colour that fills the screen in `pyproject.toml`. Use `color` for light
mode and `dark_color` for dark mode:

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.splash]
color = "#ffffff"
dark_color = "#121212"
```
</TabItem>
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --splash-color "#ffffff" --splash-dark-color "#121212"
```
</TabItem>
</Tabs>

These are also the default colours. To give one platform a different background,
use its own splash section:

```toml
[tool.flet.android.splash]
color = "#112233"
dark_color = "#080f17"
```

Command-line options
[`--splash-color`](../cli/flet-build.md#--splash-color) and
[`--splash-dark-color`](../cli/flet-build.md#--splash-dark-color) take precedence
over platform settings, followed by shared settings, then the defaults.

For dark mode, also supply a [dark splash image](#splash-images), as described
below.

#### Splash images

Use `splash.png` for shared artwork and `splash_dark.png` for a dark-mode version.
You can override either for one platform by adding its name, such as
`splash_android.png` or `splash_dark_android.png`.
SVG versions use the same names with a `.svg` extension, including
`splash.svg`, `splash_dark.svg`, and `splash_dark_android.svg`.

Flet selects the first available image in this order. Replace `<platform>` with
`android`, `ios`, or `web`:

| Mode | First choice | Second choice | Fallback |
|---|---|---|---|
| Light | `splash_<platform>.svg` or `.png` | `splash.svg` or `.png` | `icon.svg` or `.png`, then the default Flet icon |
| Dark | `splash_dark_<platform>.svg` or `.png` | `splash_dark.svg` or `.png` | The selected light-mode image |

The same [image formats as app icons](#image-sizes-and-formats) are supported;
PNG is preferred. A non-square image is centred on a square canvas with
transparent padding, without stretching or cropping the source.
SVG splash sources are rendered with their longest side at 1024 pixels,
matching the on-screen size of the recommended 1024 × 1024 PNG source.

:::note[Using the same artwork in both themes]
If you only want to change the background in dark mode, save the same artwork
as `splash_dark.png`. iOS needs a dark splash image to apply `dark_color`, and
Android 12 needs one to apply `icon_dark_background`.
:::

#### Sizing and framing

On iOS, web, and Android versions before 12, the image is displayed at a quarter
of its source dimensions: a **1024 × 1024** image occupies **256 × 256** logical
pixels on screen. Use a smaller image or add transparent margins to make the
logo appear smaller.

Flet treats a supplied splash image and a fallback app icon differently:

| Source | How Flet places the artwork |
|---|---|
| `splash.png` or `splash_<platform>.png` | Preserves the margins you supply. |
| Fallback `icon.png` | Shrinks transparent artwork, if needed, to fit within the central **60%** of the canvas width and height. |

Existing margins are preserved; small artwork is not enlarged to fill that 60%
area. Android 12 and later use a fixed icon area with
[additional fitting](#android-12-splash-icon), so source dimensions do not directly
control the displayed size there.

#### Opaque artwork

An image with no transparency keeps its own background and composition. It is
still resized to generate the required image sizes, but Flet does not add the
margins it would add to a transparent logo.

On Android 12, the system's circular crop can hide the edges of this artwork.
Keep important details inside a centred circle with a diameter of **two thirds**
of the canvas width. Use a transparent image when you want the configured splash
background to show around your logo.

#### How the Android splash is composed

The screen background and the artwork are separate layers. Before Android 12,
the artwork appears centred over the background. Android 12 and later display
it in a circular area, with an optional colour behind the icon:

<div className="icon-grid">

| Screen background | Before Android 12 | Android 12+ | Android 12+ with icon background |
|:--:|:--:|:--:|:--:|
| <Image src="/img/docs/icons/splash-background.png" alt="The splash screen background colour" /> | <Image src="/img/docs/icons/splash-legacy.png" alt="Artwork centred over the screen background" /> | <Image src="/img/docs/icons/splash-android12.png" alt="Artwork in Android 12's circular icon area" /> | <Image src="/img/docs/icons/splash-android12-bg.png" alt="Artwork on a coloured disc over the screen background" /> |
| `color` or `dark_color` | Artwork at its splash size | Artwork fitted for the circular crop | `icon_background` fills the disc |

</div>

Use `color` to change the whole screen, and `icon_background` to add the coloured
disc shown in the last example. Choose a disc colour that contrasts with your
artwork so the logo remains visible.

#### Android 12 splash icon

These settings control the splash icon on Android 12 and later. Put them under
`[tool.flet.android.splash]`, or under `[tool.flet.splash]` as shared defaults:

| Setting | Default | Effect |
|---|---|---|
| `icon_background` | No fill | Adds a background colour behind the splash icon. |
| `icon_dark_background` | Same as `icon_background` | Sets the icon background for dark mode; requires a dark splash image. |
| `icon_fit` | `"contain"` | Reduces transparent artwork when needed to leave room for the circular crop. Use `"none"` to control the margins yourself. |

```toml
[tool.flet.android.splash]
color = "#112233"
icon_background = "#ffffff"
icon_fit = "contain"
```

Here, `color` fills the screen and `icon_background` adds a white disc behind the
logo. This splash setting is separate from the
[`icon_background` used for app icons](#background-colour).

Android uses a smaller icon area when an icon background is set. Flet generates
the appropriate canvas automatically; see
[Android's splash screen dimensions](https://developer.android.com/develop/ui/views/launch/splash-screen)
if you are preparing artwork to fit it manually.

With `icon_fit = "none"`, Flet preserves your artwork's margins and warns when it
detects transparent artwork extending beyond the central area. Keep important
details inside the central circle; the system can crop anything outside it.

:::note[Renamed in 1.0.0]
`icon_background`, `icon_dark_background`, and `icon_fit` replace `icon_bgcolor`,
`icon_dark_bgcolor`, and `android_12_fit`, respectively. The old names are still
accepted.
:::

#### Disabling splash screens

To turn off Flet's splash customization for a platform, set its value to `false`:

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.splash]
android = false
ios = false
web = false
```
</TabItem>
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --no-android-splash
flet build ipa --no-ios-splash
flet build ios-simulator --no-ios-splash
flet build web --no-web-splash
```
</TabItem>
</Tabs>

Set only the platforms you want to disable; the others remain enabled. The
command-line flags
[`--no-android-splash`](../cli/flet-build.md#--no-android-splash),
[`--no-ios-splash`](../cli/flet-build.md#--no-ios-splash), and
[`--no-web-splash`](../cli/flet-build.md#--no-web-splash) take precedence over the
corresponding settings in `pyproject.toml`.

To customize what appears after Flutter starts while your Python app loads,
see [Boot screen](#boot-screen).

### Boot screen

The boot screen fills the gap between the native [splash screen](#splash-screen)
and your app's first frame — that is, while the Flutter app is up but your
Flet/Python app is not ready yet. It is told which of two stages it is in:

1. **Preparing** — the packaged app archive (`app.zip`) is being extracted to the
   app data directory (on first launch or after the app bundle changes). This
   stage occurs on **Android only**.
2. **Starting up** — the Python runtime and your app are starting, until the
   first page is shown (all platforms). If startup fails, the error is shown on
   the boot screen.

A boot screen is **always rendered**, so this gap is a controlled background
instead of a bare scaffold. By default the built-in `flet` boot screen shows
nothing but a background color — no spinner and no message — until you configure
it. You can also replace it entirely with your own widget
(see [Custom boot screen](#custom-boot-screen)).

#### Selecting a boot screen

A boot screen is addressed by `name`. The default is `flet` (the built-in
screen); custom names are provided by [extensions](#custom-boot-screen).

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.boot_screen]    # or [tool.flet.<PLATFORM>.boot_screen]
name = "flet"
```
</TabItem>
</Tabs>

Settings under `[tool.flet.<PLATFORM>.boot_screen]` override the global
`[tool.flet.boot_screen]` per key.

#### Built-in `flet` boot screen

The built-in screen is configured under a table named after it. All options are
optional:

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.boot_screen.flet]
theme_mode = "auto"                       # auto (default), light, or dark
bgcolor_light = "#ffffff"
bgcolor_dark = "#000000"
spinner_color_light = "blue"
spinner_color_dark = "yellow"
spinner_size = 30                         # 0 or absent → no spinner
text_color_light = "#000000"
text_color_dark = "#ffffff"
prepare_message = "Preparing your app…"   # Android only; empty/absent → no message
startup_message = "Starting up…"          # empty/absent → no message
```
</TabItem>
</Tabs>

| Option | Description |
|--------|-------------|
| `theme_mode` | Which color set to use: `auto` (follow the device), `light`, or `dark`. Defaults to `auto`. |
| `bgcolor_light` / `bgcolor_dark` | Background color. When omitted, follows Flet's default theme background. |
| `spinner_color_light` / `spinner_color_dark` | Spinner color. When omitted, follows Flet's default theme primary color. |
| `spinner_size` | Spinner diameter in logical pixels. `0` or absent hides the spinner. |
| `text_color_light` / `text_color_dark` | Message text color. When omitted, follows Flet's default theme on-surface color. |
| `prepare_message` | Text shown during the **preparing** stage (Android only). Empty or absent shows no message. |
| `startup_message` | Text shown during the **starting up** stage. Empty or absent shows no message. |
| `fade_out_duration` | Fade-out duration in milliseconds when the app becomes ready. Defaults to `0` (removed instantly); set a value like `300` to fade out. |

Colors accept the same formats as elsewhere in Flet (hex like `#ffffff` or named
colors like `blue`).

#### Custom boot screen

To take full control of the boot screen — including custom layouts and
animations — provide your own Flutter widget from a Flet extension and reference
it by `name`. See
[Boot screen](../extend/boot-screens.md) in the extension authoring
guide for how to implement one.

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.boot_screen]
name = "my_screen"

[tool.flet.boot_screen.my_screen]
# arbitrary options passed to your widget
```
</TabItem>
</Tabs>

:::note[Deprecated]
The older `[tool.flet.app.boot_screen]` and `[tool.flet.app.startup_screen]`
settings (with `show` / `message`) are deprecated. They are still honored — and
mapped onto the built-in `flet` boot screen — but you should migrate to
`[tool.flet.boot_screen]`.
:::

### Hidden app window on startup

:::note[Platform support]
[Windows](windows.md), [macOS](macos.md), and [Linux](linux/index.md) only.
:::

A Flet desktop app (Windows, macOS, or Linux) can start with its window hidden.
This lets your app perform initial setup (for example, add content, resize or
position the window) before showing it to the user.

See this [code example](../controls/page.md#window-hidden-on-start).

#### Resolution order

Its value is determined in the following order of precedence:

- `[tool.flet.<PLATFORM>.app].hide_window_on_start`, where `<PLATFORM>` can be `windows`, `macos` or `linux`
- `[tool.flet.app].hide_window_on_start`
- [`FLET_HIDE_WINDOW_ON_START`](../reference/environment-variables.md#flet_hide_window_on_start)

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.app]    # or [tool.flet.<PLATFORM>.app]
hide_window_on_start = true
```
</TabItem>
</Tabs>

### Renderer

:::note[Platform support]
[macOS](macos.md), [Windows](windows.md), [Linux](linux/index.md) and [Android](android/index.md).
iOS apps always render with Impeller, and web apps with Skia.
:::

Flet apps render with [Impeller](https://docs.flutter.dev/perf/impeller),
Flutter's default renderer. Build with `--no-impeller` to render with
[Skia](https://skia.org/) instead, for example when Impeller shows a
blank or flickering window, or renders slowly, on some GPUs, drivers or virtual
machines.

A desktop app also renders with Skia when the
[`FLET_NO_IMPELLER`](../reference/environment-variables.md#flet_no_impeller)
environment variable is set when it starts, so users can switch without a new
build. [`flet run --no-impeller`](../cli/flet-run.md#--no-impeller) sets it for
the app window it opens.

Flutter plans to remove the Skia option in a future release.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--impeller` / `--no-impeller`](../cli/flet-build.md#--impeller)
2. `[tool.flet.<PLATFORM>].impeller`, where `<PLATFORM>` can be `macos`, `windows`, `linux` or `android`
3. `[tool.flet].impeller`
4. `true`

On macOS, `--no-impeller` sets `FLTEnableImpeller` to `false` in the app's
[Info.plist](macos.md#infoplist), and on Android it adds the
`io.flutter.embedding.android.EnableImpeller` [meta-data](android/index.md#meta-data)
with the value `false`. An entry for the same key under
`[tool.flet.macos.info]` or `[tool.flet.android.meta_data]` takes precedence.

On Windows and Linux, a custom [build template](#build-template) honors the
setting only if its runner contains the same code as Flet's template
(`windows/runner/main.cpp` and `linux/my_application.cc`).

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --no-impeller
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]     # or [tool.flet.<PLATFORM>]
impeller = false
```
</TabItem>
</Tabs>

### Deep linking

:::note[Platform support]
[Android](android/index.md) and [iOS](ios.md) only.
:::

[Deep linking](https://en.wikipedia.org/wiki/Mobile_deep_linking) allows users
to navigate directly to specific content within a mobile app
using a [URI (Uniform Resource Identifier)](https://en.wikipedia.org/wiki/Uniform_Resource_Identifier).
Instead of opening the app's homepage, deep links direct users to a specific page,
feature, or content within the app, enhancing user experience and engagement.

- **Scheme**: the URL scheme that opens the app, e.g. `"myapp"` or `"https"`.
- **Host**: optional; when set, only links with this host open the app. It is
  required for the `http` and `https` schemes, since without one the app would
  claim every web link.

When a link opens the app, its path and query become the
[page route][flet.Page.route]: `myapp://pay/result?id=42` starts the app with
`page.route` set to `/result?id=42`, and while the app is running it triggers
[`on_route_change`][flet.Page.on_route_change] with that route. The host is not
part of the route. See [Deep links](../cookbook/navigation-and-routing.md#deep-links)
for handling it in the app.

On Android, more filters, such as several schemes, paths or verified App Links,
can be added with [activity intent filters](android/index.md#activity-intent-filters).

On iOS, `https` links open the app only as
[Universal Links](https://developer.apple.com/ios/universal-links/), which also
need the `com.apple.developer.associated-domains` [entitlement](ios.md#entitlements)
and a file hosted on your domain.

See also:

- [Flutter deep linking](https://docs.flutter.dev/ui/navigation/deep-linking)
- [Android intents and intent filters](https://developer.android.com/guide/components/intents-filters)
- [Defining a custom URL scheme for your app](https://developer.apple.com/documentation/xcode/defining-a-custom-url-scheme-for-your-app)
- [Universal Links](https://developer.apple.com/ios/universal-links/)

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--deep-linking-scheme`](../cli/flet-build.md#--deep-linking-scheme), with
   [`--deep-linking-host`](../cli/flet-build.md#--deep-linking-host) if given
2. `[tool.flet.<PLATFORM>.deep_linking].scheme` / `[tool.flet.<PLATFORM>.deep_linking].host`, where `<PLATFORM>` can be android or ios
3. `[tool.flet.deep_linking].scheme` / `[tool.flet.deep_linking].host`

A scheme passed on the command line replaces both settings from `pyproject.toml`.
Without a scheme, no deep-linking entries are added; a host without a scheme
stops the build with an error.

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> \
  --deep-linking-scheme "myapp" \
  --deep-linking-host "pay"
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.deep_linking]    # or [tool.flet.<PLATFORM>.deep_linking]
scheme = "myapp"
host = "pay"                # optional
```
</TabItem>
</Tabs>

<details>
<summary>Template translation</summary>

In the Android [`AndroidManifest.xml`](android/index.md#android-manifest),
the example above will be translated accordingly into this:

```xml
<manifest>
    <application>
        <activity android:name=".MainActivity">
            <intent-filter>
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <!-- without a host: <data android:scheme="myapp" /> -->
                <data android:scheme="myapp" android:host="pay" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

In the iOS [`ios/Runner/Info.plist`](ios.md#infoplist),
the example above will be translated accordingly into this:

```xml
<plist version="1.0">
    <dict>
        <key>CFBundleURLTypes</key>
        <array>
            <dict>
                <key>CFBundleTypeRole</key>
                <string>Editor</string>
                <key>CFBundleURLName</key>
                <!-- without a host: $(PRODUCT_BUNDLE_IDENTIFIER) -->
                <string>pay</string>
                <key>CFBundleURLSchemes</key>
                <array>
                    <string>myapp</string>
                </array>
            </dict>
        </array>
    </dict>
</plist>
```

iOS matches links on the scheme only, so on iOS any `myapp://` link opens the
app, whatever its host.
</details>

### WebAuth callback scheme \{#webauth-callback-scheme}

An app that signs in on Android or iOS (`page.login` or core
[`WebAuth`](../services/webauth/index.md)) needs a **WebAuth callback scheme**,
separate from [Deep linking](#deep-linking). Apps opt in:

```toml
[tool.flet.web_auth]
callback_scheme = true
```

`true` registers `<bundle id>.auth`, from the same bundle id as the app's
applicationId (`--bundle-id` / `tool.flet.<platform>.bundle_id` /
`tool.flet.bundle_id`, or `--org` / `tool.flet.org` + project name), sanitized
into a valid URI scheme (e.g. `com.example.my_app` → `com.example.my-app.auth`).
A string registers that scheme instead:

```toml
[tool.flet.web_auth]
callback_scheme = "com.example.myapp.auth"
```

A scheme that isn't a valid URI scheme is rejected at build time.

Register `<scheme>://oauth_callback` with your IdP. `flet build` / `flet debug`
logs the scheme and where it came from, e.g. `WebAuth callback scheme:
com.example.myapp.auth (from tool.flet.web_auth.callback_scheme = true, bundle id (…))`.
The scheme is written into the packaged app (Android manifest meta-data, iOS
`FletWebAuthCallbackScheme` Info.plist key) and read back at runtime, so the app
doesn't pass it to `page.login(...)` or `WebAuth().start()`.

An app that doesn't opt in registers no scheme: its Android build has no WebAuth
redirect activity, and its iOS build no `FletWebAuthCallbackScheme` key. On Android
and iOS, `page.login()` and `WebAuth().start()` then raise `ValueError`, unless
`callback_scheme=...` is passed in code. Such an app signs in on Android only
through an Auth Tab: a browser without Auth Tab support can't bring the sign-in
back.

#### Resolution order

The first of these that is set wins:

1. `--web-auth-callback-scheme [SCHEME]` or `--no-web-auth-callback-scheme` on
   `flet build` / `flet debug`
2. `[tool.flet.<PLATFORM>.web_auth].callback_scheme` (`android` or `ios`)
3. `[tool.flet.web_auth].callback_scheme`

`--web-auth-callback-scheme` without a scheme registers `<bundle id>.auth`, like
`true`. `false` and `--no-web-auth-callback-scheme` register none: for example,
`[tool.flet.ios.web_auth] callback_scheme = false` leaves iOS out of a shared
opt-in, and `--no-web-auth-callback-scheme` leaves one build out.

When you pass `--web-auth-callback-scheme` without a scheme, put the app's path
before it (`flet build apk my_app --web-auth-callback-scheme`): a path right after
it would be read as the scheme.

Auth0 Native + PKCE walkthrough:
[WebAuth — Auth0 native](../services/webauth/index.md#auth0-native-pkce-on-android--ios).

### Target Architecture

:::note[Platform support]
[Android](android/index.md) and [macOS](macos.md) only.
:::

A target platform can have different CPU architectures,
which in turn support different instruction sets.

It is possible to build your app for specific CPU architectures.
This is useful for reducing the size of the resulting binary or package,
or for targeting specific devices.

For more/complementary information, see the specific platform guides:
[Android](android/index.md#supported-target-architectures), [macOS](macos.md#target-architecture).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--arch`](../cli/flet-build.md#--arch)
2. `[tool.flet.<PLATFORM>].target_arch`, where `<PLATFORM>` can be `android` or `macos`
3. `[tool.flet].target_arch`
4. Platform defaults for the `<target_platform>`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build macos --arch arm64 x86_64
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.macos]     # or [tool.flet]
target_arch = ["arm64", "x86_64"]
```
</TabItem>
</Tabs>

### Excluding files and directories

Files and/or directories can be excluded from the build process.
This can be useful for reducing the size of the resulting binary or package.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--exclude`](../cli/flet-build.md#--exclude) (can be used multiple times)
2. `[tool.flet.<PLATFORM>.app].exclude` (type: list of strings)
3. `[tool.flet.app].exclude` (type: list of strings)

The files and/or directories specified should be provided as relative
paths to the [app path](#app-path) directory. Paths are matched exactly (no globs), and
directories are excluded recursively.

The `build` directory is always excluded.
Additionally, when the target_platform is web, the `assets`
directory is always excluded.

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --exclude tests docs
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.app]    # or [tool.flet.<PLATFORM>.app]
exclude = ["tests", "docs"]
```
</TabItem>
</Tabs>

#### Default exclusions

The following are also excluded by default, so development files are not shipped
to end users:

- Hidden files and directories directly in the [app path](#app-path): names
  starting with `.` on all platforms (for example `.venv`, `.git`, `.flet`,
  `.idea`, `.vscode`, `.env`), plus entries with the hidden attribute on Windows.
  Hidden entries in subdirectories are packaged.
- Virtual environments at any depth, detected by the `pyvenv.cfg` file that
  `python -m venv`, `uv venv` and `virtualenv` create, whatever the directory
  is named (for example `venv` or `env`).
- `__pycache__` directories at any depth.

`flet build` prints the default exclusions that matched something in your app.

:::warning
A `.env` file in the app path is not packaged by default. If your app loads it at
runtime (for example with python-dotenv), keep it with `include`.
:::

To package some of these anyway, list them in `include`. Its value is determined
in the following order of precedence:

1. [`--include`](../cli/flet-build.md#--include) (can be used multiple times)
2. `[tool.flet.<PLATFORM>.app].include` (type: list of strings)
3. `[tool.flet.app].include` (type: list of strings)

`include` only applies to default exclusions. It does not override `build`,
`assets` on web, or anything listed in `exclude`.

To turn default exclusions off entirely, use
[`--no-default-excludes`](../cli/flet-build.md#--no-default-excludes) or set
`default_excludes = false` under `[tool.flet.app]` (or `[tool.flet.<PLATFORM>.app]`).

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --include .env
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.app]    # or [tool.flet.<PLATFORM>.app]
include = [".env"]
```
</TabItem>
</Tabs>

### Compilation and cleanup

Flet can compile your app's `.py` files and/or installed packages' `.py` files into
`.pyc` files during the packaging process (via `python -m compileall -b`). Cleanup
removes known junk files and any additional globs you specify.

1. Compilation:
    * `compile-app`: compile app's `.py` files
    * `compile-packages`: compile site/installed packages' `.py` files

2. Cleanup:
    * `cleanup-app`: remove junk files from the app directory
    * `cleanup-app-files`: additional globs to delete from the app directory
      (implies `cleanup-app`)
    * `cleanup-package-files`: additional globs to delete from site-packages
      (implies `cleanup-packages`)
    * `cleanup-packages`: remove junk files from site-packages (defaults to `true`)

By default, Flet **compiles** both your app and the installed packages to `.pyc`
during packaging. Shipping bytecode avoids recompiling every module on each cold
start — a significant startup win on mobile, where pure Python is imported from a
stored zip and cannot cache bytecode back to disk.

Pass `--no-compile-app` / `--no-compile-packages` (or set `[tool.flet.compile].app`
/ `[tool.flet.compile].packages` to `false`) to disable it — for example to speed
up iterative builds, or to keep `.py` source in the bundle so the build still
completes with syntax errors present and tracebacks show source lines.

#### Resolution order

The values of `compile-app` and `cleanup-app` are respectively determined in the following order of precedence:

1. [`--compile-app`](../cli/flet-build.md#--compile-app) / [`--cleanup-app`](../cli/flet-build.md#--cleanup-app)
2. `[tool.flet.<PLATFORM>.compile].app` / `[tool.flet.<PLATFORM>.cleanup].app`
3. `[tool.flet.compile].app` / `[tool.flet.cleanup].app`
4. `True` / empty list

The values of `compile-packages` and `cleanup-packages` are respectively determined in the following order of precedence:

1. [`--compile-packages`](../cli/flet-build.md#--compile-packages) / [`--cleanup-packages`](../cli/flet-build.md#--cleanup-packages)
2. `[tool.flet.<PLATFORM>.compile].packages` / `[tool.flet.<PLATFORM>.cleanup].packages`
3. `[tool.flet.compile].packages` / `[tool.flet.cleanup].packages`
4. `True` / `True`

The values of `cleanup-app-files` and `cleanup-package-files` are respectively determined in the following order of precedence:

1. [`--cleanup-app-files`](../cli/flet-build.md#--cleanup-app-files) / [`--cleanup-package-files`](../cli/flet-build.md#--cleanup-package-files)
2. `[tool.flet.<PLATFORM>.cleanup].app_files` / `[tool.flet.<PLATFORM>.cleanup].package_files`
3. `[tool.flet.cleanup].app_files` / `[tool.flet.cleanup].package_files`
4. `False` / `False`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> \
  --compile-app --compile-packages \
  --cleanup-app-files "**/*.c" "**/*.h" --cleanup-package-files "**/*.pyi"
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.compile]     # or [tool.flet.<PLATFORM>.compile]
app = true
packages = true

[tool.flet.cleanup]     # or [tool.flet.<PLATFORM>.cleanup]
app = true
packages = true
app_files = ["**/*.c", "**/*.h"]
package_files = ["**/*.pyi"]
```
</TabItem>
</Tabs>

### Permissions

:::note[Platform support]
[Android](android/index.md), [iOS](ios.md), and [macOS](macos.md) only.
:::

`flet build` allows granular control over permissions, features, and entitlements
embedded into `AndroidManifest.xml`, `Info.plist` and `.entitlements` files.

See platform guides for setting specific [iOS](ios.md#permissions),
[Android](android/index.md#permissions) and [macOS](macos.md) permissions.

#### Predefined cross-platform permission bundles

Cross-platform permissions are named and predefined bundles that apply a baseline set of
platform-specific entries required for a feature. Each bundle expands into the
corresponding platform-specific equivalents. This is especially useful for beginners
who may be unfamiliar with the underlying platform APIs or prefer not to interact with them directly.

Only the bundles you list are applied. If you need different wording or extra
entries, set the platform-specific tables directly; those values are merged on top and
can override the bundle defaults. The examples below show the exact `pyproject.toml` equivalents for each bundle.

Below is a list of available bundles:

<CrossPlatformPermissions />

##### Resolution order

Its value is determined in the following order of precedence:

1. [`--permissions`](../cli/flet-build.md#--permissions)
2. `[tool.flet.<PLATFORM>].permissions` (type: list of strings)
3. `[tool.flet].permissions` (type: list of strings)
4. `[]`

A platform list replaces the common one rather than adding to it, and `[]`
applies no bundles on that platform.

##### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --permissions location microphone
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet]
permissions = ["location", "microphone"]

# macOS: only the microphone
[tool.flet.macos]
permissions = ["microphone"]
```
</TabItem>
</Tabs>

### Build template

`flet build` creates (and reuses) a Flutter project under `<app_root>/build/flutter` using a
[cookiecutter](https://cookiecutter.readthedocs.io/en/stable/) template. By default, the template
is downloaded as a zip artifact from the matching Flet GitHub Release. The version of the template
used is determined by the installed Flet version.

The cached project is refreshed when template inputs change or after you run
[`flet clean`](../cli/flet-clean.md) to delete the `build` directory.

#### Template Source

Defines the location of the cookiecutter build-template to be used.

Supported values include:

- A GitHub repository using the `gh:` prefix (e.g., `gh:org/template`)
- A full Git URL (e.g., `https://github.com/org/template.git`)
- A zip URL (e.g., `https://github.com/flet-dev/flet/releases/download/v0.83.0/flet-build-template.zip`)
- A local directory path

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--template`](../cli/flet-build.md#--template)
2. `[tool.flet.template].url`
3. The default zip URL from the Flet GitHub Release matching the installed version

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --template gh:my-org/my-custom-template
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.template]
url = "gh:my-org/my-custom-template"
```
</TabItem>
</Tabs>

#### Template Reference

Defines the branch, tag, or commit to check out from the [template source](#template-source).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--template-ref`](../cli/flet-build.md#--template-ref)
2. `[tool.flet.template].ref`
3. [`<flet_version>`](#configuration-options)

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --template-ref main
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.template]
ref = "main"
```
</TabItem>
</Tabs>

#### Template Directory

Defines the relative path to the cookiecutter template.
If [template source](#template-source) is set, the path is treated as a
subdirectory within its root; otherwise, it is relative to the template root.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--template-dir`](../cli/flet-build.md#--template-dir)
2. `[tool.flet.template].dir`
3. root of the [template source](#template-source)

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build <target_platform> --template gh:org/template --template-dir sub/directory
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.template]
url = "gh:org/template"
dir = "sub/directory"
```
</TabItem>
</Tabs>

### Additional `flutter build` Arguments

During the `flet build` process, `flutter build` command gets called internally to
package your app for the specified platform. However, not all `flutter build`
arguments are exposed or usable through the `flet build` command directly.

For possible `flutter build` arguments, see [Flutter docs](https://docs.flutter.dev/deployment)
guide. For most targets, run `flutter build <target_platform> --help`; for
[`ios-simulator`](ios.md#flet-build-ios-simulator), run `flutter build ios --simulator --help`.

:::warning[Important]
Passing additional `flutter build` arguments might cause unexpected behavior.
Use at your own risk, and only if you fully know what you're doing!
:::

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--flutter-build-args`](../cli/flet-build.md#--flutter-build-args) (can be used multiple times) or the arguments after a `--` separator, combined if both are given
2. `[tool.flet.<PLATFORM>.flutter].build_args`
3. `[tool.flet.flutter].build_args`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk -- \
  --obfuscate \
  --split-debug-info=build/symbols \
  --dart-define=API_URL=https://api.example.com

# or, one argument at a time
flet build apk \
  --flutter-build-args=--obfuscate \
  --flutter-build-args=--split-debug-info=build/symbols \
  --flutter-build-args=--dart-define=API_URL=https://api.example.com
```

- Everything after a `--` separator goes to `flutter build` as it is.
- `--flutter-build-args` passes one argument at a time. Attach a value that starts
  with `-` using `=`, e.g. `--flutter-build-args=--obfuscate`.
- [`flet debug`](../cli/flet-debug.md) passes them to `flutter run` the same way.

</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.flutter]     # or [tool.flet.<PLATFORM>.flutter]
build_args = [
  "--obfuscate",
  "--split-debug-info=build/symbols",
  "--dart-define=API_URL=https://api.example.com",
]
```
</TabItem>
</Tabs>

### Flutter dependencies

When you run `flet build`, Flet generates a Flutter shell project and then
updates its [`pubspec.yaml`](#build-template) using values from `pyproject.toml`.

Use:

- `[tool.flet.flutter.pubspec.dependencies]` for normal package declarations.
    ([Dart docs](https://dart.dev/tools/pub/dependencies))
- `[tool.flet.flutter.pubspec.dependency_overrides]` when you must force a
    version or source, for example, a local path or Git fork.
    ([Dart docs](https://dart.dev/tools/pub/dependencies#dependency-overrides))

Values follow [standard Pub dependency syntax](https://dart.dev/tools/pub/dependencies#dependency-sources),
expressed in TOML.

:::note[Note]
- **Important:** In most cases, you usually do not need to add/override Flutter dependencies.
  We recommend doing it only if you fully know what you are doing, as it can lead to
  unexpected behavior.
- If the same package appears in both `pyproject.toml` and the resulting `pubspec.yaml`,
  the value from `pyproject.toml` wins.
- If you use `{ path = "..." }` under `[tool.flet.flutter.pubspec.dependencies]`
  or `[tool.flet.flutter.pubspec.dependency_overrides]`, that path is resolved by
  Flutter from the generated `pubspec.yaml` location: `<flet_app_directory>/build/flutter/pubspec.yaml`.
  This means relative paths are **not** resolved from your `pyproject.toml` file.
:::

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.flutter.pubspec.dependencies]    # or [tool.flet.flutter.pubspec.dependency_overrides]
# Version
pkg_1 = "^1.2.3"

# Local path
pkg_2 = { path = "../pkg_2" }

# Git (short form)
pkg_3 = { git = "https://github.com/org/pkg_3.git" }

# Git (expanded form: URL + ref + subdirectory)
pkg_4 = { git = { url = "https://github.com/org/mono_repo.git", ref = "main", path = "packages/pkg_4" } }

# Hosted source
pkg_5 = { hosted = { name = "pkg_5", url = "https://pub.dev" }, version = "^1.0.0" }

# SDK package (dependencies only; typically not used in dependency_overrides)
flutter_test = { sdk = "flutter" }
```
</TabItem>
</Tabs>

### Verbose logging

The [`-v`](../cli/flet-build.md#--verbose) (or `--verbose`) and `-vv` flags
enable detailed output from all commands during the flet build process.

Use `-v` for standard/basic verbose logging, or `-vv` for even more detailed
output (higher verbosity level). If you need support,
we may ask you to share this verbose log.

## Console output

In packaged apps (`flet build` output), all output from your Python code such as
`print()` statements, `sys.stdout.write()` calls, and messages from the Python
`logging` module is redirected to a `console.log` file. The full path to this file is available via
[`StoragePaths.get_console_log_filename()`](../services/storagepaths.md#flet.StoragePaths.get_console_log_filename) or the
`FLET_APP_CONSOLE` environment variable.

Note: `FLET_APP_CONSOLE` is only set in production builds;
in development runs, output stays in your terminal.

On Android, iOS and macOS the same output also goes to the platform log, which is usually
the easier way to read it from your development machine — see "Reading your app's output"
for [Android](android/index.md#reading-your-apps-output), [iOS](ios.md#reading-your-apps-output)
and [macOS](macos.md#reading-your-apps-output). This section is about reaching it from
*inside* your app instead.

The log file is written in an unbuffered manner, allowing you to read
it at any point in your Python program using:

```python
import os
import flet as ft

async def main(page: ft.Page):
    log_file = await ft.StoragePaths().get_console_log_filename()
    # or
    # log_file = os.getenv("FLET_APP_CONSOLE")

    with open(log_file, "r") as f:
        logs = f.read()
        page.add(ft.Text(logs)) # display on UI

ft.run(main)
```

If your program calls `sys.exit(100)`, the complete log will automatically be shown in a scrollable window.
This is a special "magic" exit code for debugging purposes:

```python
import sys
sys.exit(100)
```

Calling `sys.exit()` with any other code will terminate the app without displaying the log.

## Continuous Integration/Continuous Deployment (CI/CD)

You can use `flet build` command in your CI/CD pipelines to automate
the build and release process of your Flet apps.

### GitHub Actions

You can use [GitHub Actions](https://docs.github.com/en/actions) to build your
Flet app automatically on every push, pull request, or manual run.

The recommended option is the [official Flet build action](https://github.com/flet-dev/flet-build-action),
which wraps `flet build`, sets up the required tools, installs Linux build dependencies when needed, and
creates a platform-aware archive for upload. If you need full control over every
step, you can run `flet build` **manually** in the workflow instead.

<Tabs groupId="github-actions">
<TabItem value="flet-build-action" label="Flet build action">

```yaml
name: Build Flet App # (1)!

on: # (2)!
  push: # (3)!
  pull_request: # (4)!
  workflow_dispatch: # (5)!

jobs:
  build:
    name: Build ${{ matrix.target }}
    runs-on: ${{ matrix.runner }}
    strategy: # (6)!
      fail-fast: false
      matrix:
        include:
          - target: apk
            runner: ubuntu-latest

          - target: aab
            runner: ubuntu-latest

          - target: web
            runner: ubuntu-latest

          - target: linux
            runner: ubuntu-latest

          - target: windows
            runner: windows-latest

          - target: macos
            runner: macos-latest

          - target: ipa
            runner: macos-latest

          - target: ios-simulator
            runner: macos-latest

    steps:
      - name: Checkout repository
        uses: actions/checkout@v6 # (7)!

      - name: Build app
        id: build
        uses: flet-dev/flet-build-action@v1 # (8)!
        with:
          target: ${{ matrix.target }} # (9)!
          runner-python-version: "3.14" # (10)!
          bundled-python-version: "3.14" # (11)!
          build-number: ${{ github.run_number }} # (12)!

      - name: Upload build archive
        uses: actions/upload-artifact@v7 # (13)!
        with:
          path: ${{ steps.build.outputs.archive-path }} # (14)!
          archive: false # (15)!
          if-no-files-found: error # (16)!
          overwrite: false
```

1. Workflow display name shown in the **Actions** tab.
2. Trigger block for automatic and manual workflow runs.
3. Runs this workflow on every push (unless you restrict branches).
4. Runs this workflow when pull requests are opened/updated.
5. Enables manual runs from GitHub UI (**Actions** → **Run workflow**).
6. Matrix strategy: each `include` item becomes a parallel build job.
7. Checks out your repository so this workflow can access project files. View its docs [here](https://github.com/actions/checkout).
8. Builds the selected target using the official Flet build action. View its docs [here](https://github.com/flet-dev/flet-build-action).
9. Passes the current matrix target to the action.
10. Python version used by `uv` on the GitHub Actions runner.
11. Python version bundled into the built Flet app. See [Choosing a Python version](#choosing-a-python-version).
12. Uses the GitHub run number as the app build number. Re-running a workflow keeps the
    same run number, so an app store may reject a repeat upload. To give each attempt
    a distinct build number, compute
    `$(( GITHUB_RUN_NUMBER * 100 + GITHUB_RUN_ATTEMPT ))` in an earlier step with
    `shell: bash` and pass the result to `build-number`. See [Build Number](#build-number).
13. Uploads the archive created by the Flet build action. View its docs [here](https://github.com/actions/upload-artifact).
14. Uploads the action's platform-aware archive output.
15. Disables `upload-artifact`'s own archive wrapper because the Flet build action already created an archive.
16. If no archive was found to upload, the workflow fails, indicating something went wrong during the build.

</TabItem>
<TabItem value="manual-flet-build" label="Manual flet build">

```yaml
name: Build Flet App # (1)!

on: # (2)!
  push: # (3)!
  pull_request: # (4)!
  workflow_dispatch: # (5)!

env: # (6)!
  UV_PYTHON: 3.14 # (7)!
  PYTHONUTF8: 1 # (8)!

  # https://flet.dev/docs/reference/environment-variables
  FLET_CLI_LOG_FORMAT: github # (9)!

jobs:
  build:
    name: Build ${{ matrix.name }}
    runs-on: ${{ matrix.runner }}
    strategy: # (10)!
      fail-fast: false
      matrix:
        include:
          # -------- Desktop --------
          - name: linux
            runner: ubuntu-latest
            build_cmd: "flet build linux"
            artifact_path: build/linux
            needs_linux_deps: true

          - name: macos
            runner: macos-26
            build_cmd: "flet build macos"
            artifact_path: build/macos
            needs_linux_deps: false

          - name: windows
            runner: windows-latest
            build_cmd: "flet build windows"
            artifact_path: build/windows
            needs_linux_deps: false

          # -------- Android --------
          - name: aab
            runner: ubuntu-latest
            build_cmd: "flet build aab"
            artifact_path: build/aab
            needs_linux_deps: false

          - name: apk
            runner: ubuntu-latest
            build_cmd: "flet build apk"
            artifact_path: build/apk
            needs_linux_deps: false

          # -------- iOS --------
          - name: ipa
            runner: macos-26
            build_cmd: "flet build ipa"
            artifact_path: build/ipa
            needs_linux_deps: false

          - name: ios-simulator
            runner: macos-26
            build_cmd: "flet build ios-simulator"
            artifact_path: build/ios-simulator
            needs_linux_deps: false

          # -------- Web --------
          - name: web
            runner: ubuntu-latest
            build_cmd: "flet build web"
            artifact_path: build/web
            needs_linux_deps: false

    steps:
      - name: Checkout repository
        uses: actions/checkout@v6 # (11)!

      - name: Setup uv
        uses: astral-sh/setup-uv@v6 # (12)!

      - name: Install Linux dependencies # (13)!
        if: matrix.needs_linux_deps # (14)!
        shell: bash
        run: |
            sudo apt update --allow-releaseinfo-change
            LINUX_DEPS="$(uv run flet --version --json | jq -r '.linux_dependencies | join(" ")')"
            sudo apt-get install -y --no-install-recommends $LINUX_DEPS
            sudo apt-get clean

      - name: Build app # (15)!
        shell: bash
        run: |
          uv run ${{ matrix.build_cmd }} --yes --verbose

      - name: Upload Artifact
        uses: actions/upload-artifact@v7 # (16)!
        with:
          name: ${{ matrix.name }}-build-artifact
          path: ${{ matrix.artifact_path }} # (17)!
          if-no-files-found: error # (18)!
          overwrite: false
```

1. Workflow display name shown in the **Actions** tab.
2. Trigger block for automatic and manual workflow runs.
3. Runs this workflow on every push (unless you restrict branches).
4. Runs this workflow when pull requests are opened/updated.
5. Enables manual runs from GitHub UI (**Actions** → **Run workflow**).
6. Environment variables shared by all jobs and steps.
7. Python version used by `uv`.
8. Forces UTF-8 mode for Python output/IO. Especially useful on Windows builds.
9. Prints plain `flet build` output with a collapsible group per build step and annotations for warnings and errors. See [Log formats](../cli/flet-build.md#log-formats).
10. Matrix strategy: each `include` item becomes a parallel build job.
11. Checks out your repository so this workflow can access project files. View its docs [here](https://github.com/actions/checkout).
12. Installs `uv` on the runner. View its docs [here](https://github.com/astral-sh/setup-uv).
13. Installs Linux system packages required by Linux desktop builds.
14. Runs Linux package installation only for matrix entries that need it.
15. Main build step for each target. Executes the target-specific command defined by `matrix.build_cmd`.
16. Uploads build output files as downloadable artifacts. View its docs [here](https://github.com/actions/upload-artifact).
17. Artifact path expected from each build target.
18. If no files were found to upload, the workflow fails, indicating something went wrong during the build.

</TabItem>
</Tabs>

Both workflow variants build for all major targets and upload each build output
as an artifact. You can further customize the workflow for your specific needs,
for example, restricting the build targets or adding signing, notarization,
store upload, or deployment steps.

:::note[Linux apps using `WebView`]
The Linux build dependencies installed by both variants do not include
`libwebkit2gtk-4.1-dev`, which the [`WebView`](../controls/webview/index.md#linux)
control needs. If your app uses it, install that package in a step before the
build on Linux targets.
:::

## Troubleshooting

### Prerelease compatibility

If you are using a prerelease version of the [Flet Python package](https://pypi.org/project/flet) (for example, `0.80.6.devNNNN`) to build an app,
the [build template](#build-template) may still resolve the latest **stable** [`flet` Flutter package](https://pub.dev/packages/flet), which can lead to version incompatibility issues.

**Why?**: Under normal circumstances, each prerelease of the Flet Python package would require
a matching prerelease of the Flutter Flet package to guarantee compatibility.
However, we don't publish prerelease versions of the Flutter package to [pub.dev](https://pub.dev/).
Because of this, the build template resolves the latest **stable** Flutter `flet` release instead.

This creates a version mismatch/incompatibility for apps packaged with `flet build`:

* Your Python code may depend on newly introduced controls or features.
* The packaged Flutter shell may still be using an older stable `flet` version.
* At runtime, the app fails because the Flutter layer does not recognize the new controls/features in your prerelease `flet` package, leading to errors like `Unknown control: <ControlName>`.

**Note**: this issue does not affect the development workflows (ex: running an app with [`flet run`](../getting-started/running-app.md)),
as the `flet` Flutter dependency is only resolved during the `flet build` process.

### Solution

The rule-of-thumb is, if you are using a prerelease Flet Python package, always ensure the Flutter `flet`
dependency is aligned with the same development version before building your app:

1. Override the Flutter `flet` dependency to point to the corresponding development Git reference.

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
    ```toml
    [tool.flet.flutter.pubspec.dependency_overrides]
    flet = { git = { url = "https://github.com/flet-dev/flet.git", ref = "main", path = "packages/flet" } }
    ```
</TabItem>
</Tabs>
2. Rebuild the app with the build cache cleared (run [`flet clean`](../cli/flet-clean.md) to delete the `build` directory)

To ensure reproducible builds (ex: in production or CI), prefer using a specific commit SHA, instead of a branch or tag ref.
