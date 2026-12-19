import asyncio
import inspect
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Annotated, Any, Optional

from flet.controls.base_control import BaseControl, ClientPolicy, control
from flet.controls.context import _context_page, context
from flet.controls.control_event import (
    ControlEvent,
    ControlEventHandler,
    Event,
    EventHandler,
)
from flet.controls.exceptions import FletPageDisconnectedException, HostRequestRefused
from flet.controls.layout_control import LayoutControl
from flet.controls.padding import PaddingValue
from flet.controls.types import Brightness
from flet.messaging.protocol import MsgpackEncodeError
from flet.utils.object_model import get_param_count

if TYPE_CHECKING:
    from flet.messaging.connection import Connection
    from flet.messaging.session import Session

__all__ = [
    "FletApp",
    "FletAppGuestRequestEvent",
    "FletAppOutputEvent",
    "FletAppWindowEvent",
    "HostRequest",
]

logger = logging.getLogger("flet")
_MAX_GUEST_REQUESTS = 16


@dataclass
class FletAppOutputEvent(Event["FletApp"]):
    """One stdout/stderr line from the embedded Pyodide app."""

    text: str
    """The line of text. Pyodide line-buffers stdout/stderr by default,
    so each event is typically one `print(...)` worth of output (with
    its trailing newline)."""

    is_stderr: bool = False
    """True for stderr writes; False for stdout."""


@dataclass
class FletAppWindowEvent(Event["FletApp"]):
    """The embedded app asked its window to do something."""

    action: str
    """Either a `Window` method name (`close`, `maximize`, `minimize`,
    `center`, `destroy`, ...) or `"set"` when the app wrote window properties
    directly."""

    # Not `data`: that name is already the base Event's payload, and shadowing
    # it with a default reorders the base's own non-default fields.
    args: dict[str, Any] = field(default_factory=dict, metadata={"data_field": "data"})
    """Method arguments, or the properties written when `action` is `"set"`."""


@dataclass
class FletAppGuestRequestEvent(Event["FletApp"]):
    """
    The embedded app asked its host to do something, with
    :meth:`flet.Page.request_host`.

    `control` is the [`FletApp`][flet.FletApp] that runs the app that asked.
    """

    request: str
    """The request's name, for example `"fletbase.oauth"`. Names are chosen by
    the embedded app; by convention `package.action`."""

    args: Optional[dict[str, Any]] = None
    """The request's arguments. They come from the embedded app: treat them as
    untrusted input."""

    request_id: int = field(default=0, repr=False)
    """Identifies the request between the host and the embedded app."""


class HostRequest(Enum):
    """
    Special answers of a [`FletApp.on_guest_request`][flet.FletApp.on_guest_request]
    handler.
    """

    UNHANDLED = "unhandled"
    """The host doesn't handle this request: the embedded app's
    :meth:`flet.Page.request_host` raises
    :class:`~flet.HostRequestError` with `kind` `"unhandled"`."""


