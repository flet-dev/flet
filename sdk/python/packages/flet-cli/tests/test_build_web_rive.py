"""`flet build web` serves the Rive engine from the app (flet-dev/flet#7071)."""

import argparse
import json
from pathlib import Path

import pytest

from flet_cli.commands.build import Command as BuildCommand
from flet_cli.commands.build_base import BaseBuildCommand
from flet_cli.utils import rive_native

DEFINE = "--dart-define=RIVE_NATIVE_WASM_HOST=rive_native/"
VERSION = "44.0.0"
ENGINE_FILES = (
    "wasm/rive_native.js",
    "wasm/rive_native.wasm",
    "wasm_compatibility/rive_native.js",
    "wasm_compatibility/rive_native.wasm",
)


def _build_command(tmp_path, target_platform: str) -> BuildCommand:
    cmd = BuildCommand(argparse.ArgumentParser())
    cmd.options = argparse.Namespace(build_number=None, build_version=None)
    cmd.build_dir = tmp_path / "build"
    cmd.target_platform = target_platform
    cmd.config_platform = cmd.platforms[target_platform]["config_platform"]
    cmd.template_data = {
        "split_per_abi": False,
        "ios_provisioning_profile": None,
        "_options": {"target_arch": None},
    }
    cmd.get_pyproject = lambda *_: None
    return cmd


class TestFlutterBuildArgs:
    def test_web_builds_load_the_rive_engine_from_the_app(self, tmp_path):
        args = []

        _build_command(tmp_path, "web").add_flutter_command_args(args)

        assert DEFINE in args

    @pytest.mark.parametrize("target_platform", ["apk", "linux"])
    def test_other_platforms_do_not_get_the_define(self, tmp_path, target_platform):
        args = []

        _build_command(tmp_path, target_platform).add_flutter_command_args(args)

        assert not any("RIVE_NATIVE_WASM_HOST" in arg for arg in args)


@pytest.fixture
def offline(monkeypatch, tmp_path):
    """No network; the Rive engine is only in Flet's cache if a test puts it there."""
    requests = []

    def fetch(url):
        requests.append(url)
        raise OSError("network unreachable")

    monkeypatch.setattr(rive_native, "_fetch", fetch)
    monkeypatch.setenv("FLET_CACHE_DIR", str(tmp_path / "cache"))
    return requests


def _cache_engine(tmp_path: Path) -> None:
    for name in ENGINE_FILES:
        path = tmp_path / "cache" / "rive_native" / VERSION / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"contents of {name}")


def _web_build(tmp_path: Path, *, uses_rive: bool, no_cdn: bool = False):
    """A `flet build web` whose Flutter build has finished in `tmp_path/flutter`."""
    flutter_dir = tmp_path / "flutter"
    web = flutter_dir / "build" / "web"
    (web / "canvaskit").mkdir(parents=True)
    (web / "index.html").write_text("<html></html>")

    packages = [{"name": "flutter", "rootUri": "file:///sdk/flutter"}]
    if uses_rive:
        src = tmp_path / "pub-cache" / "rive_native" / "lib" / "src"
        src.mkdir(parents=True)
        (src / "wasm_version.dart").write_text(f"const wasmVersion = '{VERSION}';")
        packages.append({"name": "rive_native", "rootUri": src.parents[1].as_uri()})
    (flutter_dir / ".dart_tool").mkdir()
    (flutter_dir / ".dart_tool" / "package_config.json").write_text(
        json.dumps({"configVersion": 2, "packages": packages})
    )

    cmd = BaseBuildCommand(argparse.ArgumentParser())
    cmd.options = argparse.Namespace(no_cdn=no_cdn)
    cmd.get_pyproject = lambda *_: None
    cmd.verbose = 0
    cmd.flutter_dir = flutter_dir
    cmd.out_dir = tmp_path / "out"
    cmd.rel_out_dir = "out"
    cmd.assets_path = tmp_path / "assets"
    cmd.target_platform = "web"
    cmd.package_platform = "Emscripten"
    cmd.template_data = {
        "artifact_name": "app",
        "project_name": "app",
        "product_name": "App",
    }
    cmd.emojis = {"checkmark": ""}
    cmd.update_status = lambda *_: None
    cmd.cleanup_messages = []

    def cleanup(exit_code, message=None, no_border=False):
        cmd.cleanup_messages.append(message)
        raise SystemExit(exit_code)

    cmd.cleanup = cleanup
    return cmd


class TestBuildOutput:
    @pytest.mark.parametrize("no_cdn", [False, True], ids=["cdn", "no-cdn"])
    def test_an_app_using_rive_ships_the_engine(self, offline, tmp_path, no_cdn):
        _cache_engine(tmp_path)
        cmd = _web_build(tmp_path, uses_rive=True, no_cdn=no_cdn)

        cmd.copy_build_output()

        for name in ENGINE_FILES:
            assert (cmd.out_dir / "rive_native" / name).is_file()
        assert offline == []

    def test_an_app_without_rive_ships_no_engine(self, offline, tmp_path):
        cmd = _web_build(tmp_path, uses_rive=False)

        cmd.copy_build_output()

        assert not (cmd.out_dir / "rive_native").exists()
        assert offline == []

    def test_the_build_stops_when_the_engine_cannot_be_downloaded(
        self, offline, tmp_path
    ):
        cmd = _web_build(tmp_path, uses_rive=True)

        with pytest.raises(SystemExit) as exit_info:
            cmd.copy_build_output()

        assert exit_info.value.code == 1
        assert (
            "registry.npmjs.org/@rive-app/flutter-native-wasm/44.0.0"
            in (cmd.cleanup_messages[0])
        )
