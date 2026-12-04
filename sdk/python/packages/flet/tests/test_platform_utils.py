import pytest

from flet.utils import platform_utils


class TestIsLinuxServer:
    """Tests :func:`flet.utils.platform_utils.is_linux_server` on a Linux host."""

    @pytest.fixture(autouse=True)
    def linux_host(self, monkeypatch):
        """Simulates a non-WSL Linux desktop host with no display variables set."""
        monkeypatch.setattr(platform_utils.platform, "system", lambda: "Linux")
        monkeypatch.setattr(platform_utils.os.path, "exists", lambda path: False)
        for name in ("FLET_PLATFORM", "DISPLAY", "WAYLAND_DISPLAY"):
            monkeypatch.delenv(name, raising=False)

    def test_no_display_is_server(self):
        """A host without `DISPLAY` or `WAYLAND_DISPLAY` is headless."""
        assert platform_utils.is_linux_server()

    def test_empty_wayland_display_is_server(self, monkeypatch):
        """An empty `WAYLAND_DISPLAY`, as some containers export, is headless."""
        monkeypatch.setenv("WAYLAND_DISPLAY", "")
        assert platform_utils.is_linux_server()

    def test_empty_x11_display_is_server(self, monkeypatch):
        """An empty `DISPLAY` names no X11 display, so the host is headless."""
        monkeypatch.setenv("DISPLAY", "")
        assert platform_utils.is_linux_server()

    def test_wayland_display_is_not_server(self, monkeypatch):
        """A Wayland session without XWayland sets only `WAYLAND_DISPLAY`."""
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        assert not platform_utils.is_linux_server()

    def test_x11_display_is_not_server(self, monkeypatch):
        """An X11 session sets `DISPLAY`."""
        monkeypatch.setenv("DISPLAY", ":0")
        assert not platform_utils.is_linux_server()

    def test_x11_and_wayland_display_is_not_server(self, monkeypatch):
        """A Wayland session with XWayland sets both variables."""
        monkeypatch.setenv("DISPLAY", ":0")
        monkeypatch.setenv("WAYLAND_DISPLAY", "wayland-0")
        assert not platform_utils.is_linux_server()
