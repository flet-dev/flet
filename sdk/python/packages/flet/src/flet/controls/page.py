import asyncio
import contextlib
import inspect
import logging
import sys
import threading
import weakref
from collections.abc import Awaitable, Coroutine, Generator
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import InitVar, dataclass, field, fields, is_dataclass
from functools import partial
from typing import (
    TYPE_CHECKING,
    Annotated,
    Any,
    Callable,
    ClassVar,
    Optional,
    ParamSpec,
    TypeVar,
    Union,
    cast,
)
from urllib.parse import parse_qs, urlparse

from flet.components.public_utils import unwrap_component
from flet.controls.base_control import (
    BaseControl,
    ClientPolicy,
    control,
)
from flet.controls.base_page import BasePage
from flet.controls.context import _context_page, context
from flet.controls.control import Control
from flet.controls.control_event import (
    ControlEvent,
    ControlEventHandler,
    Event,
    EventHandler,
)
from flet.controls.core.view import View
from flet.controls.core.window import Window
from flet.controls.device_info import (
    AndroidDeviceInfo,
    DeviceInfo,
    IosDeviceInfo,
    LinuxDeviceInfo,
    MacOsDeviceInfo,
    WebDeviceInfo,
    WindowsDeviceInfo,
)
from flet.controls.exceptions import (
    FletPageDisconnectedException,
    FletUnsupportedPlatformException,
    HostRequestError,
)
from flet.controls.keyboard_key import KeyboardKey, PhysicalKeyboardKey
from flet.controls.multi_view import MultiView
from flet.controls.package_info import PackageInfo
from flet.controls.query_string import QueryString
from flet.controls.ref import Ref
from flet.controls.services.service import Service
from flet.controls.services.url_launcher import UrlLauncher
from flet.controls.services.web_auth import WebAuth, WebAuthError
from flet.controls.types import (
    AppLifecycleState,
    Brightness,
    DeviceOrientation,
    Locale,
    PagePlatform,
    RouteUrlStrategy,
    Wrapper,
)
from flet.utils import is_pyodide
from flet.utils.from_dict import from_dict
from flet.utils.object_model import callable_name
from flet.utils.strings import random_string
from flet.utils.validation import combine_errors

if TYPE_CHECKING:
    from flet.auth.authorization import Authorization
    from flet.auth.oauth_provider import OAuthProvider
    from flet.messaging.session import Session
    from flet.pubsub.pubsub_client import PubSubClient


def _default_authorization_impl() -> "type[Authorization]":
    """Resolve the default `Authorization` implementation lazily.

    Deferring these imports keeps the auth subsystem out of the cold-start
    import graph for apps that never call `Page.login`.

    `AuthorizationService` is the implementation on every platform,
    including Pyodide: it builds the authorize URL with stdlib and does
    token/user HTTP through the browser there (`httpx`/`oauthlib` are
    excluded on Emscripten). Returning the abstract `Authorization` base
    on Pyodide crashed `login()` with `Authorization() takes no
    arguments`.
    """
    from flet.auth.authorization_service import AuthorizationService

    return AuthorizationService


logger = logging.getLogger("flet")

_SIGNED_IN_PAGE_HTML = (
    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>Signed in</title></head>"
    "<body style='font-family:system-ui,sans-serif;text-align:center;"
    "margin-top:20vh'><h1 style='font-size:1.4em'>You're signed in</h1>"
    "<p>You can close this window and return to the app.</p></body></html>"
)
"""The page a desktop browser shows once :meth:`flet.Page.login` has signed the user
in."""

_SIGN_IN_FAILED_PAGE_HTML = (
    "<!DOCTYPE html><html><head><meta charset='utf-8'>"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>Sign-in didn't finish</title></head>"
    "<body style='font-family:system-ui,sans-serif;text-align:center;"
    "margin-top:20vh'><h1 style='font-size:1.4em'>Sign-in didn't finish</h1>"
    "<p>Return to the app to see why.</p></body></html>"
)
"""The page a desktop browser shows when :meth:`flet.Page.login` couldn't sign the
user in."""


AT = TypeVar("AT", bound="Authorization")
InputT = ParamSpec("InputT")
RetT = TypeVar("RetT")


class TaskFuture(Future[RetT]):
    """
    The future of a task started with `Page.run_task()`.

    It is a `concurrent.futures.Future` that can also be awaited, from the page's
    event loop or any other one: `await` returns the task's value or raises its
    exception. Awaiting doesn't consume it: the outcome stays available through
    `result()` and `exception()`.

    Cancelling the coroutine that awaits it also cancels the task, as with an
    `asyncio.Task`; await `asyncio.shield()` of it to keep the task running.
    `result()` blocks, so call it on the page's event loop thread only once the
    task is done.

    An exception the task raises while nothing awaits the future is logged on
    the `flet` logger right away, even if the future is awaited later; await the
    future itself, before the task can fail, to handle the exception instead. An
    exception that an awaiter never gets, for example because the awaiter was
    cancelled as the task failed, is logged when the future is discarded.
    """

    _awaited: bool = False
    """Whether something awaits the future."""

    _handled: bool = False
    """Whether the outcome reached an awaiter, or the exception was logged."""

    _task_name: str = ""
    """Name of the coroutine function, for log messages."""

    def __await__(self) -> Generator[Any, None, RetT]:
        """Wait for the task to finish without blocking the event loop."""
        self._awaited = True
        return self.__wait().__await__()

    async def __wait(self) -> RetT:
        """Wait for the outcome, and record it as handled once it's delivered."""
        try:
            value = await asyncio.wrap_future(self)
        except asyncio.CancelledError:
            raise
        except BaseException:
            self._handled = True
            raise
        self._handled = True
        return value

    def _log_exception(self) -> None:
        """Log the task's exception, if any, on the `flet` logger."""
        if (exception := self.exception(0)) is not None:
            self._handled = True
            logger.error(
                "Unhandled error in run_task() task %s",
                self._task_name,
                exc_info=exception,
            )

    def __del__(self):
        if self._awaited and not self._handled and self.done() and not self.cancelled():
            # Logging may already be torn down at interpreter shutdown.
            with contextlib.suppress(Exception):
                self._log_exception()


@control("ServiceRegistry")
class ServiceRegistry(Service):
    """
    Internal container that hosts page-level service controls.

    Services register themselves through this registry so they can be mounted
    under :class:`~flet.Page` and synchronized with the frontend service
    bindings.
    """

    _services: list[Service] = field(default_factory=list)
    """
    Tracked service instances currently attached to this page.
    """

    _auto_register: ClassVar[bool] = False
    """
    Disabled so each registry belongs only to its own page. An embedded `FletApp`
    can construct a page while the host page is the current context; automatic
    registration would incorrectly add the new registry to the host's services.
    The client has no service binding for type "ServiceRegistry".
    """

    def __post_init__(self, ref: Optional[Ref[Any]]):
        super().__post_init__(ref)
        self._internals["uid"] = random_string(10)
        self._lock: threading.Lock = threading.Lock()

    def register_service(self, service: Service):
        """
        Registers a service in this registry and pushes an update.

        If the page hasn't been sent to the client yet, the service is only added
        to the registry and goes out with the page.

        If the update fails before sending, remove the service and restore the
        subtree's update tracking before re-raising. A failure after sending, such
        as a `did_mount()` exception, leaves the service registered so later patches
        account for the addition already sent.

        Args:
            service: Service instance to register.
        """
        with self._lock:
            logger.debug(
                f"Registering service {service._c}({service._i}) to registry {self._i}"
            )
            self._services.append(service)
            if self.parent is None:
                return
            restore = self.__snapshot_update_state()
            try:
                self._internal_update()
            except BaseException:
                if not self.__was_sent(service):
                    for i in range(len(self._services) - 1, -1, -1):
                        if self._services[i] is service:
                            del self._services[i]
                            break
                    restore()
                raise

    def __snapshot_update_state(self) -> Callable[[], None]:
        """Save diff bookkeeping without copying controls or application state.

        Both current fields and previous snapshots can contain controls: a child
        pending removal is only reachable through the previous snapshot. Restore
        missing attributes too, since configuring new children attaches parents
        and creates snapshots before serialization can fail.
        """
        attributes = (
            "_dirty",
            "__changes",
            "__prev_lists",
            "__prev_dicts",
            "__prev_classes",
            "_parent",
            "_initialized",
            "_frozen",
        )
        saved = []
        visited = set()

        def capture(value):
            if id(value) in visited:
                return
            visited.add(id(value))
            if is_dataclass(value) and not isinstance(value, type):
                state = {}
                for name in attributes:
                    if not hasattr(value, name):
                        continue
                    attr = getattr(value, name)
                    if isinstance(attr, dict):
                        attr = attr.copy()
                        if name in ("__prev_lists", "__prev_dicts"):
                            attr = {k: v.copy() for k, v in attr.items()}
                    state[name] = attr
                saved.append((value, state))
                for name in ("__prev_lists", "__prev_dicts", "__prev_classes"):
                    capture(state.get(name))
                for f in fields(value):
                    if not f.metadata.get("skip", False):
                        capture(getattr(value, f.name))
            elif isinstance(value, dict):
                for item in value.values():
                    capture(item)
            elif isinstance(value, (list, tuple)):
                for item in value:
                    capture(item)

        capture(self)

        def restore():
            for value, state in saved:
                for name in attributes:
                    if name in state:
                        object.__setattr__(value, name, state[name])
                    elif hasattr(value, name):
                        object.__delattr__(value, name)

        return restore

    def __was_sent(self, service: Service) -> bool:
        """
        Returns whether the patch adding `service` was sent to the client.

        The session indexes all additions after submitting the patch to the
        connection, before calling `did_mount()`. This remains true if another
        control's `did_mount()` raises; it does not confirm delivery to the client.
        """
        try:
            return self.page.session.index.get(service._i) is service
        except RuntimeError:
            return False

    def unregister_services(self):
        """
        Unregisters services that are no longer strongly referenced.

        This keeps the registry aligned with live Python references by removing
        service instances whose reference count indicates they are no longer in
        active use, then updating the control tree if removals happened.
        """
        with self._lock:
            original_len = len(self._services)
            min_refs = 3 if sys.version_info >= (3, 14) else 4
            self._services = [
                service
                for service in self._services
                if sys.getrefcount(service) > min_refs
            ]
            removed_count = original_len - len(self._services)
            if removed_count > 0:
                logger.debug("Removed %s services from the registry", removed_count)
                self._internal_update()


