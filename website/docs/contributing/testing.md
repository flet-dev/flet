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

The
[integration tests README](https://github.com/flet-dev/flet/blob/main/sdk/python/packages/flet/integration_tests/README.md)
has the other settings, such as running on an iOS simulator or an Android emulator, and a prebuilt
test app that starts in seconds instead of minutes.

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
