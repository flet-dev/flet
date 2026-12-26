from typing import Optional

from flet.controls.base_control import control
from flet.controls.layout_control import LayoutControl
from flet.controls.types import ColorValue, Number

__all__ = ["LoadingIndicator"]


@control("LoadingIndicator")
class LoadingIndicator(LayoutControl):
    """
    A Material 3 Expressive loading indicator, which morphs between shapes while \
    the application is busy.

    Use it for short waits, under about five seconds. For longer ones, prefer
    :class:`~flet.WavyProgressBar` or :class:`~flet.WavyProgressRing`.

    ```python
    ft.LoadingIndicator()
    ```
    """

    value: Optional[Number] = None
    """
    The progress made, from `0.0` to `1.0`.

    The indicator morphs from a circle to a burst as it grows. Values out of the range
    are clamped. If `None`, the indicator is indeterminate: it morphs through a
    sequence of shapes until it's removed.
    """

    color: Optional[ColorValue] = None
    """
    The color of the indicator.

    Defaults to :attr:`flet.ColorScheme.primary`, or to
    :attr:`flet.ColorScheme.on_primary_container` when :attr:`contained` is `True`.
    """

    contained: bool = False
    """
    Whether to draw the indicator on a circular container.

    It keeps the indicator visible over other content, such as in a pull to refresh.
    """

    bgcolor: Optional[ColorValue] = None
    """
    The color of the container.

    Defaults to :attr:`flet.ColorScheme.primary_container`.

    Note:
        Has effect only when :attr:`contained` is `True`.
    """

    semantics_label: Optional[str] = None
    """
    Describes what is loading to screen readers.
    """
