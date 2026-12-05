---
title: "Run apps against your changes"
sidebar_label: "Running apps"
---

import TabItem from '@theme/TabItem';
import Tabs from '@theme/Tabs';

You test a change by running an app that uses it. There are two ways, depending on what you
changed:

- **Python only:** run the app with the client you built. Python changes apply when the app
  starts again.
- **Dart:** run a debug client from `client/`. It reloads Dart changes in a second, without a
  rebuild, and prints the client's logs and errors.

Both run the Python packages of your clone. The commands below run from `sdk/python`, and the paths
of your apps are relative to it. The client's tasks, `task dev-client` among them, run from the root
of the clone (see [Run tasks](development-setup.md#run-tasks)). `task new-app -- <name>` creates an
app in `sdk/python/playground`, a folder git ignores, to try things in.

## With the client you built

Once `FLET_VIEW_PATH` and `FLET_WEB_PATH` point to your builds (see
[Development setup](development-setup.md#point-flet-at-your-client)):

```bash
uv run flet run playground/hello.py          # desktop window
uv run flet run --web playground/hello.py    # browser
```

[`flet run`](../cli/flet-run.md) restarts the app when you save its script (`--recursive` watches its whole folder). It
doesn't watch Flet's own code: after changing a file in `sdk/python/packages`, stop the app and run
it again. To run an app without the restarts, as a user would: `uv run python playground/hello.py`.

The examples of the docs are apps too:

```bash
uv run flet run examples/controls/material/alert_dialog/modal_and_non_modal/main.py
```

After a change to Dart code, rebuild the client (`task client:build`, or `task client:build-web`
for the web), then run the app again.

## With the debug client

The debug client is `client/` run with `flutter run`. It doesn't start apps: it connects to the
app at `http://localhost:8550`. So the app runs as a web server on that port, and the client runs
in a second terminal.

Terminal 1, in `sdk/python`:

```bash
task dev-app -- hello
```

which runs:

```bash
uv run flet run --web --port 8550 playground/hello.py
```

`hello` is the name of an app in `playground`. A path works too, for any other app:
`task dev-app -- examples/apps/calculator/main.py`. Arguments after the app go to `flet run`.

It also opens the app in your browser, with your web client. You can close that tab.

Terminal 2, from the root of the clone:

```bash
task dev-client
```

which runs, in `client`, `fvm flutter run -d` with your desktop's device:

<Tabs groupId="os" queryString>
<TabItem value="linux" label="Linux">

```bash
fvm flutter run -d linux
```

</TabItem>
<TabItem value="macos" label="macOS">

```bash
fvm flutter run -d macos
```

</TabItem>
<TabItem value="windows" label="Windows">

```bash
fvm flutter run -d windows
```

</TabItem>
</Tabs>

The first start compiles the client, which takes a minute or two. Then, in terminal 2:

| Key | What it does |
|-----|--------------|
| `r` | hot reload: applies your Dart changes to the running client, in about a second |
| `R` | hot restart: restarts the client, which reconnects to the app. Use it when a hot reload isn't enough, for example after changing a `State` class's fields or `initState()`. |
| `q` | quits the client |
| `h` | lists every other key `flutter run` takes |

Saving the app's script restarts it in terminal 1, and the client reconnects to it. After a change
to Flet's own Python code, stop terminal 1 with <kbd>Ctrl</kbd>+<kbd>C</kbd> and start it again.

### On other devices

After `--`, `task dev-client` takes the device to run on, from `fvm flutter devices`, and options of
`flutter run`:

```bash
task dev-client -- chrome
task dev-client -- emulator-5554
task dev-client -- chrome --web-port 8080
```

The debug client connects to a fixed address: `localhost:8550`, or `10.0.2.2:8550` on Android, the
emulator's address of your computer. Neither reaches your computer from a physical phone, so test
on an emulator or a simulator.

## Debugging Python

- **Logs:** Flet logs through Python's `logging`, under the `flet` logger. Turn them on in your app
  with `logging.basicConfig(level=logging.DEBUG)`; see [Logging](../cookbook/logging.md).
- **`flet run -v`** (or `-vv` for more) prints Flet's debug logs, such as which client it starts.
- **A debugger:** run the app with `uv run python playground/hello.py` from your IDE's debugger, with
  `sdk/python/.venv` as the interpreter.

## Stopping an app

Close the client's window: the app's Python process ends with it. In web mode, stop `flet run` with
<kbd>Ctrl</kbd>+<kbd>C</kbd>. If port 8550 stays busy (`Address already in use`), an earlier app is
still running: `task free-port` stops it on Linux and macOS.
