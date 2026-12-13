from dataclasses import dataclass

import flet as ft

__all__ = ["RewardEvent"]


@dataclass
class RewardEvent(ft.Event[ft.EventControlType]):
    """Reward granted by a rewarded ad."""

    type: str
    """The reward type configured for the ad unit."""

    amount: float
    """The numeric reward amount configured for the ad unit."""
