from dataclasses import dataclass, field
from typing import Annotated, Optional

from flet import LayoutControl
from flet.controls.base_control import ClientPolicy, control, value
from flet.controls.control_event import ControlEventHandler, Event, EventHandler
from flet.controls.material.textfield import TextInputAction
from flet.controls.types import Number

__all__ = ["AutoComplete", "AutoCompleteSelectEvent", "AutoCompleteSuggestion"]


@value
class AutoCompleteSuggestion:
    """
    Represents a suggestion item for the :class:`~flet.AutoComplete` control.
    """

    key: str
    """A unique identifier or value used for filtering and selection."""

    value: str
    """The display text shown to the user."""


@dataclass
class AutoCompleteSelectEvent(Event["AutoComplete"]):
    """Event representing the selection of a suggestion in the AutoComplete control."""

    index: int
    """
    The index of the selected suggestion from the corresponding \
    :attr:`flet.AutoComplete.suggestions` list.
    """

    selection: AutoCompleteSuggestion
    """The selected suggestion."""


@control("AutoComplete")
class AutoComplete(LayoutControl):
    """
    Helps the user make a selection by entering some text and choosing from among a \
    list of displayed options.
    """

    value: Annotated[str, ClientPolicy.WRITABLE] = ""
    """
    Current text displayed in the input field.

    This value reflects user input even if it does not match any provided suggestion.
    """

    suggestions: list[AutoCompleteSuggestion] = field(default_factory=list)
    """
    A list of :class:`~flet.AutoCompleteSuggestion`
    controls representing the suggestions to be displayed.

    Note:
        - A valid :class:`~flet.AutoCompleteSuggestion` must have at least a
            :attr:`flet.AutoCompleteSuggestion.key` or
            :attr:`flet.AutoCompleteSuggestion.value` specified, else it will be
            ignored. If only `key` is provided, `value` will be set to `key` as
            fallback and vice versa.
        - The internal filtration process of the suggestions (based on their `key`s)
            with respect to the user's input is case-insensitive because the
            comparison is done in lowercase.
    """

    suggestions_max_height: Number = 200
    """
    The maximum - visual - height of the suggestions list.
    """

    on_select: Optional[EventHandler[AutoCompleteSelectEvent]] = None
    """
    Called when a suggestion is selected.
    """

    on_change: Optional[ControlEventHandler["AutoComplete"]] = None
    """
    Called when the input text changes.
    """

    text_input_action: Optional[TextInputAction] = None
    """
    The action button of the onscreen keyboard.

    Every action also selects the highlighted suggestion, if any.

    If not set, :attr:`~flet.TextInputAction.DONE` is used.
    """

    _selected_index: Annotated[Optional[int], ClientPolicy.WRITABLE] = field(
        default=None, init=False, repr=False, compare=False, metadata={"skip": True}
    )
    """
    The value of :attr:`selected_index`, which only the client sets.
    """

    @property
    def selected_index(self) -> Optional[int]:
        """
        The index of the (last) selected suggestion.

        It is `None` until a suggestion has been selected from the UI.

        Note:
            This property is read-only.
        """
        return self._selected_index
