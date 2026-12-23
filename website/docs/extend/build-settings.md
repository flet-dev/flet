---
title: "Build settings"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

Some Flutter packages need settings that only the app can make, such as Gradle
options in the Android app module. Instead of asking every app to add them to its
`pyproject.toml`, an extension declares them in a `flet-extension.toml` file, and
[`flet build`](../cli/flet-build.md) applies them to each app that installs the
extension.

Prefer what Flutter applies on its own when it can. When the Flutter package is
an Android plugin, receivers, services and permissions in its
`android/src/main/AndroidManifest.xml` are merged into the app's manifest by
every build, without `flet-extension.toml`. The extension template's Flutter
package is not a plugin; Flutter merges nothing from it until `pubspec.yaml`
declares one:

```yaml title="pubspec.yaml"
flutter:
  plugin:
    platforms:
      android:
        package: com.example.flet_card_swiper
        pluginClass: CardSwiperPlugin
```

The plugin also needs an `android/` project with that plugin class. See the
[`android/` folder](https://github.com/flet-dev/flet/tree/main/sdk/python/packages/flet-notifications/src/flutter/flet_notifications/android)
of [`flet-notifications`](../services/notifications/index.md) for a minimal one, whose class does nothing, and add
`android/**` to the package's [`package-data`](https://setuptools.pypa.io/en/latest/userguide/datafiles.html#package-data) if its entry lists files.

## Settings

The file uses the keys of the app's [`[tool.flet]`](../publish/index.md#configuration-options) table,
without the `tool.flet` prefix. It supports these settings:

| Setting | App setting |
| --- | --- |
| `[android.compile_options]` | [Java compile options](../publish/android/index.md#java-compile-options) |
| `[android].gradle_dependencies` | [Gradle dependencies](../publish/android/index.md#gradle-dependencies) |

For example, an extension whose Flutter package requires core library
desugaring:

```toml title="flet-extension.toml"
[android]
gradle_dependencies = 'coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.4")'

[android.compile_options]
isCoreLibraryDesugaringEnabled = "true"
```

`flet build` lists the settings each extension applies. It ignores other keys,
with a warning, and fails when the file has a `[tool]` table.

## Combining with app settings

Extension settings are defaults; the app's own settings take precedence:

* Compile options are merged, and the app's value of an option wins. Two
  extensions setting an option to different values is a conflict, which fails
  the build. The app resolves it by setting that option itself.
* Gradle dependencies of extensions are placed before the app's. Each is added
  once, and is left out when the app's declarations already contain it.

## Packaging

Put the file in the Flutter package, next to its `pubspec.yaml`, and include it
in the package's `package-data` entry, so it ships with the rest of the Flutter
package. The extension template does both: its `["**/*"]` entry includes every
file of the Flutter package.

```toml title="pyproject.toml"
[tool.setuptools.package-data]
"flutter.flet_card_swiper" = [
    "lib/**",
    "pubspec.yaml",
    "flet-extension.toml",
]
```

`flet build` finds the file through the [`RECORD`](https://packaging.python.org/en/latest/specifications/recording-installed-packages/#the-record-file) of the installed distribution,
so other places in the wheel work too, as long as the file is inside one of its
packages. For example, to keep it next to `pyproject.toml`, have the build
backend place it inside a package of the wheel:

<Tabs groupId="build-backend">
<TabItem value="hatchling" label="hatchling">
```toml title="pyproject.toml"
[tool.hatch.build.targets.wheel.force-include]
"flet-extension.toml" = "flet_spinkit/flet-extension.toml"
```
</TabItem>
<TabItem value="setuptools" label="setuptools">
Setuptools only packs files from inside a package, so add a symbolic link there
that points to the file, and list the link in `package-data`. The wheel contains
the file itself.

```bash
ln -s ../../../flet-extension.toml src/flutter/flet_spinkit/flet-extension.toml
```

On Windows, Git checks out symbolic links as plain text files unless they are
enabled, so build the wheel where they are.
</TabItem>
</Tabs>

Setuptools' [`data-files`](https://setuptools.pypa.io/en/latest/userguide/datafiles.html#non-package-data-files) does not work: it installs the file outside the
extension's packages, and `flet build` warns that the settings were not applied.

A distribution can contain one `flet-extension.toml`. Its settings are not
applied when an app's
[cleanup settings](../publish/index.md#compilation-and-cleanup) remove the file
or the package's [`.dist-info`](https://packaging.python.org/en/latest/specifications/recording-installed-packages/#the-dist-info-directory) metadata. `flet build` warns about a removed file,
and about removed metadata of a package with a Flutter package. Without its
metadata, a package without one can't be identified, so keep `.dist-info`
directories when using extensions.
