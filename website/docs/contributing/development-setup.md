---
title: "Set up a development environment"
sidebar_label: "Development setup"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

This page takes you from a fresh computer to a Flet app running on a client you built from source.
It works on Linux (including WSL2), macOS and Windows.

Changing only the docs? [Writing documentation](documentation.md) lists the few tools you need.
Every other change needs the whole setup, including a client you build yourself, even if you change
only Python code: a source checkout can't download the published client.

## Install the tools

You need:

- [git](https://git-scm.com/downloads);
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which installs Python and every
  Python package for you;
- [FVM](https://fvm.app), which installs the Flutter version the repository pins in `.fvmrc`. You
  don't need to install Flutter yourself;
- [Task](https://taskfile.dev), which runs the repository's tasks (`task setup`, `task test` and
  others). It's optional: each task prints the commands it runs, and this guide shows them too;
- your OS's build tools for the Flutter client.

<Tabs groupId="os" queryString>
<TabItem value="linux" label="Linux">

These steps are for Debian 12, Ubuntu 22.04 and later, and WSL2. On other distributions, install
the equivalent packages.

```bash
sudo apt-get update
sudo apt-get install -y curl git unzip xz-utils zip
curl -LsSf https://astral.sh/uv/install.sh | sh
curl -fsSL https://fvm.app/install.sh | bash
```

The FVM script installs into `~/fvm` and prints the line to add to `~/.bashrc`:

```bash
export PATH="$HOME/fvm/bin:$PATH"
```

Open a new terminal, then install Task with uv:

```bash
uv tool install go-task-bin
```

The packages that build the Linux client come later, from `task setup-linux`, once the Python
packages are installed.

:::warning[WSL2]
Clone and build in the Linux file system (for example `~/flet`), not under `/mnt/c`, which is much
slower. Don't share a Windows Flutter with WSL2 either: if `which flutter` or `which dart` prints a
`/mnt/c/...` path, remove that folder from `PATH` in WSL2. Apps open their windows through WSLg,
which Windows 11 has; don't set `DISPLAY` yourself.
:::

</TabItem>
<TabItem value="macos" label="macOS">

Install [Xcode](https://apps.apple.com/app/xcode/id497799835) from the App Store, open it once to
accept the license and install its components, then select it:

```bash
sudo xcode-select --switch /Applications/Xcode.app
```

With [Homebrew](https://brew.sh):

```bash
brew install uv go-task cocoapods
brew tap btwld/fvm
brew install btwld/fvm/fvm
```

Without Homebrew, use the installers on the [uv](https://docs.astral.sh/uv/getting-started/installation/),
[FVM](https://fvm.app/documentation/getting-started/installation) and
[Task](https://taskfile.dev/installation/) sites, and `sudo gem install cocoapods`.

`task check-macos` checks that Xcode and CocoaPods are set up.

</TabItem>
<TabItem value="windows" label="Windows">

:::warning[Windows on ARM64]
The desktop client doesn't build on Windows on ARM64: the Rive and video player plugins only ship
x64 libraries for Windows. On an ARM64 computer, use WSL2 and follow the Linux steps instead.
:::

1. Turn on **Developer Mode** in Settings › System › For developers (Settings › Privacy & security ›
   For developers on Windows 10). Flutter needs it to create the symlinks of its plugins, and
   fails with "Building with plugins requires symlink support" without it.
2. Install [Visual Studio](https://visualstudio.microsoft.com/downloads/), or its Build Tools, with
   the **Desktop development with C++** workload and the **C++ ATL** component, which a plugin of
   the client needs. This isn't Visual Studio Code. The Build Tools install from PowerShell, run as
   administrator:

   ```powershell
   winget install --id Microsoft.VisualStudio.2022.BuildTools -e --source winget --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --add Microsoft.VisualStudio.Component.VC.ATL --includeRecommended"  # (1)!
   ```

   1. `VCTools` is the **Desktop development with C++** workload, and `--includeRecommended` adds
      its recommended components. They don't include ATL, so `VC.ATL` adds it.

3. Allow long paths, in PowerShell run as administrator. Flutter's and Node's deep folders can pass
   Windows' 260-character limit:

   ```powershell
   New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" `
     -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
   ```

4. Install git, uv and Task with winget, in PowerShell:

   ```powershell
   winget install --id Git.Git -e --source winget
   winget install --id astral-sh.uv -e --source winget
   winget install --id Task.Task -e --source winget
   ```

5. Install FVM: `choco install fvm` with [Chocolatey](https://chocolatey.org/install). Without
   Chocolatey, download `fvm-<version>-windows-x64.zip` from the
   [FVM releases](https://github.com/btwld/fvm/releases) and extract it to `C:\tools`, which
   creates `C:\tools\fvm\fvm.bat`. Then add that folder to your user `PATH`:

   ```powershell
   [Environment]::SetEnvironmentVariable("Path", [Environment]::GetEnvironmentVariable("Path", "User") + ";C:\tools\fvm", "User")
   ```

Open a new terminal so it sees the new `PATH`. Every command below works in PowerShell and CMD.
`task check-windows` checks that git, uv, FVM and Visual Studio's C++ tools and ATL are installed.

</TabItem>
</Tabs>

## Get the code

Fork [flet-dev/flet](https://github.com/flet-dev/flet) on GitHub, then clone your fork:

```bash
git clone https://github.com/<your-username>/flet.git  # (1)!
cd flet
git remote add upstream https://github.com/flet-dev/flet.git
git fetch upstream  # (2)!
```

1. Clone the whole history, without `--depth`: a source checkout reads its version from the latest
   release tag in it.
2. A fork has no tags, and this brings Flet's. [`flet build`](../cli/flet-build.md) gives the version they set to the apps
   it builds.

On Windows, a short path such as `C:\src\flet` keeps you clear of the path length limit.

## Run tasks

Run `task` from the root of the clone, where the
[Taskfile](https://github.com/flet-dev/flet/blob/main/Taskfile.yml) makes every task available:
`task` lists them, and `task --summary <task>` shows how to use one. Every command on this page
runs from the root too, unless its block starts with `cd`.

A folder without a Taskfile of its own, such as `packages/flet`, uses the root's. Three folders
have their own, with only their tasks:

| In                                                                                 | The tasks                              | Example                               |
|------------------------------------------------------------------------------------|----------------------------------------|---------------------------------------|
| [`sdk/python`](https://github.com/flet-dev/flet/blob/main/sdk/python/Taskfile.yml) | the Python tasks, named as at the root | `task test`, `task dev-app`           |
| [`client`](https://github.com/flet-dev/flet/blob/main/client/Taskfile.yml)         | the client tasks, without `client:`    | `task build`, for `task client:build` |
| [`website`](https://github.com/flet-dev/flet/blob/main/website/Taskfile.yml)       | the website tasks, without `docs:`     | `task serve`, for `task docs:serve`   |

The setup tasks and `dev-client` exist only at the root, so they don't run in those three folders.

## Install the Python packages and Flutter

```bash
task setup
```

`task setup` runs these, which you can run yourself instead:

```bash
cd sdk/python
uv sync --group all          # every package of the workspace, editable, with all tools
uv run pre-commit install    # format and lint the files of every commit
cd ../..
fvm install                  # the Flutter version of .fvmrc
cd client
fvm flutter pub get          # the client's Dart packages
```

### Install the Python packages

`uv sync` creates `sdk/python/.venv` with Python and every package of the
[uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/): `flet`, `flet-cli`,
`flet-desktop`, `flet-web` and the extensions, all installed from your clone, so your changes to
them apply at once. You never activate this environment: run commands in it with `uv run` from
`sdk/python`.

<Tabs groupId="os" queryString>
<TabItem value="linux" label="Linux">

Then install the packages that build the Linux client and Flet's extensions (GTK, GStreamer, mpv,
WebKitGTK and others), with sudo:

```bash
task setup-linux
```

Without Task, `task setup-linux --dry` prints the commands, or see `task --summary setup-linux`.
`task linux-deps` prints the package list, which comes from the Flet command line.

</TabItem>
<TabItem value="macos" label="macOS">

Nothing more to install.

</TabItem>
<TabItem value="windows" label="Windows">

Nothing more to install.

</TabItem>
</Tabs>

`task doctor` runs `fvm flutter doctor`, which should report no problem for your desktop OS (Android
and iOS issues don't matter unless you work on those).

## Build the client

The client in `client/` is a Flutter app. Build it for your desktop and for the web:

```bash
task client:build
task client:build-web
```

Or, in `client`:

<Tabs groupId="os" queryString>
<TabItem value="linux" label="Linux">

```bash
fvm flutter build linux
fvm flutter build web --wasm
```

</TabItem>
<TabItem value="macos" label="macOS">

```bash
fvm flutter build macos
fvm flutter build web --wasm
```

</TabItem>
<TabItem value="windows" label="Windows">

```bash
fvm flutter build windows
fvm flutter build web --wasm
```

</TabItem>
</Tabs>

The first build takes several minutes. Build again after you change Dart code, or after you pull
changes to it.

:::note[Linux on ARM64]
Rive, which the [`flet-rive`](../controls/rive/index.md) extension wraps, has no Linux ARM64
build, so on an ARM64 computer the Linux client builds only without it. Remove the Rive blocks from
the client before you build, as CI does for its ARM64 clients, and don't commit that change:

```bash
sed -i '/--RIVE_CLIENT_START--/,/--RIVE_CLIENT_END--/d' client/pubspec.yaml  # (1)!
sed -i '/--RIVE_IMPORT_START--/,/--RIVE_IMPORT_END--/d;/--RIVE_EXTENSION_START--/,/--RIVE_EXTENSION_END--/d' client/lib/main.dart  # (2)!
```

1. Removes the client's dependency on `flet_rive`.
2. Removes its import and its extension from the client's code.

`git checkout -- client/pubspec.yaml client/lib/main.dart` puts them back.
:::

## Point Flet at your client

A released `flet` downloads its desktop client from GitHub. A source checkout has no version number
to download, so it needs to be told where your build is, with two environment variables:

- [`FLET_VIEW_PATH`](../reference/environment-variables.md#flet_view_path): the folder of the
  desktop client;
- [`FLET_WEB_PATH`](../reference/environment-variables.md#flet_web_path): the folder of the web
  client, for apps run in web mode.

Both are absolute paths. Add them to your shell's profile so every new terminal has them. Here for a
clone in your home folder:

<Tabs groupId="os" queryString>
<TabItem value="linux" label="Linux">

In `~/.bashrc`, with `arm64` instead of `x64` on an ARM computer:

```bash
export FLET_VIEW_PATH="$HOME/flet/client/build/linux/x64/release/bundle"
export FLET_WEB_PATH="$HOME/flet/client/build/web"
```

</TabItem>
<TabItem value="macos" label="macOS">

In `~/.zshrc`:

```bash
export FLET_VIEW_PATH="$HOME/flet/client/build/macos/Build/Products/Release"
export FLET_WEB_PATH="$HOME/flet/client/build/web"
```

</TabItem>
<TabItem value="windows" label="Windows">

In PowerShell, for a clone in `C:\src\flet`:

```powershell
[Environment]::SetEnvironmentVariable("FLET_VIEW_PATH", "C:\src\flet\client\build\windows\x64\runner\Release", "User")
[Environment]::SetEnvironmentVariable("FLET_WEB_PATH", "C:\src\flet\client\build\web", "User")
```

</TabItem>
</Tabs>

Open a new terminal. `task --summary client:build-<os>` prints the folder for each OS.

:::note
These variables apply to every Flet app you run, including the ones of your other projects that
use Flet from PyPI. To run those with the client their `flet` downloads, remove the variables from
the terminal you run them in:

```shell
unset FLET_VIEW_PATH FLET_WEB_PATH                    # Linux and macOS
Remove-Item Env:FLET_VIEW_PATH, Env:FLET_WEB_PATH     # PowerShell
set "FLET_VIEW_PATH=" & set "FLET_WEB_PATH="          # CMD
```

That changes only this terminal. To remove them everywhere, delete them from your shell's profile,
or on Windows run `[Environment]::SetEnvironmentVariable("FLET_VIEW_PATH", $null, "User")` in
PowerShell, and the same for `FLET_WEB_PATH`.
:::

## Check that it works

Create a test app in `sdk/python/playground`, a folder git ignores, and run it:

```bash
cd sdk/python
task new-app -- hello
uv run flet run playground/hello.py
```

A window opens with "Hello, Flet!". Edit `playground/hello.py` and save it: the app reloads.
`uv run flet run --web playground/hello.py` runs the same app in your browser, on your web client.

You're set. [Run apps against your changes](running-apps.md) shows the debug client, which reloads
Dart changes without a rebuild.

## Troubleshooting

### Any OS

- **`Downloading Flet v from https://github.com/flet-dev/flet/releases/download/v/...` fails.**
  `FLET_VIEW_PATH` isn't set in this terminal, or doesn't point to a folder with a built client.
  See [Point Flet at your client](#point-flet-at-your-client).

- **`uv`, `fvm` or `task`: command not found.**
  The installer's folder isn't on `PATH` yet: open a new terminal, or add the folder the installer
  printed to your profile. On Ubuntu, uv and Task go to `~/.local/bin`, which joins `PATH` at your
  next login when it didn't exist before: log out and back in, or run `source ~/.profile`.

- **`Error getting Git version`, or `flet --version` prints `0.1.0`.**
  The clone has no release tags. Run `git fetch upstream`, or `git fetch --unshallow upstream` in a
  clone made with `--depth`.

- **`task setup` fails with `Failed to build` a package, such as `scikit-image`, after lines that
  say a compiler (`cl`, `gcc`, `clang`) wasn't found.**
  Without a Python of your own, uv installs the newest one the workspace allows, and a package may
  not have prebuilt files for it yet, so uv tries to compile it. Pin an earlier version for your
  clone, then run `task setup` again:

  ```bash
  cd sdk/python
  uv python pin 3.14
  ```

  `uv python pin` writes `sdk/python/.python-version`, which git ignores.

- **`Address already in use` on port 8550.**
  An earlier app is still running. Stop it, or run `task free-port` (Linux and macOS).

### Linux

- **`The following required packages were not found`**, such as `gstreamer-1.0` or
  `webkit2gtk-4.1`, during `flutter build linux`, blaming a plugin such as `audioplayers_linux` or
  `webview_all_linux`.
  Run `task setup-linux`.

- **`cannot find -lrive_native`**, with `skipping incompatible` lines before it.
  You're on ARM64: see [Linux on ARM64](#build-the-client).

- **`file INSTALL cannot copy file ... to "/usr/local/flet": Permission denied`.**
  An earlier build failed while CMake was configuring it, and left a cache that installs into
  `/usr/local`. Run `task client:clean`, then `task client:build` and `task client:build-web`: the
  clean deletes the web client too.

### Windows

- **`Building with plugins requires symlink support`.**
  Turn on Developer Mode, then open a new terminal.

- **`Unable to find suitable Visual Studio toolchain`.**
  Install the Desktop development with C++ workload in the Visual Studio Installer.
  `task check-windows` checks for it.

- **`Cannot open include file: 'atlbase.h'`.**
  Add the **C++ ATL** component in the Visual Studio Installer, then build again.

- **`rive_native: Failed to run setup command`.**
  Rive's plugin downloads its libraries during the build. Run its setup in `client` to see why it
  failed:

  ```powershell
  fvm dart run rive_native:setup --verbose -p windows
  ```

  `CERTIFICATE_VERIFY_FAILED` there is common on a fresh Windows, which installs root certificates
  only when a Windows program first needs them, while Dart only reads the ones installed. Download
  the URL that the setup prints once with Windows' own tools, then build again:

  ```powershell
  Invoke-WebRequest <url> -Method Head -UseBasicParsing
  ```

### macOS

- **`CocoaPods not installed` or `pod: command not found`.**
  Install CocoaPods (`brew install cocoapods`), then build again.
