from dataclasses import field
from typing import Optional

from flet.controls.adaptive_control import AdaptiveControl
from flet.controls.base_control import control
from flet.controls.control import Control
from flet.controls.layout_control import LayoutControl
from flet.controls.padding import PaddingValue
from flet.controls.scrollable_control import ScrollableControl
from flet.controls.types import ClipBehavior, Number

__all__ = ["ListView"]


@control("ListView")
class ListView(LayoutControl, ScrollableControl, AdaptiveControl):
    """
    A scrollable list of controls arranged linearly.

    ListView is the most commonly used scrolling control. It displays its children one
    after another in the scroll direction. In the cross axis, the children are required
    to fill the ListView.

    ```python
    ft.ListView(
        controls=[ft.Text(f"Item {i}") for i in range(1, 6)],
    )
    ```

    """

    controls: list[Control] = field(default_factory=list)
    """
    A list of `Control`s to display inside ListView.
    """

    horizontal: bool = False
    """
    Whether the :attr:`controls` should be laid out horizontally.
    """

    reverse: bool = False
    """
    Whether the scroll view scrolls in the reading direction.

    For example, if the reading direction is left-to-right and
    :attr:`horizontal` is `True`,
    then the scroll view scrolls from left to right when `reverse` is `False`
    and from right to left when `reverse` is `True`.

    Similarly, if `horizontal` is `False`, then the scroll view scrolls from top
    to bottom when `reverse` is `False` and from bottom to top when `reverse` is `True`.
    """

    spacing: Number = 0
    """
    The space between the :attr:`controls`: a height, or a width when
    :attr:`horizontal` is `True`.

    A divider is drawn in it when :attr:`divider_thickness` is greater than `0`.

    Note:
        When this is greater than `0`, :attr:`item_extent`, :attr:`prototype_item`
        and :attr:`first_item_prototype` have no effect.
    """

    item_extent: Optional[Number] = None
    """
    The height of every item, or its width when :attr:`horizontal` is `True`.

    The list can then place items without laying them out first, which makes long
    lists and jumps to distant items faster.

    Note:
        This property has no effect when :attr:`spacing` is greater than `0`. It
        takes precedence over :attr:`prototype_item` and
        :attr:`first_item_prototype`.
    """

    first_item_prototype: bool = False
    """
    Whether every item takes the height, or the width when :attr:`horizontal` is
    `True`, of the first of the :attr:`controls`.

    Note:
        This property has no effect when :attr:`spacing` is greater than `0`, or
        when :attr:`item_extent` or :attr:`prototype_item` is set.
    """

    prototype_item: Optional[Control] = None
    """
    A control whose height, or width when :attr:`horizontal` is `True`, every item
    takes.

    It is laid out to measure that size, but not shown. Like :attr:`item_extent`,
    it lets the list place items without laying them out first, with a size that
    follows the control's content, such as its font, instead of a fixed number.

    Note:
        This property has no effect when :attr:`spacing` is greater than `0`, or
        when :attr:`item_extent` is set. It takes precedence over
        :attr:`first_item_prototype`.
    """

    divider_thickness: Number = 0
    """
    The thickness of a divider drawn in the :attr:`spacing` between the
    :attr:`controls`.

    Note:
        This property has no effect when :attr:`spacing` is `0`.
    """

    padding: Optional[PaddingValue] = None
    """
    The amount of space by which to inset the :attr:`controls`.
    """

    clip_behavior: ClipBehavior = ClipBehavior.HARD_EDGE
    """
    Defines how to clip the :attr:`controls`.
    """

    semantic_child_count: Optional[int] = None
    """
    The number of children that will contribute semantic information.
    """

    cache_extent: Optional[Number] = None
    """
    The viewport has an area before and after the visible area to cache items that are \
    about to become visible when the user scrolls.

    Items that fall in this cache area are laid out even though they are not (yet)
    visible on screen. The `cache_extent` describes how many pixels the cache area
    extends before the leading edge and after the trailing edge of the viewport.

    The total extent, which the viewport will try to cover with children, is
    `cache_extent` before the leading edge + extent of the main axis + `cache_extent`
    after the trailing edge.

    The cache area is also used to implement implicit accessibility scrolling on iOS:
    When the accessibility focus moves from an item in the visible viewport to an
    invisible item in the cache area, the framework will bring that item into view
    with an (implicit) scroll action.
    """

    build_controls_on_demand: bool = True
    """
    Whether the :attr:`controls` should be built lazily/on-demand, i.e. only when they \
    are about to become visible.

    This is particularly useful when dealing with a large number of controls.
    """
