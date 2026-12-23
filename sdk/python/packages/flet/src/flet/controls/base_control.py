import asyncio
import inspect
import logging
import sys
from dataclasses import InitVar, dataclass, field, fields
from enum import Enum
from typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    Callable,
    ClassVar,
    Optional,
    TypeVar,
    Union,
    get_args,
    get_origin,
    overload,
)

from flet.controls.context import _context_page, context
from flet.controls.control_event import ControlEvent, get_event_field_type
from flet.controls.id_counter import ControlId
from flet.controls.ref import Ref
from flet.controls.value_types import (
    Prop,
    Value,
    _install_props,
    frozen_error,
    value,
)
from flet.utils.from_dict import from_dict
from flet.utils.object_model import get_param_count, is_coroutine_result
from flet.utils.typing_utils import field_annotation
from flet.utils.validation import validate

logger = logging.getLogger("flet")
controls_log = logging.getLogger("flet_controls")

if sys.version_info >= (3, 11):
    from typing import dataclass_transform
else:
    from typing_extensions import dataclass_transform


if TYPE_CHECKING:
    from flet.controls.object_patch import TrackingUndo

    from .keys import KeyValue
    from .page import Page

__all__ = [
    "BaseControl",
    "ClientPolicy",
    "Prop",
    "Value",
    "control",
    "skip_field",
    "value",
]

# ---------------------------------------------------------------------------
# Sparse property tracking is defined in value_types.py to avoid circular
# imports: value types (Duration, Alignment, etc.) need @value but are
# imported transitively by this module.
# Prop, Value, _install_props and value are re-exported from here
# for backwards compatibility.
# ---------------------------------------------------------------------------


class ClientPolicy(Enum):
    """Field metadata for client property updates and event dispatch."""

    WRITABLE = "writable"
    """Accept values reported by the Dart widget for this field."""

    ENABLED_ONLY = "enabled_only"
    """Accept client input for this field or handler only while the control and its
    ancestors are enabled."""

    EDITABLE_ONLY = "editable_only"
    """Accept client input for this field or handler only while the control's
    `read_only` is not `True`. The control must have a `read_only` field."""

    SERVER_ONLY_EVENT = "server_only_event"
    """Reserve this `on_*` handler for events dispatched by Python."""

    CLOSE_ONLY = "close_only"
    """Accept only `False` from the client for this `bool` field, such as `open` of a
    control a user can close but not open. It narrows `WRITABLE`, which the field still
    needs to receive client values."""


def skip_field():
    """
    Creates a dataclass field excluded from control tree traversal and patching.

    The returned field uses `metadata={"skip": True}` so runtime diff/configuration
    logic ignores it. This is intended for Python-side state that must not
    participate in UI reconciliation/serialization.
    """
    return field(default=None, metadata={"skip": True})


T = TypeVar("T", bound="BaseControl")


@overload
def control(cls: type[T]) -> type[T]:
    """
    Overload for using `@control` without arguments.

    Applies dataclass behavior and control wiring to `cls` using default options.
    """
    ...


@overload
def control(
    dart_widget_name: Optional[str] = None,
    *,
    isolated: Optional[bool] = None,
    post_init_args: int = 1,
    categories: Optional[tuple[str, ...]] = None,
    tags: Optional[tuple[str, ...]] = None,
    **dataclass_kwargs: Any,
) -> Callable[[type[T]], type[T]]:
    """
    Overload for using `@control(...)` with explicit decorator arguments.

    Returns a class decorator that applies dataclass behavior and optional
    control metadata (`dart_widget_name`, `isolated`, `post_init_args`).
    """
    ...


