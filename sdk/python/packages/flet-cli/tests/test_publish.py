"""`flet publish`."""

import argparse
import json
import shutil
import tarfile
from pathlib import Path

import pytest

import flet.utils.pip
import flet_web
from flet_cli.commands.publish import Command

CLIENT_WEB_DIR = Path(__file__).resolve().parents[5] / "client" / "web"


@pytest.fixture
def publish(tmp_path, monkeypatch):
    """Run `flet publish` on an app with the given `pyproject.toml`.

    Returns the published `manifest.json`.
    """
    web_dir = tmp_path / "web"
    web_dir.mkdir()
    for name in ("index.html", "manifest.json"):
        shutil.copy(CLIENT_WEB_DIR / name, web_dir / name)
    monkeypatch.setattr(flet_web, "get_package_web_dir", lambda: str(web_dir))
    monkeypatch.setattr(
        flet.utils.pip, "ensure_flet_web_package_installed", lambda: None
    )

    def run(pyproject: str, *args: str) -> dict:
        app_dir = tmp_path / "app"
        app_dir.mkdir(exist_ok=True)
        (app_dir / "main.py").write_text("import flet as ft\n", encoding="utf-8")
        (app_dir / "pyproject.toml").write_text(pyproject, encoding="utf-8")
        parser = argparse.ArgumentParser()
        command = Command(parser)
        command.handle(parser.parse_args([str(app_dir / "main.py"), *args]))
        manifest = app_dir / "dist" / "manifest.json"
        return json.loads(manifest.read_text(encoding="utf-8"))

    return run


class TestPublishManifestNames:
    def test_pwa_short_name_from_pyproject(self, publish):
        """`[tool.flet.web].pwa_short_name` sets `short_name`, not `name`."""
        manifest = publish(
            '[project]\nname = "cool_counter"\n\n'
            '[tool.flet.web]\npwa_short_name = "Short"\n'
        )
        assert manifest["short_name"] == "Short"
        assert manifest["name"] == "cool_counter"

    def test_app_short_name_flag_wins(self, publish):
        """`--app-short-name` takes precedence over `pwa_short_name`."""
        manifest = publish(
            '[project]\nname = "cool_counter"\n\n'
            '[tool.flet.web]\npwa_short_name = "Short"\n',
            "--app-short-name",
            "FromCli",
        )
        assert manifest["short_name"] == "FromCli"

    def test_short_name_defaults_to_product(self, publish):
        """Without a short name, `short_name` is the product name."""
        manifest = publish(
            '[project]\nname = "cool_counter"\n\n'
            '[tool.flet]\nproduct = "Cool Counter"\n'
        )
        assert manifest["short_name"] == "Cool Counter"
        assert manifest["name"] == "Cool Counter"

    def test_short_name_defaults_to_project_name(self, publish):
        """Without a short name or product, `short_name` is the project name."""
        manifest = publish('[project]\nname = "cool_counter"\n')
        assert manifest["short_name"] == "cool_counter"


class TestPublishAssets:
    """Copy the selected assets to the published site instead of the app archive."""

    @pytest.mark.parametrize(
        "selection",
        [
            "default",
            "relative",
            "absolute_inside",
            "absolute_outside",
            "absolute_missing",
        ],
    )
    def test_assets_directory(self, publish, tmp_path, selection):
        """Omitted and explicit asset paths select the corresponding directory."""
        app = tmp_path / "app"
        default_assets = app / "assets"
        default_assets.mkdir(parents=True)
        (default_assets / "default.txt").write_text("default", encoding="utf-8")

        custom_assets = (
            tmp_path / "shared assets"
            if selection == "absolute_outside"
            else app / "custom assets"
        )
        if selection != "absolute_missing":
            custom_assets.mkdir()
            (custom_assets / "custom.txt").write_text("custom", encoding="utf-8")

        args = []
        if selection != "default":
            path = custom_assets.name if selection == "relative" else str(custom_assets)
            args = ["--assets", path]
        publish('[project]\nname = "assets-test"\n', *args)

        dist = app / "dist"
        assert (dist / "default.txt").is_file() == (selection == "default")
        assert (dist / "custom.txt").is_file() == (
            selection not in ("default", "absolute_missing")
        )
        if (dist / "custom.txt").is_file():
            assert (dist / "custom.txt").read_text(encoding="utf-8") == "custom"

        with tarfile.open(dist / "app.tar.gz", "r:gz") as archive:
            names = {Path(member.name).name for member in archive.getmembers()}
        assert "main.py" in names
        assert ("default.txt" in names) == (selection != "default")
        assert ("custom.txt" in names) == (selection == "default")
