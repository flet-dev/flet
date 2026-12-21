import copy
import dataclasses
import datetime
import functools
import inspect
import logging
import sys
import types
from collections.abc import Callable, Coroutine
from enum import Enum
from typing import Annotated, Any, Union, get_args, get_origin, get_type_hints

from flet.utils.from_dict import convert_set_items, from_dict
from flet.utils.sets import same_items, sorted_set_items
from flet.utils.snapshots import copy_containers
from flet.utils.typing_utils import field_annotation

logger = logging.getLogger("flet")

_SCALAR_TYPES = (
    bool,
    datetime.date,
    datetime.datetime,
    datetime.time,
    datetime.timedelta,
    float,
    int,
    str,
    type(None),
)
"""Types whose fields can't hold a `dict` or a `list`."""


def patch_dataclass(
    obj: Any,
    patch: dict,
    *,
    patch_control: Callable[[Any, dict], None] | None = None,
    keep_pending: bool = False,
):
    """
    Applies a partial update to a dataclass instance in place.

    The function resolves field type hints and updates matching fields from `patch`,
    including support for nested dataclasses, lists, sets, enum values, and plain
    values. A list for a `set` or `frozenset` field becomes one. A
    key that isn't a field of `obj` is ignored, and so is a value that can't be
    converted to its field's type or a `dict` or `list` for a scalar field.

    A nested value object is replaced with a patched copy, because one object is often
    shared by many controls and sessions. A nested control is patched in place, limited
    to fields marked with :attr:`flet.ClientPolicy.WRITABLE`. Nested objects ignore
    private keys.

    For `@control` / `@value` objects (those with `_values` and
    `_prop_defaults`), Prop fields are written directly into `_values` rather
    than going through `Prop.__set__`.  This avoids unnecessary dirty-tracking,
    frozen-checks, and `_notify` calls — none of which are needed when applying
    patches that originate *from* Dart rather than from Python code.

    Args:
        obj: Dataclass instance to patch.
        patch: Mapping of field names to new values.
        patch_control: Applies session input policies to an existing child control.
        keep_pending: Preserve unsent property assignments and changes to sets
            when the client reports a whole value. Partial updates still apply.
    """
    cls = obj.__class__

    try:
        frame = inspect.currentframe().f_back
        globalns = sys.modules[cls.__module__].__dict__
        localns = frame.f_globals.copy()
        localns.update(frame.f_locals)
        hints = get_type_hints(cls, globalns=globalns, localns=localns)
    except Exception:
        hints = {f.name: field_annotation(cls, f) for f in dataclasses.fields(cls)}

    # For @control / @value objects write Prop fields directly into _values,
    # bypassing dirty-tracking and other Prop.__set__ side-effects.
    _values = getattr(obj, "_values", None)
    _prop_defaults = getattr(type(obj), "_prop_defaults", None)

    def _write(
        field_name: str,
        value: Any,
        *,
        partial: bool = False,
        client_value: Any = None,
    ) -> None:
        """
        Stores a value the client sent for a field, without marking the field changed.

        A field kept for its pending Python value still records the client's value
        as its diff snapshot, so the next update changes what the client has into
        the Python value.

        Args:
            field_name: The name of the field.
            value: The value to store.
            partial: Whether `value` updates only part of the field, so that the
                field's pending changes and diff snapshot stay as they are.
            client_value: The value as the client holds it, when it differs from
                `value`, such as the list behind a set. It becomes the snapshot.
        """
        if (
            not partial
            and keep_pending
            and _has_pending_change(obj, field_name, current_value)
        ):
            logger.debug("Kept the unsent value of %s.%s", cls.__name__, field_name)
            refresh_client_snapshot(
                obj, field_name, value if client_value is None else client_value
            )
            return
        if (
            _values is not None
            and _prop_defaults is not None
            and field_name in _prop_defaults
        ):
            prop_default = _prop_defaults[field_name]
            if value == prop_default:
                _values.pop(field_name, None)  # keep _values sparse
            else:
                _values[field_name] = value
        else:
            object.__setattr__(obj, field_name, value)
        if not partial:
            # The client already has this field. Other pending Python edits still
            # belong in the next outgoing patch.
            for log_name in ("_dirty", "__changes"):
                changes = getattr(obj, log_name, None)
                if changes:
                    changes.pop(field_name, None)
            refresh_client_snapshot(
                obj, field_name, value if client_value is None else client_value
            )

    field_names = {f.name for f in dataclasses.fields(cls)}

    for field_name, value in patch.items():
        if field_name not in hints or field_name not in field_names:
            continue

        field_type = hints[field_name]
        if get_origin(field_type) is Annotated:
            field_type = get_args(field_type)[0]
        current_value = getattr(obj, field_name, None)
        actual_type = resolve_actual_type(field_type)
        is_optional = actual_type is not field_type

        try:
            if _is_control(current_value):
                if isinstance(value, dict):
                    if patch_control is not None:
                        patch_control(current_value, value)
                    else:
                        patch_dataclass(
                            current_value,
                            {
                                k: v
                                for k, v in value.items()
                                if k in current_value._client_writable
                            },
                        )
                continue

            # Nested dataclass patching
            if dataclasses.is_dataclass(actual_type):
                if isinstance(value, dict):
                    if current_value is not None:
                        patched_copy = _copy_value(current_value)
                        patch_dataclass(
                            patched_copy,
                            _public_keys(value),
                            patch_control=patch_control,
                        )
                        _write(field_name, patched_copy, partial=True)
                        # Keep an unsent Python replacement distinct from its
                        # snapshot. An in-place edit follows the copy's change log.
                        prev_classes = getattr(obj, "__prev_classes", {})
                        if prev_classes.get(field_name) is current_value:
                            prev_classes[field_name] = patched_copy
                    elif not _is_control(actual_type):
                        _write(
                            field_name,
                            _build_client_value(actual_type, value),
                        )
                elif isinstance(value, actual_type) or (value is None and is_optional):
                    _write(field_name, value)

            # List of dataclasses or values
            elif get_origin(actual_type) is list:
                if isinstance(value, list):
                    item_type = get_args(actual_type)[0]
                    if _is_control(item_type):
                        continue
                    if dataclasses.is_dataclass(item_type):
                        _write(
                            field_name,
                            [_build_client_value(item_type, item) for item in value],
                        )
                    elif _admits_container(item_type) or not any(
                        isinstance(item, (dict, list)) for item in value
                    ):
                        _write(field_name, value)
                elif value is None and is_optional:
                    _write(field_name, value)

            # Set of values
            elif get_origin(actual_type) in (set, frozenset):
                if isinstance(value, list):
                    item_args = get_args(actual_type)
                    # The client's order is kept for the snapshot: a list assigned
                    # to the field later is diffed against the client's list.
                    items = (
                        convert_set_items(item_args[0], value)
                        if item_args
                        else value[:]
                    )
                    _write(
                        field_name,
                        get_origin(actual_type)(items),
                        client_value=items,
                    )
                elif value is None and is_optional:
                    _write(field_name, value)

            # Enum
            elif is_enum(actual_type):
                if value is not None:
                    _write(field_name, actual_type(value))
                elif is_optional:
                    _write(field_name, None)

            # Simple literal or other value
            elif _admits_container(field_type) or not isinstance(value, (dict, list)):
                _write(field_name, value)
        except (AttributeError, TypeError, ValueError):
            logger.debug(
                "Ignored invalid value of %s.%s",
                cls.__name__,
                field_name,
                exc_info=True,
            )


