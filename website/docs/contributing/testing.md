---
title: "Testing"
---

Flet has three kinds of tests. Which ones your change needs depends on where it is:

| You changed | Test it with |
|-------------|--------------|
| Python logic: updates, events, hooks, routing, the command line | [Python unit tests](#python-unit-tests) |
| How a control renders or behaves | a [Dart widget test](#dart-tests) or an [integration test](#integration-tests) |
| A control's look, end to end | an [integration test](#integration-tests) with a golden screenshot |

A control's properties are read in Dart, so a Python unit test of a control proves little: test
controls in Dart or with an integration test.

## Python unit tests

They live in each package's `tests` folder, such as `sdk/python/packages/flet/tests`, and run in
under a minute. From `sdk/python`:

```bash
uv run pytest                                          # every package, as CI runs them
uv run pytest packages/flet/tests/test_colors.py       # one file
uv run pytest packages/flet/tests -k theme             # tests whose name contains "theme"
```

`task test` runs the same, and takes the same paths and options after `--`:
`task test -- packages/flet/tests/test_colors.py`.

## Dart tests

The Dart package's tests are in `packages/flet/test`. Widget tests of controls are in its
`widgets` folder, one file per control, and pump a control the way the client does, in about a
second:

```bash
task test-dart                                         # every test, as CI runs them
task test-dart -- test/widgets/badge_test.dart         # one file, relative to packages/flet
```

`task test-dart` runs `fvm flutter test` in `packages/flet`, and passes it what comes after `--`.

Tests marked `@TestOn("browser")`, such as the web transport's, run only in Chrome:

```bash
task test-dart -- --platform chrome test/transport/web_socket_endpoint_web_test.dart
```

## Integration tests

Integration tests are Python tests that start an app in the real Flutter client, act on it as a user
would, and compare screenshots with the expected ones, called *golden* screenshots. They're in
`sdk/python/packages/flet/integration_tests`, with the goldens of each OS in the `golden/<os>`
folders next to the tests.

They need a display and take minutes: each test file builds and starts the client. Run one folder or
file at a time, since test file names repeat across folders. From the repository root:

```bash
task test-integration -- controls/material
task test-integration -- controls/material/test_button.py
```

which runs, from `sdk/python`:

```bash
uv run pytest -s -o log_cli=true -o log_cli_level=INFO packages/flet/integration_tests/controls/material
```

`task test-integration` without a path runs every folder that CI runs, one after another, which
takes a long time.

### Golden screenshots

A test that takes a screenshot fails when it differs from its golden, or when the golden doesn't
exist for your OS. After a change to how a control looks, update the goldens and check each new one
by eye before you commit it:

```bash
FLET_TEST_GOLDEN=failed task test-integration -- controls/material/test_button.py
```

`FLET_TEST_GOLDEN=failed` writes only the goldens that are missing or don't match, and
`FLET_TEST_GOLDEN=1` writes all of them.

CI runs the integration tests on macOS, and compares them with the macOS goldens. If you don't have a
Mac, open your pull request and say so: a maintainer can update the macOS goldens.

### A test app built once

Each test file runs `flutter test`, which builds the test app before it starts: that's most of the
time the tests take. On macOS, build the test app once and point
[`FLET_TEST_APP_BINARY`](../reference/environment-variables.md#flet_test_app_binary) at it. Each
start then takes a few seconds:

```bash
cd client
fvm flutter build macos --debug -t integration_test/app_test.dart
export FLET_TEST_APP_BINARY=$PWD/build/macos/Build/Products/Debug/Flet.app/Contents/MacOS/Flet
cd ..
task test-integration -- controls/material
```

Build it again after you change Dart code, or unset the variable to go back to `flutter test`.

### On a simulator or an emulator

Set [`FLET_TEST_PLATFORM`](../reference/environment-variables.md#flet_test_platform) and
[`FLET_TEST_DEVICE`](../reference/environment-variables.md#flet_test_device), with a device ID from
`fvm flutter devices`:

```bash
FLET_TEST_PLATFORM=ios FLET_TEST_DEVICE=<simulator-id> task test-integration -- controls/material
FLET_TEST_PLATFORM=android FLET_TEST_DEVICE=emulator-5554 task test-integration -- controls/material
```

Goldens are kept per platform, so the first run on a new platform needs `FLET_TEST_GOLDEN=1`. Tests
that load assets may need
[`FLET_TEST_USE_HTTP=true`](../reference/environment-variables.md#flet_test_use_http). The
[environment variables](../reference/environment-variables.md#flet_test_app_binary) reference lists
every `FLET_TEST_*` setting.

### Writing an integration test

Copy a test of a similar control. Each test gets the running app from the `flet_app` fixture, then
compares a control with its golden (`assert_control_screenshot()`) or acts on the app and checks the
result. The
[`create-flet-control-integration-tests`](https://github.com/flet-dev/flet/blob/main/.agents/skills/create-flet-control-integration-tests/SKILL.md)
skill describes the conventions in detail.

## Before you open a pull request

- Run the unit tests of the packages you changed, and the Dart tests if you changed Dart code.
- Run the integration tests of the controls you changed.
- Run the pre-commit hooks on your files, if `task setup` didn't install them: `task lint`. See
  [Sending a pull request](pull-requests.md#formatting-and-linting).

CI runs the unit and Dart tests on every pull request, and the integration tests on those that change
the client or the controls.
