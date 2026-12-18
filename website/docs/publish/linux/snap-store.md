---
title: "Publishing to the Snap Store"
---

The [Snap Store](https://snapcraft.io/store) is Ubuntu's app store, and also works
on other distributions once `snapd` is installed. Its packages, *snaps*, contain the
app and the libraries it needs, run in a sandbox, and update automatically.

`flet build` doesn't create snaps yet. You create one from `build/linux`, the output of
[`flet build linux`](index.md#flet-build-linux), with
[Snapcraft](https://ubuntu.com/docs/snapcraft/stable/), Canonical's packaging tool, and
the configuration file below.

## Prerequisites

Install Snapcraft, and LXD, which it uses to build snaps in a clean Ubuntu
container:

```bash
sudo snap install snapcraft --classic
sudo snap install lxd
sudo lxd init --auto
sudo usermod -aG lxd $USER # (1)!
```

1. Lets you use LXD without `sudo`. Log out and in again for it to take effect.

To publish, you also need a developer account, which is free: sign in at
[snapcraft.io](https://snapcraft.io/snaps) with an Ubuntu One account.

## Creating the snap

**Save** the configuration below as `snap/snapcraft.yaml` in your project's root
directory, next to `pyproject.toml`, then **edit** the values marked in the
annotations. In the standard [project structure](../index.md#project-structure), where
your app's code lives in `src`, `flet build` leaves the `snap` folder out of the app.
If your code sits in the root directory instead, add `"snap"` to your
[excluded files](../index.md#excluding-files-and-directories).

```yaml title="snap/snapcraft.yaml"
name: my-app # (1)!
title: My App # (2)!
version: '1.0.0' # (3)!
summary: A short description of My App
description: |
  A longer description of My App.
license: MIT # (4)!
contact: you@example.com
icon: src/assets/icon.svg # (5)!
base: core24 # (6)!
confinement: strict # (7)!
grade: stable
platforms:
  amd64: # (8)!

apps:
  my-app: # (9)!
    command: my_app # (10)!
    desktop: share/applications/com.example.my-app.desktop # (11)!
    extensions: [gnome] # (12)!
    plugs: [network] # (13)!

parts:
  app:
    plugin: dump # (14)!
    source: build/linux
```

1. **Edit this.** The snap's unique name in the store, which users install it by:
   up to 40 lowercase letters, digits and hyphens. It can't be changed after you
   [register](#publishing-the-snap) it.
2. **Edit this and the summary and description below.** The store page shows them.
3. **Edit this** for every release. It is the version users see.
4. **Edit this and the next line.** Your app's license, as an
   [SPDX identifier](https://spdx.org/licenses/), or `Proprietary`, and an email
   address or URL where users can reach you.
5. **Edit this** if your icon is elsewhere:
   [`flet create`](../../cli/flet-create.md) adds `src/assets/icon.svg`. The icon on
   the store page, a PNG or SVG file. The app's launcher uses the icon that
   [`flet build`](../index.md#icons) puts in `build/linux`.
6. The Ubuntu release whose libraries the app runs on, here 24.04, whatever
   distribution the user has. Run `flet build linux` on this release or an older
   one: an app built on a newer release can need a newer glibc than the base has.
7. Runs the app in the sandbox. See
   [How the snap behaves](#how-the-snap-behaves).
8. The architecture you built the app on: `amd64` or `arm64`. To support both, build
   the app and the snap on each, and upload both under the same name.
9. **Edit this** to the snap's name, so that `my-app` also starts the app from a
   terminal.
10. **Edit this.** Your executable's filename in `build/linux`, your
    [artifact name](../index.md#artifact-name).
11. **Edit this.** The desktop entry in `build/linux`, named after your
    [bundle ID](../index.md#bundle-id); `ls build/linux/share/applications` shows it.
    Snapcraft points its `Exec=` and `Icon=` lines to the installed app.
12. Provides GTK, WebKitGTK, GStreamer, graphics drivers and themes through a snap
    that all GNOME apps share, and the permissions that a desktop app needs to show
    its window. See
    [GNOME extension](https://ubuntu.com/docs/snapcraft/stable/reference/extensions/gnome-extension/).
13. What else the app may access: here, the internet. See
    [Permissions](#permissions).
14. Copies `build/linux` into the snap, as it is.

After each `flet build linux`, pack the snap from your project's root directory:

```bash
snapcraft pack --output build
```

It creates `build/my-app_1.0.0_amd64.snap`. The first run takes a few minutes, while
Snapcraft sets up its container. Snapcraft then checks the snap and lists warnings.
Those about unused libraries, and about missing `libtcl` and `libtk` libraries, which
only Python's `tkinter` module uses, are harmless.

## Adding extensions

Some Flet extensions need more in `snap/snapcraft.yaml`:

| Extension | Add |
|---|---|
| [`flet-audio`](../../services/audio/index.md) | The `audio-playback` plug |
| [`flet-secure-storage`](../../services/securestorage/index.md) | `SECRET_BACKEND: file` under the app's `environment` (see [below](#secure-storage)) |
| [`flet-video`](../../controls/video/index.md) | The `audio-playback` plug and the `libmpv2` library (see [below](#video)) |
| [`flet-webview`](../../controls/webview/index.md) | The `network-status` plug |

### Secure storage

[`SecureStorage`][flet_secure_storage.SecureStorage] keeps secrets in the desktop's
keyring, which holds those of every app, so a snap can't access it unless the user
[allows it by hand](#permissions). Have the app keep its secrets in an encrypted file
of its own instead, with a key that the desktop gives only to this app:

```yaml title="snap/snapcraft.yaml"
apps:
  my-app:
    # ...
    environment:
      SECRET_BACKEND: file
```

### Video

[`Video`][flet_video.Video] needs `libmpv`, which the GNOME extension doesn't provide.
Build the app on Ubuntu 24.04: the `libmpv2` package below provides `libmpv.so.2`,
while an app built on an older release, such as Ubuntu 22.04, expects `libmpv.so.1`
(see [Linux system libraries](../../reference/linux-system-libraries.md#libraries-by-extension)):

```yaml title="snap/snapcraft.yaml"
apps:
  my-app:
    # ...
    plugs: [network, audio-playback]
    environment:
      LD_LIBRARY_PATH: $LD_LIBRARY_PATH:$SNAP/gnome-platform/usr/lib/$CRAFT_ARCH_TRIPLET_BUILD_FOR/blas:$SNAP/gnome-platform/usr/lib/$CRAFT_ARCH_TRIPLET_BUILD_FOR/lapack # (1)!

parts:
  app:
    plugin: dump
    source: build/linux
    stage-packages: [libmpv2] # (2)!

  cleanup: # (3)!
    after: [app]
    plugin: nil
    build-snaps: [core24, gnome-46-2404]
    override-prime: |
      for snap in core24 gnome-46-2404; do
        cd "/snap/$snap/current"
        find . -type f,l -exec rm -f "$CRAFT_PRIME/{}" \;
      done
```

1. Where the GNOME extension keeps two math libraries that `libmpv` loads. Write the
   line as it is: Snapcraft fills in the variables.
2. Ubuntu packages to include in the snap, with their dependencies. Add other
   libraries that your app needs here too.
3. Removes the files that the base and the GNOME extension already provide, which
   makes the snap much smaller.

## Permissions

A snap can access only what its `plugs` name. Some *interfaces* connect when the app
is installed, and others only once the user allows them:

| Interface | Gives access to | Connects on install |
|---|---|---|
| `network` | The internet | Yes |
| `network-bind` | Running a network server | Yes |
| `audio-playback` | Playing sound | Yes |
| `home` | Files in the user's home folder, except hidden ones | Yes, on desktops |
| `audio-record` | The microphone | No |
| `camera` | Cameras | No |
| `removable-media` | USB drives and other mounted disks | No |
| `bluez` | Bluetooth | No |
| `password-manager-service` | The keyring with all apps' secrets | No |

[`FilePicker`][flet.FilePicker] needs none of them. The user's choice in the dialog
gives the app access to that file or folder.

Users connect the others in their desktop's app settings, or in a terminal:

```bash
sudo snap connect my-app:camera
```

You can also ask for your app to get an interface on install, in the
[Snapcraft forum](https://forum.snapcraft.io/t/process-for-aliases-auto-connections-and-tracks/455).
Reviewers decide case by case, on whether the app's purpose needs it. See
[Interfaces](https://ubuntu.com/docs/snapcraft/stable/explanation/interfaces/) for
how they work.

## Testing the snap locally

```bash
sudo snap install --dangerous build/my-app_1.0.0_amd64.snap # (1)!
snap run my-app # (2)!
snap connections my-app # (3)!
```

1. `--dangerous` allows a snap that didn't come from the store. The sandbox stays on.
2. Starts the app with its output in the terminal. Also start it from the
   applications menu, to check its name and icon.
3. Lists the app's interfaces. One without a *slot* isn't connected.

If something works in `build/linux` but not in the snap, the sandbox probably denied it.
Install `snappy-debug`, run it, then repeat the action: it names the interface that
would allow it.

```bash
sudo snap install snappy-debug
sudo snappy-debug
```

## How the snap behaves

Installed as a snap, the app differs from the `build/linux` folder in a few ways:

- **Its folder is read-only.** Make sure your code doesn't write next to itself.
  Write to the [app's storage folders](../../cookbook/read-and-write-files.md) instead.
- **Its data is in `~/snap/my-app`.** `HOME` points to a folder there, one for each
  revision of the snap, and the app's data storage folder is in it. The user's own
  folders, such as Documents, stay out of reach without the `home` plug. An update
  copies the data to the new revision's folder, and undoing the update brings the
  earlier data back.
- **Picked files have unusual paths.** Without the `home` plug,
  [`FilePicker`][flet.FilePicker] returns paths such as
  `/run/user/1000/doc/1a2b3c4d/report.pdf`. Reading and writing them works as usual, but
  don't show them to the user or expect other files next to them.
- **It can't run the system's programs.** `subprocess` finds only those in the snap
  and its base. Add others with `stage-packages`.

## Publishing the snap

Register the name, then upload the snap:

```bash
snapcraft login
snapcraft register my-app # (1)!
snapcraft upload --release=stable build/my-app_1.0.0_amd64.snap # (2)!
```

1. Once per app. Register the name early, as someone else may take it.
2. `stable` is the channel that users install from. Use `--release=beta` to let testers
   try the app first, with `sudo snap install my-app --beta`.

The store checks each upload automatically, and releases it when it passes. Then add
screenshots and a category to your store page, from your [list of snaps](https://snapcraft.io/snaps).

To release an update, raise `version`, build and pack the app again, and upload it.
Users' computers install it on their own, usually within a day.

To upload from CI, create credentials with `snapcraft export-login` and set them as the
`SNAPCRAFT_STORE_CREDENTIALS` environment variable. See
[Authenticate](https://ubuntu.com/docs/snapcraft/stable/how-to/publishing/authenticate/).