def _has_pending_change(obj: Any, name: str, current: Any) -> bool:
    """Checks for a pending property assignment or a set changed since its snapshot."""
    if name in getattr(obj, "_dirty", ()):
        return True
    # Sets with a default factory and in-place edits bypass Prop.__set__.
    # Match the outgoing diff, which ignores the order of the client's list.
    if isinstance(current, (set, frozenset)):
        previous = getattr(obj, "__prev_lists", {}).get(name)
        return previous is not None and not same_items(previous, current)
    return False


def _is_control(value: Any) -> bool:
    """Whether `value` is a control or a control class."""
    return hasattr(value, "_client_writable")


def refresh_client_snapshot(obj: Any, field_name: str, value: Any) -> None:
    """
    Records that the client has `value` for a list, dict or set field of `obj`.

    The next diff compares the field with this snapshot, so it sends only later
    changes. A set is recorded as the sorted list it is sent as. For a set the client
    sent, pass the client's list instead: a set field is compared by its items, but a
    list assigned to it later is compared by position. A field holding none of these
    loses its snapshot.

    Dataclasses in the value start their change tracking here, as they would when a
    diff sends them, so the next diff sends later Python edits made to them in place.

    Args:
        obj: The `@control` or `@value` instance, after it was sent to the client.
        field_name: The name of the field.
        value: The value the client has.
    """
    if isinstance(value, (set, frozenset)):
        value = sorted_set_items(value)
    for snapshots_name, kind in (("__prev_lists", list), ("__prev_dicts", dict)):
        snapshots = getattr(obj, snapshots_name, None)
        if snapshots is None:
            continue
        if isinstance(value, kind):
            snapshots[field_name] = copy_containers(value)
            if _holds_dataclass(value):
                _track_client_dataclasses(obj, value)
        else:
            snapshots.pop(field_name, None)


