"""
Printing QR codes to the terminal, readable in any console font.
"""

import sys
from typing import NamedTuple, Optional

import qrcode
from rich.color import Color
from rich.console import Console
from rich.style import Style
from rich.text import Text

from flet.utils import is_windows


def print_terminal_qr_code(data: str) -> bool:
    """
    Print `data` as a QR code to the terminal.

    The code is normally drawn with the half-block characters `▀`, `▄` and `█`,
    which fit two rows of modules into each line. The CJK fonts of the classic
    Windows console often lack `▀` and draw `▄` and `█` two cells wide, which
    smears the code beyond scanning. When the console uses such a font (see
    :attr:`WindowsConsoleInfo.cjk_font`), the code is therefore drawn with
    colors instead (see :func:`print_colored_qr_code`).

    Args:
        data: The text to encode.

    Returns:
        `True` if the code was printed, `False` if the output can't show it: a
            console with a CJK font but without colors, or an encoding that
            lacks the half blocks, as with a legacy code page when output is
            redirected.
    """

    if sys.stdout is None:
        return False
    console = get_windows_console_info()
    if console is not None and console.cjk_font:
        return print_colored_qr_code(data, console)
    try:
        "\u2580\u2584\u2588\u00a0".encode(
            getattr(sys.stdout, "encoding", None) or "utf-8"
        )
    except (LookupError, UnicodeEncodeError):
        return False
    qr = qrcode.QRCode()
    qr.add_data(data)
    qr.print_ascii(invert=True)
    return True


def print_colored_qr_code(data: str, console: "WindowsConsoleInfo") -> bool:
    """
    Print `data` as a QR code drawn with colors to a Windows console.

    Each module is two `#` characters whose foreground and background colors
    are the same, black or bright white, so no font can distort it. The
    characters aren't spaces because the console treats colored spaces at the
    end of a line as blank: it cuts them off when the window is narrowed, and
    stretches the last color to the right edge when it is widened again. With
    visible characters, the console wraps the rows instead, and joins them back
    when the window is widened. Each row ends with one `#` in the console's
    background color, so the color stretched to the right edge on widening is
    the background.

    One line per module takes twice the height of half blocks, so the code uses
    the lowest error correction level and a quiet zone of two modules instead
    of the usual four, which scanners tolerate. A typical link then takes 33
    lines of 67 characters. When the console window is narrower than that, a
    line below the code asks to widen it, which joins the wrapped rows. When it
    is too short to show the code and the lines printed after it, a line asks
    to scroll up or enlarge it.

    Args:
        data: The text to encode.
        console: The console that stdout writes to.

    Returns:
        `True` if the code was printed, `False` if the console shows no colors,
            for example because `NO_COLOR` is set.
    """

    rich_console = Console(highlight=False)
    if not rich_console.color_system or rich_console.no_color:
        return False
    qr = qrcode.QRCode(border=2, error_correction=qrcode.constants.ERROR_CORRECT_L)
    qr.add_data(data)
    matrix = qr.get_matrix()
    light = Style(color="bright_white", bgcolor="bright_white")
    dark = Style(color="black", bgcolor="black")
    background = Color.from_ansi(console.background)
    row_end = Style(color=background, bgcolor=background)
    code = Text()
    for row in matrix:
        for module in row:
            code.append("##", dark if module else light)
        code.append("#", row_end)
        code.append("\n")
    rich_console.print(code, end="", soft_wrap=True)
    if console.width <= 2 * len(matrix) + 1:
        print("Widen the window to show the QR code.")
    elif console.height < len(matrix) + 4:
        print("Scroll up or enlarge the window to see the whole QR code.")
    return True


class WindowsConsoleInfo(NamedTuple):
    """What :func:`print_terminal_qr_code` needs to know of a Windows console."""

    cjk_font: bool
    """
    Whether the console is a classic console window that draws text with a CJK
    font.

    That is when its output code page is one of :data:`CJK_CODE_PAGES`, for
    which the console offers only CJK fonts, or when its font is one of
    :data:`CJK_CONSOLE_FONTS`, which it keeps when the code page is changed.

    Terminals such as Windows Terminal host the console as a hidden pseudo
    console instead, which reports a placeholder font, the CJK default one in a
    CJK locale. They draw block characters themselves, whatever their font, so
    they don't count.
    """

    width: int
    """The width of the console's screen buffer, in characters."""

    height: int
    """The height of the console's window, in lines."""

    background: int
    """
    The ANSI color number of the console's current background color, which is
    its default one unless something printed before changed it.
    """


