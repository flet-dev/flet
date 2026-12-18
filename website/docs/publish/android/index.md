---
title: "Packaging app for Android"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';
import AndroidCompileOptionsDefaults from '@site/.crocodocs/android-compile-options-defaults.mdx';
import AndroidCompileOptionsExample from '@site/.crocodocs/android-compile-options-example.mdx';

Instructions for packaging a Flet app into an
Android APK and Android App Bundle (AAB).

:::tip[Build in Flet Studio]
Don't want to set up the Android SDK? [Flet Studio](../../studio/publishing/android.md)
builds APKs and app bundles in the cloud and publishes them to Google Play.
:::

:::tip[Info]
This guide provides detailed Android-specific information.
Complementary and more general information is available [here](../index.md).
:::

## Prerequisites

### Android SDK

The build process requires both **Java** (JDK 21) and the **Android SDK**.

If either component is missing or an incompatible version is detected, the required tools will be
**automatically installed** during the first run of the [`flet build`](../../cli/flet-build.md) command.

- The JDK is installed in `$HOME/java/<version>` (for example, `21.0.13.1+2`).
- If [**Android Studio**](https://developer.android.com/studio) is installed, Flet CLI will use its SDK:
    - macOS: `~/Library/Android/sdk`
    - Windows: `%LOCALAPPDATA%\Android\Sdk`
    - Linux: `~/Android/Sdk`
- Otherwise, a standalone Android SDK is installed in:
    - macOS/Linux: `~/Android/sdk`
    - Windows: `%USERPROFILE%\Android\sdk`

`ANDROID_HOME` and `ANDROID_SDK_ROOT` are also respected if set.

### Android wheels for binary Python packages

Binary Python packages (in contrast to "pure" Python packages written in Python only)
are packages that are partially written in C, Rust, or other languages producing native code.
Example packages are `numpy`, `cryptography`, or `pydantic-core`.

Make sure all non-pure (binary) packages used in your Flet app have
[pre-built wheels for Android](../../reference/binary-packages-android-ios.md).

## `flet build apk`

:::note[Note]
This command can be run on a **macOS**, **Linux**, or **Windows**.
:::

Builds a **release** Android APK.

Release builds are optimized for production, meaning they **don’t support debugging**
and are intended for publishing to app stores such as Google Play.

For Play Store deployment, it’s recommended to:

- Use an [**Android App Bundle (AAB)**](#flet-build-aab) for more efficient delivery and smaller install size
- Or [**split the APK by ABI**](#split-apk-per-abi) to reduce the APK size

:::tip[APK looks large?]
If the generated `.apk` file seems surprisingly big, that's expected — see
[Native library packaging](#native-library-packaging-modern-vs-legacy) for why, and when
legacy packaging produces a smaller file for side-loading.
:::

### Split APK per ABI

Android devices use different CPUs, so APKs can target different
[Application Binary Interfaces (ABIs)](https://developer.android.com/ndk/guides/abis).

By default, Flet builds a single "fat" APK that contains
native binaries for all supported ABIs. This maximizes
device compatibility but increases APK size.

Enabling ABI splits produces one APK per ABI, which reduces file size but
requires distributing the correct APK for each device.

#### Supported target architectures

The following target architectures are supported, for every
[bundled Python version](../index.md#choosing-a-python-version):

- [`arm64-v8a`](https://developer.android.com/ndk/guides/abis#arm64-v8a) (64-bit)
- [`x86_64`](https://developer.android.com/ndk/guides/abis#x86-64) (64-bit)
- [`armeabi-v7a`](https://developer.android.com/ndk/guides/abis#v7a) (32-bit)

The 32-bit `x86` ABI is not supported — specifying it fails the build since Flet 0.86.0
(see the [migration guide](../../updates/breaking-changes/v0-86-0/android-x86-arch-removed.md)).

:::note
Flet bundles [its own CPython builds](https://github.com/flet-dev/python-build) for
Android, published for all three ABIs on every supported Python version — including
32-bit `armeabi-v7a`, which upstream CPython dropped in 3.13
([PEP 738](https://peps.python.org/pep-0738/)). By default, an app is built for all
supported architectures.
:::

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--split-per-abi`](../../cli/flet-build.md#--split-per-abi)
2. `[tool.flet.android].split_per_abi`
3. `false`

When enabled, one APK is produced per ABI — by default, one for each
architecture the bundled Python version supports (see above). These can be
customized by setting [`target architectures`](../index.md#target-architecture).

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --split-per-abi
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
split_per_abi = true
```
</TabItem>
</Tabs>
## `flet build aab`

:::note[Note]
This command can be run on a **macOS**, **Linux**, or **Windows**.
:::

Builds a **release** [Android App Bundle (AAB)](https://developer.android.com/guide/app-bundle) file.

Release builds are optimized for production, meaning they **don’t support debugging**
and are intended for publishing to app stores such as the [Google Play Store](https://play.google.com/store/).

It is recommended to use this AAB format (instead of [APK](#flet-build-apk)) for publishing to the
Google Play Store due to its optimized app size.

If you need to limit the ABIs included in the bundle, use
[`--arch`](../index.md#target-architecture) / `[tool.flet.android].target_arch`
while `split_per_abi` is `false`.

## Native library packaging (modern vs legacy)

Flet apps bundle a native Python runtime and native extension modules (`.so` files) for each
[ABI](#split-apk-per-abi). How those `.so` files are stored in the APK — and whether they are
copied to disk when the app is installed — is controlled by Android's
[`useLegacyPackaging`](https://developer.android.com/build/releases/agp-4-2-0-release-notes#compress-native-libs-dsl)
setting (the `android:extractNativeLibs` manifest attribute).

### How each mode works

- **Modern packaging (default, `useLegacyPackaging = false`).** Native `.so` files are stored
  **uncompressed and page-aligned** inside the APK, and the OS maps them **directly from the
  installed APK** at runtime — no second copy of the native libraries on disk. Pure Python code
  ships in stored (uncompressed) zip assets; on first launch, the runtime copies the standard
  library and site-packages zips to app-private storage and imports from those copied zips. The
  application payload and explicitly extracted packages are unpacked there. Modern native-library
  packaging is the default since Flet re-designed Android packaging in v0.86.
- **Legacy packaging (opt-in, `useLegacyPackaging = true`).** Native `.so` files are stored
  **compressed** inside the APK, and the installer **extracts a second copy** to the app's
  `nativeLibraryDir` on install. The linker then loads the libraries from that extracted
  directory.

### "Why did my APK get bigger?"

A common surprise is that the raw `.apk` **file** looks larger with modern packaging — sometimes
roughly double. The contents are almost identical; the file is only bigger because the native
libraries are stored **uncompressed** (so they can be memory-mapped). Uncompressed libraries are
actually the recommended, more efficient choice for your users. From the Android Gradle Plugin
release notes:

> When you build your app, the plugin now sets `extractNativeLibs` to `"false"` by default. That
> is, your native libraries are page aligned and packaged uncompressed. While this results in a
> larger upload size, your users benefit from the following:
> - **Smaller app install size** because the platform can access the native libraries directly
>   from the installed APK, without creating a copy of the libraries.
> - **Smaller download size** because Play Store compression is typically better when you include
>   uncompressed native libraries in your APK or Android App Bundle.
>
> — [AGP 3.6.0 release notes](https://developer.android.com/build/releases/agp-3-6-0-release-notes#extractNativeLibs)

In other words: when you publish to Google Play, the store applies additional download
compression, which is typically more effective when native libraries are stored uncompressed.
Users therefore typically get a **smaller** download and a **smaller** install than they would
with legacy packaging — even though the uncompressed `.apk` you upload is larger. The raw file
size primarily matters when you hand the `.apk` to users directly (side-loading).

### Trade-offs

| Aspect | Modern (default) | Legacy (`--android-legacy-packaging`) |
|---|---|---|
| Raw `.apk` file size | Larger (uncompressed `.so`) | Smaller (compressed `.so`) |
| Play Store download size | **Typically smaller** | Typically larger |
| On-device install size | **Smaller** (no extra copy) | Larger (extracted 2nd copy) |
| App load / startup | Faster (mmap) | Slightly slower |

### When to use which

- **Publishing to Google Play** (recommended via [AAB](#flet-build-aab)): **keep the default
  (modern)**. Play serves an optimized, compressed download regardless of the upload size.
- **Distributing a raw `.apk` for side-loading** and you want the smallest file: use **legacy**
  packaging. Alternatively, compress the modern `.apk` before sharing it; recipients must unpack
  it before installation.

Legacy packaging can also be useful as a diagnostic fallback for packaging-related native-library
loading or installation failures. It is not a substitute for using
[16 KB-compatible native libraries](https://developer.android.com/guide/practices/page-sizes).

### Accessing a custom native library by file path

Serious Python exposes `ANDROID_NATIVE_LIBRARY_DIR` to the embedded Python process. Its value is
Android's app-specific native-library directory.

With modern packaging, the variable is still available, but the `.so` files are not extracted
into that directory; they remain inside the installed APK. Code that can load a packaged library
through Android's linker should use its name, for example `ctypes.CDLL("libxxx.so")`.

With legacy packaging, Android extracts every packaged `.so` for the device's ABI into
`ANDROID_NATIVE_LIBRARY_DIR`. This makes the option useful for code that requires a real
filesystem path to a library, including custom `ctypes` loaders or `ctypes.util.find_library`
patches:

```python
import ctypes
import os

native_library_dir = os.environ["ANDROID_NATIVE_LIBRARY_DIR"]
ctypes.CDLL(os.path.join(native_library_dir, "libxxx.so"))
```

The library must already be packaged under `lib/<abi>/` for the device's ABI, and all of its
native dependencies must also be available. Legacy packaging changes only how those libraries are
stored and loaded; it does not make an incompatible library usable.

### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-legacy-packaging`](../../cli/flet-build.md#--android-legacy-packaging) /
   `--no-android-legacy-packaging`
2. `[tool.flet.android].legacy_packaging`
3. `false` (modern packaging)

### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --android-legacy-packaging
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
legacy_packaging = true
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`android/app/build.gradle.kts`](../index.md#build-template), enabling the option adds
`useLegacyPackaging = true` to the native-library packaging block:

```kotlin
android {
    packaging {
        jniLibs {
            useLegacyPackaging = true
        }
    }
}
```

The Android Gradle Plugin translates this into `android:extractNativeLibs="true"` on the
`<application>` element of the merged `AndroidManifest.xml`.
</details>

## Signing an Android bundle

Android requires that all APKs be digitally signed with a certificate before they are installed
on a device or updated. When releasing using [Android App Bundles](#flet-build-aab), you need to sign your app bundle
with an upload key before uploading it to the Play Console, and Play App Signing takes care of the rest.
For apps distributing using APKs on the Play Store or on other stores, you must manually sign your APKs for upload.

For detailed information, see this [guide](https://developer.android.com/studio/publish/app-signing).

To publish on the Play Store, you need to sign your app with a digital certificate.

Android uses two signing keys: upload and app signing.

- Developers upload an `.aab` or `.apk` file signed with an upload key to the Play Store.
- The end-users download the `.apk` file signed with an app signing key.

To create your app signing key, use Play App Signing as described in the
[official Play Store documentation](https://support.google.com/googleplay/android-developer/answer/7384423?hl=en).

To sign your app, use the following instructions.

:::note[Note]
If you don't provide an upload keystore, release builds are signed with the
debug key. This is fine for local testing but cannot be uploaded to the Play Store.
:::

### Create an upload keystore

If you have an existing keystore, skip to the next step.
If not, create one using one of the following methods:

1. Follow the [Android Studio key generation steps](https://developer.android.com/studio/publish/app-signing#generate-key).
2. Run the following command at the command line:
    On macOS or Linux, use the following command:

    ```bash
    keytool -genkey -v -keystore ~/upload-keystore.jks -keyalg RSA \
        -keysize 2048 -validity 10000 -alias upload
    ```

    On Windows, use the following command in PowerShell:

    ```powershell
    keytool -genkey -v -keystore $env:USERPROFILE\upload-keystore.jks `
        -storetype JKS -keyalg RSA -keysize 2048 -validity 10000 `
        -alias upload
    ```
    You will be prompted for several details, such as a keystore password,
    a key alias, your names, and location. Remember the password and alias
    for use in the configuration steps below.

    A file named `upload-keystore.jks` will be created in your home directory.
    If you want to store it elsewhere, change the argument passed to the `-keystore` parameter.
    The location of the keystore file is equally important for the [key store](#key-store) step below.

:::note[Note]
    - The `keytool` command might not be in your path—it's part of Java, which is installed as part of Android Studio.
    For the concrete path, run `flutter doctor -v` and locate the path printed after 'Java binary at:'.
    Then use that fully qualified path replacing `java` (at the end) with `keytool`.
    If your path includes space-separated names, such as Program Files, use platform-appropriate notation
    for the names. For example, on macOS and Linux use `Program\ Files`, and on Windows use `"Program Files"`.

    - The `-storetype JKS` tag is only required for Java 9 or newer.
    As of the Java 9 release, the keystore type defaults to PKCS12.
:::

:::warning[Important]
Keep your `keystore` file private; never check it into public source control!
:::

### Key alias

An alias name for the key within the keystore.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-signing-key-alias`](../../cli/flet-build.md#--android-signing-key-alias)
2. `[tool.flet.android.signing].key_alias`
3. [`FLET_ANDROID_SIGNING_KEY_ALIAS`](../../reference/environment-variables.md#flet_android_signing_key_alias)
4. `"upload"`

#### Example

<Tabs groupId="flet-build--pyproject-toml--env">
<TabItem value="flet-build" label="flet build">
```bash
flet build aab --android-signing-key-alias value
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.signing]
key_alias = "value"
```
</TabItem>
<TabItem value="env" label="env var">
```dotenv
FLET_ANDROID_SIGNING_KEY_ALIAS="value"
```
</TabItem>
</Tabs>
### Key store

The path to the keystore file (with extension `.jks`).

If you used the CLI commands [above](#create-an-upload-keystore) as-is, this file might be
located at `/Users/<user name>/upload-keystore.jks` on macOS
or `C:\Users\<user name>\upload-keystore.jks` on Windows.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-signing-key-store`](../../cli/flet-build.md#--android-signing-key-store)
2. `[tool.flet.android.signing].key_store`
3. [`FLET_ANDROID_SIGNING_KEY_STORE`](../../reference/environment-variables.md#flet_android_signing_key_store)

#### Example

<Tabs groupId="flet-build--pyproject-toml--env">
<TabItem value="flet-build" label="flet build">
```bash
flet build aab --android-signing-key-store path/to/store.jks
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.signing]
key_store = "path/to/store.jks"
```
</TabItem>
<TabItem value="env" label="env var">
```dotenv
FLET_ANDROID_SIGNING_KEY_STORE="path/to/store.jks"
```
</TabItem>
</Tabs>
### Key store password

A password to unlock the keystore file (can contain multiple key entries).

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-signing-key-store-password`](../../cli/flet-build.md#--android-signing-key-store-password)
2. [`FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD`](../../reference/environment-variables.md#flet_android_signing_key_store_password)
3. [key password](#key-password)

#### Example

<Tabs groupId="flet-build--pyproject-toml--env">
<TabItem value="flet-build" label="flet build">
```bash
flet build aab --android-signing-key-store-password value
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
For security reasons, the keystore password is not read from `pyproject.toml` to
prevent accidental exposure in source control. See the other tabs for supported alternatives.
</TabItem>
<TabItem value="env" label="env var">
```dotenv
FLET_ANDROID_SIGNING_KEY_STORE_PASSWORD="value"
```
</TabItem>
</Tabs>
### Key password

A password used to access the private key inside the keystore.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-signing-key-password`](../../cli/flet-build.md#--android-signing-key-password)
2. [`FLET_ANDROID_SIGNING_KEY_PASSWORD`](../../reference/environment-variables.md#flet_android_signing_key_password)
3. [key store password](#key-store-password)

#### Example

<Tabs groupId="flet-build--pyproject-toml--env">
<TabItem value="flet-build" label="flet build">
```bash
flet build aab --android-signing-key-password value
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
For security reasons, the keystore password is not read from `pyproject.toml` to
prevent accidental exposure in source control. See the other tabs for supported alternatives.
</TabItem>
<TabItem value="env" label="env var">
```dotenv
FLET_ANDROID_SIGNING_KEY_PASSWORD="value"
```
</TabItem>
</Tabs>
## Android Manifest

The [Android Manifest](https://developer.android.com/guide/topics/manifest/manifest-intro) describes
essential information about your app to the Android build tools,
the Android operating system, and Google Play. The file in which this information is written
is `AndroidManifest.xml`, which gets populated with the information you provide.

### Application attributes

You can add or override attributes on the `<application>` element of the
`AndroidManifest.xml` file in the [build template](../index.md#build-template).

Flet always sets four of them itself: `label` to the app's
[product name](../index.md#product-name), `name` to `${applicationName}`,
`enableOnBackInvokedCallback` to `true` and `icon` to `@mipmap/ic_launcher`.
An entry with the same name replaces Flet's value.

Values must be strings, booleans, or numbers. Booleans are written as lowercase
`true` or `false`, and XML attribute values are escaped.

See also:

- [`<application>` element](https://developer.android.com/guide/topics/manifest/application-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android.manifest_application]`

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.manifest_application]
usesCleartextTraffic = "true"
allowBackup = "false"
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <!-- label, name, enableOnBackInvokedCallback and icon are Flet's defaults;
         usesCleartextTraffic and allowBackup come from the example -->
    <application
        android:label="My App"
        android:name="${applicationName}"
        android:enableOnBackInvokedCallback="true"
        android:icon="@mipmap/ic_launcher"
        android:usesCleartextTraffic="true"
        android:allowBackup="false">
    </application>
</manifest>
```
</details>

### Activity intent filters

You can add intent filters to the app's main activity, so Android offers the app
for the intents they match: links with several schemes, hosts or paths, verified
[App Links](https://developer.android.com/training/app-links), files of a given
type, content shared from other apps, and more.

Links, that is `VIEW` intents with a URL, arrive in your app as routes, in
[`page.route`][flet.Page.route], as described in
[Deep links](../../cookbook/navigation-and-routing.md#deep-links). Any other intent,
such as opening a file or `SEND`, must be handled by your app or one of its
native dependencies.

For a single link scheme, with an optional host, on both Android and iOS,
[deep linking](../index.md#deep-linking) is simpler.

See also:

- [`<intent-filter>` element](https://developer.android.com/guide/topics/manifest/intent-filter-element)
- [`<data>` element](https://developer.android.com/guide/topics/manifest/data-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android.activity]`

There are no default filters. Omitting the table adds none.

#### Supported value forms

The `intent_filter` key accepts an array of filter tables, each rendered as an
`<intent-filter>` element. A filter table has:

- `actions`: a list of at least one action name.
- `categories`: an optional list of category names.
- `data`: an optional table, or list of tables, each becoming a `<data>`
  element. Its entries become `android:<key>="<value>"` attributes, such as
  `scheme`, `host`, `pathPrefix` or `mimeType`.
- Any other entry becomes an attribute of the `<intent-filter>` element itself,
  such as `autoVerify` or `priority`.

Values must be strings, booleans, or numbers. Booleans are written as lowercase
`true` or `false`, and XML attribute values are escaped.

Flet always declares the launcher filter that opens the app from the home
screen, and the [deep linking](../index.md#deep-linking) filter when it is set.
Your filters are added after them.

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[[tool.flet.android.activity.intent_filter]]
autoVerify = true
actions = ["android.intent.action.VIEW"]
categories = ["android.intent.category.DEFAULT", "android.intent.category.BROWSABLE"]
data = [{ scheme = "https", host = "example.com", pathPrefix = "/invite" }]

[[tool.flet.android.activity.intent_filter]]
actions = ["android.intent.action.SEND"]
categories = ["android.intent.category.DEFAULT"]
data = { mimeType = "text/plain" }
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <application>
        <activity android:name=".MainActivity">
            <!-- Always added by Flet -->
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
                <category android:name="android.intent.category.LEANBACK_LAUNCHER" />
            </intent-filter>
            <!-- From the example -->
            <intent-filter android:autoVerify="true">
                <action android:name="android.intent.action.VIEW" />
                <category android:name="android.intent.category.DEFAULT" />
                <category android:name="android.intent.category.BROWSABLE" />
                <data android:scheme="https" android:host="example.com" android:pathPrefix="/invite" />
            </intent-filter>
            <intent-filter>
                <action android:name="android.intent.action.SEND" />
                <category android:name="android.intent.category.DEFAULT" />
                <data android:mimeType="text/plain" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

</details>

### Meta-data

A name-value pair for an item of additional, arbitrary data that can be supplied to the parent component.
More information [here](https://developer.android.com/guide/topics/manifest/meta-data-element).

A meta-data item is composed of:

- `name`: A unique name for the item, usually with a Java-style naming convention, for example `"com.sample.project.activity.fred"`.
- `value`: The value of the item. Android supports strings, integers, booleans, and floats.
  Flet writes values as strings, so pass the literal value you want Android to read
  (for example `"true"`, `"123"`, `"1.23"`).

See also:

- [`<meta-data>` element](https://developer.android.com/guide/topics/manifest/meta-data-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-meta-data`](../../cli/flet-build.md#--android-meta-data)
2. `[tool.flet.android.meta_data]`
3. `io.flutter.embedding.android.EnableImpeller = "false"`, when the app is built with [`--no-impeller`](../index.md#renderer).

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk \
  --android-meta-data firebase_analytics_collection_enabled=true \
  --android-meta-data default_timeout_seconds=30
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.meta_data]
"firebase_analytics_collection_enabled" = "true"
"default_timeout_seconds" = "30"
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <application>
        <meta-data android:name="firebase_analytics_collection_enabled" android:value="true" />
        <meta-data android:name="default_timeout_seconds" android:value="30" />
    </application>
</manifest>
```
</details>

### Providers

A content provider component that supplies app data to other apps or components.
More information [here](https://developer.android.com/guide/topics/manifest/provider-element).

Each provider is declared as a TOML table whose key is the provider's
`android:name` (the fully-qualified class name). The table's entries become
extra `android:<key>="<value>"` attributes on the generated `<provider>`
element. A reserved `meta_data` sub-table emits nested `<meta-data>` children
inside the provider.

See also:

- [`<provider>` element](https://developer.android.com/guide/topics/manifest/provider-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android.provider]`

#### Supported value forms

The value for each provider must be a TOML inline table or sub-table of
attributes. A value of `false` skips the entry entirely; `true` is not
accepted (a `<provider>` with no attributes is meaningless). An empty table
`{}` is also treated as `false`.

Attribute values must be strings, booleans, or numbers — they are written
verbatim into the manifest. The `name` key is reserved (the `android:name`
comes from the table key).

The reserved `meta_data` sub-table emits `<meta-data>` children. Each
sub-entry's key is the `android:name`; the value can be either:

- a scalar (string/bool/number) — rendered as `android:value="…"`, or
- an inline table — its entries become `android:<key>="<value>"` attributes
  on the `<meta-data>` element (useful for `android:resource="@xml/…"`).

Flet always declares one provider itself, `androidx.core.content.FileProvider`
with authorities `${applicationId}.provider`, which shares the app's files with
other apps; your providers are added after it.

Don't reuse `${applicationId}.provider` as the `android:authorities` of your own
provider: the Android manifest merger fails on duplicate authorities.

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.provider]
"rikka.shizuku.ShizukuProvider" = { authorities = "${applicationId}.shizuku", multiprocess = "false", enabled = "true", exported = "true", permission = "android.permission.INTERACT_ACROSS_USERS_FULL" }

[tool.flet.android.provider."com.example.MyProvider"]
authorities = "${applicationId}.myprovider"
exported = false
grantUriPermissions = true

[tool.flet.android.provider."com.example.MyProvider".meta_data]
"android.support.FILE_PROVIDER_PATHS" = { resource = "@xml/file_paths" }
"some.other.key" = "some-value"
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <application>
        <!-- Always added by Flet -->
        <provider android:name="androidx.core.content.FileProvider"
                  android:authorities="${applicationId}.provider"
                  android:exported="false"
                  android:grantUriPermissions="true">
            <meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/provider_paths" />
        </provider>
        <!-- From the example -->
        <provider android:name="rikka.shizuku.ShizukuProvider"
                  android:authorities="${applicationId}.shizuku"
                  android:multiprocess="false"
                  android:enabled="true"
                  android:exported="true"
                  android:permission="android.permission.INTERACT_ACROSS_USERS_FULL" />
        <provider android:name="com.example.MyProvider"
                  android:authorities="${applicationId}.myprovider"
                  android:exported="false"
                  android:grantUriPermissions="true">
            <meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/file_paths" />
            <meta-data android:name="some.other.key" android:value="some-value" />
        </provider>
    </application>
</manifest>
```
</details>

### Receivers

You can declare broadcast receivers inside the `<application>` element of
[`AndroidManifest.xml`](../index.md#build-template). The receiver classes must be
provided by your app or one of its native dependencies.

See also:

- [`<receiver>` element](https://developer.android.com/guide/topics/manifest/receiver-element)
- [`<intent-filter>` element](https://developer.android.com/guide/topics/manifest/intent-filter-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android.receiver]`

There are no default receivers. Omitting the table adds none.

#### Supported value forms

Each receiver's table key supplies its `android:name`. Its entries become
`android:<key>="<value>"` attributes. Attribute values must be strings, booleans,
or numbers. Booleans are written as lowercase `true` or `false`; XML attribute
values are escaped. The `name` key is reserved for the receiver table key.

A value of `false` or an empty table skips a declaration. This does not remove a
receiver contributed by a dependency's manifest.

The reserved `intent_filter` key accepts an array of filter tables, in the same
format as the [activity's intent filters](#activity-intent-filters). Receivers
with intent filters must explicitly set `exported`.

Receiver metadata isn't supported. Configure required [permissions](#permissions)
separately; for example, receiving `BOOT_COMPLETED` requires
`RECEIVE_BOOT_COMPLETED`.

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.receiver."com.example.BootReceiver"]
exported = false
enabled = true

[[tool.flet.android.receiver."com.example.BootReceiver".intent_filter]]
actions = ["android.intent.action.BOOT_COMPLETED"]

[[tool.flet.android.receiver."com.example.BootReceiver".intent_filter]]
actions = ["com.example.REFRESH", "com.example.RESET"]
categories = ["com.example.INTERNAL"]

[tool.flet.android.receiver."com.example.SyncReceiver"]
exported = false
process = ":sync"
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <application>
        <receiver android:name="com.example.BootReceiver"
                  android:exported="false"
                  android:enabled="true">
            <intent-filter>
                <action android:name="android.intent.action.BOOT_COMPLETED" />
            </intent-filter>
            <intent-filter>
                <action android:name="com.example.REFRESH" />
                <action android:name="com.example.RESET" />
                <category android:name="com.example.INTERNAL" />
            </intent-filter>
        </receiver>
        <receiver android:name="com.example.SyncReceiver"
                  android:exported="false"
                  android:process=":sync" />
    </application>
</manifest>
```

</details>

### Services

You can declare services inside the `<application>` element of
[`AndroidManifest.xml`](../index.md#build-template). The service classes must be
provided by your app or one of its native dependencies.

See also:

- [`<service>` element](https://developer.android.com/guide/topics/manifest/service-element)
- [`<property>` element](https://developer.android.com/guide/topics/manifest/property-element)
- [`<meta-data>` element](https://developer.android.com/guide/topics/manifest/meta-data-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android.service]`

There are no default services. Omitting the table adds none.

#### Supported value forms

Each service's table key supplies its `android:name`. Other entries become
`android:<key>="<value>"` attributes. Attribute values must be strings, booleans,
or numbers. Booleans are written as lowercase `true` or `false`, and XML attribute
values are escaped. The `name` key is reserved for the table key.

A value of `false` or an empty table skips a declaration. This does not remove a
service contributed by a dependency's manifest.

The reserved `property` and `meta_data` sub-tables emit nested `<property>` and
`<meta-data>` elements. Each child table key supplies its `android:name`, and its
value can be:

- A string, boolean, or number, rendered as `android:value`.
- A table with exactly one `value` entry, containing a string, boolean, or number.
- A table with exactly one `resource` entry, containing a nonempty resource string,
  such as `"@xml/service_config"`. The resource must exist in the Android project.

Service intent filters are not currently supported. Configure any required
[permissions](#permissions) separately; service declarations do not add them.

#### Example

Declare a data-sync service with metadata, and a special-use service with its
required subtype property:

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.service."com.example.SyncService"]
exported = false
foregroundServiceType = "dataSync"
stopWithTask = true

[tool.flet.android.service."com.example.SyncService".meta_data]
"com.example.RETRY_COUNT" = 3
"com.example.LOGGING_ENABLED" = false

[tool.flet.android.service."com.example.SpecialService"]
exported = false
foregroundServiceType = "specialUse"

[tool.flet.android.service."com.example.SpecialService".property]
"android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE" = "Describe the service's work"
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <application>
        <service android:name="com.example.SyncService"
                 android:exported="false"
                 android:foregroundServiceType="dataSync"
                 android:stopWithTask="true">
            <meta-data android:name="com.example.RETRY_COUNT" android:value="3" />
            <meta-data android:name="com.example.LOGGING_ENABLED" android:value="false" />
        </service>
        <service android:name="com.example.SpecialService"
                 android:exported="false"
                 android:foregroundServiceType="specialUse">
            <property android:name="android.app.PROPERTY_SPECIAL_USE_FGS_SUBTYPE"
                      android:value="Describe the service's work" />
        </service>
    </application>
</manifest>
```

</details>

### Queries

On Android 11 and later, an app sees only some of the other apps installed on
the device. To check whether another app is installed, open it, or read its
content provider, for example a payment app or apps that handle a URL scheme
(such as with [`UrlLauncher.can_launch_url()`][flet.UrlLauncher.can_launch_url]),
declare it in the `<queries>` element of
[`AndroidManifest.xml`](../index.md#build-template).

See also:

- [Package visibility](https://developer.android.com/training/package-visibility)
- [`<queries>` element](https://developer.android.com/guide/topics/manifest/queries-element)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android.queries]`

#### Supported value forms

The table accepts three keys:

- `packages`: a list of app package names, such as `"com.tencent.mm"`. Each
  becomes a `<package>` element.
- `intent`: an array of tables, each becoming an `<intent>` element, for the
  apps that can handle that intent. Each table has:
    - `action`: the name of exactly one action.
    - `categories`: an optional list of category names.
    - `data`: an optional table, or list of tables, each becoming a `<data>`
      element. Only the `scheme`, `host` and `mimeType` attributes are
      supported, and each can be set once per intent, in one `<data>` element
      or spread over several. Android allows `*` as the value of `scheme` and
      `host` and as a MIME subtype, such as `"image/*"`.
- `providers`: a list of content provider authorities, each becoming a
  `<provider>` element. One entry can list several authorities separated by
  `;`.

Repeated packages and providers are declared once. Flet always declares one
intent itself, `android.intent.action.PROCESS_TEXT` for `text/plain`, which the
text selection menu uses to find apps that can process selected text, such as
translators. Your declarations are added after it.

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.queries]
packages = ["com.eg.android.AlipayGphone", "com.tencent.mm"]
providers = ["com.example.settings.files"]

[[tool.flet.android.queries.intent]]
action = "android.intent.action.VIEW"
data = { scheme = "alipays" }

[[tool.flet.android.queries.intent]]
action = "android.intent.action.SEND"
data = { mimeType = "image/*" }

[[tool.flet.android.queries.intent]]
action = "android.intent.action.VIEW"
categories = ["android.intent.category.BROWSABLE"]
data = [{ scheme = "https" }, { host = "example.com" }]
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <queries>
        <!-- Always added by Flet, for the text selection menu -->
        <intent>
            <action android:name="android.intent.action.PROCESS_TEXT" />
            <data android:mimeType="text/plain" />
        </intent>
        <!-- From the example -->
        <package android:name="com.eg.android.AlipayGphone" />
        <package android:name="com.tencent.mm" />
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <data android:scheme="alipays" />
        </intent>
        <intent>
            <action android:name="android.intent.action.SEND" />
            <data android:mimeType="image/*" />
        </intent>
        <intent>
            <action android:name="android.intent.action.VIEW" />
            <category android:name="android.intent.category.BROWSABLE" />
            <data android:scheme="https" />
            <data android:host="example.com" />
        </intent>
        <provider android:authorities="com.example.settings.files" />
    </queries>
</manifest>
```

</details>

### Features

A hardware or software feature that is used by the application.
More information [here](https://developer.android.com/guide/topics/manifest/uses-feature-element).

- `name`: Specifies a single hardware or software feature used by the application as a descriptor string.
    Valid attribute values are listed in the Hardware features and Software features sections.
    These attribute values are case-sensitive.
- `required`: A boolean value (`true` or `false`) that indicates whether the application requires the feature specified by the `name`.

See also:

- [`<uses-feature>` element](https://developer.android.com/guide/topics/manifest/uses-feature-element)
- [Features reference](https://developer.android.com/guide/topics/manifest/uses-feature-element#features-reference)

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-features`](../../cli/flet-build.md#--android-features)
2. `[tool.flet.android.feature]`
3. Values injected by [cross-platform permission bundles](../index.md#permissions), if any.
4. defaults: `android.software.leanback=false`, `android.hardware.touchscreen=false`

#### Supported value forms

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
Accepts repeated `<name>=<required>` entries.
The `<required>` value can be `true` or `false` (case-insensitive).
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
Use boolean values. TOML booleans must be lowercase: `true` or `false`.
</TabItem>
</Tabs>
#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk \
  --android-features android.hardware.camera=true \
  --android-features android.hardware.location.gps=false
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.feature]
"android.hardware.camera" = true
"android.hardware.location.gps" = false
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`AndroidManifest.xml`](../index.md#build-template),
the example above will be translated accordingly into this:

```xml
<manifest>
    <!-- Flet's defaults, unless set in your settings -->
    <uses-feature android:name="android.software.leanback" android:required="false" />
    <uses-feature android:name="android.hardware.touchscreen" android:required="false" />
    <!-- From the example -->
    <uses-feature android:name="android.hardware.camera" android:required="true" />
    <uses-feature android:name="android.hardware.location.gps" android:required="false" />
</manifest>
```
</details>

### Permissions

Use cross-platform permissions from [Permissions](../index.md#permissions) when possible,
and add Android-specific permissions or features here.

:::danger[Declare only what you use]
Google Play rejects apps that request broad media or storage access they do not need.
In particular, its [Photo and Video Permissions policy](https://support.google.com/googleplay/android-developer/answer/14115180)
rejects apps targeting Android 13 (API 33) or higher that declare
`READ_MEDIA_IMAGES` or `READ_MEDIA_VIDEO` when the system pickers are sufficient —
and a single active version code carrying them, including on internal and closed
testing tracks, is enough to block a release.

[`FilePicker`](../../services/filepicker.md) uses the storage access framework and needs
no permission at all, and the app's own directories
(see [`StoragePaths`](../../services/storagepaths.md)) are always writable. Reach for
`READ_MEDIA_*` or the legacy `*_EXTERNAL_STORAGE` permissions only when your app truly
needs library-wide access, and bound the legacy ones with
`{ maxSdkVersion = "32" }` so they are not requested on Android 13 or higher.
:::

See also:

- [`Manifest.permission` constants](https://developer.android.com/reference/android/Manifest.permission)
- [Request app permissions](https://developer.android.com/training/permissions/requesting)

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-permissions`](../../cli/flet-build.md#--android-permissions)
2. `[tool.flet.android.permission]`
3. Values injected by [cross-platform permission bundles](../index.md#permissions), if any.
4. defaults: `android.permission.INTERNET=true`

#### Supported value forms

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
Accepts repeated `<name>=<enabled>` entries.
The `<enabled>` value can be `true` or `false` (case-insensitive).
Permissions with `false` are actively removed from the merged manifest.
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
Use boolean values. TOML booleans must be lowercase: `true` or `false`.
Permissions set to `false` are emitted with `tools:node="remove"`, which strips
them from the merged manifest even when a Flutter plugin declares them — see
[Removing a permission a plugin adds](#removing-a-permission-a-plugin-adds).

A value can also be a TOML inline table whose entries become extra
`android:<key>="<value>"` attributes on the generated `<uses-permission>`
element — useful for attributes like `maxSdkVersion` or `usesPermissionFlags`.
A non-empty table is always emitted; an empty table `{}` is treated as `false`.
</TabItem>
</Tabs>
#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk \
  --android-permissions android.permission.CAMERA=true \
  --android-permissions android.permission.RECORD_AUDIO=true
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.permission]
"android.permission.CAMERA" = true
"android.permission.RECORD_AUDIO" = true
"android.permission.ACCESS_FINE_LOCATION" = { maxSdkVersion = "30" }
"android.permission.BLUETOOTH_SCAN" = { usesPermissionFlags = "neverForLocation" }
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`AndroidManifest.xml`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```xml
<manifest>
    <!-- Flet's default, unless set to false in your settings -->
    <uses-permission android:name="android.permission.INTERNET" />
    <!-- From the example -->
    <uses-permission android:name="android.permission.CAMERA" />
    <uses-permission android:name="android.permission.RECORD_AUDIO" />
    <uses-permission android:name="android.permission.ACCESS_FINE_LOCATION" android:maxSdkVersion="30" />
    <uses-permission android:name="android.permission.BLUETOOTH_SCAN" android:usesPermissionFlags="neverForLocation" />
</manifest>
```
</details>

#### Removing a permission a plugin adds

Not every permission in your app comes from your own configuration. Gradle's manifest
merger folds in the manifest of every Flutter plugin you depend on, and it can also
*synthesize* permissions you never asked for.

A real example: `flet-camera` pulls in `camera_android_camerax`, whose manifest declares
`WRITE_EXTERNAL_STORAGE` bounded to `maxSdkVersion="28"`. The merger then implies an
**unbounded** `READ_EXTERNAL_STORAGE` from it, because on very old Android versions write
access implied read access:

```
uses-permission#android.permission.READ_EXTERNAL_STORAGE
IMPLIED from .../AndroidManifest.xml reason: io.flutter.plugins.camerax requested WRITE_EXTERNAL_STORAGE
```

Neither permission appears anywhere in your `pyproject.toml`, and both show up in the
Play Console. Setting them to `false` removes them:

```toml
[tool.flet.android.permission]
"android.permission.READ_EXTERNAL_STORAGE" = false
"android.permission.WRITE_EXTERNAL_STORAGE" = false
```

which generates:

```xml
<manifest>
    <uses-permission android:name="android.permission.READ_EXTERNAL_STORAGE" tools:node="remove" />
    <uses-permission android:name="android.permission.WRITE_EXTERNAL_STORAGE" tools:node="remove" />
</manifest>
```

Removing a permission that nothing declares is harmless — `tools:node="remove"` on an
absent element is a no-op.

:::tip[Finding where a permission came from]
Gradle writes a report naming the source of every merged manifest element:

```
build/flutter/build/app/outputs/logs/manifest-merger-release-report.txt
```

Search it for the permission name. Each entry is marked `ADDED from [:some_plugin]`,
`MERGED from [some.aar]`, or `IMPLIED from ... reason: ...`, which tells you whether to
remove it, drop the dependency, or bound it with `maxSdkVersion`.
:::

Only remove a permission the app genuinely does not need. If a plugin declares one because
a code path it owns requires it, removing the permission makes that path fail at runtime
rather than at build time.

### Minimum SDK version

The minimum Android API level your app can be installed on.

See also:

- [`<uses-sdk>` element (`minSdkVersion`)](https://developer.android.com/guide/topics/manifest/uses-sdk-element)
- [Android API level reference](https://developer.android.com/guide/topics/manifest/uses-sdk-element#ApiLevels)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android].min_sdk_version`
2. Flutter default: `flutter.minSdkVersion`

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
min_sdk_version = 24
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`android/app/build.gradle.kts`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```kotlin
defaultConfig {
    val resolvedMinSdk = 24
    minSdk = resolvedMinSdk
}
```
</details>

### Target SDK version

The Android API level your app targets for runtime behavior and compatibility.

See also:

- [`<uses-sdk>` element (`targetSdkVersion`)](https://developer.android.com/guide/topics/manifest/uses-sdk-element)
- [Target API level requirements and behavior changes](https://developer.android.com/google/play/requirements/target-sdk)

#### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android].target_sdk_version`
2. Flutter default: `flutter.targetSdkVersion`

#### Example

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
target_sdk_version = 35
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In the [`android/app/build.gradle.kts`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

```kotlin
defaultConfig {
    val resolvedTargetSdk = 35
    targetSdk = resolvedTargetSdk
}
```
</details>

### Adaptive icon background

The background color used for the Android adaptive launcher icon.

This value is applied when app icons are generated for Android.

Most apps do not need this key: [`icon_background`](../index.md#background-colour)
sets the colour behind the icon on every platform, Android included. Use this one
only when Android should differ from the rest.

#### Resolution order

Its value is determined in the following order of precedence:

1. [`--android-adaptive-icon-background`](../../cli/flet-build.md#--android-adaptive-icon-background)
2. `[tool.flet.android].adaptive_icon_background`
3. `[tool.flet.android].icon_background`
4. `[tool.flet].icon_background`
5. [Build template](../index.md#build-template) default: `#ffffff`

#### Example

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --android-adaptive-icon-background "#0B6BFF"
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
adaptive_icon_background = "#0B6BFF"
```
</TabItem>
</Tabs>

## Java compile options

You can add or override properties in the Android `compileOptions` block of
[`android/app/build.gradle.kts`](../index.md#build-template).

See also:

- [Java versions in Android builds](https://developer.android.com/build/jdks)
- [Android Gradle compile options](https://developer.android.com/reference/tools/gradle-api/8.13/com/android/build/api/dsl/CompileOptions)

### Resolution order

Each property's value is determined in the following order of precedence:

1. `[tool.flet.android.compile_options]`
2. `[android.compile_options]` in the `flet-extension.toml` of the
   [app's dependencies](../index.md#app-dependencies)
   (see [Build settings](../../extend/build-settings.md))
3. Flet's defaults:

   <AndroidCompileOptionsDefaults />

Overrides apply per property. Additional properties are added to the block;
omitted properties retain their defaults. Omitting the table or using an empty
table preserves all defaults.

### Supported value forms

Keys must be Gradle property identifiers, using Gradle's original casing.
Each value must be a nonempty string containing a Kotlin expression; Flet inserts
the expression without adding quotes. Gradle checks whether each property and
expression is supported by your Android Gradle plugin.

Use the string `"true"`, rather than the TOML boolean `true`. For a Kotlin string
literal, include its quotes in the expression, for example `encoding = '"UTF-8"'`.

### Example

For a legacy Android integration that requires Java 8 source syntax and
ISO-8859-1 encoded Java files, override only those properties:

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.compile_options]
sourceCompatibility = "JavaVersion.VERSION_1_8"
encoding = '"ISO-8859-1"'
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In [`android/app/build.gradle.kts`](../index.md#build-template),
the `pyproject.toml` example above will be translated accordingly into this:

<AndroidCompileOptionsExample />

</details>

:::note
Changing Java compatibility here does not change Kotlin's compiler target, which
the default template sets to JVM 17. Keep the Java and Kotlin targets compatible
when customizing your build template.
:::

## Gradle dependencies

You can add Kotlin declarations to the `dependencies` block in
[`android/app/build.gradle.kts`](../index.md#build-template).

See also:

- [Declaring Gradle dependencies](https://docs.gradle.org/current/userguide/declaring_dependencies_basics.html)

### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android].gradle_dependencies`
2. `[android].gradle_dependencies` in the `flet-extension.toml` of the
   [app's dependencies](../index.md#app-dependencies), placed before yours, and left
   out when yours already contain it
   (see [Build settings](../../extend/build-settings.md))

There are no default declarations. When neither the setting nor an extension
provides declarations, no Gradle dependencies are added. Your declarations supplement any dependencies
provided by the template, Flutter, and its plugins.

### Supported value forms

The value must be a string containing Kotlin code for the **body** of the
`dependencies` block. Omit the outer `dependencies { ... }` wrapper.

Use a TOML multiline literal string (`'''...'''`) to preserve Kotlin quotes and
backslashes without additional escaping. Flet removes common leading indentation
and surrounding whitespace, then indents the code inside the generated block.
Gradle validates and executes the Kotlin declarations.

You can use ordinary coordinates, `platform(...)`, `files(...)`, `project(...)`,
version-catalog references, and nested dependency configuration or `constraints`
blocks. Referenced repositories, files, project modules, catalogs, and
configurations must already be available in the Gradle project.

This setting configures native Android dependencies. Android-specific Python
packages continue to use `[tool.flet.android].dependencies`.

### Example

Add Gson for JSON handling in native Android code, annotations needed only
at compile time, and JUnit for native unit tests:

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
gradle_dependencies = '''
// Available to the app at compile time and runtime.
implementation("com.google.code.gson:gson:2.12.0")

// Available at compile time, without adding a runtime dependency.
compileOnly("org.jetbrains:annotations:24.1.0")

// Available to native Android unit tests.
testImplementation("junit:junit:4.13.2")
'''
```
</TabItem>
</Tabs>
<details>
<summary>Template translation</summary>

In [`android/app/build.gradle.kts`](../index.md#build-template),
the `gradle_dependencies` setting above will be translated accordingly into this:

```kotlin
dependencies {
    // Available to the app at compile time and runtime.
    implementation("com.google.code.gson:gson:2.12.0")

    // Available at compile time, without adding a runtime dependency.
    compileOnly("org.jetbrains:annotations:24.1.0")

    // Available to native Android unit tests.
    testImplementation("junit:junit:4.13.2")
}
```

</details>

## Resources

You can add your own files to the Android app's `res` directory, such as a
notification icon, an image, or a sound that native code or an extension looks up
by name at runtime.

See also:

- [App resources overview](https://developer.android.com/guide/topics/resources/providing-resources)

### Resolution order

Its value is determined in the following order of precedence:

1. `[tool.flet.android].res_dir`

There is no default. Omitting the setting adds no resources.

### Supported value forms

The value is the path of a directory, relative to the directory containing
`pyproject.toml`. Its layout mirrors Android's `res` directory: one level of
resource type directories, each holding resource files.

Supported resource types are `anim`, `animator`, `color`, `drawable`, `font`,
`interpolator`, `layout`, `menu`, `mipmap`, `raw`, `transition`, `values`, and
`xml`.

A type directory may carry Android
[configuration qualifiers](https://developer.android.com/guide/topics/resources/providing-resources#AlternativeResources),
such as `drawable-hdpi` or `values-night`.

A resource's name is its file name without the extension, so
`drawable/ic_stat_notify.png` is the drawable `ic_stat_notify`. File names may
contain only lowercase letters, digits, and underscores, and must start with a
letter. Hidden files, such as `.DS_Store`, are ignored.

The files are copied into the [generated project](../index.md#build-template) on every build. A file removed
from the directory is also removed from the next build.

### Reserved names

Flet generates some resources itself, such as the launcher icon and splash screen.
Android identifies a resource by its type and name, not by its file, so a file
defining one of these resources fails the build, whatever its qualifiers or
extension. For example, `drawable-ldpi/splash.png` and `drawable/splash.xml` both
define Flet's drawable `splash`. Rename such files.

| Type       | Reserved names                | Generated for                                                               |
|------------|-------------------------------|-----------------------------------------------------------------------------|
| `drawable` | `splash`, `launch_background` | [Splash screen](../index.md#splash-screen)                                     |
| `drawable` | `android12splash`             | [Android 12 splash icon](../index.md#android-12-splash-icon)                   |
| `drawable` | `ic_launcher_foreground`      | [App icon](../index.md#icons), as the adaptive icon's foreground               |
| `mipmap`   | `ic_launcher`                 | [App icon](../index.md#icons)                                                  |
| `raw`      | `flet_res_keep`               | [Keeping resources in release builds](#keeping-resources-in-release-builds) |
| `xml`      | `provider_paths`              | Flet's built-in [file provider](#providers)                                 |

Files in `values` directories merge their contents rather than replacing each
other, so only the paths of Flet's own values files are reserved:

- `values/colors.xml`, `values/ic_launcher_background.xml`, `values/styles.xml`
- `values-night/colors.xml`, `values-night/styles.xml`
- `values-v31/styles.xml`, `values-night-v31/styles.xml`

Your own values files may declare any resources except those Flet declares. Flet
doesn't check this; Android's build fails with a "Duplicate resources" error that
names both files. The reserved names are:

- the color `ic_launcher_background`, for the
  [adaptive icon background](#adaptive-icon-background);
- the color `flet_splash_background`, for the
  [splash background colors](../index.md#splash-background-colors);
- the styles `LaunchTheme` and `NormalTheme`, for the
  [splash screen](../index.md#splash-screen) and the app's window.

### Keeping resources in release builds

Release builds remove resources that no native code references. A resource your
Python code names only at runtime, such as a notification icon, would be removed
too. Flet therefore lists every copied resource in a generated keep file,
`res/raw/flet_res_keep.xml`, so all of them are kept. Resources defined inside
`values` files are not listed.

### Example

Add a notification icon, a picture, and a sound:

```tree
my_app/
├── pyproject.toml
├── android_res/
│   ├── drawable/
│   │   ├── ic_stat_notify.png
│   │   └── promo_banner.png
│   └── raw/
│       └── alert.mp3
└── src/
    └── main.py
```

<Tabs groupId="pyproject-toml">
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
res_dir = "android_res"
```
</TabItem>
</Tabs>

The app can then refer to them by name, for example with the
[notifications extension](../../services/notifications/index.md):

```python
import flet_notifications as ftn

notifications = ftn.Notifications(android_default_icon="ic_stat_notify")

options = ftn.NotificationOptions(
    android=ftn.AndroidOptions(
        style=ftn.AndroidBigPictureStyle(
            image=ftn.AndroidDrawableBitmap(name="promo_banner")
        ),
        channel=ftn.NotificationChannel(id="alerts", name="Alerts", sound="alert"),
    )
)
```

## ProGuard / R8 rules

Release builds run [R8](https://developer.android.com/build/shrink-code), which removes unused
classes and renames the ones that remain. Anything looked up by name at runtime — through
reflection or JNI — has to be exempted with a *keep rule*, or the lookup fails against a class that
no longer has the name it is being asked for.

Flet generates `android/app/proguard-rules.pro` with these defaults:

```
-keep class com.flet.serious_python_android.** { *; }
-keepnames class * { *; }
```

Flet Android apps use `FlutterFragmentActivity` (required for biometric dialogs). If you replace
the default rules, keep that class:

```
-keep class io.flutter.embedding.android.FlutterFragmentActivity { *; }
```

There are two knobs, because adding and removing rules are different problems:

- **`[tool.flet.android].proguard_rules`** — a list of rules *appended* to the defaults. R8 has no
  directive that undoes a keep, so a rule you add can only ever widen what is kept.
- **`[tool.flet.android].proguard_default_rules`** — set to `false` to drop the defaults entirely.
  This is the only way to get rid of `-keepnames class * { *; }`.

Appending is kept separate from replacing on purpose. If the only option were to replace, you would
paste today's defaults into your `pyproject.toml` and silently keep them after Flet changes them.

### Dropping the defaults

`-keepnames class * { *; }` keeps every class *and member* name in your app, which switches off
obfuscation app-wide and blocks the R8 passes that rely on renaming. It costs real size — on Flet
Studio, removing it takes `classes.dex` from 5.9 MB to 3.4 MB (**-43%**).

Dropping the defaults does **not** break Pyjnius's access to the app activity:
`serious_python_android` 4.1.0+ ships `-keep class com.flet.serious_python_android.** { *; }` in its
own `consumer-rules.pro`, so that rule applies whether or not the template repeats it.

```toml
[tool.flet.android]
proguard_default_rules = false
proguard_rules = [
  # add back names your own code looks up reflectively
  "-keepnames class com.example.myapp.** { *; }",
]
```

Test a release build on a device before shipping this — see the warning below.

### When you need this

The common case is [Pyjnius](https://flet.dev/blog/tap-into-native-android-and-ios-apis-with-Pyjnius-and-pyobjus).
`autoclass()` resolves Java classes by their fully-qualified name at runtime, so a class R8 renamed
can no longer be found:

- **Android framework classes** (`android.os.Build`, `android.bluetooth.BluetoothAdapter`, …) need
  no rule. They live in the Android runtime, not in your APK, so R8 never touches them.
- **Classes bundled by a Flutter plugin or your own Java/Kotlin** are in your APK and *are* renamed.
  These need a keep rule.

:::warning[A failed lookup crashes the process]
`autoclass()` on a renamed class does not raise a Python exception you can catch. JNI `FindClass`
returns null and the process aborts. On a debuggable build the log shows:

```
JNI DETECTED ERROR IN APPLICATION: obj == null in call to CallObjectMethodA
Fatal signal 6 (SIGABRT)
```

On a production build there is usually no message at all — just a crash. Because R8 only runs in
release builds, this never reproduces in debug.
:::

### Example

```toml
[tool.flet.android]
proguard_rules = [
  "-keep class io.flutter.embedding.android.FlutterFragmentActivity { *; }",
  "-keep class com.example.mylib.** { *; }",
]
```

<details>
<summary>Template translation</summary>

In [`android/app/proguard-rules.pro`](../index.md#build-template), the `pyproject.toml` example above
will be translated accordingly into this:

```
-keep class com.flet.serious_python_android.** { *; }
-keepnames class * { *; }
-keep class io.flutter.embedding.android.FlutterFragmentActivity { *; }
-keep class com.example.mylib.** { *; }
```
</details>

## Extract packages

On Android, pure Python code is packaged into stored zip assets. On first launch, Flet copies the
standard-library and site-packages zips to app-private storage and imports from those copied zips
with [`zipimport`](https://docs.python.org/3/library/zipimport.html). Native extension modules are
loaded memory-mapped directly from the APK. This avoids unpacking all site-packages on first
launch.

Most packages work from inside the zip. But packages that read bundled **data files** through a real
filesystem path — for example with `__file__` or `pkg_resources`, instead of the zip-safe
[`importlib.resources`](https://docs.python.org/3/library/importlib.resources.html) — may fail at
runtime because their data lives inside `sitepackages.zip`, where plain `open()` cannot read it.

List such packages in `extract_packages` to ship them extracted to the app's files directory
instead of inside `sitepackages.zip`. Flet extracts the listed package directories and everything
under them, so `__file__`-relative reads work again.

Most packages that bundle data (such as `flet` or `certifi`) read it through `importlib.resources`, which
is zip-safe, so they need no entry here. Only add packages that actually fail to find their data
when imported from the zip.

### Symptoms

The build succeeds, but the app crashes or errors on the device when the package is imported or
first used. The traceback usually contains a path where `sitepackages.zip` or `stdlib.zip` appears
as a directory component, for example (`matplotlib`):

```bash
FileNotFoundError: [Errno 2] No such file or directory:
  '/data/user/0/<applicationId>/files/.../sitepackages.zip/matplotlib/mpl-data/matplotlibrc'
```

`NotADirectoryError` or `OSError` with a similar `sitepackages.zip/...` path is also a common sign
that the package computed a data path from `__file__` and tried to read it as a regular file.

If this happens with one of your dependencies, add that package to `extract_packages` and consider
reporting it in [Flet discussions](https://github.com/flet-dev/flet/discussions) or opening a PR so
it can be added to the known packages list.

### Resolution order

1. [`--android-extract-packages`](../../cli/flet-build.md#--android-extract-packages)
2. `[tool.flet.android].extract_packages`
3. `[tool.flet].extract_packages`

### Example

Each entry is the package's **import name** — its top-level directory under site-packages — not
necessarily its PyPI distribution name. For example, use `sklearn`, not `scikit-learn`; use `cv2`,
not `opencv-python`.

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --android-extract-packages package1 package2
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android]
extract_packages = ["package1", "package2"]
```
</TabItem>
</Tabs>

### Wildcards

An entry is a path relative to site-packages and matches that path and everything under it.
Entries may also contain `*` and `?` wildcards, matched against the top-level directory name:

```toml
[tool.flet.android]
extract_packages = ["somepackage*"]
```

The wildcard form can also extract a sibling `somepackage-<version>.dist-info/` directory.
Use it for packages that read their metadata or data files through `pkg_resources`.

### Affected packages

Below are known packages that need to be extracted to work on Android:

| Package (PyPI)  | Entry              | Reason                                                                                 |
|-----------------|--------------------|----------------------------------------------------------------------------------------|
| `matplotlib`    | `"matplotlib"`     | reads `mpl-data` (fonts, `matplotlibrc`) relative to `__file__`                        |
| `scikit-learn`  | `"sklearn"`        | loads bundled data files through `__file__`-relative paths                             |
| `opencv-python` | `"cv2"`            | resolves config files and loads its native extension through `__file__`-relative paths |
| `astropy`       | `"astropy"`        | reads `astropy/CITATION` via `__file__` at import                                      |
| `thinc`         | `"thinc"`          | reads `thinc/backends/_custom_kernels.cu` via `__file__` at import                     |
| `spacy`         | `"spacy", "thinc"` | imports `thinc` at load and reads its own language data via `__file__`; list both      |

## Reading your app's output

Flet redirects the app's `stdout` and `stderr` — everything it `print()`s, plus any
traceback — to logcat under the `flet.python` tag, and also writes them to a `console.log`
file inside the app's private storage.

Stream logcat while the app runs:

```bash
adb logcat -s flet.python
```

`-s flet.python` narrows the log to the Python output alone — an unfiltered `adb logcat`
buries it under system chatter. `stdout` arrives at priority `I` and `stderr` at `E`, so
both are included. Add `-d` to dump what is already buffered and exit instead of following
the log:

```bash
adb logcat -d -s flet.python
```

Clear the buffer with `adb logcat -c` before launching the app, so you only see output from
this run.

The same lines are in `console.log`, but that file lives in the app's private storage, so
reading it needs a rooted device or emulator image (`adb root` fails on Play Store images):

```bash
adb root
adb pull /data/user/0/<applicationId>/cache/console.log
```

Prefer logcat — it needs no root and works on physical devices unchanged.

To read the same output from *inside* your app — or to show it on screen — see
[Console output](../index.md#console-output).

## ADB Tips

[Android Debug Bridge (adb)](https://developer.android.com/tools/adb) is a
command-line tool included in the Android SDK that lets you communicate
with Android devices and emulators.

If you installed Android Studio on macOS,
`adb` is typically located at: `~/Library/Android/sdk/platform-tools/adb`.

See this [guide](https://www.makeuseof.com/install-apps-via-adb-android/) for
help installing and using adb on different platforms.

1. To run interactive commands inside an Android simulator or device:
    ```bash
    adb shell
    ```

2. To overcome "permissions denied" error while trying to browse file system in interactive Android shell:
    ```bash
    su
    ```

3. To download a file from a device to your local computer:
    ```bash
    adb pull <device-path> <local-path>
    ```

4. To install an APK on an Android device:
    ```bash
    adb install <path-to-your.apk>
    ```

    This works for both physical devices and emulators. If more than one device is connected, specify the target device:
    ```bash
    adb -s <device> install <path-to-your.apk>
    ```

    You can list available devices with:
    ```bash
    adb devices
    ```

## Troubleshooting

| Symptom                                                                                                                         | Cause and fix                                                                                                                                                             |
|---------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Build succeeds but the app crashes on launch; `adb logcat` shows `FileNotFoundError`/`OSError` with a `sitepackages.zip/…` path | The package reads bundled data through `__file__`-relative paths — add it to [Extract packages](#extract-packages). Capture the traceback with [Reading your app's output](#reading-your-apps-output). |
| `keytool: command not found` when creating the upload keystore                                                                  | `keytool` ships with the Java JDK (installed with the [Android SDK](#android-sdk) prerequisite) — call it by its full path or add the JDK's `bin` directory to `PATH`.    |
| Android manifest merger fails after adding a provider                                                                           | The `authorities` value clashes with the built-in `${applicationId}.provider` — pick a different one (see [Providers](#providers)).                                       |
