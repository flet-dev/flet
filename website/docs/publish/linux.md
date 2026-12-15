---
title: "Packaging app for Linux"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';
import LinuxDependencies from '@site/.crocodocs/linux-dependencies.mdx';

Instructions for packaging a Flet app into a Linux executable.

:::tip[Note]
This guide provides detailed Linux-specific information.
Complementary and more general information is available [here](index.md).
:::

:::info[Alternative: flet pack]
For a PyInstaller-based way to package desktop apps — without the
build-toolchain prerequisites below — see [`flet pack`](using-pyinstaller.md).
:::

## Prerequisites

Flet uses [Flutter](https://flutter.dev) to build Linux apps. Compiling the app
and its native plugins links against GTK and a number of system libraries, so
these must be installed before running `flet build linux`.

On ARM64, the Dart SDK bundled with Flutter 3.50 requires glibc 2.34 or newer
on the build machine. Ubuntu 22.04 and Debian 12 meet this requirement.

On Debian/Ubuntu-based distributions, install the required packages with `apt`:

<Tabs groupId="linux-deps">
<TabItem value="packages" label="Package list">
<LinuxDependencies />
</TabItem>
<TabItem value="cli" label="From the CLI">

`flet --version` reports the same list, so a setup script never goes stale:

```bash
sudo apt update
sudo apt install -y $(flet --version --json | jq -r '.linux_dependencies | join(" ")')
```
</TabItem>
<TabItem value="cli-no-jq" label="From the CLI (without jq)">

Same thing where [`jq`](https://jqlang.org) is not installed:

```bash
sudo apt update
sudo apt install -y $(flet --version --json \
  | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin)['linux_dependencies']))")
```
</TabItem>
</Tabs>

This is the same set of packages Flet uses in its own build environment. A few
notes on what they are for:

- **Build toolchain** — `clang`, `cmake`, `ninja-build`, `pkg-config`, `llvm`,
  `lld`, `binutils` and `libgtk-3-dev` are required to compile and link the app.
  In particular, the `lld` linker must be present — without it the build fails
  with a linker error.
- **Secret storage** — `libsecret-1-0` and `libsecret-1-dev` are used for secure
  storage / keyring access.
- **Audio and video** — the `gstreamer1.0-*`, `libgstreamer*-dev`,
  `libasound2-dev`, `libmpv-dev` and `mpv` packages are required by the
  [`Audio`](../services/audio/index.md#usage) service and
  [`Video`](../controls/video/index.md#linux) control. You can omit them if your
  app does not play media, but installing the full set above avoids surprises.
- **WebView** — the [`WebView`](../controls/webview/index.md#linux) control also
  needs `libwebkit2gtk-4.1-dev`, which is not in the list above because it is
  unavailable before Debian 12 and Ubuntu 22.04. Install it with
  `sudo apt install libwebkit2gtk-4.1-dev` if your app uses that control.

[Linux system libraries](../reference/linux-system-libraries.md) lists the build
and runtime packages each extension needs.

:::note[Other distributions]
Package names differ on non-Debian distributions (e.g. Fedora, Arch). Install
the equivalent GTK 3, GStreamer, `mpv`/`libmpv`, `libsecret`, `clang`/`llvm`,
`lld`, `cmake` and `ninja` development packages for your distribution, and
WebKitGTK 4.1 if your app uses the [`WebView`](../controls/webview/index.md#linux)
control.
:::

## `flet build linux`

:::note[Note]
This command can be run on **Linux only** (or [WSL](https://docs.microsoft.com/en-us/windows/wsl/about)).
:::

Builds a Linux executable.

## App icon

The app icon is taken from `icon_linux.svg` or `icon_linux.png` (falling back to
`icon.svg`, `icon.png`, or the
default Flet icon) in the `assets` directory of your Flet app — see
[Icons](index.md#icons). `flet build linux` renders it into the bundle as
`data/app_icon.png`, and the app sets it as its window icon on startup.

How the icon shows up depends on the desktop (see
[Window positioning on Wayland](#window-positioning-on-wayland) for checking
the session type):

- **X11** (and XWayland): most taskbars and window switchers read the window
  icon directly. GNOME Shell 46 and later (Ubuntu 24.04) doesn't, even on X11.
- **Wayland** (the default session on modern GNOME/Ubuntu): the protocol has no
  window-icon concept. The desktop environment resolves the app's name and icon
  from an installed `.desktop` entry matching the app id, and shows a generic
  icon until one is installed.

So that the dock shows the app's icon and name everywhere, the app installs a
desktop entry for the current user while it runs, at
`applications/<bundle_id>.desktop` in `$XDG_DATA_HOME` (`~/.local/share` by
default), and the last running instance removes it when it closes. The entry
is hidden from the application launcher (`NoDisplay=true`), so it doesn't add
the app to the user's app grid, and as it doesn't outlive the app, pinning the
app to the dock lasts only while it runs. The app leaves alone an entry with
the same name that a package installed system-wide, or that the user
installed themselves, and installs none when it runs in Flatpak or Snap, or
from a path containing `%`.

To turn this off, set `desktop_entry` to `false`:

```toml title="pyproject.toml"
[tool.flet.linux]
desktop_entry = false
```

To list the app in the application launcher, or pin it for good, install the
desktop entry and icon the bundle ships under `share/`:

```
share/applications/<bundle_id>.desktop
share/icons/hicolor/<size>/apps/<bundle_id>.png
```

`<size>` matches the icon's own pixel size when the icon theme declares it
(`16x16`, `22x22`, `24x24`, `32x32`, `36x36`, `48x48`, `64x64`, `72x72`,
`96x96`, `128x128`, `192x192`, `256x256`, `512x512`), and is `256x256` for any
other size — desktop environments scale from it either way, though some
packaging linters expect the file to match its directory.

To register the app for the current user, copy them into `~/.local/share` and
point `Exec=` at the absolute path of the executable:

```bash
cp -r share/. ~/.local/share/
sed -i "s|^Exec=.*|Exec=\"$PWD/<executable>\" %U|" ~/.local/share/applications/<bundle_id>.desktop
update-desktop-database ~/.local/share/applications
```

(run from the bundle directory, replacing `<executable>` and `<bundle_id>`; a
system-wide install to `/usr/share` works the same way). Keep the quotes around
`Exec=` — without them a path containing spaces is split into separate
arguments and the launcher fails. Linux packaging tools
(`.deb`/`.rpm`/AppImage builders) can pick up the same two files.

The desktop entry's name comes from `--product` and its comment from
`--description` (or the corresponding `pyproject.toml` settings); the app id is
the [bundle ID](index.md#bundle-id) — `<org_name>.<project_name>` by default.
Without an entry the desktop environment has no name for the app and falls back
to that id, so the dock tooltip reads `com.example.my_app` rather than your
product name; an installed entry, the app's own or this one, fixes the name and
the icon together, since both are resolved from it. Installing this entry
replaces the one the app installs for itself, which then leaves it alone.

Its [application categories](#application-categories) decide where the app is
filed in application menus.

## Application categories

The [`Categories`](https://specifications.freedesktop.org/desktop-entry/latest/recognized-keys.html#key-categories)
key of the generated desktop entry determines which menu sections the app
appears under. Values come from the
[freedesktop category registry](https://specifications.freedesktop.org/menu/latest/category-registry.html),
which splits them in two:

- **Main categories** — the fourteen every desktop environment must support:
  `AudioVideo`, `Audio`, `Video`, `Development`, `Education`, `HealthFitness`,
  `Game`, `Graphics`, `Network`, `Office`, `Science`, `Settings`, `System` and
  `Utility`. Normally give exactly one: the spec allows several, but then "the
  entry may appear more than once in the menu".
- **Additional categories** — finer-grained values such as `TextEditor` or
  `ArcadeGame`, listed alongside a main category to refine placement.

A value outside the registry is not an error, but no menu rule matches it, so
it has no effect on where the app appears.

Its value is determined in the following order of precedence:

1. [`--linux-categories`](../cli/flet-build.md#--linux-categories)
2. `[tool.flet.linux].categories`
3. `Utility`

<Tabs groupId="flet-build--pyproject-toml">
<TabItem value="flet-build" label="flet build">
```bash
flet build linux --linux-categories Game ArcadeGame
```
</TabItem>
<TabItem value="pyproject-toml" label="pyproject.toml">
```toml
[tool.flet.linux]
categories = ["Game", "ArcadeGame"]
```
</TabItem>
</Tabs>

## App termination

Closing the window terminates the app immediately, without running Python `atexit`
handlers, C++ static destructors, or flushing writes that have not yet reached the
operating system. See [How a built app terminates](index.md#how-a-built-app-terminates).

## Distributing

`flet build linux` leaves a **relocatable bundle directory** — an executable
alongside `data/`, `lib/`, `python3.x/`, `site-packages/` and `app/` — not
something an end user can download and double-click. To ship it, wrap it in one
of the formats below.
To publish it in an app store instead, see [Snap Store](#snap-store) and
[Flathub](#flathub).

Packaging is mostly relocation, because the bundle already contains the two
files every Linux format wants:

```
share/applications/<bundle_id>.desktop
share/icons/hicolor/<size>/apps/<bundle_id>.png
```

Two rules apply to every format:

- **Keep the bundle together.** The executable finds its libraries through
  `RPATH $ORIGIN/lib` and its Python runtime through its own path, so `data/`,
  `lib/`, `python3.x/`, `site-packages/` and `app/` must stay siblings of the
  executable. Do not scatter them into `/usr/bin` and `/usr/lib`.
- **Rewrite `Exec=`.** The shipped entry names the executable without a path,
  since the bundle does not know where it will be installed. Every recipe below
  replaces that line with the real location.

<Tabs groupId="linux-packaging">
<TabItem value="appimage" label="AppImage">

A single executable file that runs without installation — the closest
equivalent to a macOS `.dmg`.

The script below fetches
[appimagetool](https://github.com/AppImage/appimagetool/releases) for you, so
there is nothing to download by hand and no path to keep in step. It picks the
build matching the machine you are on — `uname -m` reports `x86_64` or
`aarch64` — and only downloads when the file is not already there, so it costs
nothing on a rebuild and never touches a copy you placed yourself.

`appimagetool` is itself an AppImage, so running it needs
[FUSE 2](https://docs.appimage.org/user-guide/troubleshooting/fuse.html).
Distributions that have moved to FUSE 3 may not have it, so check before
assuming either way:

```bash
ldconfig -p | grep libfuse.so.2
```

If that prints nothing, either install it (`sudo apt install libfuse2`, or
`libfuse2t64` on Ubuntu 24.04 and later) or skip FUSE entirely, by setting the
variable when you run the script below:

```bash
APPIMAGE_EXTRACT_AND_RUN=1 bash build-appimage.sh
```

The same applies to the AppImage you produce: your users need FUSE 2, or must
run it with the same variable set.

**Save** the below script as `build-appimage.sh` (pasting it straight into a terminal is
fragile, and you will re-run it each time you rebuild), then **edit** the three variables
at the top (`BUNDLE`, `APP` & `ID`), and **run** it with `bash build-appimage.sh`.

```bash
#!/usr/bin/env bash
set -euo pipefail # (1)!

BUNDLE=build/linux # (2)!
APP=my_app # (3)!
ID=com.example.my_app # (4)!

APPDIR=MyApp.AppDir # (5)!
ARCH=$(uname -m) # (6)!
APPIMAGETOOL=$PWD/appimagetool-$ARCH.AppImage # (7)!

if [ ! -e "$APPIMAGETOOL" ]; then # (8)!
  wget -O "$APPIMAGETOOL.part" \
    "https://github.com/AppImage/appimagetool/releases/download/1.9.1/appimagetool-$ARCH.AppImage"
  mv "$APPIMAGETOOL.part" "$APPIMAGETOOL"
fi
chmod +x "$APPIMAGETOOL" # (9)!

test -d "$BUNDLE/share/applications" || { echo "no desktop entry in $BUNDLE"; exit 1; } # (10)!

ICON_SRC=$(find "$BUNDLE/share/icons/hicolor" -type f -name "$ID.png" | head -n1) # (11)!
ICON_SIZE=$(basename "$(dirname "$(dirname "$ICON_SRC")")") # (12)!

rm -rf "$APPDIR" # (13)!
mkdir -p "$APPDIR/usr/bin"
mkdir -p "$APPDIR/usr/share/applications"
mkdir -p "$APPDIR/usr/share/icons/hicolor/$ICON_SIZE/apps"

cp -a "$BUNDLE"/. "$APPDIR/usr/bin/" # (14)!
rm -rf "$APPDIR/usr/bin/share" # (15)!

cp "$BUNDLE/share/applications/$ID.desktop" "$APPDIR/usr/share/applications/" # (16)!
cp "$ICON_SRC" "$APPDIR/usr/share/icons/hicolor/$ICON_SIZE/apps/"

sed -i "s|^Exec=.*|Exec=$APP|" "$APPDIR/usr/share/applications/$ID.desktop" # (17)!

ln -s "usr/share/applications/$ID.desktop" "$APPDIR/$ID.desktop" # (18)!
ln -s "usr/share/icons/hicolor/$ICON_SIZE/apps/$ID.png" "$APPDIR/$ID.png" # (19)!
ln -s "usr/share/icons/hicolor/$ICON_SIZE/apps/$ID.png" "$APPDIR/.DirIcon" # (20)!

printf '#!/bin/sh\nHERE=$(dirname "$(readlink -f "$0")")\nexec "$HERE/usr/bin/%s" "$@"\n' "$APP" > "$APPDIR/AppRun" # (21)!
chmod +x "$APPDIR/AppRun"

VERSION=1.0.0 "$APPIMAGETOOL" --no-appstream "$APPDIR" # (22)!
```
1. Stops at the first failing command. Without it a failed copy leaves a
   half-built AppDir, and the error you finally see is `appimagetool`
   complaining about a missing icon several steps later.
2. **Edit this.** Path to the directory `flet build linux` produced — by
   default `build/linux` inside your project. It holds the executable next
   to `data/`, `lib/`, `python3.x/`, `site-packages/` and `app/`. A
   relative path is resolved from wherever you run the script, so prefer an
   absolute one.
3. **Edit this.** The executable's *filename* inside `BUNDLE` — a name, not
   a path. This is your [artifact name](index.md#artifact-name), which
   defaults to your project name. `ls "$BUNDLE"` will show it.
4. **Edit this.** Your [bundle ID](index.md#bundle-id). It must match what
   the app was built with, because it is also the desktop entry's filename
   and the name the window reports; a mismatch means the icon silently
   never resolves.
5. Path to the staging directory this script creates — an **AppDir**, the
   layout `appimagetool` expects: your app, plus a desktop entry, an icon
   and an `AppRun` launcher at its top level. It is deleted and rebuilt on
   every run, so point it somewhere disposable.
6. `x86_64` or `aarch64` — used only to pick the matching `appimagetool`.
7. Where the tool will live, next to wherever you run this script. Nothing
   to edit — the next block puts it there.
8. Fetches `appimagetool` if it is not already there, pinned to a release
   rather than the rolling `continuous` tag so a rebuild cannot silently
   pick up a different tool. The test is for the file *existing*, so a copy
   you put there yourself — from a mirror, say — is never touched. `wget
   -O` truncates its destination before it connects, so the download goes
   to a `.part` file that is only moved into place once it has finished; a
   failed download leaves nothing behind to be mistaken for a working tool.
9. Outside the block, so it also applies to a copy you placed yourself.
   Downloads land without the execute bit — from `wget`, a browser, or an
   extracted archive — and `appimagetool` cannot run without it.
10. Fails early with a clear message if the bundle predates desktop entry
    support, rather than failing obscurely further down.
11. The icon `flet build` installed. Its directory encodes the size, which
    the next line reads, so the AppDir mirrors whatever size your icon is.
12. The size read out of the icon path found on the previous line —
    `256x256` in `.../hicolor/256x256/apps/<id>.png` — so the AppDir
    mirrors whatever size your icon actually is, rather than assuming one.
13. Start from scratch, so a rename or size change cannot leave stale files
    behind.
14. The entire bundle, verbatim. `-a` preserves the executable bit and
    symlinks; the app resolves its libraries and Python runtime relative to
    its own location, so these files must stay together.
15. Removes the `share/` that travelled inside the bundle: the next lines
    put those same two files where AppImage expects them instead, and
    keeping both would ship the desktop entry twice.
16. Places the desktop entry and icon at the paths a Linux system normally
    keeps them. If a user later installs the AppImage into their menus, the
    integration step copies icons out of `usr/share/icons`.
17. A bare name is enough here: inside an AppImage the entry never launches
    the app — the runtime executes `AppRun`. Edit the real file, not the
    symlink created next; GNU `sed -i` would replace a symlink with a
    regular file.
18. AppImage requires exactly one `.desktop` at the AppDir root, and
    `appimagetool` aborts without it.
19. The icon named by the entry's `Icon=` key, at the root. `appimagetool`
    checks for it by that exact name.
20. `.DirIcon` is the AppImage's own icon — the image a file manager shows
    for the `.AppImage` file itself.
21. `AppRun` is the entry point the runtime executes. It only has to `exec`
    the binary — no `cd`, and deliberately no `LD_LIBRARY_PATH`.
22. `VERSION` becomes part of the output filename. `--no-appstream` skips
    AppStream metadata validation, which a minimal app does not ship. Note
    that `appimagetool` downloads the AppImage runtime it embeds, so this
    line needs network even when the tool itself is already on disk; pass
    `--runtime-file` with a locally saved runtime if your build machine has
    none.

:::warning[Do not set `LD_LIBRARY_PATH` in `AppRun`]
Many `AppRun` examples export it. `LD_LIBRARY_PATH` takes precedence over the
binary's `RUNPATH`, so setting it lets system libraries shadow the bundled
ones. The bundle needs no environment at all — `$ORIGIN` resolves against the
executable's own path, so `AppRun` only has to `exec` it.
:::

`appimagetool` requires a `Categories=` key in the desktop entry and runs
`desktop-file-validate` over it, failing on any error. Both are satisfied by
the generated entry.

:::note[An AppImage isn't listed in the app grid]
The desktop entry travels *inside* the image, where nothing scans it. While the
app runs, the hidden entry it installs for itself (see [App icon](#app-icon))
gives the dock its icon and name. But the app grid has no entry for the app.

Users can register it themselves with a tool like
[AppImageLauncher](https://github.com/TheAssassin/AppImageLauncher). If you
would rather not ask them to, ship a `.deb` or `.rpm` as well — those install
the entry as part of the package.
:::

</TabItem>
<TabItem value="deb" label=".deb">

Save this as `build-deb.sh`, edit the five variables at the top (`BUNDLE`,
`PKG`, `BIN`, `APPID` and `VER`), and run it with `bash build-deb.sh` on a
machine that has
`dpkg-deb` — that means Linux, not WSL-less Windows or macOS.

```bash
#!/usr/bin/env bash
set -euo pipefail # (1)!

BUNDLE=build/linux # (2)!
PKG=my-app # (3)!
BIN=my-app # (4)!
APPID=com.example.my_app # (5)!
VER=1.0.0 # (6)!

ARCH=$(dpkg --print-architecture) # (7)!
STAGE="build/deb/${PKG}_${VER}_${ARCH}" # (8)!

rm -rf "$STAGE" # (9)!
install -d "$STAGE/DEBIAN" "$STAGE/opt/$PKG" "$STAGE/usr/bin" "$STAGE/usr/share"

cp -a "$BUNDLE"/. "$STAGE/opt/$PKG/" # (10)!

cp -a "$STAGE/opt/$PKG/share/." "$STAGE/usr/share/" # (11)!
rm -rf "$STAGE/opt/$PKG/share" # (12)!

sed -i "s|^Exec=.*|Exec=/opt/$PKG/$BIN %U|" "$STAGE/usr/share/applications/$APPID.desktop" # (13)!

ln -sfn "/opt/$PKG/$BIN" "$STAGE/usr/bin/$PKG" # (14)!

cat > "$STAGE/DEBIAN/control" <<EOF # (15)!
Package: $PKG
Version: $VER
Architecture: $ARCH
Maintainer: Your Name <you@example.com>
Section: utils
Priority: optional
Depends: libgtk-3-0 | libgtk-3-0t64, libglib2.0-0 | libglib2.0-0t64, libgdk-pixbuf-2.0-0, libstdc++6, libgcc-s1, libc6
Description: One-line summary of My App
 A longer description, with every line indented by one space.
EOF

cat > "$STAGE/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = configure ]; then
  update-desktop-database -q /usr/share/applications 2>/dev/null || true
  gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor 2>/dev/null || true
fi
EOF
chmod 0755 "$STAGE/DEBIAN/postinst" # (16)!

dpkg-deb --build --root-owner-group "$STAGE" "build/${PKG}_${VER}_${ARCH}.deb" # (17)!
```

1. Stops at the first failing command, so a failed copy cannot produce a
   package that installs and then does not run.
2. **Edit this.** Path to the directory `flet build linux` produced — by
   default `build/linux` inside your project.
3. **Edit this.** The Debian package name — lowercase letters, digits and
   `+ - .` only. It is what users type after `apt install`, and the directory
   name under `/opt`.
4. **Edit this.** The executable's *filename* inside `BUNDLE` — a name, not a
   path. This is your [artifact name](index.md#artifact-name).
5. **Edit this.** Your [bundle ID](index.md#bundle-id), which is also the
   desktop entry's filename inside the bundle.
6. **Edit this.** The package version. Debian compares these when deciding
   whether an upgrade applies, so it must increase between releases.
7. `amd64` or `arm64` — Debian's own architecture names, which differ from
   `uname -m` (`x86_64`/`aarch64`), so ask `dpkg` rather than guessing.
8. Staging tree: a directory laid out exactly like the installed system, which
   `dpkg-deb` turns into a package at the end.
9. Rebuild the staging tree from scratch, then create the four directories the
   package installs into.
10. The bundle goes to `/opt/<pkg>` as one piece. `-a` preserves the executable
    bit and symlinks, and the app resolves its libraries and Python runtime
    relative to its own location, so these files must stay together.
11. Copies the bundle's desktop entry and icon to `/usr/share`, which is where
    the desktop looks for installed applications — nothing under `/opt` is
    scanned.
12. Removes the `/opt` copy afterwards, so the entry is not shipped twice.
13. Points `Exec=` at the real install path. The entry ships with a bare name
    because the bundle is relocatable, and nothing on `PATH` would match it.
14. Puts the app on `PATH`. It must be a **symlink, not a wrapper script**:
    the app locates its Python runtime from the path of the running
    executable, and a wrapper would resolve to `/usr/bin` instead of `/opt`.
    The target is absolute because [Debian Policy
    §10.5](https://www.debian.org/doc/debian-policy/ch-files.html#symbolic-links)
    asks for absolute links between top-level directories — the opposite of
    what the `.rpm` recipe uses, where `rpmlint` prefers relative.
15. The package metadata `dpkg` reads. `Section` and `Priority` affect how
    package managers classify it; neither changes behaviour.
16. Maintainer scripts have to be executable, and `dpkg` refuses the package
    otherwise. `postinst` refreshes the desktop and icon caches so the app
    appears in menus without a re-login.
17. `--root-owner-group` records every file as owned by `root` rather than by
    whoever built the package, which is what `lintian` and users expect.

Check the result before publishing it:

```bash
dpkg -c build/my-app_1.0.0_arm64.deb
sudo apt install ./build/my-app_1.0.0_arm64.deb
my-app
```

:::note[Runtime dependencies, not build ones]
`Depends:` lists the shared libraries the app loads at runtime. These are not
the `-dev` packages from [Prerequisites](#prerequisites), which are only needed
on the machine doing the building. The `a | b` alternatives cover Ubuntu 24.04's
rename of several libraries to `…t64`, so one package works on both. Add the
runtime packages of the extensions your app uses, such as `libwebkit2gtk-4.1-0`
when using [`flet-webview`](../controls/webview/index.md#linux), as explained in
[Linux system libraries](../reference/linux-system-libraries.md#libraries-by-extension).
:::

</TabItem>
<TabItem value="rpm" label=".rpm">

The same shape as the `.deb`: the bundle installs to `/opt`, its desktop entry
and icon move to `/usr/share`, and `/usr/bin` gets a symlink.

```bash
mkdir -p ~/rpmbuild/{BUILD,BUILDROOT,RPMS,SOURCES,SPECS,SRPMS}
cp -a build/linux ~/rpmbuild/SOURCES/bundle
```

Save the following as `~/rpmbuild/SPECS/my-app.spec` and build it with
`rpmbuild -bb ~/rpmbuild/SPECS/my-app.spec`:

```spec
%global __os_install_post %{nil} # (1)!
%global debug_package %{nil} # (2)!
AutoReqProv: no # (3)!

Name:      my-app # (4)!
Version:   1.0.0
Release:   1%{?dist}
Summary:   One-line summary of My App
License:   Apache-2.0
BuildArch: x86_64 # (5)!
Requires:  gtk3, glib2, gdk-pixbuf2 # (6)!

%description
A longer description of My App.

%install
mkdir -p %{buildroot}/opt/%{name} %{buildroot}/usr/bin %{buildroot}/usr/share
cp -a %{_sourcedir}/bundle/. %{buildroot}/opt/%{name}/ # (7)!
cp -a %{buildroot}/opt/%{name}/share/. %{buildroot}/usr/share/ # (8)!
rm -rf %{buildroot}/opt/%{name}/share
sed -i "s|^Exec=.*|Exec=/opt/%{name}/my-app %U|" %{buildroot}/usr/share/applications/com.example.my_app.desktop # (9)!
ln -sfn ../../opt/%{name}/my-app %{buildroot}/usr/bin/%{name} # (10)!

%files # (11)!
/opt/%{name}
/usr/bin/%{name}
/usr/share/applications/*
/usr/share/icons/hicolor/*/apps/*
```

1. Disables rpmbuild's post-processing. Left on, it byte-compiles the bundled
   `site-packages` with the *system* Python and rewrites shebangs inside the
   bundle — both of which corrupt an app that ships its own interpreter.
2. Skips generating a debuginfo package, which has nothing useful to extract
   from a prebuilt bundle.
3. Stops rpm scanning the bundled `.so` files to auto-generate dependencies.
   Without it the package would demand libraries it already carries.
4. `Name`, `Version` and `Release` together form the package filename, and rpm
   compares them when deciding whether an upgrade applies.
5. Set to the architecture you built on — `x86_64` or `aarch64`. The bundle
   contains a compiled binary, so it is not portable across architectures.
6. Runtime libraries, under their Fedora/RHEL names — the `.deb` names differ.
   Add those of the extensions your app uses, such as `webkit2gtk4.1` when using
   [`flet-webview`](../controls/webview/index.md#linux) (see
   [Linux system libraries](../reference/linux-system-libraries.md#libraries-by-extension)).
7. The bundle in one piece, exactly as in the `.deb`.
8. The desktop entry and icon where the desktop scans for them, then the `/opt`
   copy is removed so nothing ships twice.
9. Rewrites the relocatable `Exec=` to the real install path.
10. A symlink rather than a wrapper, so the running executable's path stays
    inside `/opt` and the app can still find its Python runtime. It is written
    relative — from `/usr/bin` that resolves to the same `/opt` path — because
    both rpm and `rpmlint` flag absolute link targets, which break inside a
    chroot.
11. Everything listed here is packaged; anything created in `%install` but not
    listed makes the build fail, which is rpm's way of catching stray files.

</TabItem>
</Tabs>

## Snap Store

The [Snap Store](https://snapcraft.io/store) is Ubuntu's app store, and also works
on other distributions once `snapd` is installed. Its packages, *snaps*, contain the
app and the libraries it needs, run in a sandbox, and update automatically.

`flet build` doesn't create snaps yet. You create one from `build/linux` with
[Snapcraft](https://ubuntu.com/docs/snapcraft/stable/), Canonical's packaging tool,
and the configuration file below.

### Snap prerequisites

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

### Creating the snap

**Save** the configuration below as `snap/snapcraft.yaml` in your project's root
directory, next to `pyproject.toml`, then **edit** the values marked in the
annotations. In the standard [project structure](index.md#project-structure), where
your app's code lives in `src`, `flet build` leaves the `snap` folder out of the app.
If your code sits in the root directory instead, add `"snap"` to your
[excluded files](index.md#excluding-files-and-directories).

```yaml title="snap/snapcraft.yaml"
name: my-app # (1)!
title: My App # (2)!
version: '1.0.0' # (3)!
summary: A short description of My App
description: |
  A longer description of My App.
license: MIT # (4)!
contact: you@example.com
icon: src/assets/icon.png # (5)!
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
5. The icon on the store page. The app's launcher uses the icon in `build/linux`.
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
    [artifact name](index.md#artifact-name).
11. **Edit this.** The desktop entry in `build/linux`, named after your
    [bundle ID](index.md#bundle-id); `ls build/linux/share/applications` shows it.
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

### Adding extensions

Some Flet extensions need more in `snap/snapcraft.yaml`:

| Extension | Add |
|---|---|
| [`flet-audio`](../services/audio/index.md) | The `audio-playback` plug |
| [`flet-secure-storage`](../services/securestorage/index.md) | `SECRET_BACKEND: file` under the app's `environment` (see [below](#secure-storage)) |
| [`flet-video`](../controls/video/index.md) | The `audio-playback` plug and the `libmpv2` library (see [below](#video)) |
| [`flet-webview`](../controls/webview/index.md) | The `network-status` plug |

#### Secure storage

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

#### Video

[`Video`][flet_video.Video] needs `libmpv`, which the GNOME extension doesn't provide:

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

### Permissions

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

### Testing the snap locally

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

### How the snap behaves

Installed as a snap, the app differs from the `build/linux` folder in a few ways:

- **Its folder is read-only.** Make sure your code doesn't write next to itself.
  Write to the [app's storage folders](../cookbook/read-and-write-files.md) instead.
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

### Publishing the snap

Register the name, then upload the snap:

```bash
snapcraft login
snapcraft register my-app # (1)!
snapcraft upload --release=stable build/my-app_1.0.0_amd64.snap # (2)!
```

1. Once per app. Register the name early, as someone else may take it.
2. `stable` is the channel that users install from. Use `--release=beta` to let testers
   try the app first, with `sudo snap install my-app --beta`.

The store checks each upload automatically, and releases it when it passes. Then add screenshots and a category to your store
page, from your [list of snaps](https://snapcraft.io/snaps).

To release an update, raise `version`, build and pack the app again, and upload it.
Users' computers install it on their own, usually within a day.

To upload from CI, create credentials with `snapcraft export-login` and set them as the
`SNAPCRAFT_STORE_CREDENTIALS` environment variable. See
[Authenticate](https://ubuntu.com/docs/snapcraft/stable/how-to/publishing/authenticate/).

## Flathub

[Flathub](https://flathub.org) is the app store for Flatpak packages, which work on
most distributions. An app whose source code is public can't be submitted there as the
output of `flet build linux`. Flathub
[builds it from source](https://docs.flathub.org/docs/for-app-authors/requirements)
on its own servers, without internet access during the build. The app's manifest
therefore has to list everything that `flet build` normally downloads, such as Flutter
and each Dart and Python package, and Flet doesn't generate that list.

Flathub also has rules about how you prepare a submission, for example that its
manifest must not contain AI-generated content. Read its
[requirements](https://docs.flathub.org/docs/for-app-authors/requirements) before you
start.

## Window positioning on Wayland

On Linux the **display server** controls window placement, and this differs
between X11 and Wayland:

- **X11** lets applications set their own top-level window position.
- **Wayland** (the default session on modern GNOME/Ubuntu) does **not** — by
  design, a client cannot position its own top-level window; the compositor
  (e.g. Mutter) decides where windows are placed.

As a result, on a Wayland session the following have **no effect** (window
*sizing* still works — only positioning is restricted):

- [`Page.window.center()`][flet.Window.center]
- setting [`Page.window.left`][flet.Window.left] / [`Page.window.top`][flet.Window.top]
- moving the window programmatically

This is a Wayland protocol limitation, not a Flet bug. The same code works as
expected on Windows, macOS, Linux X11 sessions, and Wayland sessions running the
app through **XWayland**.

To force the X11 backend (XWayland) on a Wayland session and re-enable
programmatic positioning, run the app with the `GDK_BACKEND` environment
variable:

```bash
GDK_BACKEND=x11 ./your_app
```

You can check the current session type with:

```bash
echo $XDG_SESSION_TYPE   # "wayland" or "x11"
```

## Troubleshooting

| Symptom                                                                                                             | Cause and fix                                                                                                                                                                                                                                                     |
|---------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Build fails with a linker error                                                                                     | The `lld` linker is missing — it is part of the [prerequisites](#prerequisites): `sudo apt install lld` (or your distribution's equivalent) and rebuild.                                                                                                          |
| CMake can't find `gtk+-3.0` or other packages                                                                       | One or more `-dev` [prerequisites](#prerequisites) are missing — install the full list (package names differ on non-Debian distributions).                                                                                                                        |
| The built app won't start on users' machines: no window opens, or `error while loading shared libraries: …` in a terminal | A system library the app's extensions load, such as `libmpv` for [`flet-video`](../controls/video/index.md#linux) or WebKitGTK for [`flet-webview`](../controls/webview/index.md#linux), is missing on the machine *running* the app — the build machine having it is not enough. Install the runtime packages from [Linux system libraries](../reference/linux-system-libraries.md#libraries-by-extension), and declare them as dependencies of your `.deb` or `.rpm`. |
| Window positioning or centering has no effect                                                                       | The app is running in a Wayland session — see [Window positioning on Wayland](#window-positioning-on-wayland).                                                                                                                                                    |
| The taskbar/dock shows a generic icon on Wayland                                                                    | Wayland resolves icons from an installed desktop entry, not from the window — install the bundle's `share/` files as described in [App icon](#app-icon).                                                                                                          |
| The dock tooltip or app switcher shows the bundle ID instead of the app name                                        | The desktop entry is not installed, so the desktop environment has no name for the app and falls back to the app id — install the bundle's `share/` files as described in [App icon](#app-icon). |
| `rpmbuild` fails at `%mkbuilddir`, reporting `Bad file descriptor`                                                  | An earlier build left `~/rpmbuild/BUILD/<name>-<version>-build` behind and rpm cannot clear it before rebuilding. The errno is unrelated to the real cause — delete that directory and build again. |
| The window is blank or flickers, curves and text look jagged, or the app crashes when maximized | Impeller, the default renderer, misbehaves with some GPUs, drivers and virtual machines — set [`FLET_NO_IMPELLER=1`](../reference/environment-variables.md#flet_no_impeller) or build with `--no-impeller` to render with Skia. See [Renderer](index.md#renderer). |