CJK_CONSOLE_FONTS = frozenset(
    {
        "新宋体",
        "NSimSun",
        "宋体",
        "SimSun",
        "ＭＳ ゴシック",
        "MS Gothic",
        "굴림체",
        "GulimChe",
        "細明體",
        "MingLiU",
    }
)
"""
The default fonts of the classic Windows console for the Japanese (932),
Simplified Chinese (936), Korean (949) and Traditional Chinese (950) code pages,
by their local and English names.
"""

CJK_CODE_PAGES = frozenset({932, 936, 949, 950})
"""The Japanese, Simplified Chinese, Korean and Traditional Chinese code pages."""

WINDOWS_TO_ANSI_COLOR = (0, 4, 2, 6, 1, 5, 3, 7, 8, 12, 10, 14, 9, 13, 11, 15)
"""
ANSI color numbers of the 16 Windows console colors, by Windows color number.
"""


def get_windows_console_info() -> Optional[WindowsConsoleInfo]:
    """
    Read the font, size and background color of the Windows console that
    stdout writes to.

    Unlike the terminal size Python and rich report, which can be stale inside
    `flet run`, the size read here is current. The API is called through a
    `kernel32` handle of its own, so argument types that other code sets on the
    shared `ctypes.windll.kernel32` functions can't break the calls.

    Returns:
        The console's information, or `None` if stdout isn't a Windows console.
    """

    if not is_windows():
        return None
    import ctypes
    import msvcrt
    from ctypes import wintypes

    class Coord(ctypes.Structure):
        """The `COORD` structure of the Windows console API."""

        _fields_ = [("X", wintypes.SHORT), ("Y", wintypes.SHORT)]

    class ConsoleScreenBufferInfo(ctypes.Structure):
        """The `CONSOLE_SCREEN_BUFFER_INFO` structure of the Windows console API."""

        _fields_ = [
            ("dwSize", Coord),
            ("dwCursorPosition", Coord),
            ("wAttributes", wintypes.WORD),
            ("srWindow", wintypes.SMALL_RECT),
            ("dwMaximumWindowSize", Coord),
        ]

    class ConsoleFontInfoEx(ctypes.Structure):
        """The `CONSOLE_FONT_INFOEX` structure of the Windows console API."""

        _fields_ = [
            ("cbSize", wintypes.ULONG),
            ("nFont", wintypes.DWORD),
            ("dwFontSize", Coord),
            ("FontFamily", wintypes.UINT),
            ("FontWeight", wintypes.UINT),
            ("FaceName", wintypes.WCHAR * 32),
        ]

    try:
        handle = wintypes.HANDLE(msvcrt.get_osfhandle(sys.stdout.fileno()))
    except (AttributeError, OSError, ValueError):
        return None
    kernel32 = ctypes.WinDLL("kernel32")
    user32 = ctypes.WinDLL("user32")
    kernel32.GetConsoleWindow.restype = wintypes.HWND
    buffer = ConsoleScreenBufferInfo()
    font = ConsoleFontInfoEx(cbSize=ctypes.sizeof(ConsoleFontInfoEx))
    if not kernel32.GetConsoleScreenBufferInfo(
        handle, ctypes.byref(buffer)
    ) or not kernel32.GetCurrentConsoleFontEx(handle, False, ctypes.byref(font)):
        return None
    window_class = ctypes.create_unicode_buffer(32)
    user32.GetClassNameW(kernel32.GetConsoleWindow(), window_class, 32)
    return WindowsConsoleInfo(
        cjk_font=window_class.value == "ConsoleWindowClass"
        and (
            kernel32.GetConsoleOutputCP() in CJK_CODE_PAGES
            or font.FaceName in CJK_CONSOLE_FONTS
        ),
        width=buffer.dwSize.X,
        height=buffer.srWindow.Bottom - buffer.srWindow.Top + 1,
        background=WINDOWS_TO_ANSI_COLOR[(buffer.wAttributes >> 4) & 0xF],
    )
