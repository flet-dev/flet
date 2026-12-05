# Contributing to Flet

Thank you for your interest in contributing to Flet!

## Contents

- [Clone repo](#clone-repo)
- [Taskfile for common tasks](#taskfile-for-common-tasks)
- [Python SDK](#python-sdk)
  - [Install uv](#install-uv)
  - [Open worker directory](#open-worker-directory)
  - [Install dependencies](#install-dependencies)
  - [Check the installation](#check-the-installation)
  - [Running tests](#running-tests)
  - [Code formatting](#code-formatting)
  - [pre-commit](#pre-commit)
- [Flutter client](#flutter-client)
  - [Building the Flutter client](#building-the-flutter-client)
  - [Running the Flutter client](#running-the-flutter-client)
  - [Restarting/Rebuilding](#restartingrebuilding)
- [Development & Release Workflow](#development--release-workflow)
  - [Branching strategy](#branching-strategy)
  - [Contributor guidelines](#contributor-guidelines)
  - [Starting a release cycle](#starting-a-release-cycle)
  - [Publishing a pre-release](#publishing-a-pre-release)
  - [Publishing a stable release](#publishing-a-stable-release)
  - [Hotfixes](#hotfixes)
  - [Release preparation steps](#release-preparation-steps)
- [New macOS environment for Flet developer](#new-macos-environment-for-flet-developer)
- [New Linux environment for Flet developer](#new-linux-environment-for-flet-developer)
- [New Windows environment for Flet developer](#new-windows-environment-for-flet-developer)

## Clone repo

```
git clone https://github.com/flet-dev/flet
```

## Taskfile for common tasks

[Task](https://taskfile.dev) runs the commands used below (and in CI) for
day-to-day development on **Linux** (including WSL2), **macOS**, and
**Windows**. Install Task 3.45 or later
(`brew install go-task` on macOS, `choco install go-task` or
`scoop install task` on Windows; the
[installation page](https://taskfile.dev/installation/) lists the Linux
options), then run `task` at the repo root to list all tasks, and
`task --summary <task>` to see how to use one:

```bash
task setup               # any OS: uv sync, pre-commit hooks, fvm install, flutter pub get
task setup-linux         # Linux/WSL2 only: apt packages for the Linux client (after task sync)
task check-macos         # macOS only: check Xcode / CocoaPods
task check-windows       # Windows only: check git, uv, fvm, MSVC
task doctor              # check uv, Flutter and connected devices
task test                # Python unit tests (task test-integration for integration tests)
task lint                # pre-commit hooks on staged files (task lint -- <files> for others)
task client:build        # build the Flutter client for this host OS
task client:build-web    # build the web client
task client:run          # run the local Flutter client (task client:run -- chrome for another device)
task docs:serve          # documentation website with hot reload (task docs:build to build)
```

Debugging an app against local sources still takes two terminals, as
described in [Running the Flutter client](#running-the-flutter-client):

```bash
task new-app -- hello                 # once: creates sdk/python/playground/hello.py
task dev-app -- playground/hello.py   # terminal 1: Python app on port 8550
task dev-client                       # terminal 2: local Flutter client
```

Every task runs the same `uv`, `fvm flutter`, `pytest`, `pre-commit` or
`yarn` command used in this guide and in CI. Each part of the repo has its
own Taskfile, and the root `Taskfile.yml` includes them:

* `sdk/python/Taskfile.yml`: Python SDK tasks, with no prefix (`task test`).
* `client/Taskfile.yml`: Flutter client tasks, prefixed with `client:`.
* `website/Taskfile.yml`: documentation website tasks, prefixed with `docs:`.

Inside one of these directories, its tasks run without the prefix, for
example `task build` in `client`.

## Python SDK

### Install uv

#### Windows

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Be sure to add `%USERPROFILE%\AppData\Roaming\Python\Scripts` to `PATH`.

#### macOS/Linux

```
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Open worker directory

```
cd sdk/python
```

### Install dependencies

To install all Flet dependencies and enable the project as editable package run:

```
uv sync
```

### Check the installation

Create `hello.py` file with a minimal Flet program:

```python
import flet as ft

def main(page: ft.Page):
    page.add(ft.Text("Hello, world!"))

ft.run(main)
```

and then run it:

```
uv run python hello.py
```

During the first run Flet Client (`flet`) executable will be downloaded from [Flet GitHub releases](https://github.com/flet-dev/flet/releases) to a user temp directory and then started from there. The version of release to download from is taken from `flet/version.py` file.

You should see a new native OS window opened with "Hello, world!" in it.

### Running tests

Python unit tests, same scope as CI (under a minute):

```
uv run --group test pytest packages/*/tests
```

`uv run --group test pytest` without paths runs the same tests (`testpaths`
in `pyproject.toml`), and so does `task test`. To run some tests only, pass
their paths: `task test -- packages/flet/tests/test_colors.py`.

For details on running and updating integration tests (including golden images),
see [integration tests README](sdk/python/packages/flet/integration_tests/README.md).
Run each integration-test directory in a separate pytest process (file names
repeat across directories); `task test-integration` does that for you, for
every directory CI runs or for the ones you pass, as in
`task test-integration -- controls/material`.

### Code formatting

The project uses [Black](https://github.com/psf/black) formatting style. All `.py` files in a PR must be black-formatted.

Install `black` extension for Visualtudio Code: https://marketplace.visualstudio.com/items?itemName=ms-python.black-formatter

IDE-specific Black integration guides:

- [VSCode: Using Black to automatically format Python](https://dev.to/adamlombard/how-to-use-the-black-python-code-formatter-in-vscode-3lo0)
- [Formatting Python in VS Code](https://code.visualstudio.com/docs/python/formatting)

#### Type checking

Enable "pylance" type checking in VS Code.

Open user settings, search by "pylance", scroll down to **Python > Analysis: Type checking mode** section. Enable _basic_ mode.

#### Sort imports on Save

Install `isort` extension for imports formatting: https://marketplace.visualstudio.com/items?itemName=ms-python.isort

### pre-commit

[pre-commit](https://pre-commit.com) is a dev dependency of Flet and is automatically installed by `uv sync`.
To install the pre-commit hooks run: `uv run pre-commit install`.
Once installed, every time you commit, pre-commit will run the configured hooks against changed files.

## Flutter client

Add the `FLET_VIEW_PATH` and `FLET_WEB_PATH` variables to the environment variables or profile scripts for your respective OS, making sure to modify the path accordingly:

- On macOS (in `~/.zprofile` or any other profile script)*:
```
# Flet
export FLET_VIEW_PATH="$HOME/{path-to-flet}/flet/client/build/macos/Build/Products/Release"
export FLET_WEB_PATH="$HOME/{path-to-flet}/flet/client/build/web"
```


- On Windows (open "System Properties" > "Environment Variables", then add a new environment variable):
  - as "Variable name", enter `FLET_VIEW_PATH`, and as "Value", `{path-to-flet}\flet\client\build\windows\x64\runner\Release`
  - as "Variable name", enter `FLET_WEB_PATH`, and as "Value", `{path-to-flet}\flet\client\build\web`

- On Linux (in `~/.bashrc` or any other profile script)*:
```
# Flet
export FLET_VIEW_PATH="$HOME/{path-to-flet}/flet/client/build/linux/{arch}/release/bundle"
export FLET_WEB_PATH="$HOME/{path-to-flet}/flet/client/build/web"
```


If you have Microsoft Edge installed and want to use it for debugging Flutter apps:

```
# Flutter
export CHROME_EXECUTABLE="/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"
```

If you added these through the terminal, close that terminal session and create a new one.

\* <small>if continuing in the same shell run `source ~/.zprofile` to activate variables in current session</small>

### Building the Flutter client
Open an instance of your IDE (preferably VS Code) at the `flet-dev/flet/client` directory.

First, run `printenv | grep FLET` (or `gci env:* | findstr FLET` on Windows) in the built-in terminal to make sure everything is set. You should see the above environment variables you set (`FLET_VIEW_PATH`, `FLET_WEB_PATH`) printed out.

-  To build the Flutter client for MacOS, run:
    ```
    fvm flutter build macos
    ```
    When the build is complete, you should see the Flet bundle in the `FLET_VIEW_PATH`. (Running it will open a blank window.)
-  To build the Flutter client for Linux, run:
    ```
    fvm flutter build linux
    ```
    When the build is complete, you should see the Flet bundle in the `FLET_VIEW_PATH`. This requires the system packages listed in [New Linux environment for Flet developer](#new-linux-environment-for-flet-developer) — without them the build fails during CMake configuration (for example, `gstreamer-1.0` not found, reported by a plugin such as `audioplayers_linux`).
-  To build the Flutter client for Windows, run:
    ```
    fvm flutter build windows
    ```
    When the build is complete, you should see the Flet bundle in the `FLET_VIEW_PATH`. This requires Visual Studio with the "Desktop development with C++" workload — see [New Windows environment for Flet developer](#new-windows-environment-for-flet-developer).
-  To build the Flutter client for Web, run the below command:
    ```
    fvm flutter build web --wasm
    ```
    When the build is complete, a directory `client/build/web` will be created.

### Running the Flutter client
Now open another instance of VS Code at `flet-dev/flet/sdk/python` directory.

Create a new folder preferably named `playground` (it has been added to the gitignore) in which you will test your additions.
`task new-app -- <name>` creates it with a small app in `playground/<name>.py`.

Try running the below command, where `<your-main.py>` is the file to test your additions:

```bash
uv run flet run -w -p 8550 playground/<your-main.py>
```
You should see http://127.0.0.1:8550/ opened in the browser and also a desktop window with the output of your code.
Making changes to the `<your-main.py>` will automatically trigger a hot reload.

Now, switch to your flutter vscode instance and run the below command to start/connect the flet client:
```bash
fvm flutter run
```
then choose your device from the shown options.
You will be able to see the debugging outputs of the flet client in this terminal.

### Restarting/Rebuilding

- When you make changes to the flet **dart** files, you will need to restart/rerun the Flutter client for the changes to take effect in your playground. There are two ways to do this:
  - fastest: press the keyboard button `R` while in the client's terminal (press `h` to see all other possible options);
  - slowest: use `fvm flutter run` as seen previously.

- When you make changes to the flet **python** files, you will need to restart/rerun the Python client for the changes to take effect in the opened flutter applications. This is done with the same command:

```bash
uv run flet run -w -p 8550 playground/<your-main.py>
```

## Development & Release Workflow

### Branching strategy

* **`main`** — always contains the latest stable release. Protected branch.
* **`release/v{version}`** — integration branch for the next release, for example `release/v0.85.0`. Created from `main` at the start of a release cycle.
* **`feature/*`**, **`fix/*`** — short-lived branches created from the release branch and merged back into it via PR.

### Contributor guidelines

* Target your PRs to the active `release/v{version}` branch (not `main`).
* Add a new changelog record to the active release section in the root `CHANGELOG.md` in every PR targeting `release/v{version}`.
* Assign the release milestone to all related issues and PRs.

### Starting a release cycle

1. Create a new GitHub milestone for the version (e.g., `0.85.0`).
2. Create a `release/v{version}` branch from `main`.
3. Update package version to `{version}` in `packages/flet/pubspec.yaml`.
4. Add `## {version}` into `CHANGELOG.md` and `packages/flet/CHANGELOG.md`.
5. Require every PR targeting `release/v{version}` to append a new record to the active root changelog section.

### Publishing a pre-release

1. On the release branch, create and push a tag with the format `vX.Y.Z.devN` (start from `dev0`, e.g., `v0.85.0.dev0`).
2. CI builds and runs all tests. If everything passes, it creates a pre-release GitHub Release and publishes pre-release packages to PyPI. Pre-releases are **not** published to pub.dev.
3. Increment `N` for each subsequent pre-release (`dev1`, `dev2`, ...).

### Publishing a stable release

1. Prepare the release on the release branch (see [Release preparation steps](#release-preparation-steps) below).
2. Create `Flet {version}` PR from `release/v{version}` into `main`.
3. Merge into `main` using a **regular merge** (not squash).
4. Create and push a `v{version}` tag on `main` (e.g., `v0.85.0`).
5. CI publishes to PyPI, pub.dev, and creates a GitHub Release.
6. Close the milestone — mark remaining issues as fixed.
7. Delete the `release/v{version}` branch.
8. Clean up pre-release GitHub Releases and pre-release versions on PyPI.

### Hotfixes

For patches to the current stable release, branch directly from `main`, fix, open a PR back to `main`, merge and tag.

### Release preparation steps

* Keep the `## {version}` section in `packages/flet/CHANGELOG.md` in sync with the root `CHANGELOG.md` before tagging the release.
* Ensure every merged PR on `release/v{version}` added a new record to the active root `CHANGELOG.md` section.
* Open terminal in `client` directory and run `flutter pub get` to update Flet dependency versions in `client/pubspec.lock`.
* Templates are in `sdk/python/templates/` and automatically packaged as zip artifacts with the GitHub Release. No manual branch creation in external repos is needed.
* The supported Python / Pyodide versions are loaded on demand from [python-build's](https://github.com/flet-dev/python-build) date-keyed `manifest.json`; flet pins one release via `PYTHON_BUILD_RELEASE_DATE` in `sdk/python/packages/flet-cli/src/flet_cli/utils/python_versions.py`. When bumping it, keep it aligned with serious_python's `pythonReleaseDate` (both should track the same python-build release).

## New macOS environment for Flet developer

This section outlines how to prepare a fresh macOS environment for Flet development.

### Prerequisites

* **uv**: https://docs.astral.sh/uv/getting-started/installation/
* **git**: https://git-scm.com/downloads
* **Flutter**: https://docs.flutter.dev/get-started/install/macos
* **Xcode**: Install from the Mac App Store, then open it, agree to license, and install command line tools with `xcode-select --install`.
* **Android Studio** (optional for Android development): https://developer.android.com/studio
* **FVM** - Flutter Version Manager: https://fvm.app/documentation/getting-started/installation
* **CocoaPods**: `sudo gem install cocoapods`
* **Visual Studio Code**: https://code.visualstudio.com/

`task check-macos` checks that Xcode and CocoaPods are set up.

### Clone the repository

```bash
git clone https://github.com/flet-dev/flet.git
cd flet
```

### Install Flutter

Follow the [official guide](https://docs.flutter.dev/get-started/install/macos) to install Flutter. Ensure Flutter is in your PATH and run `fvm flutter doctor` to verify.

### Install uv

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Set up Python SDK

```bash
cd sdk/python
uv sync
```

### Set up Flutter client

```bash
cd client
fvm flutter pub get
```

### Set environment variables

Add the following to your shell profile (e.g., `~/.zshrc`):

```bash
export FLET_VIEW_PATH="$HOME/flet/client/build/macos/Build/Products/Release"
export FLET_WEB_PATH="$HOME/flet/client/build/web"
```

Then reload: `source ~/.zshrc`

### Build Flutter client

```bash
cd client
fvm flutter build macos
fvm flutter build web --wasm
```

### Verify installation

Create a `hello.py` file with the updated example and run it with `uv run python hello.py`. You should see a window with "Hello, world!".

### Running tests

```bash
cd sdk/python
uv run --group test pytest packages/*/tests
```

### Additional notes

* For Android development, set up an Android emulator or connect a physical device.
* For iOS development, you need Xcode and a Mac with Apple Silicon or an Intel Mac.
* Refer to the official Flutter documentation for any platform-specific setup.

## New Linux environment for Flet developer

This section outlines how to prepare a fresh Linux (Ubuntu/Debian) environment
for Flet development, including on WSL2. It mirrors the macOS section above.
On Debian/Ubuntu, once uv is installed and `uv sync` has run (step 5),
`task setup-linux` installs the packages of steps 1 and 6 in one go (see
[Taskfile for common tasks](#taskfile-for-common-tasks)).

### Prerequisites

* **uv**: https://docs.astral.sh/uv/getting-started/installation/
* **git**: https://git-scm.com/downloads
* **Flutter**: https://docs.flutter.dev/get-started/install/linux
* **FVM** - Flutter Version Manager: https://fvm.app/documentation/getting-started/installation
* **Task** (optional, for the `task` shortcuts): https://taskfile.dev/installation/
* **Visual Studio Code**: https://code.visualstudio.com/

### 1. Install system packages

Flutter's own Linux prerequisites and the Linux desktop toolchain are needed
before Flutter can build anything (`cmake` missing is the usual first
failure). Install them before installing Flutter:

```bash
sudo apt-get update
sudo apt-get install -y curl git unzip xz-utils zip libglu1-mesa
sudo apt-get install -y clang cmake ninja-build pkg-config libgtk-3-dev liblzma-dev g++
```

`g++` brings the C++ standard library headers of your distribution's default
GCC, which `clang` needs.

### 2. Clone the repository

```bash
git clone https://github.com/flet-dev/flet.git
cd flet
```

> **WSL2:** clone into the Linux filesystem (for example `~/flet`), not under
> `/mnt/c/...`. Files on `/mnt/c` are much slower for Flutter/Gradle builds,
> and a Windows Flutter installation shows up there as Windows (`.exe`)
> binaries that cannot build a Linux client. After setup, `which flutter`
> must not print a `/mnt/c/...` path.

### 3. Install Flutter

Follow the [official guide](https://docs.flutter.dev/get-started/install/linux)
to install Flutter, then add it to `PATH` in `~/.bashrc`:

```bash
export PATH="$HOME/flutter/bin:$PATH"
```

Reload with `source ~/.bashrc`. This Flutter is only the bootstrap used to
install FVM in the next step; Flet itself builds with the pinned version.

### 4. Install FVM

The commands in this guide are run as `fvm flutter ...`, but FVM itself is
not part of Flutter. Install it with Dart, then make sure its bin directory
is on `PATH`:

```bash
dart pub global activate fvm
export PATH="$PATH:$HOME/.pub-cache/bin"   # add this to ~/.bashrc too
```

Then, from the repository root, install the Flutter version pinned in
`.fvmrc` and verify it:

```bash
fvm install
fvm flutter doctor
```

### 5. Install uv and set up the Python SDK

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
cd sdk/python
uv sync
cd ../..
```

### 6. Install native libraries for Flet's packages

Building the Linux client also links against native libraries used by
Flet's plugins — GStreamer, libmpv, libsecret, libasound, libunwind and the
`lld`/`llvm` toolchain. Flutter's own Linux setup does not install these,
and without them `fvm flutter build linux` fails at CMake configure time,
blaming a plugin rather than a missing system package:

```
CMake Error at .../FindPkgConfig.cmake (message):
  The following required packages were not found:
   - gstreamer-1.0
  flutter/ephemeral/.plugin_symlinks/audioplayers_linux/linux/CMakeLists.txt (pkg_check_modules)
Unable to generate build files
```

The packages are listed in `linux_dependencies`
(`sdk/python/packages/flet-cli/src/flet_cli/utils/linux_deps.py`), the list
CI installs. The command below asks the Flet CLI for it, so it stays current.
It reads the JSON with `python3`, since `jq` isn't installed on a fresh
Ubuntu system, and stops when the list comes back empty (for example, when
uv is missing) instead of letting `apt-get` succeed while installing nothing:

```bash
deps=$(uv run --project sdk/python/packages/flet-cli flet --version --json \
  | python3 -c "import json,sys; print(' '.join(json.load(sys.stdin)['linux_dependencies']))")
if [ -z "$deps" ]; then
  echo "Failed to resolve linux_dependencies; install uv and run uv sync in sdk/python first."
  exit 1
fi
sudo apt-get install -y --no-install-recommends $deps
```

### 7. Set up the Flutter client

From the repository root:

```bash
cd client
fvm flutter pub get
cd ..
```

### 8. Set environment variables

Add the following to your shell profile (e.g., `~/.bashrc`), replacing
`$HOME/flet` with your clone path and `x64` with `arm64` on ARM machines:

```bash
export FLET_VIEW_PATH="$HOME/flet/client/build/linux/x64/release/bundle"
export FLET_WEB_PATH="$HOME/flet/client/build/web"
```

Then reload: `source ~/.bashrc`

### 9. Build the Flutter client

```bash
cd client
fvm flutter build linux
fvm flutter build web --wasm
```

When the build is complete, you should see the Flet bundle in the `FLET_VIEW_PATH` (running it will open a blank window).

### 10. Verify installation

Create a `hello.py` file (see [Check the installation](#check-the-installation))
and run it with `uv run python hello.py`. You should see a window with
"Hello, world!".

> **WSL2:** the desktop window is shown through WSLg, which needs Windows 11
> or a recent Windows 10 build, and `DISPLAY`/`WAYLAND_DISPLAY` are already
> set by WSLg — do not hard-code `DISPLAY=:0` overrides from old WSL GUI
> guides. If no window appears, run `fvm flutter doctor` and check that
> `which flutter`/`which dart` point into the Linux filesystem (step 2).

### Running tests

```bash
cd sdk/python
uv run --group test pytest packages/*/tests
```

(`task test` runs the same suite, and
`task test-integration` runs each integration-test directory in a separate
pytest process, as CI does — see the
[integration tests README](sdk/python/packages/flet/integration_tests/README.md).
Those need a display — WSLg on WSL2, or `xvfb-run` on a headless machine.)

### Additional notes

* For Android development, set up an Android emulator or connect a physical device.
* Refer to the official Flutter documentation for any platform-specific setup.

## New Windows environment for Flet developer

This section outlines how to prepare a fresh Windows environment for Flet
development. It mirrors the macOS and Linux sections. After the tools below
are installed, day-to-day commands can be run with `task` from **CMD** or
**PowerShell** (see [Taskfile for common tasks](#taskfile-for-common-tasks)).

### Prerequisites

* **Git for Windows**: https://git-scm.com/downloads
* **uv**: https://docs.astral.sh/uv/getting-started/installation/
* **Flutter**: https://docs.flutter.dev/get-started/install/windows
* **Visual Studio 2022** (or Build Tools) with the
  **"Desktop development with C++"** workload — required to build the
  Windows desktop client:
  https://visualstudio.microsoft.com/downloads/
* **FVM** - Flutter Version Manager: https://fvm.app/documentation/getting-started/installation
* **Task** — so `task` works from CMD and PowerShell (installed in step 7):
  https://taskfile.dev/installation/
* **Node.js 24** (optional, for the docs website): https://nodejs.org/
* **Visual Studio Code**: https://code.visualstudio.com/

### 1. Enable Developer Mode (required for Flutter plugin symlinks)

Building the Windows client with plugins needs symlink support. Without it,
Flutter fails with “Building with plugins requires symlink support”. Turn on
**Developer Mode** in Windows Settings → Privacy & security → For developers
(this allows unprivileged creation of the plugin symlinks Flutter needs).

### 2. Enable long paths (recommended)

Flutter and nested `node_modules` trees can hit Windows' 260-character path
limit. In an elevated PowerShell:

```powershell
New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem" `
  -Name "LongPathsEnabled" -Value 1 -PropertyType DWORD -Force
```

This is separate from Developer Mode and does not replace it.

### 3. Clone the repository

In CMD or PowerShell:

```bat
git clone https://github.com/flet-dev/flet.git
cd flet
```

Prefer a short path such as `C:\src\flet` to keep path lengths down.

### 4. Install Flutter

Follow the
[official Windows guide](https://docs.flutter.dev/get-started/install/windows)
to install Flutter and add it to `PATH`. This Flutter is only the bootstrap
used to install FVM next; Flet itself builds with the pinned version.

Confirm Visual Studio / the C++ workload is visible:

```bat
flutter doctor
```

`flutter doctor` should not report missing Visual Studio components before
you continue.

### 5. Install FVM

```bat
dart pub global activate fvm
```

Add the pub cache bin directory to your user `PATH`:

* `%LOCALAPPDATA%\Pub\Cache\bin`

Then open a **new** CMD or PowerShell window and, from the repository root,
install the Flutter version pinned in `.fvmrc`:

```bat
fvm install
fvm flutter doctor
```

### 6. Install uv and set up the Python SDK

PowerShell:

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

Add `%USERPROFILE%\.local\bin` (and, if prompted,
`%USERPROFILE%\AppData\Roaming\Python\Scripts`) to `PATH`, then:

```bat
cd sdk\python
uv sync
cd ..\..
```

### 7. Install Task

So that `task` works the same from CMD and PowerShell:

```bat
choco install go-task
```

or:

```bat
scoop install task
```

See also the [Task installation guide](https://taskfile.dev/installation/).
Verify in both shells:

```bat
task --list
```

### 8. Set up the Flutter client

```bat
cd client
fvm flutter pub get
cd ..
```

Or: `task setup` (runs `uv sync`, installs the pre-commit hooks, then runs
`fvm install` and `flutter pub get`).

Optional check: `task check-windows` verifies git, uv, fvm and that Visual
Studio with the C++ tools is installed (via `vswhere`, the same discovery
Flutter uses — `cl.exe` need not be on `PATH` in a normal terminal).

### 9. Set environment variables

Open **System Properties → Environment Variables** and add user variables
(replace `{path-to-flet}` with your clone, e.g. `C:\src\flet`, and `x64` with
`arm64` on ARM machines):

| Variable | Value |
|---|---|
| `FLET_VIEW_PATH` | `{path-to-flet}\client\build\windows\x64\runner\Release` |
| `FLET_WEB_PATH` | `{path-to-flet}\client\build\web` |

Or in PowerShell for the current user (persist across sessions), here for a
clone in `C:\src\flet`:

```powershell
[Environment]::SetEnvironmentVariable(
  "FLET_VIEW_PATH",
  "C:\src\flet\client\build\windows\x64\runner\Release",
  "User")
[Environment]::SetEnvironmentVariable(
  "FLET_WEB_PATH",
  "C:\src\flet\client\build\web",
  "User")
```

Open a new terminal after changing user environment variables.

### 10. Build the Flutter client

```bat
cd client
fvm flutter build windows
fvm flutter build web --wasm
```

Or from the repo root:

```bat
task client:build-windows
task client:build-web
```

When the build is complete, you should see the Flet bundle in the
`FLET_VIEW_PATH` (running it will open a blank window).

### 11. Verify installation

Create a `hello.py` file (see [Check the installation](#check-the-installation))
and run it with `uv run python hello.py`. You should see a window with
"Hello, world!".

### Running tests

```bat
cd sdk\python
uv run --group test pytest packages/*/tests
```

Or: `task test`. Integration tests:
`task test-integration` (one pytest process per directory, as CI does) — see
the
[integration tests README](sdk/python/packages/flet/integration_tests/README.md).

### Debugging with the local Flutter client

Two terminals (CMD or PowerShell):

```bat
task new-app -- hello
task dev-app -- playground/hello.py
task dev-client
```

### Additional notes

* Prefer developing on native Windows or in WSL2 — not both sharing one
  Flutter SDK. A Windows Flutter under `/mnt/c/...` cannot build a Linux
  client inside WSL2 (see the Linux section).
* For Android development, install Android Studio and set up an emulator or
  device.
* Refer to the official Flutter documentation for any platform-specific setup.
