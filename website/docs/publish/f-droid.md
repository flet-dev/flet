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

- **Free software only.** The app and every library in it must have a free software
  license. Nobody can check what a proprietary library does with its users' data,
  so the policy forbids Google Play Services, Firebase, Crashlytics and advertising
  SDKs by name, and F-Droid's scanner rejects builds that contain them.
- **Built from source.** F-Droid compiles the app from its public source code, so
  that anyone can check that the APK matches that code. A prebuilt binary could
  contain anything, whatever its source code says, so a build may use prebuilt
  binaries only from a few trusted sources: Debian packages, trusted Maven
  repositories such as Maven Central and Google's, the Android and Flutter SDKs, and
  [PyPI](https://pypi.org).

## What this means for a Flet app

**Flet's own binaries.** By default, [`flet build apk`](android.md) downloads
several prebuilt binaries from Flet's GitHub releases and package index: the Python
runtime for Android, the library that connects Python to Flutter, a Python for the
build machine, and Android builds of Python packages. None of these are trusted
sources, so an F-Droid recipe builds each of them from source first and tells
`flet build` to use those builds instead, as described in
[Build recipe](#build-recipe).

**Python version.** The script that builds Python from source supports Python 3.13
and later, so your app must use one of those versions.

**Python dependencies.** A package with native code, such as NumPy or Pillow,
needs a build for Android. PyPI has none for most such packages, and Flet's own
package index, which has them, isn't a trusted source. In practice, your app's
dependencies must be pure Python. Flet's own `msgpack` dependency has a pure-Python
fallback, which the recipe selects.

**Extensions.** Most Flet extensions wrap Flutter plugins whose Android code is free
software, built from source or downloaded from Maven Central and Google's Maven
repository. These extensions break one of the rules, so an app that uses them can't
be published on F-Droid:

| Extension | Why F-Droid rejects it |
|---|---|
| [`flet-ads`](../controls/ads/index.md) | Uses Google's Mobile Ads SDK and its consent SDK, which are proprietary. |
| [`flet-geolocator`](../services/geolocator/index.md) | The Android code of the `geolocator` plugin uses Google Play Services for location, which is proprietary. |
| [`flet-video`](../controls/video/index.md) | The `media_kit` plugin downloads prebuilt libmpv libraries from GitHub while the app builds. |
| [`flet-rive`](../controls/rive/index.md) | The `rive_native` plugin comes with prebuilt native libraries. |

## Build recipe

An F-Droid recipe is a YAML file named after your app's package name, such as
`metadata/com.example.myapp.yml`, in your fork of fdroiddata. F-Droid's
[build metadata reference](https://f-droid.org/docs/Build_Metadata_Reference/)
describes every field. A Flet app needs these entries under `Builds`:

```yaml
Builds:
  - versionName: 1.0.0
    versionCode: 1
    commit: v1.0.0
    sudo:
      - apt-get update
      - apt-get install -y python3-venv build-essential pkg-config zlib1g-dev libssl-dev
        libffi-dev libbz2-dev liblzma-dev libsqlite3-dev libzstd-dev uuid-dev wget zip
    output: build/apk/*.apk
    srclibs:
      - flutter@3.50.2
      - pybuild@20261027
      - dartbridge@v1.11.0
      - pydeps@5521f2c16ee87dd7f9d081421351f675fac2ee45
    prebuild:
      - $$flutter$$/bin/flutter config --no-analytics
    build:
      - NDK_HOME=$$NDK$$ DEPS_SRC=$$pydeps$$ $$pybuild$$/android/build-from-source.sh
        3.14.10 arm64-v8a
      - NDK_HOME=$$NDK$$ $$dartbridge$$/android/build.sh $$pybuild$$/android/install/android/arm64-v8a/python-3.14.10
        arm64-v8a $$dartbridge$$/dist
      - export SERIOUS_PYTHON_BUILD_DIST=$$pybuild$$/android/dist
      - export SERIOUS_PYTHON_DART_BRIDGE_DIST=$$dartbridge$$/dist
      - export SERIOUS_PYTHON_HOST_PYTHON=$$pybuild$$/android/build/hostpython-3.14.10/bin/python
      - export SERIOUS_PYTHON_MOBILE_INDEX_URL=
      - export FLET_PYTHON_BUILD_MANIFEST=$$pybuild$$/manifest.json
      - export MSGPACK_PUREPYTHON=1
      - export PUB_CACHE=$(pwd)/.pub-cache
      - export PATH=$$flutter$$/bin:$PATH
      - export JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
      - export ANDROID_NDK_ROOT=$$NDK$$
      - python3 -m venv .venv
      - .venv/bin/pip install flet-cli==1.2.0
      - .venv/bin/flet build apk --yes --no-rich-output --arch arm64-v8a --source-packages
        msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$
    ndk: r28c
```

`output` is the APK that F-Droid collects after the build. It can be a pattern:
`build/apk/*.apk` matches the one APK that `flet build apk` writes to its default
output directory, whatever your app's artifact name is. If you pass `--output` to
`flet build`, change this path to match.

The recipe builds for `arm64-v8a`, the ABI of nearly all current Android phones.
Other ABIs are covered [below](#other-abis).

### Source libraries

`srclibs` are git repositories that F-Droid clones next to your app, at the tag or
commit given after `@`. Each needs a file in fdroiddata's `srclibs` directory, for
example `srclibs/pybuild.yml`:

```yaml
RepoType: git
Repo: https://github.com/flet-dev/python-build.git
```

| Name | Repository | Version to use |
|---|---|---|
| `flutter` | `https://github.com/flutter/flutter.git` | the Flutter version that `flet --version` prints for the `flet-cli` version the recipe installs |
| `pybuild` | `https://github.com/flet-dev/python-build.git` | `python_build_release_date` in serious_python's `android/python_versions.properties` |
| `dartbridge` | `https://github.com/flet-dev/dart-bridge.git` | `v` + `dart_bridge_version` from the same file |
| `pydeps` | `https://github.com/beeware/cpython-android-source-deps.git` | a recent commit; it builds the libraries CPython needs |

fdroiddata already has a `flutter` srclib, so you don't add that one.
`python_versions.properties` is in the serious_python version that your Flet
release's `flet build` template depends on. The same file gives the full Python
version (`3.14.full_version`) to pass to `build-from-source.sh`.

### Build steps

`sudo` installs the Debian packages that building CPython needs.

`build-from-source.sh` compiles CPython for Android, together with the libraries it
links against (OpenSSL, SQLite, libffi, bzip2, xz and zstd), from their source
code. It also builds a Python for the build machine, which `flet build` uses to
install your app's packages. This is the slowest step: count on 20 minutes or more
per ABI. `android/build.sh` in dart-bridge then compiles the library that connects that
Python to Flutter.

The exports point `flet build` at those builds:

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

F-Droid checks that the APK's version code and name match the build entry's
`versionCode` and `versionName`. In build commands it replaces `$$VERCODE$$` and
`$$VERSION$$` with those values, so `--build-number $$VERCODE$$` and
`--build-version $$VERSION$$` give the APK the same ones.

### Other ABIs

There are two ways to support more ABIs, such as `armeabi-v7a` for older 32-bit
phones and `x86_64` for Chromebooks and emulators.

**One APK per ABI.** Add a build entry for each ABI. Each entry is the recipe above
with that ABI in both scripts, in the paths that contain it and in `--arch`, and
with its own `versionCode`. F-Droid offers each device the APK with the highest
`versionCode` that the device can run, so give 64-bit ABIs higher version codes
than 32-bit ones. For example, append a digit to your app's version code: 1 for
`armeabi-v7a`, 2 for `x86_64` and 3 for `arm64-v8a`. F-Droid's `VercodeOperation`
field tells its update checker how to compute each one. Users download only the ABI
their device needs.

**One APK for all ABIs.** Run both scripts once for each ABI, and list every ABI in
`--arch`:

```yaml
      - for abi in arm64-v8a armeabi-v7a x86_64; do
          NDK_HOME=$$NDK$$ DEPS_SRC=$$pydeps$$ $$pybuild$$/android/build-from-source.sh 3.14.10 $abi &&
          NDK_HOME=$$NDK$$ $$dartbridge$$/android/build.sh $$pybuild$$/android/install/android/$abi/python-3.14.10 $abi $$dartbridge$$/dist
          || exit 1; done
      # ...the exports and the venv as above...
      - .venv/bin/flet build apk --yes --no-rich-output --arch arm64-v8a armeabi-v7a x86_64
        --source-packages msgpack --build-number $$VERCODE$$ --build-version $$VERSION$$
```

Each ABI adds about 20 minutes to the build and its own copy of Python to the APK,
so this APK is about twice as large with two ABIs.

## Testing the recipe

Run the recipe with F-Droid's own tools before you submit it. fdroiddata's
[contributing guide](https://gitlab.com/fdroid/fdroiddata/-/blob/master/CONTRIBUTING.md)
explains how to build an app locally with `fdroid build` and how to open the merge
request.
