from typing import Annotated, Optional

from flet.controls.base_control import control
from flet.controls.layout_control import LayoutControl
from flet.controls.types import ColorValue, Number
from flet.utils.validation import V

__all__ = ["WavyProgressRing"]


@control("WavyProgressRing")
class WavyProgressRing(LayoutControl):
    """
    A Material 3 Expressive circular progress indicator, whose active part is a moving \
    wave.

    It's `48` wide and high unless :attr:`~flet.LayoutControl.width` and
    :attr:`~flet.LayoutControl.height` are set.

    ```python
    ft.WavyProgressRing(value=0.6)
    ```
    """

    value: Optional[Number] = None
    """
    The progress made, from `0.0` to `1.0`.

    Values out of the range are clamped. If `None`, the ring is indeterminate: it shows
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

    Defaults to :attr:`flet.ProgressIndicatorTheme.circular_track_color`, or, if that is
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

    amplitude: Annotated[Number, V.ge(0)] = 1.6
    """
    How far the wave goes inside and outside of the ring.

    Set it to `0` for a flat ring.

    Raises:
        ValueError: If it is not greater than or equal to `0`.
    """

    wavelength: Annotated[Number, V.gt(0)] = 15
    """
    The length of one wave, adjusted so that a whole number of waves fits the ring.

    Raises:
        ValueError: If it is not strictly greater than `0`.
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