@dataclass
class RouteChangeEvent(Event["Page"]):
    """
    Event payload for :attr:`flet.Page.on_route_change`.
    """

    route: str
    """
    New route value after navigation state changed.
    """


@dataclass
class PlatformBrightnessChangeEvent(Event["Page"]):
    """
    Event payload for platform brightness changes.

    Delivered to
    :attr:`flet.Page.on_platform_brightness_change`.
    """

    brightness: Brightness
    """
    Current platform brightness mode.
    """


@dataclass
class LocaleChangeEvent(Event["Page"]):
    """
    Event payload describing a change in the host platform's locale preferences.

    See also:
    - :attr:`flet.Page.on_locale_change`: event called when locale preferences/settings
        of the host platform have changed.
    """

    locales: list[Locale]
    """
    The full, ordered list of locales reported by the host platform.

    The first item represents the highest-priority locale.
    """


@dataclass
class ViewPopEvent(Event["Page"]):
    """
    Event payload for view-pop navigation actions.

    Delivered to :attr:`flet.Page.on_view_pop` when the top view
    is being popped by system or app-bar back behavior.
    """

    route: str
    """
    Route of the view being popped.
    """

    view: Optional[View] = None
    """
    Matched :class:`~flet.View` instance for `route`, if found on the page.
    """


@dataclass
class ViewsPopUntilEvent(Event["Page"]):
    """
    Event payload delivered when :meth:`~flet.Page.pop_views_until` completes \
    navigation.

    Carries the result value back to the destination view.
    """

    route: str
    """
    Route of the destination view that remained on the stack.
    """

    result: Any = None
    """
    The result value passed from the caller of
    :meth:`~flet.Page.pop_views_until`.
    """

    view: Optional[View] = None
    """
    Matched :class:`~flet.View` instance for `route`, if found on the page.
    """


@dataclass
class KeyboardEvent(Event["Page"]):
    """
    Event payload for keyboard key-down notifications.

    Delivered to :attr:`flet.Page.on_keyboard_event`.
    """

    key: Union[KeyboardKey, str]
    """
    The pressed key, such as :attr:`~flet.KeyboardKey.A`,
    :attr:`~flet.KeyboardKey.ENTER` or :attr:`~flet.KeyboardKey.F5`.

    A key that has no :class:`~flet.KeyboardKey` member is a plain string,
    such as `"Ü"`.
    """

    shift: bool
    """
    Whether Shift was pressed when the key event was emitted.
    """

    ctrl: bool
    """
    Whether Control was pressed when the key event was emitted.
    """

    alt: bool
    """
    Whether Alt was pressed when the key event was emitted.
    """

    meta: bool
    """
    Whether Meta (Command/Windows) was pressed when the key event was emitted.
    """

    physical_key: Union[PhysicalKeyboardKey, int, None] = None
    """
    The position of the key that was pressed on the keyboard, such as
    :attr:`flet.PhysicalKeyboardKey.W`, whatever the active layout.

    A key that has no :class:`~flet.PhysicalKeyboardKey` member is its USB HID
    usage code. Older clients that omit the physical key leave this as `None`.
    """


@dataclass
class LoginEvent(Event["Page"]):
    """
    Event payload for OAuth login completion.

    Emitted to :attr:`flet.Page.on_login` for both successful and
    failed authorization attempts.
    """

    error: Optional[str]
    """
    Error code or message when login failed; empty/`None` on success.
    """

    error_description: Optional[str]
    """
    Provider-specific error details when login failed.
    """


@dataclass
class InvokeMethodResults:
    """
    Result envelope for a control invoke-method response.

    Stores the correlation identifier and either a serialized result payload or
    an error string.
    """

    method_id: str
    """
    Identifier of the invoke-method call this response belongs to.
    """

    result: Optional[str]
    """
    Serialized method result payload when the call succeeded.
    """

    error: Optional[str]
    """
    Error message when the invoke-method call failed.
    """


@dataclass
class AppLifecycleStateChangeEvent(Event["Page"]):
    """
    Event payload for app lifecycle transitions.

    Delivered to
    :attr:`flet.Page.on_app_lifecycle_state_change`.
    """

    state: AppLifecycleState
    """
    New application lifecycle state.
    """


@dataclass
class MultiViewAddEvent(Event["Page"]):
    """
    Event payload emitted when a new multi-view is created.

    Delivered to :attr:`flet.Page.on_multi_view_add`.
    """

    view_id: int
    """
    Unique identifier of the newly created view.
    """

    initial_data: Any
    """
    Optional initial payload provided when the view was opened.
    """


@dataclass
class MultiViewRemoveEvent(Event["Page"]):
    """
    Event payload emitted when a multi-view is removed.

    Delivered to :attr:`flet.Page.on_multi_view_remove`.
    """

    view_id: int
    """
    Unique identifier of the removed view.
    """