@dataclass_transform(field_specifiers=(field,))
def control(
    dart_widget_name: Optional[Union[type[T], str]] = None,
    *,
    isolated: Optional[bool] = None,
    post_init_args: int = 1,
    categories: Optional[tuple[str, ...]] = None,
    tags: Optional[tuple[str, ...]] = None,
    **dataclass_kwargs: Any,
) -> Union[type[T], Callable[[type[T]], type[T]]]:
    """
    Decorator to optionally set widget name and 'isolated' while behaving like \
    `dataclasses.dataclass`.

    Parameters:
        dart_widget_name: The name of widget on Dart side.
        isolated: If `True`, marks the control as isolated. An isolated control
            is excluded from page updates when its parent control is updated.
        post_init_args: Number of InitVar arguments to pass to __post_init__.
        categories: MCP metadata — control categories (e.g. `("input", "form")`).
        tags: MCP metadata — descriptive tags (e.g. `("text", "editable")`).
        dataclass_kwargs: Additional keyword arguments passed to `@dataclass`.

    Raises:
        ValueError: If :attr:`flet.ClientPolicy.SERVER_ONLY_EVENT` is used outside an
            `on_*` handler.

    Usage:
        - Supports `@control` (without parentheses)
        - Supports `@control("WidgetName")` (with optional arguments)
        - Supports `@control("WidgetName", post_init_args=1, isolated=True)` to
            specify the number of `InitVar` arguments and isolation
        - Supports `@control("WidgetName", categories=("input",), tags=("text",))`
            to add MCP metadata for discovery
    """

    # Case 1: If used as `@control` (without parentheses)
    if isinstance(dart_widget_name, type):
        return _apply_control(
            dart_widget_name,
            None,
            isolated,
            post_init_args,
            categories=categories,
            tags=tags,
            **dataclass_kwargs,
        )

    # Case 2: If used as `@control("custom_type", post_init_args=N, isolated=True)`
    def wrapper(cls: type[T]) -> type[T]:
        return _apply_control(
            cls,
            dart_widget_name,
            isolated,
            post_init_args,
            categories=categories,
            tags=tags,
            **dataclass_kwargs,
        )

    return wrapper


def _declared_hints(cls: type):
    """
    Yields the name and annotation of every dataclass field declared by `cls` or a
    base, including a declaration a subclass replaced.
    """
    seen = set()
    for base in cls.__mro__:
        for f in vars(base).get("__dataclass_fields__", {}).values():
            if id(f) not in seen:
                seen.add(id(f))
                yield f.name, field_annotation(cls, f)


def _markers(hint: Any) -> tuple:
    """Returns the `Annotated` metadata of `hint`, or nothing."""
    return get_args(hint)[1:] if get_origin(hint) is Annotated else ()


def _collect_client_rules(cls: type) -> None:
    """
    Read field markers. `WRITABLE` follows the field's effective declaration, while a
    restriction holds when any declaration of the field in the MRO marks it, so a
    subclass that redeclares a field can't drop it.
    """
    writable = {
        f.name
        for f in fields(cls)
        if ClientPolicy.WRITABLE in _markers(field_annotation(cls, f))
    }
    enabled_only = set()
    editable_only = set()
    server_events = set()
    close_only = set()
    names = {f.name for f in fields(cls)}
    for name, hint in _declared_hints(cls):
        if name not in names:
            continue
        for marker in _markers(hint):
            if marker is ClientPolicy.ENABLED_ONLY:
                enabled_only.add(name)
            elif marker is ClientPolicy.EDITABLE_ONLY:
                editable_only.add(name)
            elif marker is ClientPolicy.CLOSE_ONLY:
                close_only.add(name)
            elif marker is ClientPolicy.SERVER_ONLY_EVENT:
                if not name.startswith("on_"):
                    raise ValueError(
                        f"{cls.__qualname__}.{name}: "
                        "ClientPolicy.SERVER_ONLY_EVENT requires an on_* handler"
                    )
                server_events.add(name.removeprefix("on_"))

    cls._client_writable = frozenset(writable)
    if editable_only and "read_only" not in names:
        raise ValueError(
            f"{cls.__qualname__}: ClientPolicy.EDITABLE_ONLY requires a read_only field"
        )

    cls._enabled_only = frozenset(enabled_only)
    cls._editable_only = frozenset(editable_only)
    cls._server_events = frozenset(server_events)
    cls._client_close_only = frozenset(close_only)


