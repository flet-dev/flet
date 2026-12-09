import asyncio
import os
import sys

# Load Matplotlib's `ft2font` extension with RTLD_DEEPBIND, so it binds to the
# FreeType and harfbuzz it was built against.
#
# A packaged Linux app embeds Python in the Flutter process, where GTK has
# already loaded the system libfreetype/libharfbuzz into the global symbol
# namespace. `ft2font` statically links its own copies but also exports their
# symbols, so its internal calls resolve to the system ones instead. The ABI
# mismatch corrupts glyph metrics - a 10pt "-40" measures millions of points
# wide - and every text draw then fails with
# "FT_Render_Glyph ... error 0x62: raster overflow".
#
# Must run before Matplotlib is imported: the extension is cached after its
# first load. No-op wherever the flag is absent (macOS, Windows, Android, iOS,
# Pyodide) - none of those resolve symbols through a flat global namespace.
if hasattr(os, "RTLD_DEEPBIND"):
    _dlopenflags = sys.getdlopenflags()
    sys.setdlopenflags(_dlopenflags | os.RTLD_DEEPBIND)
    try:
        from matplotlib import ft2font  # noqa: F401
    finally:
        sys.setdlopenflags(_dlopenflags)


import matplotlib.pyplot as plt
import numpy as np

import flet as ft
import flet_charts as fch

FRAME_INTERVAL = 1 / 30
X = np.linspace(0, 4 * np.pi, 400)


def create_figure():
    figure, ax = plt.subplots()
    ax.set(xlim=(X[0], X[-1]), ylim=(-2.2, 2.2), title="Interference of two waves")
    ax.grid(alpha=0.3)
    ax.plot(X, np.zeros_like(X), alpha=0.4, label="wave 1")
    ax.plot(X, np.zeros_like(X), alpha=0.4, label="wave 2")
    ax.plot(X, np.zeros_like(X), linewidth=2.5, label="sum")
    ax.legend(loc="upper right")
    return figure


def draw_waves(figure, time):
    wave1 = np.sin(X - 2 * time)
    wave2 = np.sin(1.5 * X + time)
    for line, y in zip(figure.axes[0].lines, (wave1, wave2, wave1 + wave2)):
        line.set_ydata(y)
    figure.canvas.draw_idle()


@ft.component
def App():
    playing, set_playing = ft.use_state(True)
    speed, set_speed = ft.use_state(1.0)
    figure = ft.use_memo(create_figure, [])
    time = ft.use_ref(0.0)

    # Each frame changes the figure and asks the chart to redraw it, without
    # rendering the component again. The task is cancelled and started again
    # when `playing` or `speed` changes, and cancelled on unmount.
    async def animate():
        while playing:
            time.current += FRAME_INTERVAL * speed
            draw_waves(figure, time.current)
            await asyncio.sleep(FRAME_INTERVAL)

    ft.use_effect(animate, [playing, speed])

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.IconButton(
                            icon=ft.Icons.PAUSE if playing else ft.Icons.PLAY_ARROW,
                            tooltip="Pause" if playing else "Play",
                            on_click=lambda: set_playing(lambda value: not value),
                        ),
                        ft.Text(f"Speed: {speed:.1f}x"),
                        ft.Slider(
                            expand=True,
                            min=0.2,
                            max=3,
                            divisions=14,
                            value=speed,
                            on_change=lambda e: set_speed(e.control.value),
                        ),
                    ]
                ),
                fch.MatplotlibChart(figure=figure, expand=True),
            ]
        ),
    )


def main(page: ft.Page):
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
