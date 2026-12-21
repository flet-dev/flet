import asyncio
import contextlib
import contextvars
import dataclasses
import inspect
import logging
import traceback
import weakref
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime, timedelta, timezone
from threading import Lock
from typing import TYPE_CHECKING, Any, Optional

from flet.controls.base_control import BaseControl
from flet.controls.base_page import BasePage
from flet.controls.context import _context_page, context
from flet.controls.core.window import Window
from flet.controls.dialog_control import DialogControl
from flet.controls.exceptions import FletPageDisconnectedException
from flet.controls.object_patch import ObjectPatch, Operation
from flet.controls.page import Page
from flet.controls.services.service import Service
from flet.messaging.connection import Connection
from flet.messaging.protocol import (
    InvokeMethodRequestBody,
    Message,
    MessageAction,
    PatchControlBody,
    SessionCrashedBody,
)
from flet.messaging.session_store import SessionStore
from flet.pubsub.pubsub_client import PubSubClient
from flet.utils.event_loop import running_loop
from flet.utils.object_model import (
    is_coroutine_result,
    patch_dataclass,
    refresh_client_snapshot,
    restore_fields,
)
from flet.utils.strings import random_string
from flet.utils.validation import (
    combine_errors,
    failing_rules,
    has_rules,
    is_control_validation_error,
)

if TYPE_CHECKING:
    # Annotation-only (quoted at use site): deferred so a Session doesn't eagerly
    # pull the components/hooks subsystem (cold-start import cost).
    from flet.components.hooks.use_effect import EffectHook

logger = logging.getLogger("flet")
patch_logger = logging.getLogger("flet_object_patch")

__all__ = ["Session"]

_collected_effects: contextvars.ContextVar[Optional[list[tuple[Any, Any, Any]]]] = (
    contextvars.ContextVar("_collected_effects", default=None)
)
"""Effects scheduled while a patch is computed, as `(hook, setup, deps)`, held
until the patch is sent; `None` outside of one."""

_PAGE_ENVIRONMENT_FIELDS = frozenset(
    {
        "debug",
        "embedded",
        "multi_view",
        "platform",
        "pwa",
        "pyodide",
        "test",
        "wasm",
        "web",
    }
)
"""`Page` fields describing the client's environment, set when it first registers."""

_PAGE_REGISTRATION_FIELDS = frozenset({"window"})
"""`Page` fields a client sends only when it registers."""

_HIDDEN_CONTROL_EVENTS = frozenset(
    {
        "animation_end",
        "blur",
        "dismiss",
        "drag_complete",
        "enter",
        "exit",
        "hover",
        "size_change",
    }
)
"""Events a client can send for a hidden control, as they end what a control was doing
when it stopped rendering. A hidden control sends no others, as it isn't rendered."""

_REJECTED_VALUES_INTERVAL = 0.1
"""Seconds between sends of the values rejected from a client, which bounds the traffic
that small frames can cause when a field holds a large value."""

_COMPONENT_CONTROL_TYPE = "C"
"""`_c` of a `Component`, which renders no widget of its own: its `visible` has no
effect on the client."""

_warned_client_fields: set[tuple[type, str]] = set()
"""Control fields already reported by `_warn_ignored_field`."""


def _warn_ignored_field(control: BaseControl, name: str) -> None:
    """
    Logs once that a client's value for a field of a control was ignored.

    If Dart updates a field without a :attr:`flet.ClientPolicy.WRITABLE` marker, the
    warning shows the extension author how to declare it. Reporting only declared field
    names bounds what a client can make the server log.

    Args:
        control: The control the value was sent for.
        name: The property name sent by the client.
    """
    cls = type(control)
    if name not in cls.__dataclass_fields__ or (cls, name) in _warned_client_fields:
        return
    _warned_client_fields.add((cls, name))
    logger.warning(
        "Ignored a value a client sent for %s.%s. If the control's Dart code updates "
        "this property, mark its Python field with "
        "Annotated[..., ft.ClientPolicy.WRITABLE].",
        cls.__qualname__,
        name,
    )


def _is_hidden(control: BaseControl) -> bool:
    """
    Whether the client renders no widget for a control, because `visible` of the control
    or of an ancestor is `False`, or the control or an ancestor is a closed dialog.

    The walk stops at the page, whose `visible` has no effect on the client.
    """
    current = control
    while current is not None and not isinstance(current, BasePage):
        if current._c != _COMPONENT_CONTROL_TYPE and (
            getattr(current, "visible", True) is False
        ):
            return True
        if isinstance(current, DialogControl) and not current.open:
            return True
        current = current.parent
    return False


def _is_disabled(control: BaseControl) -> bool:
    """Whether `control` or one of its ancestors has `disabled` set to `True`."""
    while control is not None:
        if getattr(control, "disabled", False) is True:
            return True
        control = control.parent
    return False


def _rendering_blocks_input(
    control: BaseControl, name: str, *, event: bool = False
) -> bool:
    """
    Whether the state of a control rules out a client's event or value.

    Args:
        control: The target control.
        name: The event or field name sent by the client.
        event: Whether this is an event sent to the corresponding `on_*` field.

    Returns:
        `True` if the name can't come from a real client in the control's state: it is
            hidden, it is disabled and the field requires
            :attr:`flet.ClientPolicy.ENABLED_ONLY`, or it is read-only and the field
            requires :attr:`flet.ClientPolicy.EDITABLE_ONLY`. A hidden control can still
            close, by a field marked :attr:`flet.ClientPolicy.CLOSE_ONLY`, and send
            `_HIDDEN_CONTROL_EVENTS`. Services and windows render no widget of their
            own.
    """
    if isinstance(control, (Service, Window)):
        return False
    kept = _HIDDEN_CONTROL_EVENTS if event else control._client_close_only
    if name not in kept and _is_hidden(control):
        return True
    field_name = f"on_{name}" if event else name
    if field_name in control._enabled_only and _is_disabled(control):
        return True
    return field_name in control._editable_only and control.read_only is True


