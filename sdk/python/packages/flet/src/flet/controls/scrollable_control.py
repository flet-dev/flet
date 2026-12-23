from dataclasses import dataclass
from enum import Enum
from typing import Optional, Union

from flet.controls.animation import AnimationCurve, AnimationValue
from flet.controls.base_control import control
from flet.controls.control import Control
from flet.controls.control_event import Event, EventHandler
from flet.controls.duration import DurationValue
from flet.controls.keys import ScrollKey
from flet.controls.types import (
    Number,
    PointerDeviceType,
    ScrollMode,
)

__all__ = [
    "DragStartBehavior",
    "OnScrollEvent",
    "ScrollDirection",
    "ScrollPhysics",
    "ScrollType",
    "ScrollableControl",
    "Scrollbar",
    "ScrollbarOrientation",
]


class DragStartBehavior(Enum):
    """Where a recognized drag starts."""

    START = "start"
    """Measure from the position where the drag wins the gesture arena."""

    DOWN = "down"
    """Include movement since the pointer first went down."""


class ScrollPhysics(Enum):
    """How a scrollable responds to user input and the edges of its content."""

    BOUNCING = "bouncing"
    """Allow overscroll and spring back at the edges."""

    CLAMPING = "clamping"
    """Stop at the edges."""

    ALWAYS = "always"
    """Accept scrolling even when the content fits in the viewport."""

    NEVER = "never"
    """Disable user scrolling while allowing programmatic scrolling."""

    PAGE = "page"
    """Snap to multiples of the viewport length when scrolling settles."""


class ScrollType(Enum):
    """
    The kind of scroll notification emitted by `ScrollableControl`.
    """

    START = "start"
    """
    Scrolling has started.
    """

    UPDATE = "update"
    """
    Scroll position changed.

    See :attr:`flet.OnScrollEvent.scroll_delta`.
    """

    END = "end"
    """
    Scrolling has ended.
    """

    USER = "user"
    """
    User scroll direction changed.

    See :attr:`flet.OnScrollEvent.direction`.
    """

    OVERSCROLL = "overscroll"
    """
    Viewport was overscrolled.

    See :attr:`flet.OnScrollEvent.overscroll` and
    :attr:`flet.OnScrollEvent.velocity` are available.
    """


class ScrollDirection(Enum):
    """
    User scroll direction reported by Flutter user-scroll notifications.

    Used by :attr:`flet.OnScrollEvent.direction` when
    :attr:`flet.OnScrollEvent.event_type` is :attr:`flet.ScrollType.USER`.
    """

    IDLE = "idle"
    """
    No active user-driven scroll direction.
    """

    FORWARD = "forward"
    """
    Scrolling in the forward axis direction.
    """

    REVERSE = "reverse"
    """
    Scrolling in the reverse axis direction.
    """


class ScrollbarOrientation(Enum):
    """
    Defines the edge/side of the viewport where the :class:`~flet.Scrollbar` is shown.
    """

    LEFT = "left"
    """
    Places the scrollbar on the left/leading edge of a vertical scrollable.
    """

    RIGHT = "right"
    """
    Places the scrollbar on the right/trailing edge of a vertical scrollable.
    """

    TOP = "top"
    """
    Places the scrollbar above a horizontal scrollable.
    """

    BOTTOM = "bottom"
    """
    Places the scrollbar below a horizontal scrollable.
    """


@dataclass
class Scrollbar:
    """
    Configures the scrollbar that scrollable controls render for their content.
    """

    thumb_visibility: Optional[bool] = None
    """
    Whether this scrollbar's thumb should be always be visible, even when not being
    scrolled. When `False`, the scrollbar will be shown during scrolling and
    will fade out otherwise.

    If `None`, then :attr:`flet.ScrollbarTheme.thumb_visibility` is used.
    If that is also `None`, defaults to `False`.
    """

    track_visibility: Optional[bool] = None
    """
    Indicates whether the scrollbar track should be visible,
    so long as the :attr:`thumb_visibility` is visible.

    If `None`, then :attr:`flet.ScrollbarTheme.track_visibility` is used.
    If that is also `None`, defaults to `False`.
    """

    thickness: Optional[Number] = None
    """
    Controls the cross-axis size of the scrollbar in logical pixels.
    The thickness of the scrollbar in the cross axis of the scrollable.

    If `None`, the default value is platform dependent:
    `4.0` pixels on Android
    (:attr:`flet.Page.platform` == :attr:`flet.PagePlatform.ANDROID`) and iOS
    (:attr:`flet.Page.platform` == :attr:`flet.PagePlatform.IOS`);
    :attr:`flet.ScrollbarTheme.thickness` on the remaining platforms.
    """

    radius: Optional[Number] = None
    """
    Circular radius of the scrollbar thumb's rounded rectangle corners in logical
    pixels. If `None`, platform defaults are used.

    The radius of the scrollbar thumb's rounded rectangle corners.

    If `None`, the default value is platform dependent:
    no radius is applied on Android
    (:attr:`flet.Page.platform` == :attr:`flet.PagePlatform.ANDROID`);
    `1.5` pixels on iOS (:attr:`flet.Page.platform` == :attr:`flet.PagePlatform.IOS`);
    `8.0` pixels on the remaining platforms.
    """

    interactive: Optional[bool] = None
    """
    Whether this scroll bar should be interactive and respond to dragging on the
    thumb, or tapping in the track area.

    When `False`, the scrollbar will not respond to gesture or hover events, and will
    allow to click through it.

    If `None`, defaults to `True`, unless on Android, where it defaults to `False`.
    """

    orientation: Optional[ScrollbarOrientation] = None
    """
    Specifies where the scrollbar should appear relative to the scrollable.

    If `None`, for a vertical scroll, defaults to \
    :attr:`flet.ScrollbarOrientation.RIGHT`
    for left-to-right text direction and :attr:`flet.ScrollbarOrientation.LEFT`
    for right-to-left text direction, while for a horizontal scroll, it defaults to
    :attr:`flet.ScrollbarOrientation.BOTTOM`.

    Note:
        :attr:`flet.ScrollbarOrientation.TOP` and \
        :attr:`flet.ScrollbarOrientation.BOTTOM`
        can only be used with a horizontal scroll; \
        :attr:`flet.ScrollbarOrientation.LEFT`
        and :attr:`flet.ScrollbarOrientation.RIGHT` can only be used with a vertical
        scroll.
    """


