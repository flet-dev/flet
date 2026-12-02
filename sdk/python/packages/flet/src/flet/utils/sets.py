from collections.abc import Set
from typing import Any


def sorted_set_items(items: Set[Any]) -> list[Any]:
    """
    Returns the items of a set as a list in a stable order.

    Sets travel to the client as lists. Equal sets give the same list, so a set that
    didn't change produces no patch and a changed one only adds and removes items,
    although Python iterates equal sets in different orders.

    Items that can't be compared with each other, such as a mix of strings and
    numbers, are ordered by type name and `repr()`.

    Args:
        items: The set to order.

    Returns:
        A new list with the items of `items`.
    """
    try:
        return sorted(items)
    except TypeError:
        return sorted(items, key=lambda item: (type(item).__qualname__, repr(item)))
