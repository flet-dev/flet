from dataclasses import dataclass, field
from enum import Enum
from typing import Annotated, Any, Optional

from flet.components.public_utils import unwrap_component
from flet.controls.base_control import BaseControl, control
from flet.controls.control import Control
from flet.controls.control_event import Event, EventHandler
from flet.controls.layout_control import LayoutControl
from flet.controls.material.popup_menu_button import PopupMenuItem
from flet.controls.transform import Offset, OffsetValue
from flet.utils.validation import V

__all__ = [
    "ContextMenu",
    "ContextMenuDismissEvent",
    "ContextMenuSelectEvent",
    "ContextMenuTrigger",
]


class ContextMenuTrigger(Enum):
    """Defines how a menu is shown for a specific mouse button."""

    DOWN = "down"
    """
    Represents a trigger mode where the menu is shown when the mouse button is pressed \
    down.
    """

    LONG_PRESS = "longPress"
    """
    Represents a trigger mode where the menu is shown after a long press of the mouse \
    button.
    """


@dataclass(kw_only=True)
class ContextMenuDismissEvent(Event["ContextMenu"]):
    """Event fired when a :class:`~flet.ContextMenu` is dismissed."""

    global_position: Offset = field(metadata={"data_field": "g"})
    """
    Global pointer position in logical pixels.
    """

    local_position: Optional[Offset] = field(default=None, metadata={"data_field": "l"})
    """
    Local pointer position relative to the wrapped control.
    """

    button: Optional[str] = field(default=None, metadata={"data_field": "b"})
    """
    Mouse button that triggered the menu.

    If a string, can be one of:
    `"primary"` (linked to :attr:`flet.ContextMenu.primary_items`),
    `"secondary"` (linked to :attr:`flet.ContextMenu.secondary_items`),
    or `"tertiary"` (linked to :attr:`flet.ContextMenu.tertiary_items`).
    """

    trigger: Optional[ContextMenuTrigger] = field(
        default=None, metadata={"data_field": "tr"}
    )
    """
    The trigger mode that opened the menu.
    """

    item_count: Optional[int] = field(default=None, metadata={"data_field": "ic"})
    """
    Total number of entries displayed in the corresponding context menu.
    """


@dataclass(kw_only=True)
class ContextMenuSelectEvent(ContextMenuDismissEvent):
    """Event fired when a :class:`~flet.ContextMenu` item is selected."""

    item_id: Optional[int] = field(default=None, metadata={"data_field": "id"})
    """
    Internal numeric identifier of the selected menu item.
    """

    item_index: Optional[int] = field(default=None, metadata={"data_field": "idx"})
    """
    Index of the selected menu entry within the rendered list.
    """

    @property
    def item(self) -> Optional[PopupMenuItem]:
        """The selected menu item."""
        return self.control._selectable_item(self.item_id, self.button, opened=True)


