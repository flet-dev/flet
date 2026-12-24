from typing import Any

_COPIED_CONTAINERS = (list, dict, set, tuple)
"""
Containers that a snapshot copies: lists, dicts and sets can change in place, and a
tuple can hold one of them.
"""


def copy_containers(value: Any) -> Any:
    """
    Returns a copy of a list, dict or set for a diff snapshot.

    The lists, dicts and sets nested in `value` are copied too, also inside tuples,
    so a later change made to one of them in place shows in the next diff. Other
    items, such as controls and other dataclasses, are kept: the diff tracks their
    changes itself.

    Args:
        value: A list, dict, set or tuple. Any other value is returned as it is.

    Returns:
        The copy, or `value` itself when it isn't one of these containers or is a
            tuple without a list, dict or set inside it.
    """
    if isinstance(value, list):
        copied = value[:]
        for index, item in enumerate(copied):
            if isinstance(item, _COPIED_CONTAINERS):
                copied[index] = copy_containers(item)
        return copied
    if isinstance(value, dict):
        copied = value.copy()
        for key, item in copied.items():
            if isinstance(item, _COPIED_CONTAINERS):
                copied[key] = copy_containers(item)
        return copied
    if isinstance(value, set):
        return set(value)
    if isinstance(value, tuple):
        items = [
            copy_containers(item) if isinstance(item, _COPIED_CONTAINERS) else item
            for item in value
        ]
        if all(new is old for new, old in zip(items, value)):
            return value
        # A named tuple takes its items as separate arguments.
        return value._make(items) if hasattr(value, "_make") else tuple(items)
    return value