@control("FletApp")
class FletApp(LayoutControl):
    """
    Renders another Flet app in the current app, similar to HTML IFrame, but for Flet.
    """

    url: Optional[str] = None
    """
    Flet app URL, e.g. `http://localhost:8550` or `flet.sock`.
    """

    args: Optional[dict[str, Any]] = None
    """
    Optional dictionary of arguments to pass to the Flet app.
    """

    route: Annotated[Optional[str], ClientPolicy.WRITABLE] = None
    """
    The embedded app's current route.

    Two-way: setting it navigates the embedded app, and when the embedded app
    navigates itself this property is updated to match and
    [`on_route_change`][(c).] fires. Leave it `None` to let the embedded app
    own its own routing.

    Note:
        The embedded app routes locally - it never touches the browser address
        bar or the platform's deep links, both of which belong to the host app.
    """

    title: Annotated[Optional[str], ClientPolicy.WRITABLE] = None
    """
    The embedded app's `page.title`.

    Written by the client whenever the embedded app sets its title, together
    with [`on_title_change`][(c).]. A guest's title belongs to whatever window
    its host draws around it - it does not touch the real OS window, because
    the window service is suppressed for embedded apps.
    """

    window_state: Optional[dict[str, Any]] = None
    """
    The simulated window the embedded app should believe it lives in.

    Keys are [`Window`][flet.Window] property names - `width`, `height`,
    `top`, `left`, `maximized`, `minimized`, `full_screen`, `focused`. What
    you set here is what the embedded app reads back from `page.window`, and
    changing it raises the matching `page.window.on_event` inside the app
    (`resize`, `maximize`, `focus`, ...) exactly as a real window would.

    An embedded app never drives the real OS window, so without this its
    `page.window` is inert.
    """

    media_padding: Optional[PaddingValue] = None
    """
    Overrides the safe-area insets the embedded app sees.

    The embedded app normally inherits the host window's `MediaQuery`, so on a
    desktop window its insets are zero regardless of what the app is being
    previewed as. Setting this makes the embedded app lay out as though it had
    those insets: `page.media.padding` reports them, and
    [`SafeArea`][flet.SafeArea] avoids them.

    Intended for previewing a phone layout inside a desktop window - a device
    frame in a designer, say - where the chrome drawn around the app is not
    something the platform knows about.
    """

    platform_brightness: Optional[Brightness] = None
    """
    Overrides the system light/dark appearance the embedded app sees.

    By default the embedded app follows the host's platform brightness. Set
    this to preview it as though its device were in light or dark mode: an app
    whose [`theme_mode`][flet.Page.theme_mode] is `SYSTEM` switches to its dark
    or light theme, [`page.platform_brightness`][flet.Page.platform_brightness]
    reports the value, and
    [`on_platform_brightness_change`][flet.Page.on_platform_brightness_change]
    fires when it changes. An app that forces `LIGHT` or `DARK` keeps it, as
    on a real device.

    `None` follows the host.
    """

    assets_dir: Optional[str] = None
    """
    Base location for assets referenced by the embedded app. On web this
    is a URL prefix joined with relative `src` values (e.g. on
    `Image`/`Lottie`/`Markdown`); on desktop it is a filesystem path.
    """

    force_pyodide: bool = False
    """
    Whether to force the use of Pyodide.
    """

    storage_prefix: Optional[str] = None
    """
    Prefix for the embedded app's [`SharedPreferences`][flet.SharedPreferences]
    keys and [`FileStorage`][flet.FileStorage] folder.

    The embedded app runs in the host's process (on web, the host's browser
    origin), so without a prefix the two would share one store, and see and
    overwrite each other's keys. The prefix is applied on the client; the app
    itself uses plain key names. On web its Python can read the effective
    prefix from the `FLET_APP_STORAGE_PREFIX` environment variable.

    - `None` (default): the embedded app is isolated under a prefix derived
      from its [`url`][(c).] (or [`assets_dir`][(c).] when `url` is empty),
      `fletapp.<hash>.`. Its data is kept for as long as that location stays
      the same.
    - A string such as `"app.42."`: use that prefix. Set this when the
      embedded app's URL changes between runs (a cache-busting query, say)
      but its saved data should stay, or to give each embedded app a
      readable namespace. End it with a separator so `"app.1."` and
      `"app.12."` don't overlap.
    - `""`: share the host's keys and files. Only for an embedded app you trust as
      much as the host.

    The prefix nests under the host's own: if the host app itself runs under
    `"app.1."`, an embedded app with `"preview."` stores keys under
    `"app.1.preview."`, so it can never reach outside its host's space.
    """

    isolated: bool = False
    """
    Whether to run the embedded app's Python isolated from the host's page.

    On web, `isolated=True` runs the Pyodide worker in a sandboxed frame
    with an opaque origin. This prevents access to the host page's IndexedDB,
    Cache Storage and private file system. The worker creates `blob:` URLs
    under its own origin. Nested apps inherit isolation. A page can also
    isolate its top-level app with
    `window.flet.isolated = true`.

    The host can cache approved runtime and package downloads. These requests
    omit credentials and reject redirects. Other requests go directly from
    the worker and follow browser CORS and cross-site cookie rules. Eligible
    cookies can accompany a direct request that includes credentials.

    With a self-hosted runtime (`--no-cdn`), serve `pyodide/*.mjs` with
    CORS headers that allow the worker to import them. This setting only
    applies to Python running in the browser.
    """

    file_storage_quota: Optional[int] = None
    """
    Most bytes the embedded app may keep in
    [`FileStorage`][flet.FileStorage]: a write that would go past it fails.

    `None` (default) allows 50 MB. The limit covers only the embedded app's
    own folder. An app sharing its host's folder also inherits the host's
    limit when it is lower.
    """

    shared_preferences_quota: Optional[int] = None
    """
    Most bytes the embedded app's
    [`SharedPreferences`][flet.SharedPreferences] keys and values may take: a
    `set()` that would go past it fails.

    `None` (default) allows 1 MB. On web the host and every embedded app share
    the browser's `localStorage` for the page's origin, about 5 MB in all, so
    this keeps an embedded app from filling it and breaking the host's own
    writes. Keys under a nested prefix also count toward each enclosing
    host quota.
    """

    reconnect_interval_ms: Optional[int] = None
    """
    Delay, in milliseconds, between reconnection attempts.
    """

    reconnect_timeout_ms: Optional[int] = None
    """
    Total time to try reconnecting.
    """

    boot_screen_name: Optional[str] = None
    """
    Name of the boot screen to show while the embedded app starts up.

    When `None`, the built-in `"flet"` boot screen is used. Custom boot screens
    are provided by extensions; see the
    [boot screen docs](https://flet.dev/docs/publish/#boot-screen).
    """

    boot_screen_options: Optional[dict[str, Any]] = None
    """
    Options for the boot screen, passed through to the boot screen widget.

    For the built-in `"flet"` screen these include `spinner_size`,
    `startup_message`, `bgcolor_light`/`bgcolor_dark`, etc. See the
    [boot screen docs](https://flet.dev/docs/publish/#boot-screen).
    """

    app_error_message: Optional[str] = None
    """
    Template message to display when the app fails to load.
    Use `{message}` placeholder to include the error message
    and `{details}` to include error details.
    """

    on_error: Optional[ControlEventHandler["FletApp"]] = None
    """
    Called when a connection or any unhandled error occurs.
    """

    on_title_change: Optional[ControlEventHandler["FletApp"]] = None
    """
    Called when the embedded app sets `page.title`. The event `data` is the new
    title, which is also written back to [`title`][(c).].
    """

    on_window_event: Optional[EventHandler[FletAppWindowEvent]] = None
    """
    Called when the embedded app asks its window to do something - a method
    call like `page.window.close()`, or a property write like
    `page.window.maximized = True`.

    A request, not a command: nothing happens unless the host acts on it, which
    is how a host that does not simulate, say, minimizing simply ignores it.
    """

    on_route_change: Optional[ControlEventHandler["FletApp"]] = None
    """
    Called when the embedded app navigates itself. The event `data` is the new
    route, which is also written back to [`route`][(c).].

    Does not fire for navigation the host itself caused by setting
    [`route`][(c).].
    """

    on_connect: Optional[ControlEventHandler["FletApp"]] = None
    """
    Fires when the client allocates an in-process `dart_bridge` channel for this
    embedded app (`url="dartbridge://"`). The event `data` is the Dart native
    port the host must serve with a `FletDartBridgeServer` so the embedded app
    connects over it instead of a socket.

    Advanced / embedder use — hosts that run another Flet program in-process
    (e.g. a gallery or preview) start their server on this port in the handler.
    """

    on_python_output: Optional[EventHandler[FletAppOutputEvent]] = None
    """
    Fires once per stdout/stderr write inside the embedded Pyodide app.
    Pyodide line-buffers by default, so each event is typically one
    `print(...)` call. Only fires for embedded FletApps with
    `force_pyodide=True`; root-level Pyodide pages have nowhere to
    bubble the event.
    """

    on_guest_request: Optional[EventHandler[FletAppGuestRequestEvent]] = None
    """
    Called when the embedded app asks its host to do something, with
    :meth:`flet.Page.request_host`.

    The handler's return value is the reply, which the embedded app gets back
    from `request_host()`. It can be anything Flet can send: `None`, numbers,
    strings, bytes, lists and dicts of them. The handler may be async and may
    take as long as it needs, for example while the user signs in. Each
    `FletApp` can handle up to 16 requests at once. If the guest times out,
    its handler can finish normally and occupies a slot until it finishes.
    Additional requests while all slots are in use fail with `"failed"`.

    - Return [`HostRequest.UNHANDLED`][flet.HostRequest.UNHANDLED] for a
      request this host doesn't handle.
    - Raise :class:`~flet.HostRequestRefused` to decline it, for example when
      the user said no.
    - Any other exception fails the request; the embedded app gets its message,
      never the traceback.

    While this is not set, every request of the embedded app fails with
    `"unhandled"`, without reaching the host. Nothing is allowed by default:
    decide on each request by its name, and treat its `args` as untrusted
    input. Never let them choose what the host acts on.

    Example:
        ```python
        async def on_request(e: ft.FletAppGuestRequestEvent):
            if e.request != "share":
                return ft.HostRequest.UNHANDLED
            if not await confirm(f"Share {e.args.get('title')!r}?"):
                raise ft.HostRequestRefused("The user said no.")
            return {"shared": True}

        ft.FletApp(url=..., on_guest_request=on_request)
        ```
    """

    _guest_request_slots: asyncio.BoundedSemaphore = field(
        default_factory=lambda: asyncio.BoundedSemaphore(_MAX_GUEST_REQUESTS),
        init=False,
        repr=False,
        compare=False,
        metadata={"skip": True},
    )

    def _migrate_state(self, other: BaseControl):
        super()._migrate_state(other)
        if isinstance(other, FletApp):
            self._guest_request_slots = other._guest_request_slots

    async def _trigger_event(
        self, event_name: str, event_data: Any, e: Optional[ControlEvent] = None
    ):
        if event_name != "guest_request" or not isinstance(event_data, dict):
            return await super()._trigger_event(event_name, event_data, e)
        event = FletAppGuestRequestEvent(
            control=self,
            name=event_name,
            request=str(event_data.get("request") or ""),
            args=event_data.get("args"),
            request_id=int(event_data.get("request_id") or 0),
        )
        page = self.page
        try:
            handle_event = self.before_event(event)
        except (Exception, asyncio.CancelledError) as ex:
            await self._send_guest_reply(event.request_id, _guest_request_exception(ex))
            return
        if handle_event is not None and not handle_event:
            await self._send_guest_reply(event.request_id, _unhandled_request(event))
            return
        # A handler waiting for user input must leave dispatch free for other events.
        session = page.session
        page.run_task(self._answer_guest_request, event, session, session.connection)

    async def _answer_guest_request(
        self, e: FletAppGuestRequestEvent, session: "Session", connection: "Connection"
    ):
        """Runs `on_guest_request` for request `e` and sends its reply."""
        if session.connection is not connection:
            return
        # No waiters: a retry must not queue more work behind long-lived handlers.
        if self._guest_request_slots.locked():
            reply = _guest_request_error(
                "failed", "The host is handling too many requests."
            )
        else:
            async with self._guest_request_slots:
                reply = await self._run_guest_request_handler(e, session)
        # A re-render may have replaced this Python object while keeping its
        # client control ID. Send through the instance that owns the ID now.
        current = session.index.get(self._i)
        if isinstance(current, FletApp) and session.connection is connection:
            await current._send_guest_reply(e.request_id, reply)

    async def _run_guest_request_handler(
        self, e: FletAppGuestRequestEvent, session: "Session"
    ) -> dict[str, Any]:
        handler = self.on_guest_request
        _context_page.set(session.page)
        context.reset_auto_update()
        try:
            try:
                result = HostRequest.UNHANDLED
                if callable(handler):
                    result = handler() if get_param_count(handler) == 0 else handler(e)
                    if inspect.isawaitable(result):
                        result = await result
            finally:
                await session.after_event(self)
            if result is HostRequest.UNHANDLED:
                return _unhandled_request(e)
            return {"result": result}
        except (Exception, asyncio.CancelledError) as ex:
            return _guest_request_exception(ex)

    async def _send_guest_reply(self, request_id: int, reply: dict[str, Any]):
        async def send(payload):
            await self.page.session.invoke_method(
                self._i,
                "reply_guest_request",
                {"request_id": request_id, **payload},
                connection_bound=True,
            )

        try:
            try:
                await send(reply)
            except (MsgpackEncodeError, TypeError, ValueError, OverflowError):
                await send(
                    _guest_request_error(
                        "failed", "The host app's answer can't be sent to the app."
                    )
                )
        except (FletPageDisconnectedException, RuntimeError):
            # Removed, or the session closed, while answering.
            logger.debug("FletApp: no one to answer guest request %s", request_id)

    async def wait_idle(
        self, idle_ms: int = 300, timeout_ms: int = 30000
    ) -> dict[str, Any]:
        """
        Waits until the embedded app has rendered its UI and gone quiet.

        Useful for a host that needs to know when the embedded app is ready,
        e.g. before taking a screenshot of it or reading its output after a
        restart.

        Args:
            idle_ms: How long, in milliseconds, the embedded app must send no
                UI updates after its first one to count as idle.
            timeout_ms: Give up after this many milliseconds.

        Returns:
            A dict with `status` and `error`. `status` is `"idle"` once the
                app sent at least one UI update, then none for `idle_ms`, and
                that update is on screen; `"error"` if the app failed to start
                or crashed (`error` holds the message; `on_error` fires as
                well); `"timeout"` if it didn't settle within `timeout_ms`, for
                example an app that updates continuously. A new call supersedes
                a pending one, which returns `"timeout"`.
        """
        return await self._invoke_method(
            "wait_idle",
            arguments={"idle_ms": idle_ms, "timeout_ms": timeout_ms},
            timeout=timeout_ms / 1000 + 5,
        )

    async def describe(self, max_items: int = 100) -> dict[str, Any]:
        """
        Lists the controls the embedded app shows right now.

        For a host that lets someone (for example an AI agent) see and use the
        embedded app without a screenshot. Use :meth:`act` to tap and type.

        Only controls a person can see or use are listed: text, inputs, and
        controls with event handlers, a `key` or a tooltip. Layout controls
        (`Row`, `Column`, `Container` without events) are left out, and so is
        anything off screen or behind an opaque route: `scrollables` says
        where there's more to scroll to.

        Args:
            max_items: The most controls to return.

        Returns:
            A dict with `status` (`"ok"` or `"error"`), `width` and `height`
                (the embedded page's size in logical pixels), `controls` and
                `truncated`. Each control has `id`, `type`, `key`, `text` (its
                label or the first `Text` in it), `value` (a field's text or a
                checkbox's state; never a password), `tooltip`, `disabled`,
                `events` (its `on_*` handlers, without the prefix), `rect`
                (`[x, y, width, height]` of its visible part, in the embedded
                page's logical pixels), `covered` (something such as a dialog is
                on top of its centre) and `layer` (`"dialog"` for dialogs, sheets
                and snack bars). Keys without a value are left out. Text drawn by
                a control without a `Text` control of its own, such as a
                navigation bar's labels, is listed with `type` `"label"` and `in`,
                the id of the control around it. `scrollables` lists the
                scrolling areas with more content than they show: the control
                that scrolls (`id`, `type`, `key`), `axis` (`"vertical"` or
                `"horizontal"`), its visible `rect`, and the logical pixels of
                content `before` (above or left of) and `after` (below or right
                of) what it shows, and `covered` when something such as a modal
                dialog is on top of it. A lazy list's extents are estimates.
        """
        return await self._invoke_method("describe", arguments={"max_items": max_items})

    async def act(
        self,
        steps: list[dict[str, Any]],
        pointer: str = "touch",
        idle_ms: int = 500,
        timeout_ms: int = 5000,
    ) -> dict[str, Any]:
        """
        Taps and types in the embedded app, like a person would.

        Each step is a dict with an `action`:

        - `{"action": "tap", "target": ...}`, and `"long_press"` the same way.
        - `{"action": "enter_text", "target": ..., "text": "Ada"}` replaces a
          text field's text (its `on_change` fires). With `"submit": True`
          the field is then submitted, as when pressing Enter.
        - `{"action": "tap_at", "x": 120, "y": 300}` taps a point, in the
          embedded page's logical pixels. For games and drawing.
        - `{"action": "scroll", "dy": 400}` scrolls the largest scrolling area
          that scrolls vertically, so a positive `dy` shows what's below (`dx`
          for horizontal ones, positive shows what's to the right). Add a
          `"target"` to scroll that control, or the one around it. The result
          has `scrolled` (the pixels it moved, less at an end), `before` and
          `after` (content left to see).
        - `{"action": "scroll", "to": {"text": "Item 80"}}` scrolls until the
          target is in the middle of its scrolling area. A lazy list builds
          only what's near the screen, so the list (or `"target"`) is paged
          through until the target is built, with exactly that text if any
          control has it; if it never is, the list is left where it was and
          the step fails with `not_found`. The paging sends no `on_scroll`
          events: the app gets one scroll, to where the target is.
          A scrolling area under something else, such as a modal dialog,
          fails the step as `covered`, as a tap would.
        - `{"action": "drag", "target": ..., "dx": 200, "dy": 0}` presses on
          the target's centre (or `"x"`, `"y"`), moves the pointer by `dx`,
          `dy` over 300 ms and lifts it after a pause, so nothing flings. For
          sliders, swipes and reordering; Flutter lists don't scroll by mouse
          drag, so use `scroll` to scroll.
        - `{"action": "wait", "ms": 500}`.

        A target picks a control the way :meth:`describe`
        reports it: `{"key": "email"}`, `{"text": "Save"}` (exact, then
        case-insensitive containing), `{"tooltip": "Delete"}`,
        `{"type": "Checkbox"}` or `{"id": 42}`, with an optional `"index"`
        among the matches. Dialogs come first, so with one open,
        `{"text": "OK"}` is its button.

        A disabled or covered target fails the step. Coordinate taps also fail
        if the host covers the point. Read-only fields reject text entry.
        After the first step, a missing target can appear in a later frame
        while the embedded app processes the preceding action. Steps stop
        at the first failure.

        Args:
            steps: The steps, run in order.
            pointer: `"touch"` or `"mouse"`. Mouse also sends hover events.
            idle_ms: After the last step, wait until the app sent no UI
                update for this long, so the result shows the app's reaction.
            timeout_ms: Maximum time to wait for each missing target after the
                first step, and separately for the final idle period, in
                milliseconds.

        Returns:
            A dict with `status` (`"idle"`, `"timeout"` or `"error"`, from
                the wait after the steps; `error` holds the message) and `steps`:
                one result per step that ran, with `action`, `status` (`"ok"`,
                `"not_found"`, `"covered"`, `"disabled"`, `"read_only"`,
                `"not_a_text_field"` or `"error"`), the `target` used, the tap
                `point` (and a drag's end, `to`) and, when nothing matched, a few
                `candidates`.
        """
        # A step can wait up to 10 seconds, or wait for a target and then
        # long-press it. Allow for every step before the separate idle wait.
        timeout_seconds = max(timeout_ms, 0) / 1000
        step_budget = max(10, timeout_seconds + 1)
        return await self._invoke_method(
            "act",
            arguments={
                "steps": steps,
                "pointer": pointer,
                "idle_ms": idle_ms,
                "timeout_ms": timeout_ms,
            },
            timeout=timeout_seconds + max(30, len(steps) * step_budget + 5),
        )


def _guest_request_error(kind: str, message: str) -> dict[str, Any]:
    return {"error": {"kind": kind, "message": message}}


def _unhandled_request(event: FletAppGuestRequestEvent) -> dict[str, Any]:
    return _guest_request_error(
        "unhandled", f"The host app doesn't handle {event.request!r}."
    )


def _guest_request_exception(ex: Exception | asyncio.CancelledError) -> dict[str, Any]:
    if isinstance(ex, asyncio.CancelledError):
        return _guest_request_error("failed", "The host request handler was cancelled.")
    if isinstance(ex, HostRequestRefused):
        return _guest_request_error("refused", str(ex))
    logger.error("Unhandled error in 'on_guest_request' handler", exc_info=True)
    return _guest_request_error("failed", str(ex) or "The host app failed to answer.")
