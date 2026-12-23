---
title: "Publishing to F-Droid"
---

[F-Droid](https://f-droid.org) builds every app itself, from its source code, on
its own build servers. You don't upload an APK: you submit a build recipe to
[fdroiddata](https://gitlab.com/fdroid/fdroiddata), and F-Droid runs it.

## What F-Droid accepts

F-Droid promises its users that every app in its catalog is free software that
anyone can inspect, and that the APK they install was built from that software. Its
[inclusion policy](https://f-droid.org/docs/Inclusion_Policy/) turns this promise
into two rules. Both apply to everything that ends up in your app, not only your own
code:

- **Free software only:** The app and every library in it must have a free software
  license. Nobody can check what a proprietary library does with its users' data,
  so the policy forbids Google Play Services, Firebase, Crashlytics and advertising
  SDKs by name, and F-Droid's scanner rejects builds that contain them.
- **Built from source:** F-Droid compiles the app from its public source code, so
  that anyone can check that the APK matches that code. A prebuilt binary could
  contain anything, whatever its source code says, so a build may use prebuilt
  binaries only from a few trusted sources: Debian packages, trusted Maven
  repositories such as Maven Central and Google's, the Android and Flutter SDKs, and
  [PyPI](https://pypi.org).

## What this means for a Flet app

### Flet's own binaries

By default, [`flet build apk`](index.md) downloads several prebuilt binaries from
Flet's GitHub releases and package index: the Python runtime for Android, the library
that connects Python to Flutter, a Python for the build machine, and Android builds
of Python packages. None of these are trusted sources, so an F-Droid recipe builds
each of them from source first and tells `flet build` to use those builds instead, as
described in [Build recipe](#build-recipe).

### Python version

The recipe compiles the Python version your app uses, so every version that Flet
supports works, 3.12 included. Without a `requires-python` that asks for another,
`flet build` uses the default, 3.14.

### Python dependencies

A package with native code, such as NumPy or Pillow, needs a build for Android. PyPI
has none for most such packages, and [Flet's own package
index](../../reference/binary-packages-android-ios.md), which has them, isn't one of
F-Droid's trusted sources. In practice, your app's dependencies must be pure Python.
Flet's own `msgpack` dependency has a pure-Python fallback, which the recipe selects.

### Extensions

Most Flet extensions wrap Flutter plugins whose Android code is free software, built
from source or downloaded from Maven Central and Google's Maven repository. These
extensions break one of the rules, so an app that uses them can't be published on
F-Droid:

| Extension | Why F-Droid rejects it |
|---|---|
| [`flet-ads`](../../controls/ads/index.md) | Uses Google's Mobile Ads SDK and its consent SDK, which are proprietary. |
| [`flet-geolocator`](../../services/geolocator/index.md) | The Android code of the `geolocator` plugin uses Google Play Services for location, which is proprietary. |
| [`flet-video`](../../controls/video/index.md) | The `media_kit` plugin downloads prebuilt libmpv libraries from GitHub while the app builds. |
| [`flet-rive`](../../controls/rive/index.md) | The `rive_native` plugin comes with prebuilt native libraries. |

### Anti-features

F-Droid accepts some things it warns its users about, such as an app that depends on
one particular network service. The recipe lists them under
[`AntiFeatures`](https://f-droid.org/docs/Anti-Features/), and F-Droid shows them on
the app's page. They don't make the extensions above acceptable: proprietary code or
prebuilt binaries can't be in the APK at all. Which anti-features apply depends on
what your app does, not on the extensions it uses. For example, a
[`flet-map`](../../controls/map/index.md) app that shows tiles from
`tile.openstreetmap.org` gets
[`TetheredNet`](https://f-droid.org/docs/Anti-Features/#TetheredNet), unless users
can switch to another tile server in its settings, and an app that shows tiles from a
proprietary service gets
[`NonFreeNet`](https://f-droid.org/docs/Anti-Features/#NonFreeNet).

## Build recipe

An F-Droid recipe is a YAML file named after your app's package name, such as
`metadata/com.example.myapp.yml`, in your fork of
[fdroiddata](https://gitlab.com/fdroid/fdroiddata). F-Droid's
[build metadata reference](https://f-droid.org/docs/Build_Metadata_Reference/)
describes every field. A Flet app needs these entries under
[`Builds`](https://f-droid.org/docs/Build_Metadata_Reference/#builds):

```yaml
Builds:
  - versionName: 1.0.0
    versionCode: 1
    commit: v1.0.0
    sudo: # (1)!
      - apt-get update
      - apt-get install -y python3-venv jq build-essential pkg-config zlib1g-dev libssl-dev
        libffi-dev libbz2-dev liblzma-dev libsqlite3-dev libzstd-dev uuid-dev wget
        zip
    output: build/apk/*.apk # (2)!
    srclibs: # (3)!
      - flutter@stable
      - python-build@main
      - dart-bridge@main
      - cpython-android-source-deps@5521f2c16ee87dd7f9d081421351f675fac2ee45 # (4)!
    build:
      - abi=arm64-v8a # (5)!
      - python3 -m venv .tools
      - .tools/bin/pip install uv
      - .tools/bin/uv export --frozen --only-group dev -o .tools/requirements.txt # (6)!
      - .tools/bin/pip install -r .tools/requirements.txt
      - versions=$(.tools/bin/flet --version --json) # (7)!
      - git -C $$flutter$$ checkout -f $(echo "$versions" | jq -r .flutter)
      - git -C $$python-build$$ checkout -f $(echo "$versions" | jq -r .python_build)
      - manifest=$$python-build$$/manifest.json
      - python=$(jq -r '.pythons[.default_python_version].full_version' $manifest) # (8)!
      - git -C $$dart-bridge$$ checkout -f v$(jq -r .dart_bridge_version $manifest)
      - NDK_HOME=$$NDK$$ DEPS_SRC=$$cpython-android-source-deps$$ $$python-build$$/android/build-from-source.sh
        $python $abi # (9)!
      - NDK_HOME=$$NDK$$ $$dart-bridge$$/android/build.sh $$python-build$$/android/install/android/$abi/python-$python
        $abi $$dart-bridge$$/dist # (10)!
      - export SERIOUS_PYTHON_BUILD_DIST=$$python-build$$/android/dist # (11)!
      - export SERIOUS_PYTHON_DART_BRIDGE_DIST=$$dart-bridge$$/dist
      - export SERIOUS_PYTHON_HOST_PYTHON=$$python-build$$/android/build/hostpython-$python/bin/python
      - export SERIOUS_PYTHON_MOBILE_INDEX_URL=
      - export FLET_PYTHON_BUILD_MANIFEST=$manifest
      - export MSGPACK_PUREPYTHON=1 # (12)!
      - export PUB_CACHE=$(pwd)/.pub-cache
      - export PATH=$$flutter$$/bin:$PATH
      - export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
      - export ANDROID_NDK_ROOT=$$NDK$$
      - flutter config --no-analytics
      - .tools/bin/flet build apk --yes --no-rich-output --arch $abi --source-packages
        msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$ # (13)!
    ndk: r28c
```

1. [`sudo`](https://f-droid.org/docs/Build_Metadata_Reference/#build_sudo) runs as root before the build. It installs the Debian packages that building CPython needs, and `jq`, which reads the versions below from JSON.
2. [`output`](https://f-droid.org/docs/Build_Metadata_Reference/#build_output) is the APK that F-Droid collects after the build. `build/apk/*.apk` matches the one APK that `flet build apk` writes to its default output directory, whatever your app's artifact name is. If you pass `--output` to `flet build`, change this path to match.
3. [`srclibs`](https://f-droid.org/docs/Build_Metadata_Reference/#build_srclibs) are git repositories that F-Droid clones next to your app. F-Droid requires a branch, tag or commit after `@`, but for the first three it's only a starting point: the build checks out the versions your `flet-cli` expects. See [Source libraries](#source-libraries).
4. CPython's build scripts for the libraries it links against. Any recent commit works.
5. The [ABI](https://developer.android.com/ndk/guides/abis) to build for: `arm64-v8a` runs on nearly all Android phones sold in recent years. See [Choosing ABIs](#choosing-abis).
6. Installs the build tools locked in your app's `uv.lock`, the `dev` dependency group with `flet-cli`, into `.tools`, a virtual environment that uses Debian's Python and that `flet build` leaves out of the app. Only the tools, without your app's own packages, so this works whatever Python version your app's `requires-python` asks for. The `flet-cli` version decides every other version in the build.
7. The Flutter version and the python-build release that this `flet-cli` builds with. The next lines check out those versions of the source libraries.
8. The full version of the default Python, such as `3.14.11`, from the python-build release's `manifest.json`. If your app pins another Python version, such as with `requires-python = "==3.12.*"`, replace `.default_python_version` with `"3.12"`.
9. Compiles CPython for Android from source, together with the libraries it links against (OpenSSL, SQLite, libffi, bzip2, xz and zstd), and a Python for the build machine, which `flet build` uses to install your app's packages. This is the slowest step: count on 20 minutes or more per ABI.
10. Compiles dart-bridge, the library that connects that Python to Flutter.
11. This and the next exports point `flet build` at the builds above. See [Build steps](#build-steps).
12. Together with [`--source-packages msgpack`](../index.md#source-packages), installs `msgpack` without its C extension. See [Build steps](#build-steps).
13. [`--yes`](../../cli/flet-build.md#--yes) answers yes to `flet build`'s questions, such as whether to install missing Android SDK packages, and [`--no-rich-output`](../../cli/flet-build.md#--no-rich-output) writes plain text to F-Droid's build log. [`--arch`](../index.md#target-architecture) builds only for the ABI that Python was built for above. F-Droid replaces `$$VERCODE$$` and `$$VERSION$$` with the build entry's `versionCode` and `versionName`, which [`--build-number`](../index.md#build-number) and [`--build-version`](../index.md#build-version) give the APK, and checks that the APK has the same ones.

Your app's repository needs a `uv.lock` that includes `flet-cli`. `flet create` lists
`flet-cli` in the `dev` dependency group of `pyproject.toml`, and `uv lock` writes
the lock file. Commit it, and the build uses the same `flet-cli` version as you do.
When you upgrade Flet, the lock file changes, and the next build uses the matching
Flutter, Python and dart-bridge versions without changes to the recipe.

The lock file sets the versions of the build tools only. `flet build` installs the
packages that go into the APK from the dependencies in your `pyproject.toml`, at the
newest versions that match them when F-Droid builds your app, which can be days
after you tag a release. `flet` and its extensions get the `flet-cli` version. Pin
your other dependencies with `==`, such as `requests==2.32.3`, so that the APK has
the versions you tested.

**Without `uv.lock`:** Replace the three lines that install uv and the tools with
`.tools/bin/pip install flet-cli==1.2.0`, using your app's Flet version. The other
versions still follow from the `flet-cli` version. Each Flet upgrade then needs a merge request to fdroiddata
that changes this version, because F-Droid's update bot copies build entries as
they are.

### Source libraries

`srclibs` are git repositories that F-Droid clones next to your app, at the branch,
tag or commit given after `@`. Each needs a file in fdroiddata's `srclibs` directory,
named after it, for example `srclibs/python-build.yml`:

```yaml
RepoType: git
Repo: https://github.com/flet-dev/python-build.git
```

| Name | Repository |
|---|---|
| `flutter` | `https://github.com/flutter/flutter.git` |
| `python-build` | `https://github.com/flet-dev/python-build.git` |
| `dart-bridge` | `https://github.com/flet-dev/dart-bridge.git` |
| `cpython-android-source-deps` | `https://github.com/beeware/cpython-android-source-deps.git` |

fdroiddata has a `flutter` srclib. If it doesn't have the other three yet, add their
files in the merge request that adds your app.

For `flutter`, python-build and dart-bridge, the branch after `@` is only a starting
point. Before using them, the build checks out the versions your `flet-cli` expects,
the way fdroiddata's
[Flutter template](https://gitlab.com/fdroid/fdroiddata/-/blob/master/templates/build-flutter.yml)
checks out the Flutter version of a Flutter app, so these entries stay the same when
you upgrade Flet. Nothing changes the version of `cpython-android-source-deps` later,
so it has a fixed commit.

A build step may not fetch source code itself, such as with `git clone`: `fdroid lint`
rejects it, and every repository the build uses must be a srclib.

### Build steps

The exports point `flet build` at the builds from source:

| Variable | Replaces |
|---|---|
| `SERIOUS_PYTHON_BUILD_DIST` | the Python runtime from python-build's GitHub releases |
| `SERIOUS_PYTHON_DART_BRIDGE_DIST` | the library from dart-bridge's GitHub releases |
| `SERIOUS_PYTHON_HOST_PYTHON` | the build machine's Python from python-build-standalone |
| `SERIOUS_PYTHON_MOBILE_INDEX_URL` (empty) | Flet's package index, `pypi.flet.dev`; packages come from PyPI only |
| `FLET_PYTHON_BUILD_MANIFEST` | the list of Python versions from python-build's GitHub releases |

`--source-packages msgpack` lets pip build `msgpack` from its source distribution,
and `MSGPACK_PUREPYTHON=1` builds it without its C extension. Only F-Droid builds
need this: a normal `flet build apk` installs a prebuilt `msgpack` from Flet's
package index, so keep `msgpack` out of the `source_packages` setting in your
`pyproject.toml`. `--source-packages` replaces that setting, though, so if your
`pyproject.toml` lists packages there, repeat them after `msgpack`. Add any other
pure-Python package that PyPI has only as a source distribution the same way.

### Choosing ABIs

Android phones have different CPUs, and native code, such as Python, is compiled
separately for each CPU family, or [ABI](https://developer.android.com/ndk/guides/abis).
A normal `flet build apk` downloads Flet's prebuilt Python for all three
[supported ABIs](index.md#supported-target-architectures) and puts them in one
APK. In an F-Droid build, Python is compiled from source before `flet build` runs,
once for each ABI. `flet build` needs a Python build for every ABI it targets, so the
recipe passes the ABIs it built to `--arch`. Without `--arch`, `flet build` would
look for all three.

Each ABI adds about 20 minutes to the build and about 50 MB to the APK.
`arm64-v8a` runs on nearly all phones sold in recent years, so the recipe builds only
that one. To also support older 32-bit phones (`armeabi-v7a`) and Chromebooks and
emulators (`x86_64`), choose one of two ways:

| | One APK per ABI | One APK for all ABIs |
|---|---|---|
| Build entries per version | three, one per ABI | one |
| Build time | about 30 minutes per entry | about 70 minutes |
| What users download | one ABI, about 55 MB | all three ABIs, about 150 MB |
| Version codes | one per ABI | one |

:::note[Leave `--split-per-abi` off]
In an F-Droid recipe, don't use [`--split-per-abi`](index.md#split-apk-per-abi) or
`split_per_abi` in `pyproject.toml`, whichever way you choose. Flutter then gives
each APK
[its own version code](https://developer.android.com/build/configure-apk-splits#configure-APK-versions),
1000 × n + the [build number](../index.md#build-number), where n is 1 for
`armeabi-v7a`, 2 for `arm64-v8a` and 4 for `x86_64`. The APK's version code no
longer matches the build entry's
[`versionCode`](https://f-droid.org/docs/Build_Metadata_Reference/#builds), and
F-Droid fails the build. [`--arch`](../index.md#target-architecture) already limits the
APK to the ABIs you built.
:::

#### One APK per ABI

Add a build entry for each ABI: a copy of the entry above with another `abi=` and
its own `versionCode`. fdroiddata's Flutter template does the same. F-Droid offers each device the APK with the highest `versionCode` that the
device can run, so give 64-bit ABIs higher version codes than 32-bit ones. For
example, append a digit to your app's version code: 1 for `armeabi-v7a`, 2 for
`x86_64` and 3 for `arm64-v8a`.
[`VercodeOperation`](https://f-droid.org/docs/Build_Metadata_Reference/#vercodeoperation) tells F-Droid's update checker how to
compute each one.

<details>
<summary>Recipe for three ABIs, one APK each</summary>

```yaml
Builds:
  - versionName: 1.0.0
    versionCode: 11
    commit: v1.0.0
    sudo:
      - apt-get update
      - apt-get install -y python3-venv jq build-essential pkg-config zlib1g-dev libssl-dev
        libffi-dev libbz2-dev liblzma-dev libsqlite3-dev libzstd-dev uuid-dev wget
        zip
    output: build/apk/*.apk
    srclibs:
      - flutter@stable
      - python-build@main
      - dart-bridge@main
      - cpython-android-source-deps@5521f2c16ee87dd7f9d081421351f675fac2ee45
    build:
      - abi=armeabi-v7a
      - python3 -m venv .tools
      - .tools/bin/pip install uv
      - .tools/bin/uv export --frozen --only-group dev -o .tools/requirements.txt
      - .tools/bin/pip install -r .tools/requirements.txt
      - versions=$(.tools/bin/flet --version --json)
      - git -C $$flutter$$ checkout -f $(echo "$versions" | jq -r .flutter)
      - git -C $$python-build$$ checkout -f $(echo "$versions" | jq -r .python_build)
      - manifest=$$python-build$$/manifest.json
      - python=$(jq -r '.pythons[.default_python_version].full_version' $manifest)
      - git -C $$dart-bridge$$ checkout -f v$(jq -r .dart_bridge_version $manifest)
      - NDK_HOME=$$NDK$$ DEPS_SRC=$$cpython-android-source-deps$$ $$python-build$$/android/build-from-source.sh
        $python $abi
      - NDK_HOME=$$NDK$$ $$dart-bridge$$/android/build.sh $$python-build$$/android/install/android/$abi/python-$python
        $abi $$dart-bridge$$/dist
      - export SERIOUS_PYTHON_BUILD_DIST=$$python-build$$/android/dist
      - export SERIOUS_PYTHON_DART_BRIDGE_DIST=$$dart-bridge$$/dist
      - export SERIOUS_PYTHON_HOST_PYTHON=$$python-build$$/android/build/hostpython-$python/bin/python
      - export SERIOUS_PYTHON_MOBILE_INDEX_URL=
      - export FLET_PYTHON_BUILD_MANIFEST=$manifest
      - export MSGPACK_PUREPYTHON=1
      - export PUB_CACHE=$(pwd)/.pub-cache
      - export PATH=$$flutter$$/bin:$PATH
      - export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
      - export ANDROID_NDK_ROOT=$$NDK$$
      - flutter config --no-analytics
      - .tools/bin/flet build apk --yes --no-rich-output --arch $abi --source-packages
        msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$
    ndk: r28c

  - versionName: 1.0.0
    versionCode: 12
    commit: v1.0.0
    sudo:
      - apt-get update
      - apt-get install -y python3-venv jq build-essential pkg-config zlib1g-dev libssl-dev
        libffi-dev libbz2-dev liblzma-dev libsqlite3-dev libzstd-dev uuid-dev wget
        zip
    output: build/apk/*.apk
    srclibs:
      - flutter@stable
      - python-build@main
      - dart-bridge@main
      - cpython-android-source-deps@5521f2c16ee87dd7f9d081421351f675fac2ee45
    build:
      - abi=x86_64
      - python3 -m venv .tools
      - .tools/bin/pip install uv
      - .tools/bin/uv export --frozen --only-group dev -o .tools/requirements.txt
      - .tools/bin/pip install -r .tools/requirements.txt
      - versions=$(.tools/bin/flet --version --json)
      - git -C $$flutter$$ checkout -f $(echo "$versions" | jq -r .flutter)
      - git -C $$python-build$$ checkout -f $(echo "$versions" | jq -r .python_build)
      - manifest=$$python-build$$/manifest.json
      - python=$(jq -r '.pythons[.default_python_version].full_version' $manifest)
      - git -C $$dart-bridge$$ checkout -f v$(jq -r .dart_bridge_version $manifest)
      - NDK_HOME=$$NDK$$ DEPS_SRC=$$cpython-android-source-deps$$ $$python-build$$/android/build-from-source.sh
        $python $abi
      - NDK_HOME=$$NDK$$ $$dart-bridge$$/android/build.sh $$python-build$$/android/install/android/$abi/python-$python
        $abi $$dart-bridge$$/dist
      - export SERIOUS_PYTHON_BUILD_DIST=$$python-build$$/android/dist
      - export SERIOUS_PYTHON_DART_BRIDGE_DIST=$$dart-bridge$$/dist
      - export SERIOUS_PYTHON_HOST_PYTHON=$$python-build$$/android/build/hostpython-$python/bin/python
      - export SERIOUS_PYTHON_MOBILE_INDEX_URL=
      - export FLET_PYTHON_BUILD_MANIFEST=$manifest
      - export MSGPACK_PUREPYTHON=1
      - export PUB_CACHE=$(pwd)/.pub-cache
      - export PATH=$$flutter$$/bin:$PATH
      - export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
      - export ANDROID_NDK_ROOT=$$NDK$$
      - flutter config --no-analytics
      - .tools/bin/flet build apk --yes --no-rich-output --arch $abi --source-packages
        msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$
    ndk: r28c

  - versionName: 1.0.0
    versionCode: 13
    commit: v1.0.0
    sudo:
      - apt-get update
      - apt-get install -y python3-venv jq build-essential pkg-config zlib1g-dev libssl-dev
        libffi-dev libbz2-dev liblzma-dev libsqlite3-dev libzstd-dev uuid-dev wget
        zip
    output: build/apk/*.apk
    srclibs:
      - flutter@stable
      - python-build@main
      - dart-bridge@main
      - cpython-android-source-deps@5521f2c16ee87dd7f9d081421351f675fac2ee45
    build:
      - abi=arm64-v8a
      - python3 -m venv .tools
      - .tools/bin/pip install uv
      - .tools/bin/uv export --frozen --only-group dev -o .tools/requirements.txt
      - .tools/bin/pip install -r .tools/requirements.txt
      - versions=$(.tools/bin/flet --version --json)
      - git -C $$flutter$$ checkout -f $(echo "$versions" | jq -r .flutter)
      - git -C $$python-build$$ checkout -f $(echo "$versions" | jq -r .python_build)
      - manifest=$$python-build$$/manifest.json
      - python=$(jq -r '.pythons[.default_python_version].full_version' $manifest)
      - git -C $$dart-bridge$$ checkout -f v$(jq -r .dart_bridge_version $manifest)
      - NDK_HOME=$$NDK$$ DEPS_SRC=$$cpython-android-source-deps$$ $$python-build$$/android/build-from-source.sh
        $python $abi
      - NDK_HOME=$$NDK$$ $$dart-bridge$$/android/build.sh $$python-build$$/android/install/android/$abi/python-$python
        $abi $$dart-bridge$$/dist
      - export SERIOUS_PYTHON_BUILD_DIST=$$python-build$$/android/dist
      - export SERIOUS_PYTHON_DART_BRIDGE_DIST=$$dart-bridge$$/dist
      - export SERIOUS_PYTHON_HOST_PYTHON=$$python-build$$/android/build/hostpython-$python/bin/python
      - export SERIOUS_PYTHON_MOBILE_INDEX_URL=
      - export FLET_PYTHON_BUILD_MANIFEST=$manifest
      - export MSGPACK_PUREPYTHON=1
      - export PUB_CACHE=$(pwd)/.pub-cache
      - export PATH=$$flutter$$/bin:$PATH
      - export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
      - export ANDROID_NDK_ROOT=$$NDK$$
      - flutter config --no-analytics
      - .tools/bin/flet build apk --yes --no-rich-output --arch $abi --source-packages
        msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$
    ndk: r28c
```

</details>

#### One APK for all ABIs

Build Python and dart-bridge once for each ABI in a loop, and pass every ABI to
`--arch`. F-Droid stops a build after 2 hours by default. If your build gets close,
raise the limit with the build entry's
[`timeout`](https://f-droid.org/docs/Build_Metadata_Reference/#build_timeout), in seconds.

<details>
<summary>Recipe for three ABIs in one APK</summary>

```yaml
Builds:
  - versionName: 1.0.0
    versionCode: 1
    commit: v1.0.0
    sudo:
      - apt-get update
      - apt-get install -y python3-venv jq build-essential pkg-config zlib1g-dev libssl-dev
        libffi-dev libbz2-dev liblzma-dev libsqlite3-dev libzstd-dev uuid-dev wget
        zip
    output: build/apk/*.apk
    srclibs:
      - flutter@stable
      - python-build@main
      - dart-bridge@main
      - cpython-android-source-deps@5521f2c16ee87dd7f9d081421351f675fac2ee45
    build:
      - abis="arm64-v8a armeabi-v7a x86_64"
      - python3 -m venv .tools
      - .tools/bin/pip install uv
      - .tools/bin/uv export --frozen --only-group dev -o .tools/requirements.txt
      - .tools/bin/pip install -r .tools/requirements.txt
      - versions=$(.tools/bin/flet --version --json)
      - git -C $$flutter$$ checkout -f $(echo "$versions" | jq -r .flutter)
      - git -C $$python-build$$ checkout -f $(echo "$versions" | jq -r .python_build)
      - manifest=$$python-build$$/manifest.json
      - python=$(jq -r '.pythons[.default_python_version].full_version' $manifest)
      - git -C $$dart-bridge$$ checkout -f v$(jq -r .dart_bridge_version $manifest)
      - for abi in $abis; do NDK_HOME=$$NDK$$ DEPS_SRC=$$cpython-android-source-deps$$
        $$python-build$$/android/build-from-source.sh $python $abi && NDK_HOME=$$NDK$$
        $$dart-bridge$$/android/build.sh $$python-build$$/android/install/android/$abi/python-$python
        $abi $$dart-bridge$$/dist || exit 1; done
      - export SERIOUS_PYTHON_BUILD_DIST=$$python-build$$/android/dist
      - export SERIOUS_PYTHON_DART_BRIDGE_DIST=$$dart-bridge$$/dist
      - export SERIOUS_PYTHON_HOST_PYTHON=$$python-build$$/android/build/hostpython-$python/bin/python
      - export SERIOUS_PYTHON_MOBILE_INDEX_URL=
      - export FLET_PYTHON_BUILD_MANIFEST=$manifest
      - export MSGPACK_PUREPYTHON=1
      - export PUB_CACHE=$(pwd)/.pub-cache
      - export PATH=$$flutter$$/bin:$PATH
      - export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
      - export ANDROID_NDK_ROOT=$$NDK$$
      - flutter config --no-analytics
      - .tools/bin/flet build apk --yes --no-rich-output --arch $abis --source-packages
        msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$
    ndk: r28c
```

</details>

## Testing the recipe

Run the recipe with F-Droid's own tools before you submit it. fdroiddata's
[contributing guide](https://gitlab.com/fdroid/fdroiddata/-/blob/master/CONTRIBUTING.md)
explains how to build an app locally with `fdroid build` and how to open the merge
request.

fdroiddata's CI runs `fdroid lint` and `fdroid rewritemeta` on your recipe.
`rewritemeta` rewrites a recipe in F-Droid's own format: it removes comments and
wraps long lines at its own width. CI fails when it would change your file, so run
`fdroid rewritemeta com.example.myapp` before you commit, and commit its result.
Use the fdroidserver version that CI uses, from its git repository, because the
format can change between versions.

## Releasing updates

You don't open a merge request for each new version of your app. F-Droid's update
bot checks your repository several times a day. When it finds a new version, it adds
a build entry for it to fdroiddata: a copy of your last one, with the new version
and commit. Then F-Droid builds and publishes it. These fields at the end of the
recipe set this up:

```yaml
AutoUpdateMode: Version # (1)!
UpdateCheckMode: Tags # (2)!
UpdateCheckData: pyproject.toml|(?m)^build_number\s*=\s*(\d+)|.|(?m)^version\s*=\s*"(.+)" # (3)!
CurrentVersion: 1.0.0 # (4)!
CurrentVersionCode: 1
```

1. [`AutoUpdateMode`](https://f-droid.org/docs/Build_Metadata_Reference/#autoupdatemode): adds a build entry for each new version, built from its tag.
2. [`UpdateCheckMode`](https://f-droid.org/docs/Build_Metadata_Reference/#updatecheckmode): looks for new versions in your repository's git tags.
3. [`UpdateCheckData`](https://f-droid.org/docs/Build_Metadata_Reference/#updatecheckdata): reads each tag's version code from `build_number` under `[tool.flet]` in `pyproject.toml`, and its version name from `version` under `[project]`, the settings `flet build` reads for the [build number](../index.md#build-number) and the [build version](../index.md#build-version). `(?m)` lets `^` match at the start of any line.
4. [`CurrentVersion`](https://f-droid.org/docs/Build_Metadata_Reference/#currentversion) and `CurrentVersionCode`: the version F-Droid recommends. The bot updates them.

With one build entry per ABI, add the [`VercodeOperation`](https://f-droid.org/docs/Build_Metadata_Reference/#vercodeoperation)
list too, one line per ABI, so that the bot adds one build entry for each ABI and
computes its version code from `build_number`. Set `CurrentVersionCode` to the
highest version code of your build entries, `13` in the recipe for three ABIs,
because `fdroid lint` rejects a `CurrentVersionCode` lower than the lowest one.
The bot then sets it to the highest version code of each new version:

```yaml
CurrentVersionCode: 13
VercodeOperation:
  - '%c * 10 + 1'
  - '%c * 10 + 2'
  - '%c * 10 + 3'
```

To release a version:

1. Raise `version` under `[project]` and `build_number` under `[tool.flet]` in
   your `pyproject.toml`. If you upgraded Flet, update `uv.lock` too, with `uv lock`.
2. Commit, and tag the commit with the version, such as `v1.1.0`.
3. Push the commit and the tag.

The bot needs `build_number` in `pyproject.toml`, so add it if your app passes
`--build-number` to `flet build` instead. Each version needs a higher number than
the last, because F-Droid, like Android, orders versions by version code.

If a new version doesn't appear in F-Droid, its build
[may have failed](https://f-droid.org/docs/FAQ_-_App_Developers/#ive-published-a-new-release-why-is-it-not-in-the-repository).
[F-Droid Monitor](https://monitor.f-droid.org/builds) shows the builds that are
running and the logs of the last build cycle. A failed build doesn't remove the
versions already published: users keep getting the last one. Fix the cause, then
release a new version, or open a merge request that fixes the build entry.