@dataclass
class OnScrollEvent(Event["ScrollableControl"]):
    """
    Payload for :attr:`flet.ScrollableControl.on_scroll` handlers.
    """

    event_type: ScrollType
    """
    Logical type of the scroll notification.

    Determines which optional fields are populated:

    - :attr:`flet.ScrollType.UPDATE`: :attr:`scroll_delta`
    - :attr:`flet.ScrollType.USER`: :attr:`direction`
    - :attr:`flet.ScrollType.OVERSCROLL`: :attr:`overscroll` and :attr:`velocity`
    """

    pixels: float
    """
    Current scroll offset in logical pixels.
    """

    min_scroll_extent: float
    """
    Minimum in-range value for :attr:`pixels`.

    :attr:`pixels` may still be :attr:`out_of_range` during overscroll.
    For unbounded scrollables this value can be negative infinity.
    """

    max_scroll_extent: float
    """
    Maximum in-range value for :attr:`pixels`.

    :attr:`pixels` may still be :attr:`out_of_range` during overscroll.
    For unbounded scrollables this value can be positive infinity.
    """

    viewport_dimension: float
    """
    Visible viewport extent along the scroll axis, in logical pixels.
    """

    scroll_delta: Optional[float] = None
    """
    Delta in logical pixels since the previous update.

    Populated for :attr:`flet.ScrollType.UPDATE` notifications.
    """

    direction: Optional[ScrollDirection] = None
    """
    User scroll direction reported by Flutter.

    Populated for :attr:`flet.ScrollType.USER` notifications.
    """

    overscroll: Optional[float] = None
    """
    Logical pixels that were prevented from being applied to `pixels`.

    Negative values indicate overscroll on the start side; positive values
    indicate overscroll on the end side. Populated for \
    :attr:`flet.ScrollType.OVERSCROLL`.
    """

    velocity: Optional[float] = None
    """
    Scroll velocity when overscroll occurred, in logical pixels per second.

    Populated for :attr:`flet.ScrollType.OVERSCROLL`.
    """

    @property
    def out_of_range(self) -> bool:
        """
        Whether :attr:`pixels` is outside scroll extents.

        Returns:
            `True` if :attr:`pixels` < :attr:`min_scroll_extent` or
                :attr:`pixels` > :attr:`max_scroll_extent`; otherwise `False`.
        """
        return (
            self.pixels < self.min_scroll_extent or self.pixels > self.max_scroll_extent
        )

    @property
    def at_edge(self) -> bool:
        """
        Whether :attr:`pixels` is exactly at either scroll edge.

        Returns:
            `True` when `pixels` equals `min_scroll_extent` or
                `max_scroll_extent`; otherwise `False`.
        """
        return (
            self.pixels == self.min_scroll_extent
            or self.pixels == self.max_scroll_extent
        )

    @property
    def extent_before(self) -> float:
        """
        Quantity of content conceptually "before" the viewport.

        This corresponds to the content preceding the visible region in the
        current scroll direction.
        """
        return max(self.pixels - self.min_scroll_extent, 0.0)

    @property
    def extent_after(self) -> float:
        """
        Quantity of content conceptually "after" the viewport.

        This corresponds to the content following the visible region in the
        current scroll direction.
        """
        return max(self.max_scroll_extent - self.pixels, 0.0)

    @property
    def extent_total(self) -> float:
        """
        Total conceptual content extent available to the scrollable.

        Equivalent to: :attr:`max_scroll_extent` - :attr:`min_scroll_extent`
        + :attr:`viewport_dimension`.
        """
        return self.max_scroll_extent - self.min_scroll_extent + self.viewport_dimension