def _holds_dataclass(value: Any) -> bool:
    """Whether a list or dict holds a dataclass instance at any depth."""
    items = value.values() if isinstance(value, dict) else value
    return any(
        (dataclasses.is_dataclass(item) and not isinstance(item, type))
        or (isinstance(item, (list, dict)) and _holds_dataclass(item))
        for item in items
    )


def _track_client_dataclasses(obj: Any, value: Any) -> None:
    """
    Starts the change tracking of the dataclasses in `value`, which the client has.

    A diff that sends a dataclass links it to its control, starts its change log and
    records its own snapshots. A dataclass the client sent, or one sent outside a
    diff, gets the same here.

    Args:
        obj: The `@control` or `@value` instance holding `value`.
        value: The list or dict the client has.
    """
    # Imported here: these modules build on this one.
    import msgpack

    from flet.controls.base_control import BaseControl
    from flet.controls.object_patch import DiffBuilder
    from flet.messaging.protocol import configure_encode_object_for_msgpack

    if isinstance(obj, BaseControl):
        parent = obj
    else:
        parent_ref = getattr(obj, "_parent", None)
        parent = parent_ref() if parent_ref else None
    builder = DiffBuilder(None, None, control_cls=BaseControl)
    for _ in builder._configure_dataclass(value, parent, frozen=False):
        pass
    # Encoding records the snapshots of each dataclass, as sending it does.
    msgpack.packb(value, default=configure_encode_object_for_msgpack(BaseControl))


def restore_fields(obj: Any, values: dict[str, Any]) -> None:
    """
    Writes back field values read from `obj` before a client patch, without
    conversion or change tracking.

    A dataclass value that a patch replaced with a patched copy also becomes the diff
    snapshot again.

    Args:
        obj: The `@control` or `@value` instance the values were read from.
        values: The values to restore, by field name.
    """
    _values = getattr(obj, "_values", None)
    _prop_defaults = getattr(type(obj), "_prop_defaults", None)
    prev_classes = getattr(obj, "__prev_classes", {})
    for name, value in values.items():
        if (
            _values is not None
            and _prop_defaults is not None
            and name in _prop_defaults
        ):
            if value == _prop_defaults[name]:
                _values.pop(name, None)
            else:
                _values[name] = value
        else:
            object.__setattr__(obj, name, value)
        if name in prev_classes and dataclasses.is_dataclass(value):
            prev_classes[name] = value


def _admits_container(tp: Any) -> bool:
    """
    Whether a field annotated with `tp` can hold a `dict` or a `list` as sent.

    An annotation that can't be resolved, such as a forward reference, gets the benefit
    of the doubt.

    Args:
        tp: The annotation of the field.

    Returns:
        `False` if every type `tp` allows is a scalar or a dataclass, as a `dict` isn't
            converted to a dataclass of a union. `True` otherwise.
    """
    origin = get_origin(tp)
    if origin is Annotated:
        return _admits_container(get_args(tp)[0])
    if origin in (Union, types.UnionType):
        return any(_admits_container(arg) for arg in get_args(tp))
    return not (
        tp in _SCALAR_TYPES
        or dataclasses.is_dataclass(tp)
        or (isinstance(tp, type) and issubclass(tp, Enum))
    )


