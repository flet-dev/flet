import json

from flet_cli.cli import _render_version
from flet_cli.utils.python_versions import PYTHON_BUILD_RELEASE_DATE


class TestVersionJson:
    """`flet --version --json` output."""

    def test_python_build_is_the_pinned_release(self, monkeypatch):
        """`python_build` is the python-build release date flet-cli pins."""
        monkeypatch.delenv("FLET_PYTHON_BUILD_RELEASE_DATE", raising=False)
        info = json.loads(_render_version(as_json=True))
        assert info["python_build"] == PYTHON_BUILD_RELEASE_DATE

    def test_python_build_follows_the_override(self, monkeypatch):
        """`FLET_PYTHON_BUILD_RELEASE_DATE` changes the reported release date."""
        monkeypatch.setenv("FLET_PYTHON_BUILD_RELEASE_DATE", "20990101")
        info = json.loads(_render_version(as_json=True))
        assert info["python_build"] == "20990101"