def _apply_control(
    cls: type[T],
    type_name: Optional[str],
    isolated: Optional[bool],
    post_init_args: int,
    categories: Optional[tuple[str, ...]] = None,
    tags: Optional[tuple[str, ...]] = None,
    **dataclass_kwargs,
) -> type[T]:
    """Applies @control logic, ensuring compatibility with @dataclass."""
    cls = dataclass(**dataclass_kwargs)(cls)  # Apply @dataclass first
    _install_props(cls)  # Install Prop descriptors for sparse tracking

    _collect_client_rules(cls)

    # Store MCP metadata for discovery by Flet MCP server
    cls.__control_meta__ = {
        "categories": tuple(categories) if categories else (),
        "tags": tuple(tags) if tags else (),
    }

    orig_post_init = getattr(cls, "__post_init__", lambda self, *args: None)

    def new_post_init(self: T, *args):
        """Set the type and isolation only if explicitly provided."""
        if type_name is not None and (not hasattr(self, "_c") or self._c is None):
            self._c = type_name  # Only set type if explicitly provided

        if isolated is not None:
            self._isolated = isolated  # Set the _isolated field if provided

        # Pass only the correct number of arguments to `__post_init__`
        orig_post_init(self, *args[:post_init_args])

    cls.__post_init__ = new_post_init
    return cls


