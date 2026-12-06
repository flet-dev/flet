"""Tests for `flet pack` on macOS.

`flet pack` changes the icon and `Info.plist` of Flet's desktop client, then
re-signs it. These tests check that the new signature keeps the client's
entitlements, such as the file access `FilePicker` needs.

PyInstaller isn't a test dependency, so the tests stub `PyInstaller.building.icon`,
the only part of it `flet_cli.__pyinstaller.macos_utils` imports. The test marked
`skipif(sys.platform != "darwin")` runs the real `codesign`; ad-hoc signing needs
no certificate, so it runs on any Mac.
"""

import importlib
import plistlib
import shutil
import subprocess
import sys
import types
from pathlib import Path

import pytest

READ_WRITE = "com.apple.security.files.user-selected.read-write"
"""The entitlement `FilePicker` needs in Flet's desktop client."""


@pytest.fixture
def macos_utils(monkeypatch):
    """
    `flet_cli.__pyinstaller.macos_utils`, imported with or without PyInstaller.

    Without PyInstaller, the module is imported against a stub and removed again
    after the test, so no later import gets the stub-bound copy.
    """
    module_name = "flet_cli.__pyinstaller.macos_utils"
    try:
        import PyInstaller.building.icon  # noqa: F401
    except ImportError:
        pass
    else:
        return importlib.import_module(module_name)

    icon = types.ModuleType("PyInstaller.building.icon")
    icon.normalize_icon_type = lambda *args, **kwargs: None
    for name in ("PyInstaller", "PyInstaller.building"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, "PyInstaller.building.icon", icon)
    # Recording the module's entry and its package attribute first makes
    # monkeypatch restore both (or remove them) after the test.
    package = importlib.import_module("flet_cli.__pyinstaller")
    monkeypatch.setitem(sys.modules, module_name, None)
    monkeypatch.setattr(package, "macos_utils", None, raising=False)
    del sys.modules[module_name]
    return importlib.import_module(module_name)


def _make_signed_app(root: Path) -> Path:
    """Builds a minimal app bundle, ad-hoc signed with the read-write entitlement."""
    app = root / "Client.app"
    executable = app / "Contents" / "MacOS" / "Client"
    executable.parent.mkdir(parents=True)
    shutil.copy("/usr/bin/true", executable)
    (app / "Contents" / "Info.plist").write_bytes(
        plistlib.dumps(
            {
                "CFBundleExecutable": "Client",
                "CFBundleIdentifier": "dev.flet.test-client",
                "CFBundlePackageType": "APPL",
            }
        )
    )
    entitlements = root / "client.entitlements"
    entitlements.write_bytes(plistlib.dumps({READ_WRITE: True}))
    subprocess.run(
        ["codesign", "-s", "-", "--force", "--entitlements", entitlements, app],
        check=True,
        capture_output=True,
    )
    return app


def _entitlements(app: Path) -> dict:
    """Returns the entitlements in an app bundle's signature."""
    output = subprocess.run(
        ["codesign", "-d", "--entitlements", "-", "--xml", app],
        check=True,
        capture_output=True,
    ).stdout
    return plistlib.loads(output) if output.strip() else {}


class TestSignAppBundle:
    """`sign_app_bundle()` re-signs the client without dropping its entitlements."""

    def test_asks_codesign_to_keep_entitlements(self, macos_utils, monkeypatch):
        """The `codesign` call keeps the existing entitlements."""
        calls = []

        def run(args, **kwargs):
            """Records the `codesign` arguments and reports success."""
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, "")

        monkeypatch.setattr(macos_utils.subprocess, "run", run)
        macos_utils.sign_app_bundle("/tmp/Flet.app")

        assert calls[0][0] == "codesign"
        assert "--preserve-metadata=entitlements" in calls[0]
        assert calls[0][-1] == "/tmp/Flet.app"

    @pytest.mark.skipif(sys.platform != "darwin", reason="needs macOS codesign")
    def test_signed_client_keeps_its_entitlements(self, macos_utils, tmp_path):
        """A re-signed bundle still has the entitlement `FilePicker` needs."""
        app = _make_signed_app(tmp_path)
        assert _entitlements(app).get(READ_WRITE) is True

        macos_utils.sign_app_bundle(str(app))

        assert _entitlements(app).get(READ_WRITE) is True
