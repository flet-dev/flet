---
class_name: "flet_secure_storage.SecureStorage"
examples: "extensions/secure_storage"
title: "SecureStorage"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';
import {ClassAll, CodeExample} from '@site/src/components/crocodocs';

# Secure Storage

A service for safely storing sensitive key–value data using the platform’s native secure storage mechanisms—Keychain on iOS/macOS, Windows Credential Manager, libsecret on Linux, and Keystore on Android.

Powered by Flutter's [`flutter_secure_storage`](https://pub.dev/packages/flutter_secure_storage) package.

## Platform Support

| Platform | Windows | macOS | Linux | iOS | Android | Web |
|----------|---------|-------|-------|-----|---------|-----|
| Supported|    ✅    |   ✅   |   ✅   |  ✅  |    ✅    |  ✅  |

## Usage

Add `flet-secure-storage` to your project dependencies:

<Tabs groupId="uv--pip">
<TabItem value="uv" label="uv">
```bash
uv add flet-secure-storage
```

</TabItem>
<TabItem value="pip" label="pip">
```bash
pip install flet-secure-storage  # (1)!
```

1. After this, you will have to manually add this package to your `requirements.txt` or `pyproject.toml`.
</TabItem>
</Tabs>

## Requirements

### Windows

Building the app with [`flet build windows`](../../publish/windows.md) needs
Visual Studio's **C++ ATL for latest build tools** component, for the
architecture you build for. The Visual Studio Installer selects the x86 & x64
one with the [Desktop development with C++](../../publish/windows.md#visual-studio)
workload, but not in Build Tools installations, and the ARM64 one, needed on
Windows on Arm, is never selected. Without it, the build fails with
`Cannot open include file: 'atlstr.h'`. Add it in the Visual Studio Installer,
under **Modify** > **Individual components**.

### macOS

By default, values are stored in the data protection keychain, which is available only to apps
signed with a provisioning profile, such as [Mac App Store](../../publish/macos.md#mac-app-store)
builds. In other apps, including those started with `flet run` and those signed with a
*Developer ID* certificate, reading and writing fail with error `-34018`
(`A required entitlement is not present`). Use the login keychain in them, by setting
[`uses_data_protection_keychain`][flet_secure_storage.MacOsOptions.uses_data_protection_keychain]
to `False`:

```python
import flet_secure_storage as fss

storage = fss.SecureStorage(
    macos_options=fss.MacOsOptions(uses_data_protection_keychain=False),
)
```

:::warning
Don't add the `keychain-access-groups` entitlement to an app without a provisioning profile:
macOS stops such an app when it starts.
:::

### Linux

Building the app requires `libsecret-1-dev`, and running it requires `libsecret-1-0`:

```bash
sudo apt-get install libsecret-1-dev libsecret-1-0
```

The machine that runs the app also needs a keyring service, such as
[`gnome-keyring`](https://wiki.gnome.org/Projects/GnomeKeyring) on GNOME,
[`kwalletmanager`](https://wiki.archlinux.org/title/KDE_Wallet) on KDE, or
[`secret-service`](https://github.com/yousefvand/secret-service). An app in the
[Snap Store](../../publish/linux/snap-store.md#secure-storage) can keep its secrets in a file of
its own instead.

### Android

The encryption keys stay on the device, so values restored from a backup can't be decrypted.
To leave the app's data out of Android's cloud backups, set `allowBackup` to `false` in its
[application attributes](../../publish/android/index.md#application-attributes):

```toml title="pyproject.toml"
[tool.flet.android.manifest_application]
allowBackup = "false"
```

For apps that target Android 12 or later, some manufacturers' devices still copy the data to a
new device in a
[device-to-device transfer](https://developer.android.com/identity/data/autobackup#EnablingAutoBackup),
where its values can't be decrypted.

To ask for a fingerprint, a face or the screen lock before values can be used, set
[`enforce_biometrics`][flet_secure_storage.AndroidOptions.enforce_biometrics] and the key cipher
that supports it:

```python
import flet_secure_storage as fss

storage = fss.SecureStorage(
    android_options=fss.AndroidOptions(
        enforce_biometrics=True,
        key_cipher_algorithm=fss.KeyCipherAlgorithm.AES_GCM_NO_PADDING,
    ),
)
```

This needs Android 9 (API 28) or later. On Android 11 (API 30) and later, users unlock the
values with a fingerprint, a face or the screen lock. On Android 9 and 10, the screen lock alone
isn't accepted: users need a
[strong (Class 3)](https://source.android.com/docs/security/features/biometric/measure#biometric-classes)
fingerprint or face enrolled.

It also needs the `USE_BIOMETRIC` [permission](../../publish/android/index.md#permissions):

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build apk --android-permissions android.permission.USE_BIOMETRIC=true
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.android.permission]
"android.permission.USE_BIOMETRIC" = true
```
</TabItem>
</Tabs>

### Web

The page must be served over HTTPS or from `localhost`.

## Example

<CodeExample path={frontMatter.examples + '/secure_storage/main.py'} language="python" />

## Description

<ClassAll name={frontMatter.class_name} />
