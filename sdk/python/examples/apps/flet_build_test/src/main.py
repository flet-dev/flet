import asyncio
import os
import sys
from pathlib import Path

import flet_code_editor  # noqa: F401
import flet_spinkit  # noqa: F401
import numpy
import PIL
from modules.utils import greet

import flet as ft
import flet.version as fv
import flet_ads  # noqa: F401
import flet_audio  # noqa: F401
import flet_audio_recorder  # noqa: F401
import flet_charts  # noqa: F401
import flet_color_pickers  # noqa: F401
import flet_datatable2  # noqa: F401
import flet_flashlight  # noqa: F401
import flet_geolocator  # noqa: F401
import flet_lottie  # noqa: F401
import flet_map  # noqa: F401
import flet_notifications  # noqa: F401
import flet_permission_handler  # noqa: F401
import flet_rive  # noqa: F401
import flet_secure_storage  # noqa: F401
import flet_video  # noqa: F401
import flet_webview  # noqa: F401

READY_MARKER = "FLET_BUILD_TEST_READY"
"""
Printed once the page is built; CI's launch check waits for it
(`.github/scripts/check_app_launch.py`).
"""

ALIVE_MARKER = "FLET_BUILD_TEST_ALIVE"
"""
Printed every second after the page is built, so the launch check can tell that
Python is still running.
"""


async def print_heartbeat():
    """Print `ALIVE_MARKER` every second until the app stops."""
    while True:
        await asyncio.sleep(1)
        print(ALIVE_MARKER, flush=True)


def main(page: ft.Page):
    page.theme_mode = ft.ThemeMode.SYSTEM
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER

    page.appbar = ft.AppBar(
        title=ft.Text("Flet Build Test"),
        # center_title=True,
        actions=[
            ft.Container(
                content=ft.Text(f"v{ft.__version__}", weight=ft.FontWeight.BOLD),
                padding=ft.Padding.only(right=15),
            )
        ],
    )

    page.floating_action_button = ft.FloatingActionButton(
        icon=ft.Icons.INFO,
        bgcolor=ft.Colors.BLUE,
        on_click=lambda: page.show_dialog(
            ft.AlertDialog(
                title="Debug Info",
                scrollable=True,
                content=ft.Column(
                    controls=[
                        ft.Text(f"Python: v{sys.version}"),
                        ft.Text(f"Flet: v{ft.__version__}"),
                        ft.Text(f"Flutter: v{fv.flutter_version}"),
                        ft.Text(f"Numpy: v{numpy.__version__}"),
                        ft.Text(f"Numpy: v{numpy.__version__}"),
                        ft.Text(f"Pillow: v{PIL.__version__}"),
                        ft.Text(f"sys.path: {sys.path}"),
                    ]
                ),
            )
        ),
    )

    page.add(
        ft.SafeArea(
            content=ft.Column(
                controls=[
                    ft.Text(greet("Flet"), size=20, weight=ft.FontWeight.BOLD),
                ],
            )
        )
    )

    print(READY_MARKER, flush=True)
    if ready_file := os.getenv("FLET_BUILD_TEST_READY_FILE"):
        Path(ready_file).write_text(READY_MARKER)
    page.run_task(print_heartbeat)


if __name__ == "__main__":
    ft.run(main)
