---
name: run-tests
description: Use when asked to run tests, or to check a change with tests - Python unit tests, Dart tests of packages/flet, or integration tests with golden screenshots. Says which tests a change needs and how to run and report them.
---

## Which tests

| The change is in                                                | Run                                        |
|-----------------------------------------------------------------|--------------------------------------------|
| Python logic: updates, events, hooks, routing, the command line | Python unit tests                          |
| How a control renders or behaves (Dart, `packages/flet`)        | Dart tests, or integration tests           |
| A control's look, end to end                                    | integration tests, with golden screenshots |

A control's properties are read in Dart, so a Python unit test of a control proves little. Test
controls with a Dart widget test or an integration test.

Run `task` commands from the repository root. The `uv run` commands run from `sdk/python`.

## Python unit tests

Under a minute. Every package, as CI runs them:

```bash
task test
task test -- packages/flet/tests/test_colors.py        # one file
task test -- packages/flet/tests -k theme              # tests whose name contains "theme"
```

`task test` runs `uv run pytest` in `sdk/python`, with the paths and options after `--`.

## Dart tests

The tests of `packages/flet/test`: widget tests of controls in `test/widgets`, one file per control.
About 15 seconds for all of them:

```bash
task test-dart
task test-dart -- test/widgets/badge_test.dart         # one file, relative to packages/flet
```

`task test-dart` runs `fvm flutter test` in `packages/flet`. Tests marked `@TestOn("browser")` run
only in Chrome, as CI's second Dart step does:

```bash
task test-dart -- --platform chrome test/transport/web_socket_endpoint_web_test.dart
```

## Integration tests

Python tests in `sdk/python/packages/flet/integration_tests` that start apps in the real Flutter
client and compare screenshots with goldens. They need a desktop session and take minutes.

- Run one folder or file at a time: test file names repeat across folders. Don't run the whole
  suite (`task test-integration` without a path) unless asked.

  ```bash
  task test-integration -- controls/material
  task test-integration -- controls/material/test_button.py
  PYTEST_ADDOPTS="-k test_basic" task test-integration -- controls/material/test_button.py
  ```

- Each test file builds the client with `flutter test` unless `FLET_TEST_APP_BINARY` points to a
  test app built once (on macOS:
  `cd client && fvm flutter build macos --debug -t integration_test/app_test.dart`, then
  `client/build/macos/Build/Products/Debug/Flet.app/Contents/MacOS/Flet`). Rebuild it after any
  Dart change, or the tests run the old Dart code.
- A failed screenshot test writes `<file>_<name>_actual.png` next to its golden in
  `golden/<platform>/<file>/`. Look at both images: the similarity number alone doesn't say what
  changed.
- Goldens are kept per platform. Only macOS has a full set, and CI compares only those. On another
  platform, a missing golden fails the test. Don't commit goldens of other platforms unless asked.
- Update goldens only for an intended visual change: `FLET_TEST_GOLDEN=failed` rewrites the missing
  and mismatching ones, `FLET_TEST_GOLDEN=1` all of them. Look at every new golden before you
  commit it.
- On a simulator or an emulator, set `FLET_TEST_PLATFORM` (`ios`, `android`) and `FLET_TEST_DEVICE`
  (an ID from `fvm flutter devices`).

## Reporting

Say which commands you ran and what they printed at the end: the counts of passed, failed and
skipped tests. For each failure, give the test's name and its error. For a screenshot failure, also
give the path of its `_actual.png`. Say which tests the change needed that you didn't run, and why.

## References

- `website/docs/contributing/testing.md`: the same, for people, with more detail.
- `website/docs/reference/environment-variables.md`: every `FLET_TEST_*` setting.
- `create-flet-control-integration-tests`: how to write integration tests.
