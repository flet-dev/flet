"""How `flet run` prints the QR code and link for a mobile device."""

import io
import types

import pytest

from flet_cli.commands import run as run_module
from flet_cli.utils import terminal_qr_code
from flet_cli.utils.terminal_qr_code import WindowsConsoleInfo, print_terminal_qr_code


class _Stdout:
    """A stdout of one encoding whose written text can be read back."""

    def __init__(self, encoding):
        """Creates the stream with `encoding`."""
        self.buffer = io.BytesIO()
        self.stream = io.TextIOWrapper(self.buffer, encoding=encoding)

    def text(self):
        """Returns the text written so far."""
        self.stream.flush()
        return self.buffer.getvalue().decode(self.stream.encoding)


@pytest.fixture
def stdout(monkeypatch):
    """Returns a function that makes stdout a stream of the given encoding."""

    def make(encoding):
        """Replaces stdout with a `_Stdout` of `encoding` and returns it."""
        out = _Stdout(encoding)
        monkeypatch.setattr("sys.stdout", out.stream)
        return out

    return make


@pytest.fixture
def console(monkeypatch):
    """Returns a function that sets the Windows console stdout writes to."""

    def set_console(info):
        """Makes `get_windows_console_info()` return `info`."""
        monkeypatch.setattr(terminal_qr_code, "get_windows_console_info", lambda: info)

    set_console(None)
    return set_console


_CJK_CONSOLE = WindowsConsoleInfo(cjk_font=True, width=120, height=50, background=0)


class TestPrintTerminalQrCode:
    """The renderer :func:`print_terminal_qr_code` picks for the output."""

    def test_uses_half_blocks_for_utf8_output(self, stdout, console):
        """Output that can encode half blocks gets the compact code."""
        out = stdout("utf-8")

        assert print_terminal_qr_code("flet://flet-host/x") is True
        assert "\u2584" in out.text()

    def test_uses_colors_in_a_console_with_a_cjk_font(
        self, stdout, console, monkeypatch
    ):
        """A console with a CJK font gets the code drawn in colors, without half
        blocks."""
        monkeypatch.delenv("NO_COLOR", raising=False)
        monkeypatch.setenv("FORCE_COLOR", "1")
        monkeypatch.setenv("TERM", "xterm-256color")
        out = stdout("utf-8")
        console(_CJK_CONSOLE)

        assert print_terminal_qr_code("flet://flet-host/x") is True
        text = out.text()
        assert "\x1b[" in text
        assert "##" in text
        assert "\u2584" not in text

    def test_prints_nothing_in_a_cjk_console_without_colors(
        self, stdout, console, monkeypatch
    ):
        """With `NO_COLOR`, a console with a CJK font gets no code at all."""
        monkeypatch.setenv("NO_COLOR", "1")
        monkeypatch.setenv("FORCE_COLOR", "1")
        out = stdout("utf-8")
        console(_CJK_CONSOLE)

        assert print_terminal_qr_code("flet://flet-host/x") is False
        assert out.text() == ""

    def test_prints_nothing_for_output_redirected_to_a_cjk_code_page(
        self, stdout, console
    ):
        """Output in a code page without the half blocks gets no code at all."""
        out = stdout("cp936")

        assert print_terminal_qr_code("flet://flet-host/x") is False
        assert out.text() == ""


class TestMobileOutput:
    """What `flet run --ios` and `--android` print while the app runs."""

    @pytest.mark.parametrize("android", [False, True])
    def test_link_and_app_output_reach_stdout_in_a_cjk_code_page(
        self, stdout, console, monkeypatch, android
    ):
        """With stdout in CP936 and a Korean path in the app's URL, the URL is
        printed percent-encoded, followed by the device link and the app's next
        line of output."""
        monkeypatch.setattr(run_module, "get_local_ip", lambda: "192.168.1.2")
        out = stdout("cp936")
        handler = run_module.Handler.__new__(run_module.Handler)
        handler.page_url_prefix = "PAGE_URL_TEST"
        handler.page_url = None
        handler.hidden = False
        handler.web = False
        handler.ios = not android
        handler.android = android

        handler.print_output(
            types.SimpleNamespace(
                stdout=io.StringIO(
                    "PAGE_URL_TEST http://127.0.0.1:8550/\ud55c\uae00\nnext line\n"
                )
            )
        )

        lines = out.text().splitlines()
        assert (
            lines[0] == "App is running on: http://192.168.1.2:8550/%ED%95%9C%EA%B8%80"
        )
        assert lines[-3:] == [
            "Open on the device:",
            "https://android.flet.dev/192.168.1.2%3A8550/%ED%95%9C%EA%B8%80"
            if android
            else "flet://flet-host/http%3A%2F%2F192.168.1.2%3A8550%2F%ED%95%9C%EA%B8%80",
            "next line",
        ]
