# Integration tests

Python tests that start apps in the real Flutter client, act on them and compare screenshots with
the golden ones in the `golden/<platform>` folders. Run one folder or file at a time, from the
repository root:

```bash
task test-integration -- controls/material
task test-integration -- controls/material/test_button.py
```

[Testing](https://flet.dev/docs/contributing/testing#integration-tests)
([source](../../../../../website/docs/contributing/testing.md)) explains how to update goldens,
build the test app once, and run on a simulator or an emulator.
[Environment variables](https://flet.dev/docs/reference/environment-variables#flet_test_app_binary)
describes every `FLET_TEST_*` setting.