@control(kw_only=True)
class ScrollableControl(Control):
    """
    Shared scroll behavior for controls that expose a scrollable viewport.

    This mixin-style control is inherited by controls such as
    :class:`~flet.Column`, :class:`~flet.Row`, :class:`~flet.ResponsiveRow`,
    :class:`~flet.View`, :class:`~flet.ListView`, and :class:`~flet.GridView`.
    It provides a common API for:

    - enabling/disabling scrolling and scrollbar visibility via :attr:`scroll`;
    - receiving throttled scroll notifications via :attr:`on_scroll` and
        :attr:`scroll_interval`;
    - imperatively changing position with :meth:`scroll_to`.
    """

    drag_devices: Optional[list[PointerDeviceType]] = None
    """
    Pointer devices allowed to drag the scrollable. Defaults to the inherited
    Flutter behavior. An empty list disables dragging. Enabling mouse dragging
    may interfere with text selection. This does not filter wheel events.
    Nested scrollables inherit this setting even when the parent has
    `scroll=None`. Set a child's `drag_devices` to `None` to restore inheritance.
    An explicit list replaces the inherited devices. This setting alone does
    not make the parent scrollable.

    Example:
        ```python
        ft.ListView(
            expand=True,
            drag_devices=[
                ft.PointerDeviceType.MOUSE,
                ft.PointerDeviceType.TOUCH,
                ft.PointerDeviceType.TRACKPAD,
            ],
            scroll_physics=ft.ScrollPhysics.BOUNCING,
            controls=[ft.Text(f"Line {i}") for i in range(100)],
        )
        ```
    """

    scroll_physics: Optional[ScrollPhysics] = None
    """Scroll physics. Defaults to the platform behavior."""

    drag_start_behavior: Optional[DragStartBehavior] = None
    """
    Where to start measuring drag movement after gesture recognition.
    Defaults to :attr:`~flet.DragStartBehavior.START`.
    """

    scroll: Optional[Union[ScrollMode, Scrollbar]] = None
    """
    Defines the scroll bar configuration of this control.

    Can be a :class:`~flet.Scrollbar` instance for full control over the appearance of \
    the
    scrollbar, or a :class:`~flet.ScrollMode` value, for ready-made scrollbar behaviors.
    """

    auto_scroll: bool = False
    """
    Whether to automatically move the scroll position to the end when the content
    changes.

    This keeps the view pinned to the end as new children are added *and* as
    existing content grows in place (e.g. text streamed into an existing child).
    Pinning is suspended while the user has scrolled away from the end, and
    resumes once they scroll back.

    Note:
        Must be `False` for :meth:`scroll_to` method to work.
    """

    auto_scroll_animation: Optional[AnimationValue] = None
    """
    Animation used when :attr:`auto_scroll` moves the view to the end.

    Accepts an :class:`~flet.Animation` (duration + curve), an `int` duration in
    milliseconds, or `True`. Defaults to a 1 second `ease` animation; set a
    duration of `0` for an instant jump (recommended when following fast,
    token-by-token streaming so the view stays tightly pinned).
    """

    scroll_interval: Number = 10
    """
    Throttling in milliseconds for :attr:`on_scroll` event.
    """

    on_scroll: Optional[EventHandler[OnScrollEvent]] = None
    """
    Called when scroll position is changed by a user.
    """

    async def scroll_to(
        self,
        offset: Optional[float] = None,
        delta: Optional[float] = None,
        scroll_key: Union[ScrollKey, str, int, float, bool, None] = None,
        duration: DurationValue = 0,
        curve: AnimationCurve = AnimationCurve.EASE,
    ):
        """
        Moves the scroll position.

        Args:
            offset: Absolute scroll target in pixels. A negative value is interpreted
                relative to the end (e.g. `-1` to jump to the very end).
            delta: Relative scroll change in pixels. Positive values scroll forward,
                negative values scroll backward.
            scroll_key: Key of the target control to scroll to.
            duration: The scroll animation duration.
            curve: The scroll animation curve.

        Notes:
            - Exactly one of `offset`, `delta` or `scroll_key` should be provided.
            - :attr:`auto_scroll` must be `False`.
            - This method is ineffective for controls (e.g.
                :class:`~flet.ListView`, :class:`~flet.GridView`) that build items \
                dynamically.

        Examples:
            ```python
            await products.scroll_to(offset=100, duration=1000)
            await products.scroll_to(offset=-1, duration=1000)  # to the end
            await products.scroll_to(delta=50)  # forward 50px
            await products.scroll_to(scroll_key="item_20", duration=500)
            ```
        """

        await self._invoke_method(
            "scroll_to",
            {
                "offset": offset,
                "delta": delta,
                "scroll_key": scroll_key,
                "duration": duration,
                "curve": curve,
            },
        )
