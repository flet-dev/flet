from dataclasses import dataclass, field
from enum import Enum

import flet as ft


class SwipeDirection(Enum):
    """
    A direction to swipe a card in.
    """

    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


@dataclass
class SwipeEvent(ft.Event["CardSwiper"]):
    """
    The event of :attr:`CardSwiper.on_swipe`.
    """

    index: int
    """
    The index, in :attr:`CardSwiper.cards`, of the card swiped away.
    """

    direction: SwipeDirection
    """
    The direction the card was swiped in.
    """


@ft.control("flet_card_swiper.CardSwiper")
class CardSwiper(ft.LayoutControl):
    """
    A stack of cards that the user swipes away, one at a time.
    """

    cards: list[ft.Control] = field(default_factory=list)
    """
    The cards, from the top of the stack down.
    """

    visible_cards: int = 2
    """
    How many cards of the stack are visible at once.
    """

    loop: bool = True
    """
    Whether the first card comes back after the last one is swiped away.
    """

    on_swipe: ft.EventHandler[SwipeEvent] | None = None
    """
    Called when a card is swiped away.
    """

    async def swipe(self, direction: SwipeDirection = SwipeDirection.RIGHT):
        """
        Swipes the top card away, as if the user did.

        Args:
            direction: The direction to swipe the card in.
        """
        await self._invoke_method("swipe", {"direction": direction})

    async def undo(self):
        """
        Brings back the last card swiped away.
        """
        await self._invoke_method("undo")
