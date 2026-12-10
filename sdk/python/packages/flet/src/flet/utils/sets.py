import math
from collections.abc import Iterable, Set
from dataclasses import is_dataclass
from enum import Enum
from typing import Any


def sorted_set_items(items: Set[Any]) -> list[Any]:
    """
    Returns the items of a set as a list in a stable order.

    Sets travel to the client as lists. Equal sets always give the same list,
    although Python iterates equal sets in different orders, even between runs.

    Args:
        items: The set to order.

    Returns:
        A new list with the items of `items`.
    """
    return sorted(items, key=_order_key)


def same_items(a: Iterable[Any], b: Iterable[Any]) -> bool:
    """
    Returns whether two collections hold the same items, in any order.

    Args:
        a: A collection, such as the list a client holds for a set.
        b: Another collection.

    Returns:
        `True` when both hold the same items.
    """
    a, b = list(a), list(b)
    if len(a) != len(b):
        return False
    try:
        return set(a) == set(b)
    except TypeError:  # unhashable items: compare in order
        return a == b


def find_dataclass(items: Iterable[Any]) -> Any:
    """
    Returns a dataclass or control among the items of a set, if there is one.

    A set can't hold one when it is sent to the client. Tuples and frozensets in
    `items` are searched too.

    Args:
        items: The items of a set.

    Returns:
        The first dataclass found, or `None`.
    """
    pending = list(items)
    while pending:
        item = pending.pop()
        if is_dataclass(item):
            return item
        if isinstance(item, (tuple, frozenset)):
            pending.extend(item)
    return None


def _order_key(item: Any) -> tuple:
    """
    Returns a sort key that orders any mix of set items the same way every time.

    Items of different kinds are ordered by kind, then by value: numbers by value
    (NaN after all of them), enum members by class and value, tuples and frozensets
    by their items, and anything else by type and `repr()`.
    """
    if item is None:
        return (0,)
    if isinstance(item, Enum):
        return (1, type(item).__qualname__, _order_key(item.value))
    if isinstance(item, bool):
        return (2, item)
    if isinstance(item, (int, float)):
        if isinstance(item, float) and math.isnan(item):
            return (3, 1, 0)
        return (3, 0, item)
    if isinstance(item, str):
        return (4, item)
    if isinstance(item, bytes):
        return (5, item)
    if isinstance(item, tuple):
        return (6, tuple(_order_key(i) for i in item))
    if isinstance(item, (set, frozenset)):
        return (7, tuple(sorted(_order_key(i) for i in item)))
    return (8, type(item).__qualname__, repr(item))
