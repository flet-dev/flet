import dataclasses
import sys
import types
from collections.abc import Callable, Iterable
from enum import Enum
from typing import (
    Any,
    ForwardRef,
    TypeVar,
    Union,
    get_args,
    get_origin,
    get_type_hints,
)

from flet.utils.sets import find_dataclass
from flet.utils.typing_utils import eval_type

T = TypeVar("T")


def from_dict(
    cls: type[T], data: Any, *, build_nested: Callable[[type, dict], Any] | None = None
) -> T:
    """
    Converts `data` into an instance of `cls`.

    The function supports dataclasses, nested dataclasses, generic aliases,
    `ForwardRef` annotations, enum values, lists, dictionaries, and optionals.

    Args:
        cls: Target type to construct.
        data: Input value to convert.
        build_nested: Optional constructor for nested dataclass values.

    Returns:
        Converted value as an instance of `cls` (or compatible type).
    """
    # Handle generic types and ForwardRefs
    origin = get_origin(cls) or cls
    args = get_args(cls)

    # If cls is a generic like Event[T], resolve T
    if args:
        cls = origin  # drop the generic info; dataclasses only apply to the base class

    # If cls is a ForwardRef, resolve it
    if isinstance(cls, ForwardRef):
        globalns = sys.modules[cls.__module__].__dict__
        cls = eval_type(cls, globalns, None)

    if dataclasses.is_dataclass(cls):
        try:
            type_hints = get_type_hints(
                cls, globalns=sys.modules[cls.__module__].__dict__
            )
        except Exception:
            type_hints = {f.name: f.type for f in dataclasses.fields(cls)}  # fallback

        init_values = {}
        post_values = {}

        for field in dataclasses.fields(cls):
            field_name = field.name
            field_type = type_hints.get(field_name, field.type)
            data_field_name = field.metadata.get("data_field", field_name)

            if data_field_name in data:
                value = data[data_field_name]
                converted = convert_value(field_type, value, build_nested=build_nested)
                init_values[field_name] = converted

                # set _prev_* values
                post_values[f"_prev_{field_name}"] = converted

        # First create the object using init-only fields
        instance = cls(**init_values)

        # Now set the _prev_* fields via setattr (won’t raise errors
        # if they're not declared)
        for k, v in post_values.items():
            setattr(instance, k, v)

        return instance

    else:
        return convert_value(cls, data, build_nested=build_nested)


def convert_value(
    field_type: type,
    value: Any,
    *,
    build_nested: Callable[[type, dict], Any] | None = None,
) -> Any:
    """
    Converts a value to its appropriate type based on the field_type.
    Handles nested dataclasses, enums, lists, tuples, sets, dicts, optionals and
    unions, written with `Union`/`Optional` or with `|`. A tuple or a set arrives as
    a list.

    Args:
        field_type: The type to convert the value to.
        value: The value to convert.
        build_nested: Optional constructor for nested dataclass values.

    Returns:
        The converted value.

    Raises:
        ValueError: If a value isn't a member of its enum, a list has another
            length than its fixed-length tuple type, or a set would hold a
            dataclass.
    """
    origin = get_origin(field_type)
    args = get_args(field_type)

    # Union[A, B] / Optional[T], also written as A | B
    if origin is Union or origin is types.UnionType:
        nullable = type(None) in args
        if nullable:
            if value is None:
                return None
            args = tuple(arg for arg in args if arg is not type(None))
            # Optional[T] uses T's normal conversion, including enum validation.
            if len(args) == 1:
                return convert_value(args[0], value, build_nested=build_nested)

        # In KeyboardKey | str, known labels become enum members and
        # layout-specific labels fall through as strings.
        for arg in args:
            if isinstance(arg, type) and issubclass(arg, Enum):
                try:
                    return arg(value)
                except ValueError:
                    pass

        if nullable and isinstance(value, (list, dict)):
            # The payload shape can identify a union member. For example, a
            # dict in Offset | str | None carries the fields of an Offset.
            wire_types = (
                (list, tuple, set, frozenset) if isinstance(value, list) else (dict,)
            )
            candidates = [
                arg
                for arg in args
                if (get_origin(arg) or arg) in wire_types
                or (dict in wire_types and dataclasses.is_dataclass(arg))
            ]
            if len(candidates) == 1:
                return convert_value(candidates[0], value, build_nested=build_nested)
            # A dict can represent either a dataclass or a mapping. If several
            # members fit, honor the legacy first non-None member when it fits.
            if args[0] in candidates:
                return convert_value(args[0], value, build_nested=build_nested)
        return value

    # Enum
    if isinstance(field_type, type) and issubclass(field_type, Enum):
        return field_type(value)

    # Dataclass
    if dataclasses.is_dataclass(field_type) and isinstance(value, dict):
        return (build_nested or from_dict)(field_type, value)

    # List[T]
    if origin is list and isinstance(value, list):
        item_type = args[0]
        return [
            convert_value(item_type, item, build_nested=build_nested) for item in value
        ]

    # Tuple[T, ...] / Tuple[A, B], sent as a list
    if origin is tuple and isinstance(value, (list, tuple)):
        if not args:
            return tuple(value)
        if len(args) == 2 and args[1] is Ellipsis:
            item_types = [args[0]] * len(value)
        elif len(args) == len(value):
            item_types = args
        else:
            raise ValueError(f"Expected {len(args)} items for {field_type}: {value}")
        return tuple(
            convert_value(item_type, item, build_nested=build_nested)
            for item_type, item in zip(item_types, value)
        )

    # Set[T] / FrozenSet[T], sent as a list
    if origin in (set, frozenset) and isinstance(value, (list, set, frozenset)):
        if not args:
            return origin(value)
        return origin(convert_set_items(args[0], value))

    # Dict[K, V]
    if origin is dict and isinstance(value, dict):
        key_type, val_type = args
        return {
            convert_value(key_type, k, build_nested=build_nested): convert_value(
                val_type, v, build_nested=build_nested
            )
            for k, v in value.items()
        }

    # Literal or any other value, kept as it is
    return value


def convert_set_items(item_type: Any, items: Iterable[Any]) -> list[Any]:
    """
    Converts the items of a list sent for a set field to `item_type`.

    A set can't hold a dataclass or a control, as it couldn't be sent back to the
    client. An item that would become one, also inside a tuple or frozenset, is
    refused before its constructor runs, and so is an item that already is one, such
    as in a Python set. A union such as `str | Point` still takes its other members,
    such as a string.

    Args:
        item_type: The annotated type of the set's items.
        items: The items as they were sent.

    Returns:
        The converted items, in the order of `items`.

    Raises:
        ValueError: If an item would become a dataclass or a control.
    """
    converted = [
        convert_value(item_type, item, build_nested=_refuse_set_dataclass)
        for item in items
    ]
    if find_dataclass(converted) is not None:
        raise ValueError(f"A set can't hold a dataclass or control: {item_type}")
    return converted


def _refuse_set_dataclass(cls: type, data: dict) -> Any:
    """
    Refuses to build a dataclass for a set item, used as `build_nested`.

    Raises:
        ValueError: Always, before `cls` is constructed.
    """
    raise ValueError(f"A set can't hold a dataclass or control: {cls}")


def is_literal(value: Any) -> bool:
    """
    Checks if a value is a basic literal (int, float, str, bool, or None).

    Args:
        value: The value to check.

    Returns:
        True if the value is a literal type; False otherwise.
    """
    return isinstance(value, (int, float, str, bool, type(None)))