class Session:
    """
    Represents a server-side Flet session.

    A session owns the root :class:`~flet.Page`, tracks mounted controls, dispatches
    control events, synchronizes UI patches with the client connection, and coordinates
    deferred updates/effects.
    """

    def __init__(self, conn: Connection):
        self.__conn = conn
        self.__send_buffer: list[Message] = []
        self.__id = random_string(16)
        self.__expires_at = None
        self.__index: weakref.WeakValueDictionary[int, BaseControl] = (
            weakref.WeakValueDictionary()
        )
        self.__page = Page(self)
        self.__index[self.__page._i] = self.__page
        self.__moves_in_flight: set[int] = set()
        """IDs of controls whose addition was sent in an update that failed before
        it sent their removal, so the updates that send a removal of them move
        them. A control stays listed until such an update finds it off the
        page."""
        self.__store: SessionStore = SessionStore()
        self.__pubsub_client = PubSubClient(conn.pubsubhub, self.__id)
        self.__method_calls: dict[str, asyncio.Future] = {}
        self.__connection_bound_calls: set[asyncio.Future] = set()
        self.__updates_lock = Lock()
        """Guards the update and effect queues and the state that decides whether
        they accept work (`conn`, `expires_at`, `closed`), which worker threads
        read when they queue work."""
        self.__wakeup_pending = False
        """Whether a worker thread posted a scheduler wakeup to the event loop that
        hasn't run yet, so later workers don't post another one."""
        self.__updates_ready: asyncio.Event = asyncio.Event()
        self.__pending_updates: set[BaseControl] = set()
        self.__pending_effects: list[
            tuple[EffectHook, Callable[[], Any | Awaitable[Any]] | None]
        ] = []
        self.__effect_cleanup_tasks: set[asyncio.Task] = set()
        """Tasks awaiting `async` effect cleanups, held until they finish so they
        aren't garbage collected while pending."""
        self.__updates_task: Optional[asyncio.Task] = None
        self.__closed = False
        # Whether this session's app renders via the declarative components
        # API (page.render/render_views). Tracked per-session — not on the
        # global `context` singleton — so concurrent apps in one process
        # (e.g. an embedded FletApp) keep independent update behavior.
        self.__components_mode = False
        self.__page_registered = False
        """Whether a client has registered with this session, which sets the page's
        environment fields once."""
        self.__rejected_fields: dict[int, set[str]] = {}
        """Names of the fields to send back to the client, by control ID."""
        self.__rejected_fields_timer: Optional[asyncio.TimerHandle] = None
        """The pending send of :attr:`__rejected_fields`, if any."""

        session_id = self.__id
        weakref.finalize(
            self,
            lambda: logger.info("Session was garbage collected: %s", session_id),
        )

    @property
    def components_mode(self) -> bool:
        """
        Whether this session's app uses the declarative components API.

        Set by `Page.render`/`render_views` and read by
        :meth:`flet.context.auto_update_enabled`. Kept on the session so that
        multiple apps sharing one process do not interfere.
        """
        return self.__components_mode

    @components_mode.setter
    def components_mode(self, value: bool) -> None:
        self.__components_mode = value

    @property
    def connection(self) -> Connection:
        """
        Returns the current messaging connection for this session.

        Returns:
            Active `Connection` instance. It may be `None` after
                :meth:`disconnect` until a reconnect occurs.
        """
        return self.__conn

    @property
    def id(self):
        """
        Returns the unique session identifier.

        Returns:
            Randomly generated session ID string.
        """
        return self.__id

    @property
    def expires_at(self) -> Optional[datetime]:
        """
        Returns the UTC expiration timestamp for a disconnected session.

        Returns:
            Expiration time in UTC, or `None` when the session is currently connected.
        """
        return self.__expires_at

    @property
    def index(self):
        """
        Returns the live control index for this session.

        Returns:
            Weak mapping of control IDs to mounted :class:`~flet.BaseControl` instances.
        """
        return self.__index

    @property
    def page(self):
        """
        Returns the root :class:`~flet.Page` associated with this session.
        """
        return self.__page

    @property
    def pubsub_client(self) -> PubSubClient:
        """
        Returns the session-scoped pub/sub client.

        Returns:
            `PubSubClient` bound to this session ID.
        """
        return self.__pubsub_client

    @property
    def store(self) -> SessionStore:
        """
        Returns the key-value store associated with this session.

        Returns:
            `SessionStore` instance for session state persistence.
        """
        return self.__store

    def attach_connection(self, conn: Connection) -> None:
        """
        Attaches or re-attaches this session to an active connection.

        This method resets expiration state and flushes buffered outbound messages.

        Args:
            conn: Active connection to bind to this session.
        """
        logger.debug("Connect session: %s", self.id)
        _context_page.set(self.__page)
        with self.__updates_lock:
            self.__conn = conn
            self.__expires_at = None
        for message in self.__send_buffer:
            self.__send_message(message)
        self.__send_buffer.clear()

    async def dispatch_connect_event(self) -> None:
        """
        Dispatches the page-level `connect` event for this session.
        """
        await self.__dispatch_page_event("connect")

    async def connect(self, conn: Connection) -> None:
        """
        Attaches or re-attaches this session to an active connection and then
        dispatches the page-level `connect` event.

        Args:
            conn: Active connection to bind to this session.
        """
        self.attach_connection(conn)
        await self.dispatch_connect_event()

    async def disconnect(self, session_timeout_seconds: int) -> None:
        """
        Marks the session disconnected and schedules its expiration window.

        The current connection is disposed, `expires_at` is set to now plus
        `session_timeout_seconds`, and the page-level `disconnect` event is dispatched.

        Args:
            session_timeout_seconds: Grace period before the disconnected session is
                considered expired.
        """
        logger.debug("Disconnect session: %s", self.id)
        with self.__updates_lock:
            self.__expires_at = datetime.now(timezone.utc) + timedelta(
                seconds=session_timeout_seconds
            )
            conn, self.__conn = self.__conn, None
            discarded = self.__take_pending()
        del discarded
        self.__send_buffer.clear()
        self.__updates_ready.clear()
        self.__fail_connection_bound_calls()
        if conn:
            conn.dispose()
        await self.__dispatch_page_event("disconnect")

    def close(self):
        """
        Closes the session and stops background scheduling work.

        This method marks the session as closed, cancels the updates scheduler,
        unsubscribes pub/sub handlers, resolves pending invoke-method calls with
        a closure error, and dispatches the page-level `close` event.
        """
        logger.debug("Closing expired session: %s", self.id)
        with self.__updates_lock:
            self.__closed = True
            discarded = self.__take_pending()
        del discarded
        self.__updates_ready.set()
        if self.__updates_task and not self.__updates_task.done():
            self.__updates_task.cancel()
        self.__pubsub_client.unsubscribe_all()
        self.__fail_connection_bound_calls()
        self.__cancel_method_calls()
        asyncio.create_task(self.__dispatch_page_event("close"))

    def patch_control(
        self,
        control: BaseControl,
        prev_control: Optional[BaseControl] = None,
        parent: Any = None,
        path: Optional[list[Any]] = None,
        frozen: bool = False,
    ):
        """
        Computes and sends a patch for a control subtree.

        The patch is calculated from `prev_control` to `control`, sent to the client,
        and then applied to the local session index by unmounting removed controls and
        mounting added controls.

        Every added control is indexed before any of them runs `did_mount()`, so the
        index includes all additions in the submitted patch even if a callback raises.

        A control on the page that fails validation is left out of the patch with its
        children, and its changes stay pending until it's valid. Its error is raised
        once, after the rest was sent.

        If the patch can't be sent, the changes stay pending too, so the next update
        sends them.

        The effects that components schedule while the patch is computed are queued
        only once it's sent, and dropped with it otherwise.

        Args:
            control: Current control state to patch from.
            prev_control: Previous control snapshot. If `None`, `control` is used.
            parent: Parent control context used by patch generation.
            path: Tree path used by patch generation.
            frozen: Whether object diff should treat controls as frozen.

        Raises:
            ValueError: If a control fails validation. Nothing was sent if it's one
                that this update adds or a component rendered.
        """
        self.__patch([(control, prev_control or control, parent, path, frozen)])

    def patch_controls(self, controls: Sequence[BaseControl]):
        """
        Computes and sends the patches of several controls as one update.

        Works like :meth:`patch_control` for each of them, but every patch is
        computed before any is sent, and the session index is updated for all of
        them at once. A control that moves from one of them to another is then
        handled like a move within one: if the control it leaves or joins is held
        back or fails validation, the patch with the other half of the move waits
        for it too.

        Args:
            controls: The controls to update.

        Raises:
            ValueError: If a control fails validation. The other controls were sent.
        """
        self.__patch([(control, control, None, None, False) for control in controls])

    def __patch(self, targets: list[tuple[Any, Any, Any, Any, bool]]):
        """
        Computes, sends and commits the patches of one update.

        Args:
            targets: `(control, prev_control, parent, path, frozen)` of each patch.

        Raises:
            ValueError: If a control fails validation.
        """
        errors: list[ValueError] = []
        prepared: list[tuple[Any, Any, Any, ObjectPatch, list, list]] = []
        failed: list[tuple[set[int], set[int]]] = []
        effects: dict[int, list[tuple[Any, Any, Any]]] = {}
        try:
            for control, prev_control, parent, path, frozen in targets:
                try:
                    with self.__collecting_effects() as collected:
                        patch, added, removed = ObjectPatch.from_diff(
                            prev_control,
                            control,
                            control_cls=BaseControl,
                            parent=parent,
                            path=path,
                            frozen=frozen,
                        )
                    effects[id(patch)] = collected
                except ValueError as ex:
                    errors.append(ex)
                    failed.append(
                        ObjectPatch.tree_ids(prev_control, control, BaseControl)
                    )
                    continue
                prepared.append((control, prev_control, parent, patch, added, removed))
        except BaseException:
            for *_, patch, _, _ in reversed(prepared):
                patch.undo.restore()
            raise

        left_out = self.__hold_back_moves(prepared, failed)

        sent = 0
        try:
            for control, _, parent, patch, _, removed in prepared:
                patch_logger.debug("\npatch removed_controls (%s):", len(removed))
                for c in removed:
                    patch_logger.debug("   %s", c)
                message = patch.to_message()
                if len(message) > 1:
                    self.__send_message(
                        Message(
                            MessageAction.PATCH_CONTROL,
                            PatchControlBody(
                                parent._i if parent else control._i, message
                            ),
                        )
                    )
                sent += 1
        except BaseException:
            for *_, patch, _, _ in reversed(prepared[sent:]):
                patch.undo.restore()
            for *_, patch, _, _ in prepared[:sent]:
                self.__queue_collected_effects(effects[id(patch)])
            self.__commit(
                prepared[:sent],
                unsent_removed_ids={
                    c._i for *_, removed in prepared[sent:] for c in removed
                },
            )
            raise
        for *_, patch, _, _ in prepared:
            self.__queue_collected_effects(effects[id(patch)])
        self.__commit(prepared)

        # Left for the next update if a callback above raised.
        held_back = [
            item
            for patch in [*(entry[3] for entry in prepared), *left_out]
            for item in patch.held_back
        ]
        held_back_error = self.__new_validation_error(held_back)
        if held_back_error is not None:
            errors.append(held_back_error)
        error = combine_errors(errors)
        if error is not None:
            try:
                raise error
            finally:
                del error, errors, held_back_error  # The traceback holds this frame.

    @staticmethod
    def __hold_back_moves(
        prepared: list[tuple[Any, Any, Any, ObjectPatch, list, list]],
        failed: list[tuple[set[int], set[int]]],
    ) -> list[ObjectPatch]:
        """
        Leaves out a patch that has half of a move whose other half isn't sent.

        The other half isn't sent when it's in a held-back control of another
        patch, in a target whose patch couldn't be built, or in a patch left out
        here. A patch that adds a control the client has in such a part, or removes
        a control that such a part holds now, would make the client hold the control
        twice or lose it. Such a patch is taken out of `prepared` and its changes
        stay pending, so the next update sends the move whole. As it isn't sent,
        it can hold back other patches in turn.

        A control that a patch both removes and adds moves within that patch, which
        :meth:`ObjectPatch.from_diff` checks.

        Args:
            prepared: `(control, prev_control, parent, patch, added, removed)` of
                each patch.
            failed: IDs of each target whose patch couldn't be built, as the client
                has them and as the target holds them now.

        Returns:
            The patches left out. Their held-back controls still failed validation,
                so their errors are raised with the others.
        """
        left_out: list[ObjectPatch] = []
        unsent: list[tuple[Optional[ObjectPatch], set[int], set[int]]] = [
            (None, client_ids, current_ids) for client_ids, current_ids in failed
        ]
        for *_, patch, _, _ in prepared:
            if patch.held_back_client_ids or patch.held_back_current_ids:
                unsent.append(
                    (patch, patch.held_back_client_ids, patch.held_back_current_ids)
                )
        changed = True
        while changed:
            changed = False
            for entry in list(prepared):
                control, prev_control, _, patch, added, removed = entry
                added_ids = {c._i for c in added}
                removed_ids = {c._i for c in removed}
                moved_in = added_ids - removed_ids
                moved_out = removed_ids - added_ids
                if any(
                    owner is not patch
                    and (moved_in & client_ids or moved_out & current_ids)
                    for owner, client_ids, current_ids in unsent
                ):
                    patch.undo.restore()
                    prepared.remove(entry)
                    left_out.append(patch)
                    unsent.append(
                        (
                            None,
                            *ObjectPatch.tree_ids(prev_control, control, BaseControl),
                        )
                    )
                    changed = True
        return left_out

    def __commit(
        self,
        prepared: list[tuple[Any, Any, Any, ObjectPatch, list, list]],
        unsent_removed_ids: Optional[set[int]] = None,
    ):
        """
        Updates the session index for sent patches, then runs lifecycle callbacks.

        The whole index is committed before the callbacks, so a control that one
        patch removes and another adds stays indexed and mounted, and a failed
        callback doesn't roll back what the client already has.

        When an update fails after sending only some of its patches, a control
        whose addition was sent while its removal wasn't is moving: it isn't
        mounted again, and no later update that sends a removal of it unindexes
        or unmounts it while it's still on the page. It stops moving once such
        an update finds it off the page, so a removal sent for a later move
        doesn't end the wait for the first one.

        Args:
            prepared: `(control, prev_control, parent, patch, added, removed)` of
                each sent patch.
            unsent_removed_ids: IDs of the controls that the update's unsent
                patches remove.
        """
        added_controls = [c for *_, added, _ in prepared for c in added]
        removed_controls = []
        removed_ids = set()
        for *_, removed in prepared:
            for c in removed:
                if c._i not in removed_ids:
                    removed_ids.add(c._i)
                    removed_controls.append(c)
        if unsent_removed_ids:
            self.__moves_in_flight.update(
                c._i for c in added_controls if c._i in unsent_removed_ids
            )
        if self.__moves_in_flight:
            in_flight = removed_ids & self.__moves_in_flight
            if in_flight:
                on_page = {
                    i
                    for i in in_flight
                    if self.__find_live_control(self.__page, i) is not None
                }
                self.__moves_in_flight.difference_update(in_flight - on_page)
                removed_controls = [c for c in removed_controls if c._i not in on_page]

        patch_logger.debug("\npatch added_controls: (%s)", len(added_controls))
        for ac in added_controls:
            patch_logger.debug("   %s", ac)

        added_ids = {added_control._i for added_control in added_controls}
        for removed_control in removed_controls:
            if removed_control._i not in added_ids:
                self.__index.pop(removed_control._i, None)
        for added_control in added_controls:
            self.__index[added_control._i] = added_control

        for removed_control in removed_controls:
            if removed_control._i not in added_ids:
                removed_control.will_unmount()

        removed_ids.update(unsent_removed_ids or ())
        for added_control in added_controls:
            if added_control._i not in removed_ids:
                added_control.did_mount()

    @staticmethod
    def __new_validation_error(
        held_back: list[tuple[BaseControl, ValueError]],
    ) -> Optional[ValueError]:
        """
        Returns the error to raise for the controls an update left out, and empties
        the list.

        A control that stays invalid is left out of every update, but its error is
        raised only once, so that the code updating the rest of the page keeps
        running.

        Args:
            held_back: The controls left out, each with its error.

        Returns:
            The error not raised before, one that lists them all if there are
                several, or `None`.
        """
        errors = []
        for control, error in held_back:
            signature = (type(error), str(error))
            if control._reported_error == signature:
                logger.debug("%s is still invalid, not updated: %s", control, error)
                continue
            object.__setattr__(control, "_reported_error", signature)
            errors.append(error)
        held_back.clear()
        return combine_errors(errors)

    def apply_patch(self, control_id: int, patch: dict[str, Any]):
        """
        Applies a partial property patch received from the client to a control in the
        session index.

        Only fields marked with :attr:`flet.ClientPolicy.WRITABLE` receive updates, and
        only when the widget could change them in its current state. If the state blocks
        an update to a marked field, the client receives its current value.

        Args:
            control_id: Target control ID.
            patch: Property/value mapping to apply.
        """
        if control := self.__index.get(control_id):
            self.__apply_client_patch(control, patch, warn=True)

    def apply_page_patch(self, patch: dict[str, Any]):
        """
        Applies the page state a client sends when it registers: the fields marked
        with :attr:`flet.ClientPolicy.WRITABLE` on `Page`, and `window`.

        The fields describing the client's environment, such as `web` and `platform`,
        are applied only the first time a client registers with this session. The rest
        of `patch` is ignored.

        Args:
            patch: Property/value mapping to apply to the page.
        """
        writable = self.__page._client_writable | _PAGE_REGISTRATION_FIELDS
        if not self.__page_registered:
            self.__page_registered = True
            writable |= _PAGE_ENVIRONMENT_FIELDS
        self.__apply_client_patch(self.__page, patch, writable)

    def __apply_client_patch(
        self,
        control: BaseControl,
        patch: Any,
        writable: frozenset[str] | None = None,
        warn: bool = False,
        staged: list[tuple[BaseControl, dict[str, Any]]] | None = None,
    ) -> None:
        """
        Applies the part of a client's patch that the client is allowed to change.

        A field holding a control is patched by that control's own rules, in place. A
        value can't replace the control. A field marked with
        :attr:`flet.ClientPolicy.CLOSE_ONLY`, such as `open` of a dialog, only accepts
        `False`. Values that fail the validation rules of the control, or of a control
        holding it, aren't kept. A client report of a whole value preserves pending
        property assignments and set changes until the next update. For example,
        a window event can report the old state before the client receives a
        request to maximize the window.

        The client receives the current value of each field whose value is rejected.

        Args:
            control: The control to patch.
            patch: Property/value mapping sent by the client.
            writable: Names of the fields the client may change.
            warn: Whether to report a field of the control that isn't in `writable`.
            staged: For a nested control, receives the control and the previous values
                of the fields it accepted, so that the control holding it can restore
                them if its own rules reject the patch.
        """
        if not isinstance(patch, dict):
            return

        if writable is None:
            writable = control._client_writable
        allowed = {}
        rejected = []
        for name, value in patch.items():
            if name not in writable:
                if warn:
                    _warn_ignored_field(control, name)
            elif _rendering_blocks_input(control, name) or (
                name in control._client_close_only and value is not False
            ):
                logger.debug("Ignored a client's value of %s.%s", control, name)
                rejected.append(name)
            else:
                allowed[name] = value

        validated = allowed and has_rules(type(control))
        before = {
            name: getattr(control, name)
            for name in (allowed if validated or staged is not None else ())
            if not isinstance(getattr(control, name, None), BaseControl)
        }
        failing_before = failing_rules(control) if validated else set()
        # Values each nested control accepted, which this control's rules can undo.
        nested: list[tuple[BaseControl, dict[str, Any]]] = []
        patch_dataclass(
            control,
            allowed,
            patch_control=lambda child, child_patch: self.__apply_client_patch(
                child, child_patch, staged=nested
            ),
            keep_pending=True,
        )
        if validated and failing_rules(control) - failing_before:
            # A rule can relate fields, so every value of the patch goes back,
            # including those of nested controls.
            logger.debug("Ignored invalid client values of %s", control)
            restore_fields(control, before)
            rejected.extend(before)
            for child, child_before in reversed(nested):
                restore_fields(child, child_before)
                self.__schedule_field_values(child, list(child_before))
        elif staged is not None:
            staged.append((control, before))
            staged.extend(nested)

        if rejected:
            self.__schedule_field_values(control, rejected)

    def __schedule_field_values(self, control: BaseControl, names: list[str]) -> None:
        """
        Schedules sending the current values of a control's fields to the client.

        Values rejected in quick succession are sent once, at most once per
        `_REJECTED_VALUES_INTERVAL`.

        Args:
            control: The control the fields belong to.
            names: Names of the fields to send.
        """
        self.__rejected_fields.setdefault(control._i, set()).update(names)
        if self.__rejected_fields_timer is not None:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self.__send_rejected_fields()
        else:
            self.__rejected_fields_timer = loop.call_later(
                _REJECTED_VALUES_INTERVAL, self.__send_rejected_fields
            )

    def __send_rejected_fields(self) -> None:
        """
        Sends the current values of the scheduled fields to the client.

        The client applies a value before sending it, so the widget shows a rejected
        value until it gets this one, and a later write of the same value in Python
        wouldn't produce a patch.
        """
        self.__rejected_fields_timer = None
        rejected, self.__rejected_fields = self.__rejected_fields, {}
        for control_id, names in rejected.items():
            if control := self.__index.get(control_id):
                self.__send_field_values(control, names)

    def __send_field_values(self, control: BaseControl, names: set[str]) -> None:
        """
        Sends the current values of a control's fields to the client.

        The diff snapshots of list and dict fields take the values too, so that the next
        update doesn't apply a pending change to them a second time.

        Args:
            control: The control the fields belong to.
            names: Names of the fields to send.
        """
        operations = []
        for name in names:
            value = getattr(control, name)
            operations.append([Operation.Replace, 0, name, value])
            refresh_client_snapshot(control, name, value)
        self.__send_message(
            Message(
                MessageAction.PATCH_CONTROL,
                PatchControlBody(control._i, [[0], *operations]),
            )
        )

    def set_field_values(self, control: BaseControl, values: dict[str, Any]) -> None:
        """
        Sets fields of a control and sends them to the client, without a diff.

        Unlike assigning the fields, this also works for a control frozen by a
        component, and sends values that Python already has.

        Args:
            control: The control to change. If a re-render replaced it, the instance
                that took its place is changed too.
            values: Field names and their new values.
        """
        patch_dataclass(control, values)
        live = self.__index.get(control._i)
        if live is None:
            return
        if live is not control:
            patch_dataclass(live, values)
        self.__send_field_values(live, set(values))

    def get_page_patch(self):
        """
        Generates a serialized patch payload for the root page.

        During patch generation, newly discovered controls are indexed and mounted.

        Returns:
            Serialized page patch payload suitable for register-client responses.
        """
        patch, added_controls, _, _, _ = self.__get_update_control_patch(
            self.__page, prev_control=None
        )

        for added_control in added_controls:
            self.__index[added_control._i] = added_control
            added_control.did_mount()

        # patch format:
        # [[<tree_index>], <operation_1>, <operation_2>, ...]
        # <operation> := [<type>, <tree_node_index>, <property|index>, <value>]
        return patch[1][3]  # [1] - 1st operation -> [3] - Page

    def __is_mounted_control(self, control: BaseControl) -> bool:
        try:
            return control.page is self.__page
        except RuntimeError:
            return False

    def __find_live_control(
        self,
        value: Any,
        control_id: int,
        parent: Optional[BaseControl] = None,
        visited: Optional[set[int]] = None,
    ) -> Optional[BaseControl]:
        if value is None:
            return None

        if visited is None:
            visited = set()

        value_id = id(value)
        if value_id in visited:
            return None

        current_parent = parent
        if isinstance(value, BaseControl):
            visited.add(value_id)
            if parent is not None and parent is not value:
                value._parent = weakref.ref(parent)
            if value._i == control_id:
                return value
            current_parent = value
        elif dataclasses.is_dataclass(value) or isinstance(value, (list, tuple, dict)):
            visited.add(value_id)

        if dataclasses.is_dataclass(value):
            for field in dataclasses.fields(value):
                if field.metadata.get("skip", False) or field.name == "_parent":
                    continue
                found = self.__find_live_control(
                    getattr(value, field.name, None),
                    control_id,
                    current_parent,
                    visited,
                )
                if found is not None:
                    return found
        elif isinstance(value, dict):
            for item in value.values():
                found = self.__find_live_control(
                    item, control_id, current_parent, visited
                )
                if found is not None:
                    return found
        elif isinstance(value, (list, tuple)):
            for item in value:
                found = self.__find_live_control(
                    item, control_id, current_parent, visited
                )
                if found is not None:
                    return found

        return None

    def __resolve_event_control(self, control_id: int) -> Optional[BaseControl]:
        control = self.__index.get(control_id)
        if control is not None and self.__is_mounted_control(control):
            return control

        live_control = self.__find_live_control(self.__page, control_id)
        if live_control is not None:
            if control is not None and control is not live_control:
                logger.debug(
                    "Recovered stale control %s -> %s for event dispatch",
                    control,
                    live_control,
                )
            self.__index[control_id] = live_control
            return live_control

        if control is not None:
            # The control was removed from the page after the client queued
            # the event (e.g. a size_change from a widget that was just torn
            # down). There is no page to run the handler against, so drop it
            # rather than failing with "Control must be added to the page
            # first".
            logger.debug(
                "Dropping event for detached control %s (%s)", control, control_id
            )
        return None

    # optimizations:
    # - disable auto-update
    # - auto-update to skip already updated items
    # - add-only list
    # - disable mount/unmount

    def dispatch_event(
        self,
        control_id: int,
        event_name: str,
        event_data: Any,
    ) -> Awaitable[None]:
        """
        Dispatches an event received from the client to a control by ID.

        A client can send anything, so an event only Python code triggers is ignored,
        and so is an event a real client can't send in the control's current state.

        The event is checked when this is called, so in the order the client's messages
        arrive, even if a patch received after it is applied before its handler runs.
        The handler runs when the returned awaitable is awaited.

        Args:
            control_id: Target control ID.
            event_name: Event name without the `on_` prefix.
            event_data: Raw event payload.

        Returns:
            An awaitable that runs the handler, if the event is accepted.
        """
        control = self.__admit_event(control_id, event_name, event_data)
        return self.__run_event(control, event_name, event_data)

    def __admit_event(
        self, control_id: int, event_name: Any, event_data: Any
    ) -> Optional[BaseControl]:
        """Returns the control a client's event is for, or `None` if it's ignored."""
        control = self.__resolve_event_control(control_id)
        if not control:
            logger.debug("Control with ID %s not found.", control_id)
            return None

        if (
            not isinstance(event_name, str)
            or event_name in control._server_events
            or _rendering_blocks_input(control, event_name, event=True)
        ):
            logger.debug("Ignored client event %s of %s", event_name, control)
            return None
        return control

    async def __run_event(
        self, control: Optional[BaseControl], event_name: str, event_data: Any
    ) -> None:
        """
        Runs the handler of an event accepted by `__admit_event` on the control that has
        its ID now, as a re-render can replace the instance. The event is dropped if no
        control with that ID is on the page anymore.
        """
        if control is None:
            return
        control = self.__resolve_event_control(control._i)
        if control is None:
            return
        # Bind the page context to THIS session for the duration of the event.
        # Event dispatch runs in a fresh task whose context var may otherwise
        # carry another session's page (e.g. when a host app embeds a FletApp),
        # which would make context-derived state such as auto-update mode
        # resolve against the wrong session.
        _context_page.set(self.__page)
        await self.__trigger_event(control, event_name, event_data)

    async def __dispatch_page_event(self, event_name: str):
        """
        Dispatches a page-level event that this session originates.

        Args:
            event_name: Event name without the `on_` prefix.
        """
        _context_page.set(self.__page)
        await self.__trigger_event(self.__page, event_name, None)

    async def __trigger_event(
        self, control: BaseControl, event_name: str, event_data: Any
    ):
        """
        Runs a control's event handler and reports an error it raises to the client.

        Args:
            control: Target control.
            event_name: Event name without the `on_` prefix.
            event_data: Raw event payload.
        """
        try:
            await control._trigger_event(event_name, event_data)
        except Exception as e:
            logger.error(
                "Unhandled error in 'on_%s' handler", event_name, exc_info=True
            )
            self.error(f"{e}\n{traceback.format_exc()}")

    async def invoke_method(
        self,
        control_id: int,
        method_name: str,
        args: Any,
        timeout: Optional[float] = None,
        *,
        connection_bound: bool = False,
    ):
        """
        Invokes a client-side control method and waits for the response.

        Args:
            control_id: Target control ID.
            method_name: Method name to invoke on the client.
            args: Method arguments payload.
            timeout: Optional timeout in seconds.
            connection_bound: End the call when its client disconnects.

        Returns:
            Result returned by the client-side method invocation.

        Raises:
            TimeoutError: If no invoke-method response is received before timeout.
            FletPageDisconnectedException: If a connection-bound call loses its client
                or starts after disconnection.
            RuntimeError: If the client reports an invocation error, or the
                session is closed before or while waiting for the response.
            asyncio.CancelledError: If the calling task is cancelled while
                waiting; a response that arrives afterwards is dropped.
        """
        if connection_bound and (self.__closed or self.__conn is None):
            raise FletPageDisconnectedException("The client disconnected.")
        if self.__closed:
            raise RuntimeError("Session closed")

        call_id = random_string(10)

        # register callback
        loop = asyncio.get_running_loop()
        fut = loop.create_future()
        self.__method_calls[call_id] = fut
        if connection_bound:
            self.__connection_bound_calls.add(fut)
        timeout_handle: Optional[asyncio.TimerHandle] = None

        def expire():
            if not fut.done():
                fut.set_exception(
                    TimeoutError(
                        f"Timeout waiting for invokeMethod {method_name}({args}) call"
                    )
                )

        try:
            # call method
            self.__send_message(
                Message(
                    MessageAction.INVOKE_METHOD,
                    InvokeMethodRequestBody(
                        control_id=control_id,
                        call_id=call_id,
                        name=method_name,
                        args=args,
                    ),
                )
            )

            # The response, the timeout and session close all complete the
            # same future, so whichever comes first wins. The future is
            # awaited directly (not via `asyncio.wait_for()` or
            # `asyncio.wait()`) so that cancelling the calling task always
            # raises CancelledError, even if the future completes in the same
            # event-loop turn.
            if timeout is not None:
                timeout_handle = loop.call_later(timeout, expire)
            return await fut
        finally:
            if timeout_handle is not None:
                timeout_handle.cancel()
            if connection_bound:
                self.__connection_bound_calls.discard(fut)
            self.__method_calls.pop(call_id, None)
            if not fut.cancel() and not fut.cancelled():
                # Done but not consumed (cancelled or failed caller): mark an
                # error as retrieved so it isn't logged as never retrieved.
                fut.exception()

    def handle_invoke_method_results(
        self, control_id: int, call_id: str, result: Any, error: Optional[str]
    ):
        """
        Stores and signals completion of a pending invoke-method request.

        Args:
            control_id: Control ID included in the response.
            call_id: Invoke-method call ID.
            result: Returned result payload.
            error: Optional error message returned by the client.

        The result goes to the waiting call (matched by `call_id`) even if
        the control has been removed from the page in the meantime - e.g. an
        embedded app replaced while its `wait_idle()` was pending. It's a
        legitimate answer to a legitimate call; raising here instead killed
        the connection's receive loop and froze the whole app. A result
        nobody is waiting for is dropped.
        """
        fut = self.__method_calls.pop(call_id, None)
        if fut is None or fut.done():
            logger.debug(
                "Dropping invoke method result for call %s (control %s): "
                "nobody is waiting for it.",
                call_id,
                control_id,
            )
            return
        if control_id not in self.__index:
            logger.debug(
                "Invoke method result for call %s arrived after control %s "
                "was removed; delivering it anyway.",
                call_id,
                control_id,
            )
        if error:
            fut.set_exception(RuntimeError(error))
        else:
            fut.set_result(result)

    def __fail_connection_bound_calls(self):
        for fut in self.__connection_bound_calls:
            if not fut.done():
                fut.set_exception(
                    FletPageDisconnectedException("The client disconnected.")
                )
        self.__connection_bound_calls.clear()

    def __cancel_method_calls(self):
        """
        Resolves all pending invoke-method waits with a session-closed error.
        """
        method_calls = list(self.__method_calls.values())
        self.__method_calls.clear()
        for fut in method_calls:
            if not fut.done():
                fut.set_exception(RuntimeError("Session closed"))

    async def after_event(self, control: BaseControl | None):
        """
        Runs post-event housekeeping operations.

        This currently performs optional auto-update behavior and unregisters
        unreferenced page services.

        Args:
            control: Control that handled the event, or `None` for the page.
        """
        await self._auto_update_if_needed(control)
        context.reset_update_called()

        # unregister unreferenced services
        self.page._services.unregister_services()

    async def _auto_update_if_needed(self, control: BaseControl | None):
        """Send pending changes if the current handler relies on auto-update."""
        if context.auto_update_enabled() and not context.was_update_called():
            await self.__auto_update(self.__mounted_control(control))

    def __mounted_control(self, control: BaseControl | None) -> BaseControl:
        """
        Returns the mounted instance of `control` or of its nearest mounted ancestor.

        A handler can unmount the control that raised its event, as dismissing a
        dialog removes the dialog from the page. Auto-update then starts from the
        closest ancestor still on the page, or from the page itself.

        Args:
            control: Control that handled the event, or `None` for the page.

        Returns:
            The control auto-update starts from.
        """
        while control is not None:
            if (mounted := self.__index.get(control._i)) is not None:
                return mounted
            control = control.parent
        return self.__page

    async def __auto_update(self, control: BaseControl | None):
        """
        Performs auto-update on the nearest eligible isolated ancestor.

        Traverses parent controls until it finds an isolated control that is not
        frozen and an active connection exists, then calls `update()` on that control.

        Args:
            control: Starting control for parent traversal.
        """
        while control:
            if (
                control.is_isolated()
                and not hasattr(control, "_frozen")
                and self.__conn
            ):
                control.update()
                break
            control = control.parent

    def error(self, message: str):
        """
        Sends a session-crashed message to the connected client.

        Args:
            message: Error message to report.
        """
        self.__send_message(
            Message(MessageAction.SESSION_CRASHED, SessionCrashedBody(message))
        )

    def __send_message(self, message: Message):
        """
        Sends a message immediately or buffers it until reconnection.

        Args:
            message: Outbound client message.
        """
        if self.__conn:
            self.__conn.send_message(message)
        elif self.__expires_at is not None:
            # Session is disconnected and waiting for eviction/reconnect.
            # Drop incremental traffic to avoid unbounded buffering.
            return
        else:
            self.__send_buffer.append(message)

    def __get_update_control_patch(
        self,
        control: BaseControl,
        prev_control: Optional[BaseControl],
        parent: Any = None,
        path: Optional[list[Any]] = None,
        frozen: bool = False,
    ):
        """
        Computes a serialized object patch and control mount/unmount deltas.

        Args:
            control: Current control state.
            prev_control: Previous control state.
            parent: Parent control context for diff generation.
            path: Tree path for nested patch generation.
            frozen: Whether diff generation should treat controls as frozen.

        Returns:
            Tuple of
                `(patch_message, added_controls, removed_controls, held_back, undo)`,
                where `held_back` are the controls left out of the patch because
                they failed validation, each with its error, and `undo` the
                :class:`~flet.controls.object_patch.TrackingUndo` to restore if the
                patch can't be sent.
        """
        # start_time = datetime.now()

        # calculate patch
        patch, added_controls, removed_controls = ObjectPatch.from_diff(
            prev_control,
            control,
            control_cls=BaseControl,
            parent=parent,
            path=path,
            frozen=frozen,
        )

        # end_time = datetime.now()
        # elapsed_time = end_time - start_time
        # print(
        #     "Time spent calculating patch: "
        #     f"{elapsed_time.total_seconds() * 1000:.3f} ms"
        # )

        # print("\n\npatch:", patch)

        return (
            patch.to_message(),
            added_controls,
            removed_controls,
            patch.held_back,
            patch.undo,
        )

    def schedule_update(self, control: BaseControl):
        """
        Queues a control for update by the background scheduler.

        Safe to call from any thread, e.g. when state changes in a
        :meth:`flet.Page.run_thread` worker.

        Args:
            control: Control to update.
        """
        logger.debug("Schedule_update(%s)", control)
        self.__enqueue(update=control)

    def schedule_effect(self, hook: "EffectHook", is_cleanup: bool):
        """
        Queues an effect hook setup/cleanup operation for scheduler execution.

        Safe to call from any thread.

        Args:
            hook: Effect hook to process.
            is_cleanup: `True` to run cleanup, `False` to run setup.
        """
        logger.debug("Schedule_effect(%s, %s)", hook, is_cleanup)
        # Keep the hook alive until cleanup and capture this render's setup.
        self.__queue_effect(hook, None if is_cleanup else hook.setup, hook.deps)

    def __queue_effect(
        self,
        hook: "EffectHook",
        setup: Callable[[], Any | Awaitable[Any]] | None,
        deps: Optional[list[Any]],
    ):
        """
        Queues an effect setup, or cleanup if `setup` is `None`, or holds it with
        the patch being computed.

        A queued setup's `deps` become the hook's `prev_deps`, which the next
        render compares its dependencies with, so a render whose effects are
        dropped with its patch doesn't count.

        Args:
            hook: Effect hook to process.
            setup: The setup to run, or `None` to run the cleanup.
            deps: The dependencies the setup was scheduled with.
        """
        collected = _collected_effects.get()
        if collected is not None:
            collected.append((hook, setup, deps))
            return
        if setup is not None:
            hook.prev_deps = deps
        self.__enqueue(effect=(hook, setup))

    @contextlib.contextmanager
    def __collecting_effects(self):
        """
        Holds the effects scheduled inside the block, such as by components that
        render while a patch is computed, in the list it yields.
        """
        collected: list[tuple[Any, Any, Any]] = []
        token = _collected_effects.set(collected)
        try:
            yield collected
        finally:
            _collected_effects.reset(token)

    def __queue_collected_effects(self, collected: list[tuple[Any, Any, Any]]):
        """
        Queues the effects held with a patch that was sent.

        Args:
            collected: `(hook, setup, deps)` of each effect, in scheduling order.
        """
        for hook, setup, deps in collected:
            self.__queue_effect(hook, setup, deps)

    def start_updates_scheduler(self):
        """
        Starts the deferred updates/effects scheduler task if not already running.

        Work queued on the event loop also starts it, so calling this is only
        needed to start it before anything is queued.
        """
        if self.__updates_task and not self.__updates_task.done():
            return
        logger.debug("Starting updates scheduler: %s", self.id)
        self.__updates_task = asyncio.create_task(self.__updates_scheduler())

    def __accepting_work(self) -> bool:
        """
        Whether the session takes new updates and effects: it's neither closed nor
        disconnected. Worker threads call it under the queue lock.
        """
        return not self.__closed and self.__expires_at is None

    def __event_loop(self) -> Optional[asyncio.AbstractEventLoop]:
        """
        The connection's event loop, called under the queue lock. `None` if the
        session is disconnected or its connection has no loop.
        """
        try:
            return self.__conn.loop if self.__conn else None
        except RuntimeError:
            return None

    def __enqueue(
        self,
        update: Optional[BaseControl] = None,
        effect: Optional[
            tuple["EffectHook", Callable[[], Any | Awaitable[Any]] | None]
        ] = None,
    ):
        """
        Queues a control to update or an effect operation if the session accepts
        work, then wakes the scheduler.

        On the event loop it wakes the scheduler right away, unless it's already
        woken. A worker thread posts the wakeup to the loop instead, unless another
        worker's wakeup is still on its way: that one drains this work too.
        """
        running = running_loop()
        with self.__updates_lock:
            if not self.__accepting_work():
                return
            loop = self.__event_loop()
            from_worker = loop is not None and running is not loop
            if from_worker and loop.is_closed():
                return  # A worker outlived the app's event loop.
            if effect is None:
                self.__pending_updates.add(update)
            else:
                self.__pending_effects.append(effect)
            if from_worker:
                if self.__wakeup_pending:
                    return
                self.__wakeup_pending = True
        if not from_worker:
            if not self.__updates_ready.is_set():
                self.__wake_scheduler()
            return
        # RuntimeError: the loop closed after the check above.
        with contextlib.suppress(RuntimeError):
            loop.call_soon_threadsafe(self.__on_posted_wakeup)

    def __on_posted_wakeup(self):
        """Runs on the event loop the wakeup a worker thread posted."""
        with self.__updates_lock:
            self.__wakeup_pending = False
        self.__wake_scheduler()

    def __wake_scheduler(self):
        """
        Wakes the scheduler, starting it if needed, unless the session no longer
        accepts work. Runs on the event loop.

        Without a running loop, as in synchronous tests, only the wakeup is
        recorded and the scheduler drains the queues once it starts.
        """
        if not self.__accepting_work():
            return
        if running_loop() is not None:
            self.start_updates_scheduler()
        self.__updates_ready.set()

    def __take_pending(self) -> tuple[set, list]:
        """
        Empties the queues, called under the queue lock, and returns what they held.

        The caller drops the result after releasing the lock: releasing the last
        reference to a control or hook can run a finalizer that queues work, which
        takes the lock again.
        """
        pending = (self.__pending_updates, self.__pending_effects)
        self.__pending_updates = set()
        self.__pending_effects = []
        return pending

    async def __updates_scheduler(self):
        """
        Background loop that drains queued updates and effect operations.

        The scheduler waits for work signals, updates pending controls, then executes
        pending effect hook setup/cleanup callbacks. An error in an update or effect
        doesn't stop the others. It's reported to the client via :meth:`error`, except
        the error of a control that fails validation, which is only logged: the
        update sent the rest of its changes, or none so that the next one sends them
        all, so the app keeps working and the error screen mustn't cover it. A
        `ValueError` raised by the app's own code, such as a component's render, is
        reported.
        """
        # The task copies the context of whoever started it, often an event
        # handler. Its updates must not count as that handler's `.update()`.
        context.reset_auto_update()
        try:
            while not self.__closed:
                await self.__updates_ready.wait()
                self.__updates_ready.clear()

                # Process pending updates
                with self.__updates_lock:
                    pending_updates = self.__pending_updates
                    self.__pending_updates = set()

                for control in pending_updates:
                    try:
                        control.update()
                    except Exception as ex:
                        if is_control_validation_error(ex):
                            logger.error("A control failed validation", exc_info=True)
                        else:
                            logger.error("Unhandled error in an update", exc_info=True)
                            self.error(f"{ex}\n{traceback.format_exc()}")

                # Process pending effects
                with self.__updates_lock:
                    pending_effects = self.__pending_effects
                    self.__pending_effects = []

                for hook, setup in pending_effects:
                    if hook:
                        self.__run_effect(hook, setup)
        except asyncio.CancelledError:
            pass

    def __run_effect(
        self, hook: "EffectHook", setup: Callable[[], Any | Awaitable[Any]] | None
    ):
        """
        Runs an effect's `setup`, the setup function it was scheduled with, or its
        cleanups when `setup` is `None`. Queues it while the effect's previous
        cleanups are still finishing.

        Cleanups run only if a setup ran since the last ones, and always before the
        next setup, even when that setup was scheduled without them. A setup that
        runs after its component unmounted is cleaned up right away. A
        `CancelledError` the effect raises itself means it was cancelled, which
        isn't an error: running an effect never awaits, so it can't come from the
        scheduler being cancelled. Other errors are reported.
        """
        try:
            if hook.running_cleanup():
                hook._queued.append(setup)
                return
            hook.cancel_setup()
            if hook._active and (setup is None or hook.has_cleanup()):
                hook._active = False
                self.__run_effect_cleanups(hook, hook.take_cleanups())
                if hook.running_cleanup() and setup is not None:
                    hook._queued.append(setup)
                    return
            if setup is not None:
                hook._active = True
                res = setup()
                if is_coroutine_result(res):
                    # An `async` setup, or a plain function that returns a
                    # coroutine (`lambda: load(item_id)` with an `async` `load`):
                    # either way it runs as the effect's task.
                    # ensure_future also schedules awaitable generators.
                    hook._setup_task = asyncio.ensure_future(res)
                else:
                    hook._returned_cleanup = res if callable(res) else None
                if not hook.is_live():
                    hook.cancel_setup()
                    hook._active = False
                    self.__run_effect_cleanups(hook, hook.take_cleanups())
        except asyncio.CancelledError:
            pass
        except Exception as ex:
            self.__report_effect_error(ex)

    def __run_effect_cleanups(
        self,
        hook: "EffectHook",
        cleanups: list[Callable[[], Any | Awaitable[Any]]],
    ):
        """
        Runs an effect's cleanups in order.

        Non-`async` cleanups run right away, up to the first `async` one. That one
        and the rest are finished in a task. Until it finishes, the effect's next
        setups and cleanups wait. Then they run right away, before anything
        scheduled later, unless the session has closed or disconnected.
        """
        started = None
        for i, cleanup in enumerate(cleanups):
            if inspect.iscoroutinefunction(cleanup):
                break
            started = self.__call_effect_cleanup(cleanup)
            if started is not None:
                i += 1
                break
        else:
            return
        task = asyncio.create_task(self.__finish_effect_cleanups(cleanups[i:], started))
        hook._cleanup_task = task
        self.__effect_cleanup_tasks.add(task)

        def done(task: asyncio.Task):
            self.__effect_cleanup_tasks.discard(task)
            hook._cleanup_task = None
            queued = hook.take_queued()
            if not self.__accepting_work():
                return
            for setup in queued:
                self.__run_effect(hook, setup)

        task.add_done_callback(done)

    def __call_effect_cleanup(
        self, cleanup: Callable[[], Any | Awaitable[Any]]
    ) -> Awaitable[Any] | None:
        """
        Calls a cleanup and returns what it returned if that is awaitable.

        A cleanup that raises is reported; one that raises `CancelledError` was
        cancelled, which isn't an error.
        """
        try:
            res = cleanup()
            return res if inspect.isawaitable(res) else None
        except asyncio.CancelledError:
            return None
        except Exception as ex:
            self.__report_effect_error(ex)
            return None

    async def __finish_effect_cleanups(
        self,
        cleanups: list[Callable[[], Any | Awaitable[Any]]],
        started: Awaitable[Any] | None,
    ):
        """
        Finishes an effect's cleanups in order: awaits `started`, then calls and
        awaits each of `cleanups`.

        One that raises is reported, and one that raises or is cancelled doesn't
        keep the others from running. If this task itself is cancelled, the
        cleanups not reached are skipped. Telling that apart from a cleanup
        cancelled on its own needs `Task.cancelling()`, so on Python 3.10 they
        still run.
        """
        pending = [started] if started is not None else []
        for item in pending + cleanups:
            try:
                res = item if inspect.isawaitable(item) else item()
                if inspect.isawaitable(res):
                    await res
            except asyncio.CancelledError:
                task = asyncio.current_task()
                if task is not None and getattr(task, "cancelling", lambda: 0)():
                    raise
            except Exception as ex:
                self.__report_effect_error(ex)

    def __report_effect_error(self, ex: Exception):
        """Reports an exception raised by an effect setup or cleanup."""
        tb = "".join(traceback.format_exception(type(ex), ex, ex.__traceback__))
        self.error(f"Exception in effect: {ex}\n{tb}")
