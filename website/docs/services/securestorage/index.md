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

:::note[Linux]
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
:::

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
## Example

<CodeExample path={frontMatter.examples + '/secure_storage/main.py'} language="python" />

## Description

<ClassAll name={frontMatter.class_name} />