@control(
    "Page",
    isolated=True,
    post_init_args=2,
)
class Page(BasePage):
    """
    Page is a container for :class:`~flet.View` controls.

    A page instance and the root view are automatically created when a new
    user session started.
    """

    sess: InitVar["Session"]
    """
    The session that this page belongs to.
    """

    multi_views: list[MultiView] = field(default_factory=list)
    """
    The list of multi-views associated with this page.
    """

    window: Window = field(default_factory=lambda: Window())
    """
    Provides properties/methods/events to monitor and control the app's native OS \
    window.
    """

    route: Annotated[str, ClientPolicy.WRITABLE] = "/"
    """
    Gets current app route.

    In an app opened from a deep link, it starts as the link's path and query.

    Note:
        This property is read-only.
    """

    embedded: bool = False
    """
    Whether this app is running as a guest inside another Flet app, embedded
    with [`FletApp`][flet.FletApp].

    An embedded app does not own the real OS window: `page.window` is not
    applied, and `page.title` is reported to the host rather than renaming the
    window around it. Check this to skip anything that assumes the app owns its
    window.
    """

    web: bool = False
    """
    `True` if the application is running in the web browser.

    Note:
        This property is read-only.
    """

    pwa: bool = False
    """
    `True` if the application is running as Progressive Web App (PWA).

    Note:
        This property is read-only.
    """
    debug: bool = False
    """
    `True` if Flutter client of Flet app is running in debug mode.

    Note:
        This property is read-only.
    """

    wasm: bool = False
    """
    `True` if the application is running in WebAssembly (WASM) mode.

    Note:
        This property is read-only.
    """

    test: bool = False
    """
    `True` if the application is running with test mode.

    Note:
        This property is read-only.
    """

    multi_view: bool = False
    """
    `True` if the application is running with multi-view support.

    Note:
        This property is read-only.
    """

    pyodide: bool = False
    """
    `True` if the application is running in Pyodide (WebAssembly) mode.

    Note:
        This property is read-only.
    """

    platform_brightness: Annotated[Optional[Brightness], ClientPolicy.WRITABLE] = None
    """
    The current brightness mode of the host platform.

    Note:
        This property is read-only.
    """

    client_ip: Optional[str] = None
    """
    IP address of the connected user.

    Note:
        This property is web- and read-only only.
    """

    client_user_agent: Optional[str] = None
    """
    Browser details of the connected user.

    Note:
        This property is web- and read-only only.
    """

    platform: Optional[PagePlatform] = None
    """
    The operating system the application is running on.
    """

    fonts: Optional[dict[str, str]] = None
    """
    Defines the custom fonts to be used in the application.

    Value is a dictionary, in which:
    - Key: The font family name used for reference.
    - Value: The font source, either an absolute URL or a relative path to a
        local asset.

    Supported font file formats are `.ttf`, `.otf` and `.ttc` on every platform.
    `.woff2` fonts load on web, macOS and iOS only. Windows, Linux and Android
    ignore them, and text in that family uses the families in
    :attr:`flet.TextStyle.font_family_fallback`, or the platform's default font.

    Usage example [here](https://flet.dev/docs/cookbook/fonts#importing-fonts).
    """

    on_platform_brightness_change: Optional[
        EventHandler[PlatformBrightnessChangeEvent]
    ] = None
    """
    Called when brightness of app host platform has changed.
    """

    on_locale_change: Optional[EventHandler[LocaleChangeEvent]] = None
    """
    Called when the locale preferences/settings of the host platform have changed.

    For example, when the user updates device language
    settings or browser preferred languages.
    """

    on_app_lifecycle_state_change: Optional[
        EventHandler[AppLifecycleStateChangeEvent]
    ] = None
    """
    Called when app lifecycle state changes.
    """

    on_route_change: Optional[EventHandler[RouteChangeEvent]] = None
    """
    Called when page route changes either programmatically, by editing application \
    URL, using browser Back/Forward buttons, or when a deep link opens the running \
    app.
    """

    on_view_pop: Optional[EventHandler[ViewPopEvent]] = None
    """
    Called when the user clicks automatic "Back" button in :class:`~flet.AppBar` \
    control.
    """

    on_views_pop_until: Annotated[
        Optional[EventHandler[ViewsPopUntilEvent]], ClientPolicy.SERVER_ONLY_EVENT
    ] = None
    """
    Called when :meth:`pop_views_until` reaches the destination view.

    The event carries the result value passed by the caller.
    """

    on_keyboard_event: Optional[EventHandler[KeyboardEvent]] = None
    """
    Called when a keyboard key is pressed.
    """

    on_connect: Annotated[
        Optional[ControlEventHandler["Page"]], ClientPolicy.SERVER_ONLY_EVENT
    ] = None
    """
    Called when a web user (re-)connects to a page session.

    It is not triggered when an app page is first opened, but is triggered when
    the page is refreshed, or Flet web client has re-connected after computer
    was unlocked. This event could be used to detect when a web user becomes
    "online".
    """

    on_disconnect: Annotated[
        Optional[ControlEventHandler["Page"]],
        ClientPolicy.SERVER_ONLY_EVENT,
    ] = None
    """
    Called when a web user disconnects from a page session, i.e. closes browser \
    tab/window.
    """

    on_close: Annotated[
        Optional[ControlEventHandler["Page"]], ClientPolicy.SERVER_ONLY_EVENT
    ] = None
    """
    Called when a session has expired after configured amount of time (60 minutes by \
    default).
    """

    on_login: Annotated[
        Optional[EventHandler[LoginEvent]], ClientPolicy.SERVER_ONLY_EVENT
    ] = None
    """
    Called upon successful or failed OAuth authorization flow.

    See [Authentication](https://flet.dev/docs/cookbook/authentication#checking-authentication-results)
    guide for more information and examples.
    """  # noqa: E501

    on_logout: Annotated[
        Optional[ControlEventHandler["Page"]], ClientPolicy.SERVER_ONLY_EVENT
    ] = None
    """
    Called after `page.logout()` call.
    """

    on_error: Optional[ControlEventHandler["Page"]] = None
    """
    Called when unhandled exception occurs.
    """

    on_multi_view_add: Optional[EventHandler[MultiViewAddEvent]] = None
    """
    Called when a new multi-view is created.

    The event payload includes the new view's identifier and any initial data passed
    when opening the view.
    """

    on_multi_view_remove: Optional[EventHandler[MultiViewRemoveEvent]] = None
    """
    Called when a multi-view is removed.

    The event payload includes the identifier of the removed view.
    """
    _services: ServiceRegistry = field(default_factory=ServiceRegistry)

    def __post_init__(
        self,
        ref,
        sess: "Session",
    ) -> None:
        BasePage.__post_init__(self, ref)
        self._i = 1
        self.__session = weakref.ref(sess)
        self.__last_route = None
        self.__query: QueryString = QueryString(self)
        self.__authorization: Optional[Authorization] = None
        self.__reauth_after_logout: bool = False
        """Set by :meth:`flet.Page.logout`: the next interactive login must not
        silently reuse the IdP's browser SSO cookie, which Auth Tab and Custom Tabs
        share with Chrome."""
        self.__login_generation: int = 0
        """The current login's generation. Every interactive :meth:`flet.Page.login`
        captures its own :class:`flet.auth.Authorization` and generation, and its
        completion publishes only while that generation is current.
        :meth:`flet.Page.login` and :meth:`flet.Page.logout` advance it, and a new
        login cancels the pending one's wait or session."""
        self.__server_login_generation: Optional[int] = None
        """The generation of the login waiting for a server callback, which arrives
        through `_authorize_callback()` rather than a task."""
        self.__login_task: Optional[asyncio.Task] = None
        """The task waiting for the pending WebAuth login's callback."""
        self.__login_webauth_session: Optional[Any] = None
        """The pending WebAuth login's session, cancelled by a newer login or a
        logout."""
        self.__login_popup: Optional[WebAuth] = None
        """The WebAuth service opening a server-callback login's popup, whose
        "Continue to sign in" prompt may still be waiting on the user."""
        self.__background_tasks: set[asyncio.Task] = set()
        """Strong references to fire-and-forget tasks (session cancels,
        window-to-front): asyncio only weakly references tasks, so an untracked task
        can be garbage-collected mid-flight."""
        self.__app_visible = True
        """Whether the app or its window is visible, driven by
        :attr:`flet.Page.on_app_lifecycle_state_change`. Starts visible."""
        self.__app_visible_event = asyncio.Event()
        """Set while the app is visible and cleared while it's hidden. Producer loops
        (e.g. :meth:`flet.RawImage.render`) await :meth:`flet.Page.wait_until_visible`
        to park while the tab is in the background, instead of streaming frames a
        suspended client can only pile up."""
        self.__app_visible_event.set()

    def __track_background_task(self, coro) -> asyncio.Task:
        """Create a task and keep a strong reference to it until it ends."""
        task = asyncio.create_task(coro)
        self.__background_tasks.add(task)
        task.add_done_callback(self.__background_tasks.discard)
        return task

    def get_control(self, id: int) -> Optional[BaseControl]:
        """
        Get a control by its `id`.

        Example:
            ```python
            def main(page: ft.Page):
                x = ft.IconButton(ft.Icons.ADD)
                page.add(x)
                print(type(page.get_control(x._i)))
            ```
        """
        return self.session.index.get(id)

    def render(
        self,
        component: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ):
        """
        Render a component tree into controls of the root view.

        The rendered result replaces `page.views[0].controls`, then triggers
        initial page update and component update scheduler startup.

        Args:
            component: Component function to render.
            *args: Positional arguments passed to `component`.
            **kwargs: Keyword arguments passed to `component`.
        """

        from flet.components.component import Renderer

        logger.debug("Page.render()")
        self._notify = self.__notify
        self.views[0].controls = Renderer().render(component, *args, **kwargs)
        self.__render()

    def render_views(
        self,
        component: Callable[..., Any],
        *args: Any,
        **kwargs: Any,
    ):
        """
        Render a component tree as the full list of page views.

        The rendered result replaces `page.views`, then triggers initial page
        update and component update scheduler startup.

        Args:
            component: Component function to render.
            *args: Positional arguments passed to `component`.
            **kwargs: Keyword arguments passed to `component`.
        """

        from flet.components.component import Renderer

        logger.debug("Page.render_views()")
        self._notify = self.__notify
        self.views = Renderer().render(component, *args, **kwargs)
        self.__render()

    def __render(self):
        """
        Finalize component rendering setup.

        Performs initial page update, enables components mode, and starts
        batched updates scheduler for component-driven state changes.
        """

        self.update()
        context.enable_components_mode()
        self.session.start_updates_scheduler()

    def schedule_update(self):
        """
        Queue this page for a deferred batched update.
        """

        self.session.schedule_update(self)

    def update(self, *controls: Control) -> None:
        """
        Push pending state changes to the client.

        A control that fails validation isn't updated, and neither are its children,
        until its properties are valid again. The other changes are sent, then the
        error is raised, once for as long as the control stays invalid. If a control
        being added fails validation, nothing is sent until it's fixed or removed.

        Args:
            *controls: Specific controls to patch. When omitted, patches the
                whole page state.

        Raises:
            ValueError: If a control fails validation.
        """
        context.mark_update_called()
        self._send_update(*controls)

    def _send_update(self, *controls: BaseControl) -> None:
        """
        Sends pending changes like `update()`, without counting as an explicit
        `.update()` that turns auto-update off.

        Args:
            *controls: Specific controls to patch. When omitted, patches the
                whole page state.
        """
        if len(controls) == 0:
            self.__update(self)
        else:
            self.__update(*controls)

    def __notify(self, name: str, value: Any):
        """
        Schedule page update when reactive component state changes.

        Args:
            name: Changed value identifier.
            value: New value.
        """

        self.schedule_update()

    def __update(self, *controls: Control):
        """
        Send control patches for the provided controls.

        A control that fails validation doesn't stop the others from being sent:
        the errors are raised together at the end.

        Args:
            *controls: Controls whose updates should be sent to the client.

        Raises:
            ValueError: If a control fails validation.
        """
        errors = []
        for c in controls:
            try:
                self.session.patch_control(c)
            except ValueError as ex:
                errors.append(ex)
        error = combine_errors(errors)
        if error is not None:
            try:
                raise error
            finally:
                del error, errors  # The traceback holds this frame.

    def error(self, message: str) -> None:
        """
        Report an application error to the current session/client.

        Args:
            message: Error message to send.
        """

        self.session.error(message)

    def before_event(self, e: ControlEvent):
        if isinstance(e, RouteChangeEvent):
            if self.__last_route == e.route:
                return False
            self.__last_route = e.route

        elif isinstance(e, ViewPopEvent | ViewsPopUntilEvent):
            # From the top: a pop takes the top-most view with the route, and two
            # views on the stack may share one.
            e.view = None
            for v in reversed(unwrap_component(self.views)):
                v = unwrap_component(v)
                if v.route == e.route:
                    e.view = v
                    break

        elif isinstance(e, AppLifecycleStateChangeEvent):
            # `HIDE`/`PAUSE` are the only states where the client cannot
            # display frames (backgrounded tab, minimized/paused window).
            # `DETACH` unparks so loops don't hang on teardown.
            self.__set_app_visible(
                e.state not in (AppLifecycleState.HIDE, AppLifecycleState.PAUSE)
            )

        return super().before_event(e)

    def __set_app_visible(self, visible: bool) -> None:
        self.__app_visible = visible
        if visible:
            self.__app_visible_event.set()
        else:
            self.__app_visible_event.clear()

    @property
    def app_visible(self) -> bool:
        """
        Whether the app window (or browser tab) is currently visible.

        Driven by `on_app_lifecycle_state_change`: `False` while the
        state is `HIDE` or `PAUSE`, `True` otherwise. Distinct from the
        control-level `visible` property, which hides the page itself.
        """
        return self.__app_visible

    async def wait_until_visible(self) -> None:
        """
        Suspend until the app window (or browser tab) is visible.

        Returns immediately when already visible. While hidden, the client's
        render pipeline is suspended, so a producer loop that keeps pushing
        frames only builds a backlog that floods the client on resume.
        Awaiting this at the top of such a loop parks the producer until the
        tab returns:

        ```python
        while True:
            await page.wait_until_visible()
            await raw_image.render(produce_frame())
        ```

        The streaming controls (`RawImage`, `MatplotlibChart`) already gate
        their sends on this internally.
        """
        await self.__app_visible_event.wait()

    def run_task(
        self,
        handler: Callable[InputT, Awaitable[RetT]],
        *args: InputT.args,
        **kwargs: InputT.kwargs,
    ) -> TaskFuture[RetT]:
        """
        Run `handler` coroutine as a new Task in the event loop associated with the \
        current page.

        Can be called from any thread.

        Args:
            handler: The coroutine function to run.
            *args: Positional arguments to call `handler` with.
            **kwargs: Keyword arguments to call `handler` with.

        Returns:
            A future of the task. Awaiting it returns the value of `handler`, or
                raises its exception. The future keeps that outcome, so keep a
                reference to it to call `cancel()`, `result()` or
                `add_done_callback()` later.

        Raises:
            TypeError: If `handler` is not a coroutine function.

        Example:
            ```python
            future = page.run_task(fetch_users)
            users = await future  # the value, not a future
            future.result()  # the same value, without blocking
            ```
        """
        _context_page.set(self)
        if not inspect.iscoroutinefunction(handler):
            raise TypeError("handler must be a coroutine function")

        future = asyncio.run_coroutine_threadsafe(
            handler(*args, **kwargs), self.session.connection.loop
        )
        future.__class__ = TaskFuture
        future._task_name = callable_name(handler)

        def _on_completion(f: TaskFuture[RetT]):
            """
            Log the exception of a task nothing is awaiting.

            Args:
                f: Completed future returned by `run_coroutine_threadsafe()`.
            """
            if not f._awaited and not f.cancelled():
                f._log_exception()

        future.add_done_callback(_on_completion)

        return cast(TaskFuture[RetT], future)

    def __context_wrapper(self, handler: Callable[..., Any]) -> Wrapper:
        """
        Wrap a callable to execute with this page bound to context vars.

        Args:
            handler: Handler function to wrap.

        Returns:
            Wrapped callable that restores page context before invocation.
        """

        def wrapper(*args, **kwargs):
            """
            Execute wrapped handler with page context initialized.

            Args:
                *args: Positional arguments forwarded to wrapped handler.
                **kwargs: Keyword arguments forwarded to wrapped handler.
            """

            _context_page.set(self)
            try:
                handler(*args, **kwargs)
            except Exception:
                logger.error(
                    "Unhandled error in run_thread() function %s",
                    callable_name(handler),
                    exc_info=True,
                )

        return wrapper

    def run_thread(
        self,
        handler: Callable[InputT, Any],
        *args: InputT.args,
        **kwargs: InputT.kwargs,
    ) -> None:
        """
        Run `handler` in a thread of [`executor`][flet.Page.executor], with this page
        as the current page.

        In a static website, which runs on Pyodide and has no threads, `handler`
        runs before this method returns.

        Args:
            handler: The function to run.
            *args: Positional arguments to call `handler` with.
            **kwargs: Keyword arguments to call `handler` with.

        Note:
            The value `handler` returns is discarded. To get the value or the
            exception back, await `asyncio.to_thread()` instead.
        """
        handler_with_context = self.__context_wrapper(handler)
        if is_pyodide():
            handler_with_context(*args, **kwargs)
        else:
            loop = self.session.connection.loop
            loop.call_soon_threadsafe(
                loop.run_in_executor,
                self.executor,
                partial(handler_with_context, *args, **kwargs),
            )

    async def push_route(self, route: str, **kwargs: Any) -> None:
        """
        Pushes a new navigation route to the browser history stack.
        Changing route will fire [`page.on_route_change`](#on_route_change) event
        handler.

        Example:
            ```python
            import asyncio

            import flet as ft


            def main(page: ft.Page):
                page.title = "Routes Example"

                def route_change():
                    page.views.clear()
                    page.views.append(
                        ft.View(
                            route="/",
                            controls=[
                                ft.AppBar(
                                    title=ft.Text("Flet app"),
                                ),
                                ft.Button(
                                    "Visit Store",
                                    on_click=lambda: asyncio.create_task(
                                        page.push_route("/store")
                                    ),
                                ),
                            ],
                        )
                    )
                    if page.route == "/store":
                        page.views.append(
                            ft.View(
                                route="/store",
                                controls=[
                                    ft.AppBar(
                                        title=ft.Text("Store"),
                                    ),
                                    ft.Button(
                                        "Go Home",
                                        on_click=lambda: asyncio.create_task(
                                            page.push_route("/")
                                        ),
                                    ),
                                ],
                            )
                        )
                    page.update()

                async def view_pop(e):
                    if e.view is not None:
                        print("View pop:", e.view)
                        page.views.remove(e.view)
                        top_view = page.views[-1]
                        await page.push_route(top_view.route)

                page.on_route_change = route_change
                page.on_view_pop = view_pop

                route_change()


            if __name__ == "__main__":
                ft.run(main)
            ```

        Args:
            route: New navigation route.
            **kwargs: Additional query string parameters to be added to the route.
        """

        new_route = route if not kwargs else route + self.query.post(kwargs)
        await self._invoke_method(
            "push_route",
            arguments={"route": new_route},
        )

    def navigate(self, route: str, **kwargs: Any) -> None:
        """
        Navigate to a new route (sync convenience wrapper).

        Equivalent to `asyncio.create_task(page.push_route(route, **kwargs))`.
        Use this in synchronous callbacks (e.g. `on_click`) where awaiting
        is not possible.

        Args:
            route: New navigation route.
            **kwargs: Additional query string parameters to be added to the route.
        """
        asyncio.create_task(self.push_route(route, **kwargs))

    async def pop_views_until(self, route: str, result: Any = None) -> None:
        """
        Pops views from the navigation stack until a view with the given
        `route` is found, then delivers `result` via the
        :attr:`on_views_pop_until` event.

        Example:
            ```python
            import flet as ft


            def main(page: ft.Page):
                def on_pop_result(e: ft.ViewsPopUntilEvent):
                    page.show_dialog(ft.SnackBar(ft.Text(f"Result: {e.result}")))

                page.on_views_pop_until = on_pop_result

                # ... later, from a deeply nested view:
                async def go_back(ev):
                    await page.pop_views_until("/", result="Done!")
            ```

        Args:
            route: Target route to navigate back to. Must match the `route`
                of an existing :class:`~flet.View` in :attr:`~flet.Page.views`.
            result: Optional value delivered to
                :attr:`on_views_pop_until` on the destination view.

        Raises:
            ValueError: If no view with the given `route` exists in
                :attr:`~flet.Page.views`.
        """
        views = unwrap_component(self.views)

        # Find the target view (first match from bottom of the stack)
        target_idx = None
        for i, v in enumerate(views):
            v = unwrap_component(v)
            if v.route == route:
                target_idx = i
                break

        if target_idx is None:
            raise ValueError(f"No view found with route '{route}' in page.views")

        # Remove views above the target
        del self.views[target_idx + 1 :]

        # Update browser URL
        await self.push_route(route)

        # Fire on_views_pop_until for the destination view
        if self.on_views_pop_until:
            target_view = unwrap_component(views[target_idx])
            e = ViewsPopUntilEvent(
                name="views_pop_until",
                control=self,
                route=route,
                result=result,
                view=target_view,
            )
            await self._trigger_event("views_pop_until", event_data=None, e=e)

        self._internal_update()

    def get_upload_url(self, file_name: str, expires: int) -> str:
        """
        Generates presigned upload URL for built-in upload storage:

        * `file_name` - a relative to upload storage path.
        * `expires` - a URL time-to-live in seconds.

        Example:
            ```python
            upload_url = page.get_upload_url("dir/filename.ext", 60)
            ```

            To enable built-in upload storage, provide the `upload_dir `
            argument to `ft.run()` call:

            ```python
            ft.run(main, upload_dir="uploads")
            ```
        """
        return self.session.connection.get_upload_url(file_name, expires)

    def _is_webauth_login_platform(self) -> bool:
        """
        Whether this page should complete OAuth via core WebAuth
        (Android/iOS/web/Windows/Linux/macOS).
        """
        if self.web:
            return True
        platform = self.platform
        if platform is None:
            return False
        if isinstance(platform, PagePlatform):
            return platform in {
                PagePlatform.ANDROID,
                PagePlatform.IOS,
                PagePlatform.WINDOWS,
                PagePlatform.LINUX,
                PagePlatform.MACOS,
            }
        return platform in {"android", "ios", "windows", "linux", "macos"}

    def _is_pyodide_runtime(self) -> bool:
        """Whether this app runs in the browser via Pyodide (no server)."""
        return bool(getattr(self, "pyodide", False)) or is_pyodide()

    def _python_is_local_to_client(self) -> bool:
        """
        Whether Python runs on the same machine as the client.

        Source of truth is `Connection.local_data_transport` (plan 004 C):
        only local socket / Dart-bridge transports set it; WebSocket/FastAPI
        transports leave it `False`, which means *not local*.
        """
        try:
            connection = self.session.connection
        except Exception:
            return False
        return bool(getattr(connection, "local_data_transport", False))

    def __cancel_pending_login(self) -> None:
        """
        Supersede a pending interactive login, if any.

        Advances the login generation (so a late completion is discarded),
        cancels the background wait task, and best-effort cancels its
        WebAuth session so ports/native sessions are released.
        """
        self.__login_generation += 1
        task, self.__login_task = self.__login_task, None
        if task is not None and not task.done():
            task.cancel()
        session, self.__login_webauth_session = self.__login_webauth_session, None
        if session is not None:
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                return
            self.__track_background_task(self.__cancel_webauth_session(session))
        popup, self.__login_popup = self.__login_popup, None
        if popup is not None:
            # Closes its prompt, if the user hasn't answered it yet.
            self.__track_background_task(popup._cancel())

    @staticmethod
    async def __cancel_webauth_session(session: Any) -> None:
        """Cancel a WebAuth session, ignoring any error."""
        with contextlib.suppress(Exception):
            await session.cancel()

    @staticmethod
    def _accepts_redirect_url(authorization: "Authorization") -> bool:
        """Whether :meth:`flet.auth.Authorization.get_authorization_data` takes a
        `redirect_url` argument."""
        try:
            params = inspect.signature(authorization.get_authorization_data).parameters
        except (TypeError, ValueError):
            return True
        return "redirect_url" in params or any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        )

    @staticmethod
    def _get_authorization_data_compat(
        authorization: "Authorization",
        extra_authorization_params: Optional[dict[str, str]],
        *,
        redirect_url: Optional[str] = None,
        ensure_pkce: bool = False,
    ) -> tuple[str, str]:
        """
        Call `get_authorization_data` tolerating pre-1.2 implementations.

        Custom `Authorization` classes written against the old no-argument
        signature (plan 004 F) are called without the new arguments; their
        authorization URL is then built exactly as before.
        """
        fn = authorization.get_authorization_data
        try:
            params = inspect.signature(fn).parameters
        except (TypeError, ValueError):
            return fn(
                extra_authorization_params,
                redirect_url=redirect_url,
                ensure_pkce=ensure_pkce,
            )
        accepts_kwargs = any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        )
        kwargs: dict[str, Any] = {}
        if accepts_kwargs or "extra_authorization_params" in params:
            kwargs["extra_authorization_params"] = extra_authorization_params
        if accepts_kwargs or "redirect_url" in params:
            kwargs["redirect_url"] = redirect_url
        elif redirect_url is not None:
            # Its URL keeps its own redirect, which WebAuth isn't listening
            # on: the sign-in would never come back, and the login would only
            # end with a timeout. Say so now.
            logger.warning(
                "%s.get_authorization_data() takes no redirect_url, so its "
                "sign-in page won't return to WebAuth's %s and this login "
                "will time out. Accept redirect_url (and ensure_pkce) keyword "
                "arguments, as Authorization.get_authorization_data() does.",
                type(authorization).__name__,
                redirect_url,
            )
        if accepts_kwargs or "ensure_pkce" in params:
            kwargs["ensure_pkce"] = ensure_pkce
        return fn(**kwargs)

    @staticmethod
    async def _request_token_compat(
        authorization: "Authorization",
        code: str,
        code_verifier: Optional[str] = None,
    ) -> None:
        """Call `request_token` tolerating the pre-1.2 `(code)` signature."""
        fn = authorization.request_token
        try:
            params = inspect.signature(fn).parameters
        except (TypeError, ValueError):
            await fn(code, code_verifier=code_verifier)
            return
        accepts_kwargs = any(
            p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()
        )
        if accepts_kwargs or "code_verifier" in params:
            await fn(code, code_verifier=code_verifier)
        else:
            await fn(code)

    async def _trigger_event(
        self, event_name: str, event_data: Any, e: Optional[ControlEvent] = None
    ):
        """Trigger the event, cancelling the pending login first when the session
        closes: a closed session must not leave a login wait (or its loopback port
        or native session) behind, nor publish a late :attr:`flet.Page.on_login`."""
        if event_name == "close":
            self.__cancel_pending_login()
        await super()._trigger_event(event_name, event_data, e=e)

    async def login(
        self,
        provider: "OAuthProvider",
        fetch_user: bool = True,
        fetch_groups: bool = False,
        scope: Optional[list[str]] = None,
        saved_token: Optional[str] = None,
        on_open_authorization_url: Optional[
            Callable[[str], Coroutine[Any, Any, None]]
        ] = None,
        complete_page_html: Optional[str] = None,
        redirect_to_page: Optional[bool] = False,
        authorization: "Optional[type[AT]]" = None,
        *,
        callback_scheme: Optional[str] = None,
        loopback_port: Optional[int] = None,
        web_redirect_url: Optional[str] = None,
    ) -> "AT":
        """
        Signs the user in with an OAuth provider.

        Without `saved_token`, this starts the OAuth authorization code flow
        and returns **without waiting for the user**, as in earlier
        releases: the sign-in page is opened, and the result — token, user, or
        error — is delivered later via [`on_login`][flet.Page.on_login].
        Start/open failures (unsupported platform, embedded app on web,
        Android or iOS, Pyodide server-callback selectors, cross-origin
        `web_redirect_url`) raise
        from this call; failures after the page opens arrive via `on_login`.

        Which path completes the flow is chosen here (WebAuth itself never
        looks at `provider.redirect_url`):

        * **Served web app, `provider.redirect_url` set** — the *server
          callback*: that exact URL is sent as `redirect_uri` and the flow
          completes through the app's `/oauth_callback` endpoint. Passing
          `on_open_authorization_url`,
          `complete_page_html`, or `redirect_to_page` also selects it, as
          does an `authorization` class whose
          :meth:`flet.auth.Authorization.get_authorization_data` takes no
          `redirect_url` (its URL carries its own redirect).
        * **Served web app, no `provider.redirect_url`** — [`WebAuth`][flet.WebAuth]:
          popup + same-origin `/web_auth_callback.html` (BroadcastChannel).
        * **Pyodide** — always WebAuth; a set `provider.redirect_url` is
          ignored for redirect resolution (with a warning), and the three
          server-callback selectors above raise, as there is no server.
        * **Android/iOS** — WebAuth (Auth Tab / `ASWebAuthenticationSession`).
          The app opts in to a callback scheme at build time
          (`callback_scheme = true` under `[tool.flet.web_auth]` in
          `pyproject.toml` registers `<bundle id>.auth`), and it's used
          automatically; pass `callback_scheme` only for apps that registered
          none.
        * **Windows/Linux/macOS with Python on the client machine** — WebAuth
          system browser + Python loopback on a free ephemeral port
          (`http://127.0.0.1:<port>/oauth_callback`); pass `loopback_port`
          to pin a fixed port registered with the provider (e.g. Auth0).
          With Python elsewhere (remote server), the loopback cannot work
          and the server-callback path above is used instead.

        Starting a new interactive login supersedes a still-pending one, and
        [`logout`][flet.Page.logout] discards a pending login's completion.

        With `saved_token`, this restores an earlier sign-in instead, without
        opening any page: it refreshes the token if it has expired and can be
        refreshed, fetches the user if requested and calls `on_login`.

        See the [Authentication](https://flet.dev/docs/cookbook/authentication)
        guide for more information and examples.

        Args:
            provider: The OAuth provider to sign in with.
            fetch_user: Whether to fetch the signed-in user's details, available
                as the authorization's `user`.
            fetch_groups: Whether to also fetch the user's groups into
                `user.groups`. Groups are fetched only together with the user.
                Of the built-in providers, only GitHub provides them; with the
                others, `groups` is empty.
            scope: Scopes to request in addition to the provider's default ones.
            saved_token: A token from an earlier sign-in to restore, as returned
                by [`OAuthToken.to_json()`][flet.auth.OAuthToken.to_json].
            on_open_authorization_url: Async function that opens the
                authorization URL it receives. On served web apps it selects
                the server-callback path; on desktop it replaces the default
                loopback browser opening. By default WebAuth opens the page.
            complete_page_html: HTML of the page that the browser shows when
                the provider redirects back. On served web apps it selects
                the server-callback path. On desktop it is the page the
                user's browser tab shows once the sign-in succeeded; a
                failed one shows a "Sign-in didn't finish" page, and without
                it a successful one shows "You're signed in".
            redirect_to_page: Whether to send the browser back to the app's
                current page and route when the provider redirects back
                (server-callback web path only).
            authorization: Class that performs the authorization. It is created
                as `authorization(provider, fetch_user=..., fetch_groups=...,
                scope=...)`. Defaults to
                [`AuthorizationService`][flet.auth.AuthorizationService].
                Classes written against the pre-1.2 `Authorization` signatures
                keep working on the server-callback path, which served web
                apps use for them. The WebAuth paths need
                :meth:`flet.auth.Authorization.get_authorization_data` to take a
                `redirect_url` argument;
                without one, a warning is logged and the sign-in can't come
                back.
            callback_scheme: Custom URI scheme for mobile WebAuth redirects
                (e.g. `com.example.myapp.auth`). Optional on Android/iOS:
                when omitted, the scheme registered at build time is used;
                when passed, it must match that registered scheme. Ignored
                on web/desktop.
            loopback_port: Optional fixed loopback port for desktop WebAuth
                (Windows/Linux/macOS). `None` (default) picks a free
                ephemeral port. Ignored on mobile/web.
            web_redirect_url: Optional same-origin override of the web
                WebAuth redirect URL (the page at that URL must post the
                callback to the `flet_web_auth` BroadcastChannel). Passed
                through to `WebAuth.start()` on the WebAuth path only;
                a cross-origin value fails immediately.

        Returns:
            The authorization, also available as [`auth`][flet.Page.auth].
                Without `saved_token`, it has no token or user until `on_login`
                is called.

        Raises:
            ValueError: If the arguments can't work here: a server-callback
                selector in a Pyodide app, no callback scheme on mobile, a
                `callback_scheme` that differs from the one registered at
                build time, or a `loopback_port` out of range.
            FletUnsupportedPlatformException: On a platform without
                sign-in support, or in an app embedded in another on web,
                Android or iOS.
            WebAuthError: If `WebAuth.start()` fails, for example with code
                `invalid_redirect_url` for a cross-origin `web_redirect_url`.
        """
        if authorization is None:
            authorization = _default_authorization_impl()
        auth = authorization(
            provider,
            fetch_user=fetch_user,
            fetch_groups=fetch_groups,
            scope=scope,
        )
        self.__authorization = auth
        # A new login supersedes any still-pending interactive login: its
        # wait is cancelled and its late completion will be discarded.
        self.__cancel_pending_login()
        generation = self.__login_generation

        if saved_token is not None:
            # Restore the saved sign-in; there is no redirect to wait for.
            # Do not clear __reauth_after_logout — no interactive authorize ran.
            await auth.dehydrate_token(saved_token)
            await self._emit_login_event(
                error="",
                error_description="",
                interactive=False,
                authorization=auth,
                # A logout or another login during the restore wins.
                generation=generation,
            )
            return auth

        prefer_ephemeral = bool(self.__reauth_after_logout)
        reauth_params: dict[str, str] = (
            {"prompt": "login", "max_age": "0"} if prefer_ephemeral else {}
        )
        selects_server_callback = bool(
            on_open_authorization_url is not None
            or complete_page_html
            or redirect_to_page
        )
        pyodide = self._is_pyodide_runtime()

        if pyodide and selects_server_callback:
            raise ValueError(
                "on_open_authorization_url, complete_page_html, and "
                "redirect_to_page select the server-callback login path, "
                "which is not available in Pyodide apps (there is no "
                "server). Remove them to sign in with WebAuth."
            )
        if pyodide and provider.redirect_url:
            logger.warning(
                "provider.redirect_url (%s) is ignored for redirect "
                "resolution in Pyodide apps: WebAuth supplies the redirect "
                "URL. Register the WebAuth redirect URL with your provider "
                "instead.",
                provider.redirect_url,
            )

        # Path selection: page.login picks the path; WebAuth never reads
        # provider.redirect_url (see plan 004 Resolved decisions).
        # An `Authorization` written before WebAuth builds its authorization
        # URL with its own redirect, which only the server callback receives.
        builds_own_redirect = not self._accepts_redirect_url(auth)
        use_server_callback = False
        if self.web and not pyodide:
            use_server_callback = bool(
                selects_server_callback or provider.redirect_url or builds_own_redirect
            )
        elif (
            not self.web
            and self._is_webauth_login_platform()
            and not self._is_mobile_login_platform()
            and not self._python_is_local_to_client()
        ):
            # Desktop client, Python elsewhere: loopback would bind and
            # open a browser on the wrong machine — use the pre-WebAuth
            # server-callback path instead.
            use_server_callback = True

        if use_server_callback:
            if not provider.redirect_url and (
                redirect_to_page or not builds_own_redirect
            ):
                raise ValueError(
                    "provider.redirect_url is required for the "
                    "server-callback login path selected by "
                    "on_open_authorization_url / complete_page_html / "
                    "redirect_to_page (or by a remote-Python desktop "
                    "client). Set it, or remove those arguments to sign "
                    "in with WebAuth."
                )
            authorization_url, state = self._get_authorization_data_compat(
                auth, reauth_params or None
            )
            with contextlib.suppress(Exception):
                auth.state = state  # for _authorize_callback validation
            auth_attrs = {"state": state}
            if complete_page_html:
                auth_attrs["completePageHtml"] = complete_page_html
            if redirect_to_page:
                # The current page on the redirect URL's host, with the
                # route in the URL path or after `#`, as the client expects.
                connection = self.session.connection
                base_path = connection.page_base_path
                redirect_url = urlparse(provider.redirect_url)
                if connection.route_url_strategy == RouteUrlStrategy.HASH:
                    complete_page_url = redirect_url._replace(
                        path=base_path, query="", fragment=self.route
                    )
                else:
                    complete_page_url = redirect_url._replace(
                        path=base_path.rstrip("/") + self.route
                    )
                auth_attrs["completePageUrl"] = complete_page_url.geturl()
            self.__server_login_generation = generation
            self.session.connection.oauth_authorize(auth_attrs)
            if on_open_authorization_url:
                await on_open_authorization_url(authorization_url)
            elif self.web:
                # Through WebAuth, so a popup the browser blocks (Safari,
                # after the click has been to Python) gets the "Continue to
                # sign in" prompt, as on the WebAuth path. In the background:
                # login() returns once the page is asked to open.
                web_auth = WebAuth()
                self.__login_popup = web_auth
                self.__login_task = asyncio.create_task(
                    self.__open_server_login_popup(
                        web_auth, authorization_url, auth, generation
                    )
                )
            else:
                await UrlLauncher().launch_url(authorization_url)
            return auth

        if not self._is_webauth_login_platform():
            raise RuntimeError(
                "page.login() OAuth is not supported on this platform yet. "
                "Use web, Android/iOS (callback_scheme), or desktop "
                "WebAuth loopback (Windows/Linux/macOS)."
            )

        await self.__start_webauth_login(
            auth,
            provider=provider,
            generation=generation,
            prefer_ephemeral_session=prefer_ephemeral,
            reauth_params=reauth_params,
            callback_scheme=callback_scheme,
            loopback_port=loopback_port,
            web_redirect_url=web_redirect_url,
            on_open_authorization_url=on_open_authorization_url,
            complete_page_html=complete_page_html,
        )
        return auth

    def _is_mobile_login_platform(self) -> bool:
        """Whether the page runs on Android or iOS."""
        platform = self.platform
        if isinstance(platform, PagePlatform):
            return platform in {PagePlatform.ANDROID, PagePlatform.IOS}
        return platform in {"android", "ios"}

    async def __open_server_login_popup(
        self, web_auth: WebAuth, url: str, auth: "Authorization", generation: int
    ) -> None:
        """Opens a server-callback login's popup; reports a blocked or
        cancelled one to `on_login`, since nothing else will come back."""
        try:
            try:
                result = await web_auth._open_popup(url)
            except Exception as ex:  # noqa: BLE001
                result = {"error": "authorize_failed", "error_description": str(ex)}
            error = result.get("error") if isinstance(result, dict) else None
            if error:
                await self._emit_login_event(
                    error=str(error),
                    error_description=result.get("error_description"),
                    authorization=auth,
                    generation=generation,
                )
        finally:
            if generation == self.__login_generation:
                self.__login_task = None
                self.__login_popup = None

    async def __start_webauth_login(
        self,
        auth: "Authorization",
        *,
        provider: "OAuthProvider",
        generation: int,
        prefer_ephemeral_session: bool = False,
        reauth_params: Optional[dict[str, str]] = None,
        callback_scheme: Optional[str] = None,
        loopback_port: Optional[int] = None,
        web_redirect_url: Optional[str] = None,
        on_open_authorization_url: Optional[
            Callable[[str], Coroutine[Any, Any, None]]
        ] = None,
        complete_page_html: Optional[str] = None,
    ) -> None:
        """
        Start a WebAuth login inline, then wait in a background task.

        Start/open failures that are detectable up front (unsupported
        platform, embedded app on web, Android or iOS, bad arguments, a
        `WebAuthError` from `start()` such as `invalid_redirect_url`) raise
        to `login()`; anything after that is reported via `on_login` only.
        """
        web_auth = WebAuth()
        is_desktop = not self.web and not self._is_mobile_login_platform()
        try:
            session = await web_auth.start(
                callback_scheme=callback_scheme,
                loopback_port=loopback_port,
                web_redirect_url=web_redirect_url,
            )
        except (ValueError, FletUnsupportedPlatformException, WebAuthError):
            raise
        except Exception as ex:
            await self._emit_login_event(
                error="webauth_start_failed",
                error_description=str(ex),
                authorization=auth,
                generation=generation,
            )
            return

        if generation != self.__login_generation:
            # A logout or a newer login happened while start() waited on the
            # client: this login is over. Release its session (a desktop
            # port) without touching the newer one.
            await self.__cancel_webauth_session(session)
            return

        if is_desktop and on_open_authorization_url is not None:
            # Desktop honors a custom opener for the loopback flow.
            session._loopback_opener = on_open_authorization_url

        try:
            authorization_url, state = self._get_authorization_data_compat(
                auth,
                reauth_params or None,
                redirect_url=session.redirect_url,
                ensure_pkce=True,
            )
        except BaseException:
            # start() may have bound a desktop port: free it, or a pinned
            # port stays taken and the next login can't start.
            await self.__cancel_webauth_session(session)
            raise
        with contextlib.suppress(Exception):
            auth.state = state

        self.__login_webauth_session = session
        self.__login_task = asyncio.create_task(
            self.__complete_webauth_login(
                session=session,
                auth=auth,
                generation=generation,
                authorization_url=authorization_url,
                state=state,
                prefer_ephemeral_session=prefer_ephemeral_session,
                complete_page_html=complete_page_html,
            )
        )

    async def __complete_webauth_login(
        self,
        *,
        session: Any,
        auth: "Authorization",
        generation: int,
        authorization_url: str,
        state: str,
        prefer_ephemeral_session: bool = False,
        complete_page_html: Optional[str] = None,
    ) -> None:
        """Background wait for a WebAuth login (fire-and-forget, plan 004 F)."""
        try:
            try:
                callback_url = await session.authenticate(
                    authorization_url,
                    ephemeral=prefer_ephemeral_session,
                    expect={"state": state},
                )
            except asyncio.CancelledError:
                raise  # superseded / logged out / page closed: stay silent
            except Exception as ex:
                await self._complete_webauth_callback(
                    callback_url=None,
                    failure=ex,
                    session=session,
                    auth=auth,
                    generation=generation,
                    state=state,
                    complete_page_html=complete_page_html,
                )
                return
            await self._complete_webauth_callback(
                callback_url=callback_url,
                failure=None,
                session=session,
                auth=auth,
                generation=generation,
                state=state,
                complete_page_html=complete_page_html,
            )
        finally:
            if generation == self.__login_generation:
                self.__login_task = None
                self.__login_webauth_session = None

    async def _complete_webauth_callback(
        self,
        *,
        callback_url: Optional[str],
        failure: Optional[Exception],
        session: Any,
        auth: "Authorization",
        generation: int,
        state: str,
        complete_page_html: Optional[str] = None,
    ) -> bool:
        """
        Finish a WebAuth sign-in from what came back: the callback URL, or
        the failure that ended it. Exchanges the code, fires `on_login`, and
        shows the desktop browser how it went. Returns whether it signed in.

        """
        # Whether the sign-in succeeded, for the page the desktop browser
        # shows (session.finish()); anything short of a token is a failure.
        signed_in = False
        try:
            if failure is not None or callback_url is None:
                await self._emit_login_event(
                    # Keep the stable WebAuth code (`cancelled`, `no_browser`,
                    # `timeout`, ...) so apps can branch on it; anything else
                    # is an unexpected authorize failure.
                    error=(
                        failure.code
                        if isinstance(failure, WebAuthError)
                        else "authorize_failed"
                    ),
                    error_description=str(failure),
                    authorization=auth,
                    generation=generation,
                )
                return False

            # Both, as the callback matchers read them: the redirect URL may
            # carry its own query while the response is in the fragment.
            # The query wins where both have a name.
            parsed = urlparse(callback_url)
            params = {**parse_qs(parsed.fragment), **parse_qs(parsed.query)}

            def _first(name: str) -> Optional[str]:
                """The first value of the callback parameter `name`, if any."""
                values = params.get(name)
                return values[0] if values else None

            error = _first("error")
            error_description = _first("error_description")
            code = _first("code")
            returned_state = _first("state")

            if error:
                await self._emit_login_event(
                    error=error,
                    error_description=error_description,
                    authorization=auth,
                    generation=generation,
                )
                return False

            if returned_state != state:
                await self._emit_login_event(
                    error="invalid_state",
                    error_description="OAuth state mismatch; possible CSRF.",
                    authorization=auth,
                    generation=generation,
                )
                return False

            if code in (None, ""):
                await self._emit_login_event(
                    error="missing_authorization_code",
                    error_description=error_description
                    or "Authorization completed without an authorization code.",
                    authorization=auth,
                    generation=generation,
                )
                return False

            e = await self._emit_login_event(
                error=None,
                error_description=None,
                code=code,
                authorization=auth,
                generation=generation,
            )
            signed_in = e is not None and not e.error
            return signed_in
        finally:
            # On desktop the user's browser tab is still waiting on the
            # loopback: show it how the sign-in went. (Elsewhere a no-op.)
            with contextlib.suppress(Exception):
                await session.finish(
                    html=(complete_page_html or _SIGNED_IN_PAGE_HTML)
                    if signed_in
                    else _SIGN_IN_FAILED_PAGE_HTML
                )

    async def _emit_login_event(
        self,
        *,
        error: Optional[str],
        error_description: Optional[str] = None,
        code: Optional[str] = None,
        code_verifier: Optional[str] = None,
        interactive: bool = True,
        authorization: "Optional[Authorization]" = None,
        generation: Optional[int] = None,
    ) -> Optional[LoginEvent]:
        """
        Exchange authorization code when needed and emit `on_login`.

        Returns the event it emitted, or `None` when the completion was
        discarded (logged out, or superseded by a newer login).

        Operates on the *captured* `authorization` (plan 004 D): a flow
        never re-reads shared page auth state for its token exchange. When
        `generation` is given, the result is published only if that login
        generation is still current — a superseded or post-logout
        completion exchanges nothing and fires no event.
        """
        auth = authorization if authorization is not None else self.__authorization
        if auth is None:
            return None  # logged out before completion: discard silently
        if generation is not None and generation != self.__login_generation:
            return None  # superseded by a newer login/logout: discard silently
        e = LoginEvent(
            error=error,
            error_description=error_description,
            control=self,
            name="login",
        )
        if not e.error and code not in [None, ""]:
            try:
                await self._request_token_compat(
                    auth, code, code_verifier=code_verifier
                )
            except Exception as ex:
                e.error = str(ex)
        # The login may have been superseded *during* the token exchange;
        # in that case this flow publishes nothing after all.
        if generation is not None and generation != self.__login_generation:
            return None
        # Consume post-logout reauth only after a successful *interactive*
        # sign-in (authorization code). saved_token restore must not clear it.
        if interactive and not e.error and code not in [None, ""]:
            self.__reauth_after_logout = False
        if self.on_login:
            asyncio.create_task(self._trigger_event("login", event_data=None, e=e))
        return e

    async def _authorize_callback(self, data: dict[str, Optional[str]]) -> None:
        """
        Complete OAuth flow using callback payload returned by provider.

        Validates state token, optionally closes/foregrounds app UI, exchanges
        authorization code for access token, and raises `login` event with
        success or failure details.

        Args:
            data: OAuth callback query payload (e.g. `state`, `code`,
                `error`, `error_description`).
        """

        auth = self.__authorization
        if auth is None:
            # No login in progress (e.g. logout() already ran): the
            # completion belongs to a discarded flow.
            logger.warning("OAuth callback received with no login in progress.")
            return
        state = data.get("state")
        if state != getattr(auth, "state", None):
            # Not this login's callback (superseded or stale): discard it
            # rather than failing the login that is actually pending.
            logger.warning("OAuth callback state does not match the pending login.")
            return
        # Read before any await: a newer login started meanwhile must not
        # lend this callback its generation.
        generation = self.__server_login_generation

        error = data.get("error")
        error_description = data.get("error_description")
        code = data.get("code")
        if not error and not code:
            error = "missing_authorization_code"
            error_description = (
                error_description
                or "Authorization completed without an authorization code."
            )

        if not self.web:
            if self.platform in ["ios", "android"] or self.platform in {
                PagePlatform.IOS,
                PagePlatform.ANDROID,
            }:
                # close web view on mobile
                await self.close_in_app_web_view()
            else:
                # activate desktop window
                await self.window.to_front()
        await self._emit_login_event(
            error=error,
            error_description=error_description,
            code=code,
            authorization=auth,
            # Its login's generation: a logout or a newer login while the
            # token is being exchanged discards this completion, and leaves
            # the re-authentication flag that logout set.
            generation=generation,
        )

    def logout(self) -> None:
        """
        Clears current authentication context.

        Also marks the next interactive [`login`][flet.Page.login] so it cannot
        silently reuse an identity-provider browser SSO session: the next
        authorize request carries `prompt=login` and `max_age=0`, and on
        Android/iOS uses an ephemeral WebAuth session.
        Clear any tokens you persisted yourself (for example with
        SharedPreferences) before or after calling this.

        See [Authentication](https://flet.dev/docs/cookbook/authentication#signing-out)
        guide for more information and examples.
        """  # noqa: E501
        self.__authorization = None
        self.__reauth_after_logout = True
        # A pending login's late completion must publish nothing.
        self.__cancel_pending_login()
        e = ControlEvent(name="logout", control=self)
        if self.on_logout:
            asyncio.create_task(self._trigger_event("logout", event_data=None, e=e))

    @property
    def session(self) -> "Session":
        """
        The session that this page belongs to.
        """
        if sess := self.__session():
            return sess
        raise RuntimeError("An attempt to fetch destroyed session.")

    @property
    def query(self) -> QueryString:
        """
        The query string parameters of the current :attr:`route`.

        See :class:`~flet.QueryString`.
        """
        return self.__query

    @property
    def url(self) -> Optional[str]:
        """
        The URL of the current page.
        """
        return self.session.connection.page_url

    @property
    def name(self) -> str:
        """
        The name of the current page.
        """
        return self.session.connection.page_name

    @property
    def loop(self) -> asyncio.AbstractEventLoop:
        """
        The event loop for the current page.
        """
        return self.session.connection.loop

    @property
    def executor(self) -> Optional[ThreadPoolExecutor]:
        """
        The executor for the current page.
        """
        return self.session.connection.executor

    @property
    def auth(self) -> "Optional[Authorization]":
        """
        The current authorization context, or `None` if the user is not authorized.
        """
        return self.__authorization

    @property
    def pubsub(self) -> "PubSubClient":
        """
        The PubSub client for the current page.
        """
        return self.session.pubsub_client

    async def get_device_info(self) -> Optional[DeviceInfo]:
        """
        Returns device information.

        Returns:
            The device information object for the current platform,
                or `None` if unavailable.
        """
        info = await self._invoke_method("get_device_info")

        if self.web:
            return from_dict(WebDeviceInfo, info)
        elif self.platform in [PagePlatform.ANDROID, PagePlatform.ANDROID_TV]:
            return from_dict(AndroidDeviceInfo, info)
        elif self.platform == PagePlatform.IOS:
            return from_dict(IosDeviceInfo, info)
        elif self.platform == PagePlatform.MACOS:
            return from_dict(MacOsDeviceInfo, info)
        elif self.platform == PagePlatform.LINUX:
            return from_dict(LinuxDeviceInfo, info)
        elif self.platform == PagePlatform.WINDOWS:
            return from_dict(WindowsDeviceInfo, info)
        else:
            return None

    async def get_package_info(self) -> PackageInfo:
        """
        Returns package metadata of the running application, such as its name,
        version and build number.

        For an app packaged with `flet build`, this is the metadata of the
        built app, including the version and build number it was built with.
        Otherwise, it describes the Flet client that renders the app.
        See :class:`~flet.PackageInfo` for details.

        Returns:
            The application's package information.
        """
        return from_dict(PackageInfo, await self._invoke_method("get_package_info"))

    async def request_host(
        self,
        name: str,
        args: Optional[dict[str, Any]] = None,
        timeout: Optional[float] = None,
    ) -> Any:
        """
        Asks the host app to do something for this app, when this app is
        embedded in it with [`FletApp`][flet.FletApp].

        An embedded app can't do some things itself, such as sign in through
        a redirect or open the host's own dialogs. Its host can do them for it
        if it handles the request, in
        [`FletApp.on_guest_request`][flet.FletApp.on_guest_request]. The host
        decides on every request; nothing is allowed by default.

        Args:
            name: The request's name. By convention `package.action`, for
                example `"fletbase.oauth"`; the host reads it to decide what
                to do.
            args: The request's arguments, at most about 64 KB.
            timeout: Seconds to wait for the host's answer. `None` waits as
                long as it takes: the host may need the user to do something
                first.

        Returns:
            The host's answer: whatever its handler returned.

        Raises:
            HostRequestError: If the host doesn't answer with a result; its
                `kind` says why: `"not_embedded"`, `"unhandled"`, `"refused"`,
                `"failed"` or `"timeout"`.

        Example:
            ```python
            try:
                result = await page.request_host("share", {"title": "Notes"})
            except ft.HostRequestError as e:
                if e.kind != "unhandled":
                    raise
                ...  # the host doesn't do this; carry on without it
            ```
        """
        if not self.embedded:
            raise HostRequestError(
                "not_embedded", "The app isn't embedded in another app."
            )
        try:
            reply = await self.session.invoke_method(
                self._i,
                "request_host",
                args={
                    "name": name,
                    "args": args,
                    "timeout_ms": round(timeout * 1000)
                    if timeout is not None
                    else None,
                },
                # The client times the request out itself; this only covers a
                # client that never answers.
                timeout=timeout + 5 if timeout is not None else None,
                connection_bound=True,
            )
        except TimeoutError as ex:
            raise HostRequestError("timeout", "The host didn't answer in time.") from ex
        except FletPageDisconnectedException as ex:
            raise HostRequestError("unhandled", "The app was disconnected.") from ex
        error = reply.get("error") if isinstance(reply, dict) else None
        if error:
            raise HostRequestError(
                str(error.get("kind") or "failed"), str(error.get("message") or "")
            )
        return reply.get("result") if isinstance(reply, dict) else None

    async def set_allowed_device_orientations(
        self, orientations: list[DeviceOrientation]
    ) -> None:
        """
        Constrains the allowed orientations for the app when running on a mobile \
        device.

        Args:
            orientations: A list of allowed device orientations.
                Set to an empty list to use the system default behavior.

        Raises:
            FletUnsupportedPlatformException: If the method is called
                on a non-mobile platform.

        Limitations:
            - **Android**: On Android 16 (API 36) or later, this method won't be able to
                change the orientation of **devices with a display width ≥ 600 dp**
                cannot change orientation. For more details see Android 16 docs
                [here](https://developer.android.com/about/versions/16/behavior-changes-16#ignore-orientation).
                Also, Android limits the [orientations](https://developer.android.com/reference/android/R.attr#screenOrientation) to the following combinations:
                    - `[]` → `unspecified`
                    - `[PORTRAIT_UP]` → `portrait`
                    - `[LANDSCAPE_LEFT]` → `landscape`
                    - `[PORTRAIT_DOWN]` → `reversePortrait`
                    - `[PORTRAIT_UP, PORTRAIT_DOWN]` → `userPortrait`
                    - `[LANDSCAPE_RIGHT]` → `reverseLandscape`
                    - `[LANDSCAPE_LEFT, LANDSCAPE_RIGHT]` → `userLandscape`
                    - `[PORTRAIT_UP, LANDSCAPE_LEFT, LANDSCAPE_RIGHT]` → `user`
                    - `[PORTRAIT_UP, PORTRAIT_DOWN, LANDSCAPE_LEFT, LANDSCAPE_RIGHT]` →
                    `fullUser`

            - **iOS**: This setting will only be respected on iPad if multitasking is
            disabled.
                You can decide to opt out of multitasking on iPad, then this will work
                but your app will not support Slide Over and Split View multitasking
                anymore. Should you decide to opt out of multitasking you can do this by
                setting "Requires full screen" to true in the Xcode Deployment Info.
        """  # noqa: E501
        if not self.platform.is_mobile():
            raise FletUnsupportedPlatformException(
                "set_allowed_device_orientations is only supported on mobile platforms"
            )
        await self._invoke_method(
            "set_allowed_device_orientations",
            arguments={"orientations": orientations},
        )
