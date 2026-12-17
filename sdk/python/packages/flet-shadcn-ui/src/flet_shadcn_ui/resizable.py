from dataclasses import dataclass, field
from typing import Annotated, Optional

import flet as ft
from flet.utils.validation import V, ValidationRules

__all__ = ["ResizablePanel", "ResizablePanelGroup", "ResizablePanelGroupResizeEvent"]


def _effective_size(panel: "ResizablePanel") -> Optional[float]:
    """Returns the panel's size, or its deprecated `default_size` if `size` is
    not set."""
    return panel.size if panel.size is not None else panel.default_size


@ft.control("ShadResizablePanel")
class ResizablePanel(ft.Control):
    """
    One panel of a :class:`~flet_shadcn_ui.ResizablePanelGroup`.

    Sizes are fractions of the group's length along its axis, from `0` to `1`.
    """

    __validation_rules__: ValidationRules = (
        V.ensure(
            lambda p: _effective_size(p) is not None,
            message="size must be set",
        ),
        V.ensure(
            lambda p: p.min_size <= _effective_size(p) <= p.max_size,
            message="size must be between min_size and max_size",
        ),
    )

    content: ft.Control
    """
    The control shown in this panel.
    """

    size: Annotated[
        Optional[ft.Number],
        ft.ClientPolicy.WRITABLE,
        V.between(0, 1),
    ] = field(default=None, kw_only=True)
    """
    The share of the group's length this panel takes up, from `0` to `1`.

    The sizes of all panels in a group must add up to `1`. Set it at any time to
    resize the panel, together with the sizes of the panels that make room for it.
    When the user drags a divider, or double-taps one, the new size is written here.

    The visible panels share the space of a panel that isn't
    :attr:`~flet.Control.visible`, in proportion to their sizes. It gets its
    size back when it is shown again.

    Raises:
        ValueError: If it is not between `0` and `1`, inclusive.
        ValueError: If it is not between :attr:`min_size` and
            :attr:`max_size`.
        ValueError: If neither it nor :attr:`default_size` is set.
    """

    default_size: Annotated[
        Optional[ft.Number],
        V.between(0, 1),
        V.deprecated(
            "size",
            version="1.2.0",
            delete_version="1.5.0",
            reason="Use size instead.",
            docs_reason=(
                "Use :attr:`size` instead. See the [migration guide]"
                "(/docs/updates/breaking-changes/v1-2-0/resizable-panel-default-size)."
            ),
        ),
    ] = None
    """
    The initial size of this panel, used when :attr:`size` is not set.

    Raises:
        ValueError: If it is not between `0` and `1`, inclusive.
        ValueError: If it is not between :attr:`min_size` and
            :attr:`max_size`.
    """

    min_size: Annotated[
        ft.Number,
        V.between(0, 1),
        V.le_field("max_size"),
    ] = 0.0
    """
    The smallest size the user can shrink this panel to.

    Raises:
        ValueError: If it is not between `0` and `1`, inclusive.
        ValueError: If it is not less than or equal to :attr:`max_size`.
    """

    max_size: Annotated[
        ft.Number,
        V.between(0, 1),
        V.ge_field("min_size"),
    ] = 1.0
    """
    The largest size the user can grow this panel to.

    Raises:
        ValueError: If it is not between `0` and `1`, inclusive.
        ValueError: If it is not greater than or equal to :attr:`min_size`.
    """


@dataclass
class ResizablePanelGroupResizeEvent(ft.Event["ResizablePanelGroup"]):
    """
    Event fired when the user changes the sizes of the panels of a
    :class:`~flet_shadcn_ui.ResizablePanelGroup`.
    """

    sizes: list[float]
    """
    The new :attr:`~flet_shadcn_ui.ResizablePanel.size` of every visible panel,
    in order.
    """


@ft.control("ShadResizablePanelGroup")
class ResizablePanelGroup(ft.LayoutControl):
    """
    A Shadcn group of panels with draggable dividers between them.

    The group fills the space it is given, so give it a
    :attr:`~flet.LayoutControl.width` and :attr:`~flet.LayoutControl.height`,
    or let it :attr:`~flet.Control.expand`.

    Example:
    ```python
    shad.ResizablePanelGroup(
        width=500,
        height=200,
        panels=[
            shad.ResizablePanel(size=0.5, content=ft.Text("One")),
            shad.ResizablePanel(size=0.5, content=ft.Text("Two")),
        ],
    )
    ```
    """

    __validation_rules__: ValidationRules = (
        V.ensure(
            lambda g: (
                not g.panels
                or abs(sum(_effective_size(p) or 0 for p in g.panels) - 1) <= 0.01
            ),
            message="the size of all panels must add up to 1",
        ),
    )

    panels: list[ResizablePanel] = field(default_factory=list)
    """
    The panels, in order along the group's axis.

    Raises:
        ValueError: If the :attr:`flet_shadcn_ui.ResizablePanel.size`
            of all panels does not add up to `1`.
    """

    vertical: bool = False
    """
    Whether the panels are stacked top to bottom instead of left to right.
    """

    show_handle: bool = False
    """
    Whether to show a grip on each divider.
    """

    divider_color: Optional[ft.ColorValue] = None
    """
    The color of the dividers.

    If `None`, the border color of the theme is used.
    """

    on_resize: Optional[ft.EventHandler[ResizablePanelGroupResizeEvent]] = field(
        default=None, kw_only=True
    )
    """
    Called when the user has changed the sizes of the panels: after dragging a
    divider, or double-tapping one, which returns all panels to the sizes the app
    last set.

    Each panel's :attr:`flet_shadcn_ui.ResizablePanel.size` already holds its
    new size when this is called. It is not called when the app sets sizes,
    which also ends a drag in progress.
    """
