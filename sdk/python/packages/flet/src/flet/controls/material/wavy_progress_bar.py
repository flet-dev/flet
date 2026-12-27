from typing import Annotated, Optional

from flet.controls.base_control import control
from flet.controls.layout_control import LayoutControl
from flet.controls.types import ColorValue, Number
from flet.utils.validation import V

__all__ = ["WavyProgressBar"]


@control("WavyProgressBar")
class WavyProgressBar(LayoutControl):
    """
    A Material 3 Expressive linear progress indicator, whose active part is a moving \
    wave.

    It fills the available width unless :attr:`~flet.LayoutControl.width` is set.

    ```python
    ft.WavyProgressBar(value=0.6, width=300)
    ```
    """

    value: Optional[Number] = None
    """
    The progress made, from `0.0` to `1.0`.

    Values out of the range are clamped. If `None`, the bar is indeterminate: it shows
    an animation that doesn't say how much progress is made.

    The wave is flat up to `0.1` and from `0.95`.
    """

    color: Optional[ColorValue] = None
    """
    The color of the active part.

    Defaults to :attr:`flet.ProgressIndicatorTheme.color`, or, if that is `None`, to
    :attr:`flet.ColorScheme.primary`.
    """

    bgcolor: Optional[ColorValue] = None
    """
    The color of the track.

    Defaults to :attr:`flet.ProgressIndicatorTheme.linear_track_color`, or, if that is
    `None`, to :attr:`flet.ColorScheme.secondary_container`.
    """

    stroke_width: Annotated[Number, V.gt(0)] = 4
    """
    The thickness of the active part and the track.

    Raises:
        ValueError: If it is not strictly greater than `0`.
    """

    track_gap: Annotated[Number, V.ge(0)] = 4
    """
    The gap between the active part and the track.

    Raises:
        ValueError: If it is not greater than or equal to `0`.
    """

    amplitude: Annotated[Number, V.ge(0)] = 3
    """
    How far the wave goes above and below its middle line.

    Set it to `0` for a flat bar.

    Raises:
        ValueError: If it is not greater than or equal to `0`.
    """

    wavelength: Annotated[Optional[Number], V.gt(0)] = None
    """
    The length of one wave.

    Defaults to `40`, or to `20` when :attr:`value` is `None`.

    Raises:
        ValueError: If it is not strictly greater than `0`, when set.
    """

    wave_speed: Annotated[Optional[Number], V.ge(0)] = None
    """
    How far the wave moves in a second.

    Defaults to one :attr:`wavelength`. Set it to `0` for a still wave. The wave is
    also still when the user turned animations off in the system settings.

    Raises:
        ValueError: If it is not greater than or equal to `0`, when set.
    """

    semantics_label: Optional[str] = None
    """
    Describes what is in progress to screen readers.
    """
