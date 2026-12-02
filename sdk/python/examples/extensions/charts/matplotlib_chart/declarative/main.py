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

X = np.linspace(0, 10, 500)


def create_figure():
    figure, ax = plt.subplots()
    ax.set(xlim=(0, 10), ylim=(-1.1, 1.1), xlabel="time", ylabel="amplitude")
    ax.grid(alpha=0.3)
    (line,) = ax.plot(X, np.zeros_like(X))
    return figure, line


@ft.component
def App():
    frequency, set_frequency = ft.use_state(1.0)
    cosine, set_cosine = ft.use_state(False)

    # Create the figure once and change it on each render: the chart redraws
    # a figure that has changed, and keeps its zoom and pan.
    figure, line = ft.use_memo(create_figure, [])
    wave = np.cos if cosine else np.sin
    line.set_ydata(wave(frequency * X))
    line.axes.set_title(f"{wave.__name__}({frequency:.1f}x)")

    return ft.SafeArea(
        expand=True,
        content=ft.Column(
            controls=[
                ft.Row(
                    controls=[
                        ft.Text("Frequency"),
                        ft.Slider(
                            expand=True,
                            min=0.5,
                            max=5,
                            divisions=45,
                            value=frequency,
                            on_change=lambda e: set_frequency(e.control.value),
                        ),
                        ft.Switch(
                            label="Cosine",
                            value=cosine,
                            on_change=lambda e: set_cosine(e.control.value),
                        ),
                    ]
                ),
                fch.MatplotlibChartWithToolbar(figure=figure, expand=True),
            ]
        ),
    )


def main(page: ft.Page):
    page.render(App)


if __name__ == "__main__":
    ft.run(main)
