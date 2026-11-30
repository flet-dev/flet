from dataclasses import dataclass
from typing import Annotated, Optional

from flet.controls.adaptive_control import AdaptiveControl
from flet.controls.base_control import ClientPolicy
from flet.controls.control_event import ControlEventHandler


@dataclass(kw_only=True)
class DialogControl(AdaptiveControl):
    """
    A base class for dialog controls.
    """

    open: Annotated[bool, ClientPolicy.CLOSE_ONLY] = False
    """
    Set to `True` to display this dialog.

    A client can only close a dialog, so this field accepts only `False` from it.
    """

    on_dismiss: Optional[ControlEventHandler["DialogControl"]] = None
    """
    Called when dialog is dismissed.
    """

    def _client_renders(self, child) -> bool:
        return self.open