@control("ContextMenu")
class ContextMenu(LayoutControl):
    """
    Wraps its :attr:`content` and displays contextual menus for specific mouse events.

    Tip:
        On web, call [`BrowserContextMenu.disable()`][flet.BrowserContextMenu.disable]
        method to suppress the default browser context menu before relying
        on custom menus.
    """

    content: Annotated[
        Control,
        V.visible_control(),
    ]
    """
    The child control that listens for mouse interaction.

    Raises:
        ValueError: If not visible.
    """

    items: list[PopupMenuItem] = field(default_factory=list)
    """
    A list of menu items to display in the context menu, when :meth:`open` is called.
    """

    primary_items: list[PopupMenuItem] = field(default_factory=list)
    """
    A list of menu items to display in the context menu, for primary (usually left) \
    mouse button actions.

    These items are displayed when the corresponding
    :attr:`primary_trigger` is activated.
    """

    secondary_items: list[PopupMenuItem] = field(default_factory=list)
    """
    A list of menu items to display in the context menu for secondary (usually right) \
    mouse button actions.

    These items are displayed when the corresponding
    :attr:`secondary_trigger` is activated.
    """

    tertiary_items: list[PopupMenuItem] = field(default_factory=list)
    """
    A list of menu items to display in the context menu for tertiary (usually middle) \
    mouse button actions.

    These items are displayed when the corresponding
    :attr:`tertiary_trigger` is activated.
    """

    primary_trigger: Optional[ContextMenuTrigger] = None
    """
    Defines a trigger mode for the display of :attr:`primary_items`.

    If set to `None`, the trigger is disabled.
    """

    secondary_trigger: Optional[ContextMenuTrigger] = ContextMenuTrigger.DOWN
    """
    Defines a trigger mode for the display of :attr:`secondary_items`.

    If set to `None`, the trigger is disabled.
    """

    tertiary_trigger: Optional[ContextMenuTrigger] = ContextMenuTrigger.DOWN
    """
    Defines a trigger mode for the display of :attr:`tertiary_items`.

    If set to `None`, the trigger is disabled.
    """

    on_select: Optional[EventHandler[ContextMenuSelectEvent]] = None
    """
    Fires when a context menu item is selected.
    """

    on_dismiss: Optional[EventHandler[ContextMenuDismissEvent]] = None
    """
    Fires when the menu is dismissed without a selection, or when an attempt is made \
    to open the menu but no items are available.
    """

    _python_opened: bool = field(
        default=False, init=False, repr=False, compare=False, metadata={"skip": True}
    )
    """
    Whether :meth:`open` showed :attr:`items` and the client hasn't reported a
    selection or dismissal since.
    """

    def _shown_entries(
        self, button: Optional[str], *, opened: bool = False
    ) -> Optional[list[Control]]:
        """
        Returns the entries the client shows for `button`, as Dart lists them, or `None`
        if the client doesn't show a menu for it.

        :attr:`items` are shown after :meth:`open` (no button), or always with `opened`,
        for an event already accepted. The primary list needs
        :attr:`primary_trigger`; the client always shows the secondary and tertiary
        lists, because it reads a missing trigger as `DOWN`.
        """
        if button is None:
            group = self.items if self._python_opened or opened else None
        elif button == "primary":
            group = self.primary_items if self.primary_trigger is not None else None
        elif button == "secondary":
            group = self.secondary_items
        elif button == "tertiary":
            group = self.tertiary_items
        else:
            return None
        if group is None:
            return None
        entries = unwrap_component(group)
        if not isinstance(entries, list):
            entries = [entries]
        return [
            control
            for entry in entries
            if isinstance(control := unwrap_component(entry), Control)
            and control.visible
        ]

    def _is_selectable(self, item: Control, entries: list[Control]) -> bool:
        """
        Whether a user can pick `item` in a menu showing `entries`: it's one of them,
        enabled, and not drawn as a divider for lack of visible content or icon.
        """
        if not isinstance(item, PopupMenuItem) or not any(
            entry is item for entry in entries
        ):
            return False
        if not any(
            value is not None and (not isinstance(value, Control) or value.visible)
            for value in (unwrap_component(item.content), unwrap_component(item.icon))
        ):
            return False
        current = item
        while current is not None:
            if getattr(current, "disabled", False) is True:
                return False
            current = current.parent
        return True

    def _client_renders(self, child: BaseControl) -> bool:
        if child is self.content:
            return True
        menu_item = unwrap_component(child)
        return any(
            entries is not None and self._is_selectable(menu_item, entries)
            for entries in map(
                self._shown_entries, (None, "primary", "secondary", "tertiary")
            )
        )

    def _selectable_item(
        self,
        item_id: Any,
        button: Optional[str],
        index: Any = None,
        *,
        opened: bool = False,
    ) -> Optional[PopupMenuItem]:
        """
        Returns the item with ID `item_id` that a user can select in the menu the client
        shows for `button`, or `None`. With `index`, the item must be at that position
        among the entries, as the client reports it. `opened` is passed on to
        :meth:`_shown_entries`.
        """
        if type(item_id) is not int or not isinstance(button, (str, type(None))):
            return None
        entries = self._shown_entries(button, opened=opened)
        if entries is None:
            return None
        for position, entry in enumerate(entries):
            if entry._i == item_id:
                if index is not None and index != position:
                    return None
                return entry if self._is_selectable(entry, entries) else None
        return None

    def _accepts_client_event(self, name: str, data: Any) -> bool:
        if name not in ("select", "dismiss"):
            return True
        if not isinstance(data, dict):
            return False
        button = data.get("b")
        if name == "select":
            index = data.get("idx")
            if (
                type(index) is not int
                or self._selectable_item(data.get("id"), button, index) is None
            ):
                return False
        if button is None:
            # The menu :meth:`open` showed is closed now.
            self._python_opened = False
        return True

    async def open(
        self,
        global_position: Optional[OffsetValue] = None,
        local_position: Optional[OffsetValue] = None,
    ) -> None:
        """
        Opens the context menu programmatically, and displays :attr:`items`.

        Args:
            global_position: A global coordinate describing where the menu
                should appear. If omitted, `local_position` or the center of the
                :attr:`content` is used.
            local_position: A local coordinate relative to the :attr:`content`.
                When provided without `global_position`, the coordinate is translated
                to global space automatically.
        """
        self._python_opened = True
        await self._invoke_method(
            "open",
            {
                "global_position": global_position,
                "local_position": local_position,
            },
        )