@dataclass(kw_only=True)
class BaseControl:
    """
    Base class for all Flet controls and services.
    """

    _client_writable: ClassVar[frozenset[str]] = frozenset()
    """
    Names of the effective dataclass fields marked with
    :attr:`flet.ClientPolicy.WRITABLE`.
    """

    _enabled_only: ClassVar[frozenset[str]] = frozenset()
    """
    Field names marked with :attr:`flet.ClientPolicy.ENABLED_ONLY`. Handlers keep the
    `on_` prefix.
    """

    _editable_only: ClassVar[frozenset[str]] = frozenset()
    """
    Field names marked with :attr:`flet.ClientPolicy.EDITABLE_ONLY`. Handlers keep the
    `on_` prefix.
    """

    _server_events: ClassVar[frozenset[str]] = frozenset()
    """
    Wire names of events marked with :attr:`flet.ClientPolicy.SERVER_ONLY_EVENT`.
    """

    _client_close_only: ClassVar[frozenset[str]] = frozenset()
    """
    Names of the fields marked with :attr:`flet.ClientPolicy.CLOSE_ONLY`.
    """

    # ------------------------------------------------------------------
    # Sparse property tracking — MUST be the first two init=False fields
    # so the dataclass-generated __init__ initialises them before any
    # Prop.__set__ call for init=True fields.
    # ------------------------------------------------------------------
    _values: dict = field(
        default_factory=dict,
        init=False,
        repr=False,
        compare=False,
        metadata={"skip": True},
    )
    _dirty: dict = field(
        default_factory=dict,
        init=False,
        repr=False,
        compare=False,
        metadata={"skip": True},
    )

    _i: int = field(init=False, compare=False)
    """
    Runtime-generated internal control id used by the session protocol.
    """

    _c: str = field(init=False)
    """
    Dart-side control type name set by the `@control` decorator.
    """

    data: Any = skip_field()
    """
    Arbitrary data of any type.
    """

    key: Optional["KeyValue"] = None
    """
    A stable key used to preserve control identity across updates.
    """

    ref: InitVar[Optional[Ref["BaseControl"]]] = None
    """A reference to this control."""

    _internals: dict = field(
        default_factory=dict, init=False, repr=False, compare=False
    )
    """
    A dictionary for storing internal control configuration.
    """

    _reported_error: ClassVar[Optional[tuple[type, str]]] = None
    """
    Type and message of the validation error already raised for this control, while
    it's still invalid.
    """

    def __post_init__(self, ref: Optional[Ref[Any]]):
        """
        Finalize control bootstrap after dataclass initialization.

        Assigns an internal id, validates `@control` metadata, attaches `ref`
        when provided, and then calls `init()`. Override `init()` for setup
        logic; avoid overriding this method in normal controls.
        """
        self.__class__.__hash__ = BaseControl.__hash__
        self._i = ControlId.next()
        if not hasattr(self, "_c") or self._c is None:
            cls_name = f"{self.__class__.__module__}.{self.__class__.__qualname__}"
            raise ValueError(
                f"Control {cls_name} must have @control decorator with "
                "type_name specified."
            )

        if ref is not None:
            ref.current = self

        self.init()
        # Construction is not a mutation: clear dirty tracking so only
        # post-construction mutations are visible to the non-frozen diff.
        self._dirty.clear()

        # control_id = self._i
        # object_id = id(self)
        # ctrl_type = self._c
        # weakref.finalize(
        #     self,
        #     lambda: controls_log.debug(
        #         f"Control was garbage collected: {ctrl_type}({control_id} "
        #         f"- {object_id})"
        #     ),
        # )

    def __hash__(self) -> int:
        """
        Preserve object-identity hashing for mutable dataclass controls.
        """
        return object.__hash__(self)

    @property
    def parent(self) -> Optional["BaseControl"]:
        """
        The direct ancestor(parent) of this control.

        It defaults to `None` and will only have a value when this control is mounted
        (added to the page tree).

        The `Page` control (which is the root of the tree) is an exception - it always
        has `parent=None`.
        """
        parent_ref = getattr(self, "_parent", None)
        return parent_ref() if parent_ref else None

    @property
    def page(self) -> "Page":
        """
        The page to which this control belongs to.
        """
        from .page import Page

        parent = self
        while parent:
            if isinstance(parent, Page):
                return parent
            parent = parent.parent
        raise RuntimeError(
            f"{self.__class__.__qualname__}({self._i}) "
            "Control must be added to the page first"
        )

    def is_isolated(self):
        """
        Return whether this control is marked as isolated.

        Isolated controls are excluded from parent-driven update traversal and
        are expected to manage their own update boundaries.
        """
        return hasattr(self, "_isolated") and self._isolated

    def init(self):
        """
        Called after control instance initialization and before \
        the first build / update cycle.

        Override this hook to perform lightweight setup that depends on initialized
        fields. Do not call `update()` here.

        See :class:`~flet.Service` for service registration timing and page access
        during this hook.
        """
        pass

    def build(self):
        """
        Called once during control initialization to define its child controls.
        `page` property is available/usable in this method.
        """
        pass

    def before_update(self):
        """
        This method is called every time when this control is being updated.

        Note:
            Make sure not to call/request an `update()` here.
        """
        pass

    def _build_safe(self):
        """
        Run `build()` while preserving the frozen marker.

        Internal runtime helper. It temporarily removes `_frozen` so the hook
        can set properties and then restores the previous frozen state.
        """
        frozen = getattr(self, "_frozen", None)
        if frozen is not None:
            del self._frozen
        try:
            self.build()
        finally:
            if frozen is not None:
                self._frozen = frozen

    def _migrate_state_safe(self, other: "BaseControl"):
        """
        Run `_migrate_state()` while preserving the frozen marker.

        Internal runtime helper. A component freezes the controls it returns before
        they are reconciled, so the hook couldn't set properties of such a control.
        """
        frozen = getattr(self, "_frozen", None)
        if frozen is not None:
            del self._frozen
        try:
            self._migrate_state(other)
        finally:
            if frozen is not None:
                self._frozen = frozen

    def _before_update_safe(self):
        """
        Run `before_update()` while preserving the frozen marker.

        Internal runtime helper. It temporarily removes `_frozen` so the hook
        can adjust properties and then restores the previous frozen state.
        """
        frozen = getattr(self, "_frozen", None)
        if frozen is not None:
            del self._frozen

        try:
            self.before_update()
            validate(self)
        finally:
            if frozen is not None:
                self._frozen = frozen

    def before_event(self, e: ControlEvent):
        """
        Intercept an event before its handler is executed.

        Return `False` to cancel dispatch. Return `True` or `None` to continue
        normal event processing.
        """
        return True

    def did_mount(self):
        """
        Called after the control is mounted into the page tree.

        Override to start resources that require an attached page, for example
        subscriptions, timers, or service listeners.
        """
        controls_log.debug("%s.did_mount()", self)
        pass

    def will_unmount(self):
        """
        Called before the control is removed from the page tree.

        Override to dispose resources created in `did_mount()`, such as
        subscriptions, timers, or external handles.
        """
        controls_log.debug("%s.will_unmount()", self)
        pass

    def get_data_channel(self, channel_id: int):
        """
        Resolve the :class:`~flet.DataChannel` allocated on the Dart side for this
        control or service.

        Example:
            A custom service whose Dart implementation opens a data channel and
            raises `data_channel_open` can capture it during initialization:

            ```python
            import flet as ft


            @ft.control("MyService")
            class MyService(ft.Service):
                on_data_channel_open: ft.EventHandler[ft.DataChannelOpenEvent] | None = None

                def init(self):
                    super().init()
                    self.on_data_channel_open = self._on_open

                def _on_open(self, e: ft.DataChannelOpenEvent):
                    self._channel = self.get_data_channel(e.channel_id)
            ```

        Idempotent — the underlying Connection caches DataChannels by id,
        so repeated calls return the same instance. No error path: the id
        always comes from a framework-fired event, so by the time this
        runs the channel exists on both sides.
        """  # noqa: E501
        return self.page.session.connection.data_channel_for(channel_id)

    # public methods
    def update(self) -> None:
        """
        Request a UI update for this control.

        Call after changing control state or properties. The control must be
        attached to a page and not marked as frozen.

        Raises:
            ValueError: If a control fails validation. See
                :meth:`flet.Page.update` for what is sent then.
        """
        self.__check_updatable()
        self.page.update(self)

    def _internal_update(self) -> None:
        """
        Sends this control's changes without counting as an explicit `.update()`.

        An explicit `.update()` in an event handler turns auto-update off for the rest
        of that handler. Flet's own methods that send changes along the way, such as
        `page.show_dialog()` or `page.add()`, use this instead, so auto-update still
        sends the handler's other changes when it finishes.
        """
        self.__check_updatable()
        # Only this send goes uncounted: an `.update()` that a control makes while
        # it's sent, such as in `did_mount()`, still counts.
        self.page._send_update(self)

    def __check_updatable(self) -> None:
        """Raises if this control can't send an update: it's frozen or not on a page."""
        if hasattr(self, "_frozen"):
            raise frozen_error(self)
        if not self.page:
            raise RuntimeError(
                f"{self.__class__.__qualname__} Control must be added to the page first"
            )

    async def _invoke_method(
        self,
        method_name: str,
        arguments: Optional[dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        """
        Invoke a runtime method for this control via the active session.

        Internal async bridge used by controls and services for imperative
        method calls on the backend/runtime side.
        """
        if not self.page:
            raise RuntimeError(
                f"{self.__class__.__qualname__} Control must be added to the page first"
            )

        return await self.page.session.invoke_method(
            self._i, method_name, arguments, timeout
        )

    async def _trigger_event(
        self, event_name: str, event_data: Any, e: Optional[ControlEvent] = None
    ):
        """
        Resolve and dispatch an event to the matching `on_<event>` handler.

        Internal helper that builds event objects, calls `before_event()`,
        executes sync/async handlers, and notifies session progress.
        """
        field_name = f"on_{event_name}"
        if not hasattr(self, field_name):
            # field_name not defined
            return

        event_type = get_event_field_type(self, field_name)
        if event_type is None:
            return

        if e is None:
            if event_type == ControlEvent or not isinstance(event_data, dict):
                # simple ControlEvent
                e = ControlEvent(control=self, name=event_name, data=event_data)
            else:
                # custom ControlEvent
                args = {
                    **(event_data or {}),
                    "control": self,
                    "name": event_name,
                }
                e = from_dict(event_type, args)

        handle_event = self.before_event(e)

        if handle_event is None or handle_event:
            _context_page.set(self.page)
            # A handler can run inside another one, such as `on_views_pop_until`
            # during `page.pop_views_until()`. Its auto-update state is its own,
            # and the caller's comes back when it ends.
            auto_update_token = context.reset_auto_update()
            # Parents are weak references. Hold them until auto-update has run, so
            # a handler that removes one doesn't let it be collected before
            # auto-update looks for where to start.
            ancestors = []
            parent = self.parent
            while parent is not None:
                ancestors.append(parent)
                parent = parent.parent
            try:
                controls_log.debug("Trigger event %s.%s %s", self, field_name, e)

                if not self.page:
                    raise RuntimeError(
                        "Control must be added to a page before triggering events. "
                        "Use page.add(control) or add it to a parent control that's "
                        "on a page."
                    )
                session = self.page.session

                # Call the handler, then run what calling it started: a coroutine,
                # an async generator or a generator. Checking the result rather than
                # the handler also runs one that a plain function returns, such as
                # `lambda: save(item)` with an `async` `save`, which would otherwise
                # be dropped without running.
                event_handler = getattr(self, field_name)
                if callable(event_handler):
                    res = (
                        event_handler()
                        if get_param_count(event_handler) == 0
                        else event_handler(e)
                    )
                    if is_coroutine_result(res) or inspect.iscoroutinefunction(
                        event_handler
                    ):
                        await res

                    elif inspect.isasyncgen(res):
                        async for _ in res:
                            await session.after_event(self)
                            # A `yield` asks for an intermediate UI update, so give
                            # the connection's send loop a turn to flush the patch
                            # before the handler resumes. Without it a handler that
                            # blocks right after the `yield` (e.g. `time.sleep()`)
                            # keeps the queued patch from reaching the client until
                            # the whole handler is done.
                            await asyncio.sleep(0)

                    elif inspect.isgenerator(res):
                        for _ in res:
                            await session.after_event(self)
                            # See the note in the async generator branch above.
                            await asyncio.sleep(0)

                await session.after_event(self)
            finally:
                context._restore_auto_update(auto_update_token)

    def _record_migration_undo(
        self, other: "BaseControl", undo: "TrackingUndo"
    ) -> None:
        """
        Record in `undo` how to reverse what `_migrate_state(other)` changes outside
        this control, so a diff that fails can undo it.

        Override along with `_migrate_state()` when it changes `other` or objects
        they share.

        Args:
            other: The control whose state migrates to this one.
            undo: The undo record of the diff.
        """

    def _migrate_state(self, other: "BaseControl"):
        """
        Transfer transient runtime state from a previous control instance.

        This hook is used by reconciliation when replacing controls with newer
        instances of the same logical node. Override to copy extra runtime
        fields, and always call `super()._migrate_state(other)` first.
        """
        if not isinstance(other, BaseControl):
            return
        self._i = other._i
        if self.data is None:
            self.data = other.data

    def __str__(self):
        """
        Return a debug-friendly control identifier string.
        """
        return f"{self._c}({self._i} - {id(self)})"


# Install Prop descriptors for BaseControl's own public fields (key).
# Subclasses decorated with @control get this called via _apply_control.
_install_props(BaseControl)