def _build_client_value(cls: type, data: dict) -> Any:
    """Construct value objects recursively. Only Python can create a control."""
    if _is_control(cls):
        raise ValueError("A client patch cannot construct a control")
    return from_dict(
        cls, _typed_items(cls, _public_keys(data)), build_nested=_build_client_value
    )


def _typed_items(cls: type, patch: dict) -> dict:
    """
    Returns the items of `patch` that can be used to build an instance of a value class.

    Args:
        cls: The dataclass to build.
        patch: Mapping of field names to values.

    Returns:
        `patch` without a `dict` or `list` meant for a field holding a single value.
    """
    try:
        hints = get_type_hints(cls, globalns=sys.modules[cls.__module__].__dict__)
    except Exception:
        hints = {f.name: f.type for f in dataclasses.fields(cls)}
    return {
        name: value
        for name, value in patch.items()
        if not isinstance(value, (dict, list))
        or dataclasses.is_dataclass(resolve_actual_type(hints.get(name)))
        or _admits_container(hints.get(name))
    }


def _public_keys(patch: dict) -> dict:
    """Returns the items of `patch` whose keys are public field names."""
    return {
        key: value
        for key, value in patch.items()
        if isinstance(key, str) and not key.startswith("_")
    }


def _copy_value(value: Any) -> Any:
    """
    Returns a copy of a value object that can be changed without affecting `value`.

    The copy gets its own property storage, pending changes, and diff snapshots.

    Args:
        value: The `@value` or plain dataclass instance to copy.

    Returns:
        A shallow copy of `value`.
    """
    copied = copy.copy(value)
    state = getattr(copied, "__dict__", {})
    for name in (
        "_values",
        "_dirty",
        "__changes",
        "__prev_lists",
        "__prev_dicts",
        "__prev_classes",
    ):
        if name in state:
            state[name] = dict(state[name])
    return copied


def resolve_actual_type(tp: Any) -> Any:
    """
    Resolves effective runtime type for common optional annotations.

    For `Optional[T]` (represented as `Union[T, None]`), this function returns `T`.
    Other annotations are returned unchanged.

    Args:
        tp: Type annotation to resolve.

    Returns:
        Resolved type annotation.
    """
    origin = get_origin(tp)
    args = get_args(tp)

    if origin in (Union, types.UnionType) and len(args) == 2 and type(None) in args:
        # It's Optional[T]
        return args[0] if args[1] is type(None) else args[1]

    return tp


def is_enum(tp: Any) -> bool:
    """
    Indicates whether a value is an enum class.

    Args:
        tp: Value to check.

    Returns:
        `True` if `tp` is a subclass of `enum.Enum`, otherwise `False`.
    """
    return isinstance(tp, type) and issubclass(tp, Enum)


def is_coroutine_result(value: object) -> bool:
    """Recognize coroutine objects, including awaitable generators."""
    return isinstance(value, Coroutine) or (
        inspect.isgenerator(value) and inspect.isawaitable(value)
    )


def callable_name(fn: Any) -> str:
    """
    Return the qualified name of `fn` for log messages.

    The function a `functools.partial` wraps is named, and an object without
    a `__qualname__` is named after its type, so no arguments or `repr()` end
    up in the message.

    Args:
        fn: The callable to name.
    """
    while isinstance(fn, functools.partial):
        fn = fn.func
    name = getattr(fn, "__qualname__", None)
    return name if isinstance(name, str) else type(fn).__qualname__


def get_param_count(fn):
    """
    Returns the number of declared parameters for a callable.

    Args:
        fn: Callable object to inspect.

    Returns:
        Parameter count, or `None` when a signature cannot be determined.
    """
    try:
        return len(inspect.signature(fn).parameters)
    except (ValueError, TypeError):
        return None
