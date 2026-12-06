from typing import Any

_MUTABLE_CONTAINERS = (list, dict, set)
"""Containers that a snapshot copies, because they can change in place."""


def copy_containers(value: Any) -> Any:
    """
    Returns a copy of a list, dict or set for a diff snapshot.

    The lists, dicts and sets nested in `value` are copied too, so a later change
    made to one of them in place shows in the next diff. Other items, such as
    controls and other dataclasses, are kept: the diff tracks their changes itself.

    Args:
        value: A list, dict or set. Any other value is returned as it is.

    Returns:
        The copy, or `value` itself when it isn't a list, dict or set.
    """
    if isinstance(value, list):
        copied = value[:]
        for index, item in enumerate(copied):
            if isinstance(item, _MUTABLE_CONTAINERS):
                copied[index] = copy_containers(item)
        return copied
    if isinstance(value, dict):
        copied = value.copy()
        for key, item in copied.items():
            if isinstance(item, _MUTABLE_CONTAINERS):
                copied[key] = copy_containers(item)
        return copied
    if isinstance(value, set):
        return set(value)
    return value
