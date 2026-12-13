"""
Desktop test-ad simulation for ``flet_ads``.

Google Mobile Ads only runs on Android and iOS. This module lets the very same
application code run on a computer (Windows, macOS, Linux) so the ad flow and
all of its callbacks (``on_load``, ``on_open``, ``on_impression``, ``on_paid``,
``on_reward``, ``on_close`` ...) can be tested without a phone.

Everything here is pure Python + Flet controls: no Flutter/Dart code is needed,
so it also works with a plain ``flet run``.

How it works
------------
* The ad classes detect the platform. On a desktop (and not on web) they use
  this module instead of the native SDK. On mobile nothing changes.
* Banner / native ads become a small test creative of the requested size.
* Interstitial, rewarded, rewarded-interstitial and app-open ads are shown as
  a full-window overlay.
* A creative is one of three built-in pixel-art images picked at random, your
  own images, or a gray placeholder with a small "Test ads for PC" label.
* Timed mode: the ad closes itself after ``duration`` seconds. In both modes a
  close (X) button is available.

Configuration (optional, all defaults work out of the box)::

    import flet_ads as fta

    fta.DesktopTestMode.configure(timed=True, duration=5, use_images=True)

Set the environment variable ``FLET_ADS_DESKTOP_TEST=0`` (or call
``fta.DesktopTestMode.disable()``) to turn the simulation off and get the
original "mobile only" behaviour back.
"""

from __future__ import annotations

import asyncio
import contextlib
import inspect
import logging
import os
import random
import time
from dataclasses import dataclass, fields
from functools import lru_cache
from typing import Any

import flet as ft
from flet_ads.reward_event import RewardEvent
from flet_ads.types import (
    AdManagerBannerSize,
    BannerAdSize,
    NativeAdTemplateType,
    PaidAdEvent,
    PrecisionType,
)

__all__ = ["DesktopTestConfig", "DesktopTestMode"]

logger = logging.getLogger("flet_ads.desktop_test")

_DESKTOP_PLATFORMS = {"WINDOWS", "MACOS", "LINUX"}
_GRAY = "#9E9E9E"
_BUILTIN_IMAGES = (
    # (file name, background color matching the picture's own background)
    ("uncle_gedo.png", "#AADCFF"),
    ("cat_and_mouse.png", "#EBD7AA"),
    ("free_hamburger.png", "#78BEFF"),
)


# --------------------------------------------------------------------------- #
# Configuration
# --------------------------------------------------------------------------- #
@dataclass
class DesktopTestConfig:
    """Settings of the desktop test-ad simulation."""

    enabled: bool | None = None
    """`None` = automatic (simulate on desktop only), `True` = simulate on every
    non-web platform, `False` = never simulate."""

    timed: bool = False
    """If `True` the ad closes itself after :attr:`duration` seconds."""

    duration: float = 5.0
    """Seconds an ad stays visible in timed mode."""

    use_images: bool = True
    """Show a random picture. If `False` a gray placeholder is shown."""

    images: list | None = None
    """Your own creatives: file paths (``str``) or raw image ``bytes``. When
    empty the three built-in pictures are used."""

    show_label: bool = True
    """Show the small test label in the corner of every ad."""

    label_text: str = "Test ads for PC"
    """Text of the corner label."""

    load_delay: float = 0.4
    """Seconds between creating an ad and its ``on_load`` event."""

    close_button_delay: float = 0.0
    """Seconds before the X button appears (0 = immediately)."""

    reward_type: str = "test_reward"
    reward_amount: float = 1

    grant_reward_on_early_close: bool = False
    """Timed mode only: grant the reward if the user closes with X before the
    timer ends. In untimed mode the reward is always granted when X is pressed
    (there is no timer to wait for)."""

    paid_value: float = 0.0
    """Value reported by the simulated ``on_paid`` event (USD)."""


class DesktopTestMode:
    """Global switch and settings of the desktop test-ad simulation."""

    _config = DesktopTestConfig()

    @classmethod
    def config(cls) -> DesktopTestConfig:
        """The current settings."""
        return cls._config

    @classmethod
    def configure(cls, **kwargs) -> DesktopTestConfig:
        """Change one or more settings, e.g. ``configure(timed=True)``."""
        valid = {f.name for f in fields(DesktopTestConfig)}
        for key, val in kwargs.items():
            if key not in valid:
                raise TypeError(
                    f"Unknown desktop test setting {key!r}. "
                    f"Valid settings: {', '.join(sorted(valid))}"
                )
            setattr(cls._config, key, val)
        return cls._config

    @classmethod
    def enable(cls, **kwargs) -> DesktopTestConfig:
        """Force the simulation on (on every non-web platform)."""
        return cls.configure(enabled=True, **kwargs)

    @classmethod
    def disable(cls) -> None:
        """Turn the simulation off (original mobile-only behaviour)."""
        cls._config.enabled = False

    @classmethod
    def reset(cls) -> None:
        """Restore the default settings."""
        cls._config = DesktopTestConfig()

    @classmethod
    def is_active(cls, page: Any = None) -> bool:
        """Whether ads are simulated for ``page`` (default: current page)."""
        return is_simulated(page if page is not None else current_page())


def current_page():
    try:
        return ft.context.page
    except Exception:
        return None


def _effective_enabled() -> bool | None:
    env = os.environ.get("FLET_ADS_DESKTOP_TEST", "").strip().lower()
    if env in ("0", "false", "off", "no"):
        return False
    if env in ("1", "true", "on", "yes"):
        return True
    return DesktopTestMode._config.enabled


def is_simulated(page: Any) -> bool:
    """`True` when ads on ``page`` must be simulated instead of using the SDK."""
    if page is None or getattr(page, "web", False):
        return False
    enabled = _effective_enabled()
    if enabled is False:
        return False
    if enabled is True:
        return True
    platform = getattr(page, "platform", None)
    return getattr(platform, "name", "") in _DESKTOP_PLATFORMS


# --------------------------------------------------------------------------- #
# Creatives
# --------------------------------------------------------------------------- #
@dataclass
class _Creative:
    src: bytes | None
    bg: str


@lru_cache(maxsize=1)
def _builtin_creatives() -> tuple:
    from importlib import resources

    out = []
    base = resources.files("flet_ads").joinpath("assets", "desktop_test")
    for name, bg in _BUILTIN_IMAGES:
        try:
            out.append(_Creative(base.joinpath(name).read_bytes(), bg))
        except Exception:  # pragma: no cover - missing asset
            logger.warning("Built-in test image %s not found", name)
    return tuple(out)


def _custom_creatives(images: list) -> list:
    out = []
    for item in images:
        try:
            data = item if isinstance(item, (bytes, bytearray)) else None
            if data is None:
                with open(item, "rb") as f:
                    data = f.read()
            out.append(_Creative(bytes(data), "#333333"))
        except Exception as ex:
            logger.warning("Could not read test image %r: %s", item, ex)
    return out


def pick_creative(cfg: DesktopTestConfig) -> _Creative:
    """Random picture when images are enabled, otherwise the gray placeholder."""
    if cfg.use_images:
        pool = (_custom_creatives(cfg.images) if cfg.images else []) or list(
            _builtin_creatives()
        )
        if pool:
            return random.choice(pool)
    return _Creative(None, _GRAY)


_FILL = dict(left=0, top=0, right=0, bottom=0)


def _label(cfg: DesktopTestConfig, size: int, **pos) -> ft.Control | None:
    if not cfg.show_label:
        return None
    return ft.Container(
        content=ft.Text(cfg.label_text, size=size, color=ft.Colors.WHITE),
        bgcolor=ft.Colors.BLACK_54,
        padding=(
            ft.Padding.symmetric(horizontal=4, vertical=1)
            if hasattr(ft, "Padding") and hasattr(ft.Padding, "symmetric")
            else 2
        ),
        **pos,
    )


def _creative_layers(creative: _Creative, cfg: DesktopTestConfig, label_size: int):
    layers: list = [ft.Container(bgcolor=creative.bg, **_FILL)]
    if creative.src is not None:
        layers.append(
            ft.Container(
                content=ft.Image(
                    src=creative.src,
                    fit=ft.BoxFit.CONTAIN,
                    filter_quality=ft.FilterQuality.NONE,
                    gapless_playback=True,
                ),
                **_FILL,
            )
        )
    lab = _label(cfg, label_size, right=2, bottom=2)
    if lab is not None:
        layers.append(lab)
    return layers


# --------------------------------------------------------------------------- #
# Events
# --------------------------------------------------------------------------- #
class _State:
    """Python-side state of one simulated ad."""

    def __init__(self):
        self.loaded = False
        self.shown = False
        self.loading = False


def _param_count(fn) -> int | None:
    try:
        return len(inspect.signature(fn).parameters)
    except (ValueError, TypeError):
        return None


def _set_context(page) -> None:
    try:
        from flet.controls.context import _context_page

        _context_page.set(page)
    except Exception:  # pragma: no cover
        pass


async def fire(ad: Any, name: str, page: Any = None, **data) -> None:
    """Call ``ad.on_<name>`` the way the real SDK bridge would."""
    handler = getattr(ad, f"on_{name}", None)
    if handler is None:
        return
    if name == "reward":
        e = RewardEvent(
            name=name,
            control=ad,
            data=dict(data),
            type=data["type"],
            amount=data["amount"],
        )
    elif name == "paid":
        e = PaidAdEvent(
            name=name,
            control=ad,
            data=dict(data),
            value=data["value"],
            precision=data["precision"],
            currency_code=data["currency_code"],
        )
    else:
        e = ft.Event(name=name, control=ad, data=data or None)
    if page is not None:
        _set_context(page)
    try:
        res = handler() if _param_count(handler) == 0 else handler(e)
        if inspect.isawaitable(res):
            await res
    except Exception:
        logger.exception("Error in %s handler of %s", f"on_{name}", type(ad).__name__)


async def _fire_paid(ad, page, cfg) -> None:
    if getattr(ad, "on_paid", None) is not None:
        await fire(
            ad,
            "paid",
            page,
            value=cfg.paid_value,
            precision=PrecisionType.ESTIMATED,
            currency_code="USD",
        )


# --------------------------------------------------------------------------- #
# Full-screen ads (interstitial, rewarded, rewarded interstitial, app open)
# --------------------------------------------------------------------------- #
_ACTIVE_PAGES: set = set()


class _FullScreenSession:
    def __init__(self, ad, page, rewarded: bool, on_finished=None):
        self.ad = ad
        self.page = page
        self.rewarded = rewarded
        self.cfg = DesktopTestMode.config()
        self.closed = False
        self.on_finished = on_finished
        self._tasks: list = []
        self.root: ft.Control | None = None
        self.close_btn: ft.Control | None = None
        self.counter: ft.Text | None = None

    # -- view ---------------------------------------------------------------
    def _build(self) -> ft.Control:
        cfg = self.cfg
        creative = pick_creative(cfg)
        layers = _creative_layers(creative, cfg, label_size=12)
        if cfg.timed:
            self.counter = ft.Text(
                f"{int(cfg.duration + 0.999)}s", size=14, color=ft.Colors.WHITE
            )
            layers.append(
                ft.Container(
                    content=self.counter,
                    bgcolor=ft.Colors.BLACK_54,
                    padding=6,
                    border_radius=12,
                    left=10,
                    top=10,
                )
            )
        self.close_btn = ft.Container(
            content=ft.IconButton(
                icon=ft.Icons.CLOSE,
                icon_color=ft.Colors.WHITE,
                tooltip="Close",
                on_click=self._on_x,
            ),
            bgcolor=ft.Colors.BLACK_54,
            border_radius=24,
            right=10,
            top=10,
            visible=cfg.close_button_delay <= 0,
        )
        layers.append(self.close_btn)
        # no left/top/right/bottom here: parent is a Container, not a Stack
        return ft.Stack(layers)

    # -- lifecycle ----------------------------------------------------------
    async def start(self) -> None:
        self.root = ft.Container(content=self._build(), **_FILL)
        self.page.overlay.append(self.root)
        self.page.update()
        await fire(self.ad, "open", self.page)
        await fire(self.ad, "impression", self.page)
        await _fire_paid(self.ad, self.page, self.cfg)
        if self.cfg.close_button_delay > 0:
            self._tasks.append(asyncio.ensure_future(self._reveal_x()))
        if self.cfg.timed:
            self._tasks.append(asyncio.ensure_future(self._timer()))

    async def _reveal_x(self) -> None:
        await asyncio.sleep(self.cfg.close_button_delay)
        if not self.closed and self.close_btn is not None:
            self.close_btn.visible = True
            self.close_btn.update()

    async def _timer(self) -> None:
        end = time.monotonic() + self.cfg.duration
        last = None
        while True:
            left = end - time.monotonic()
            if left <= 0:
                break
            shown = int(left + 0.999)
            if shown != last and self.counter is not None:
                last = shown
                self.counter.value = f"{shown}s"
                with contextlib.suppress(Exception):
                    self.counter.update()
            await asyncio.sleep(min(0.25, max(left, 0.01)))
        await self.finish("timer")

    async def _on_x(self, e=None) -> None:
        await self.finish("x")

    async def finish(self, reason: str) -> None:
        if self.closed:
            return
        self.closed = True
        for t in self._tasks:
            if t is not asyncio.current_task():
                t.cancel()
        try:
            self.page.overlay.remove(self.root)
            self.page.update()
        except Exception:
            logger.debug("Could not remove test ad overlay", exc_info=True)
        if self.rewarded and self._earned(reason):
            await fire(
                self.ad,
                "reward",
                self.page,
                type=self.cfg.reward_type,
                amount=self.cfg.reward_amount,
            )
        await fire(self.ad, "close", self.page)
        _ACTIVE_PAGES.discard(id(self.page))
        if self.on_finished is not None:
            try:
                await self.on_finished()
            except Exception:
                logger.exception("Error finishing desktop test ad")

    def _earned(self, reason: str) -> bool:
        if reason == "timer":
            return True
        if not self.cfg.timed:  # no timer: pressing X completes the ad
            return True
        return self.cfg.grant_reward_on_early_close


def _resolve_page(ad):
    page = getattr(ad, "_sim_page", None)
    if page is not None:
        return page
    page = current_page()
    if is_simulated(page):
        return page
    try:
        page = ad.page
    except Exception:
        return None
    return page if is_simulated(page) else None


def simulated_page(ad):
    """The page when ``ad`` must be simulated, otherwise ``None``."""
    return _resolve_page(ad)


async def _present(ad, page, rewarded: bool, on_finished=None) -> None:
    if id(page) in _ACTIVE_PAGES:
        raise RuntimeError("Another full-screen ad is currently showing.")
    _ACTIVE_PAGES.add(id(page))
    try:
        await _FullScreenSession(ad, page, rewarded, on_finished).start()
    except Exception:
        _ACTIVE_PAGES.discard(id(page))
        raise


def _state(ad) -> _State:
    st = getattr(ad, "_sim_state", None)
    if st is None:
        st = _State()
        ad._sim_state = st
    return st


def start_load(ad) -> None:
    """Schedule the simulated load of a full-screen ad service."""
    page = _resolve_page(ad)
    if page is None:
        return
    st = _state(ad)
    if st.loading:
        return
    st.loading = True
    ad._sim_page = page

    async def _load():
        cfg = DesktopTestMode.config()
        await asyncio.sleep(cfg.load_delay)
        st.loading = False
        st.loaded = True
        await fire(ad, "load", page, response_id="desktop-test", mediation_adapter=None)

    try:
        page.run_task(_load)
    except Exception:
        st.loading = False
        logger.debug("Could not schedule simulated load", exc_info=True)


async def show_fullscreen(ad, kind: str) -> None:
    """Simulated ``show()`` of a full-screen ad. ``kind`` is one of
    ``interstitial``, ``rewarded``, ``rewarded_interstitial``, ``app_open``."""
    page = _resolve_page(ad)
    st = _state(ad)
    name = type(ad).__name__
    if not st.loaded:
        raise RuntimeError(
            f"{name} is not loaded yet. Wait for on_load before calling show() "
            "(desktop test mode)."
        )
    if kind == "app_open":
        st.loaded = False
        reload = True
    else:
        if st.shown:
            raise RuntimeError(
                f"{name} can be shown only once. Create a new instance "
                "(desktop test mode)."
            )
        st.shown = True
        reload = False

    async def _after():
        if reload:
            start_load(ad)

    await _present(
        ad,
        page,
        rewarded=kind in ("rewarded", "rewarded_interstitial"),
        on_finished=_after,
    )


# -- app-open: simulated "foreground" via the page lifecycle ------------------ #
_LIFECYCLE_HOOKED: dict = {}


def hook_app_open_foreground(ad) -> None:
    """Fire ``on_foreground`` (and auto-show) when the window is restored."""
    page = _resolve_page(ad)
    if page is None or id(page) in _LIFECYCLE_HOOKED:
        return
    _LIFECYCLE_HOOKED[id(page)] = {"ads": [], "was_background": False}
    entry = _LIFECYCLE_HOOKED[id(page)]
    entry["ads"].append(ad)
    previous = getattr(page, "on_app_lifecycle_state_change", None)

    async def _handler(e):
        state = str(getattr(e, "state", getattr(e, "data", ""))).lower()
        if any(s in state for s in ("pause", "hide", "detach")):
            entry["was_background"] = True
        elif any(s in state for s in ("resume", "show")):
            was_bg, entry["was_background"] = entry["was_background"], False
            for a in list(entry["ads"]):
                await fire(a, "foreground", page)
                if (
                    was_bg
                    and getattr(a, "show_on_foreground", True)
                    and _state(a).loaded
                    and id(page) not in _ACTIVE_PAGES
                ):
                    await show_fullscreen(a, "app_open")
        if previous is not None:
            res = previous(e) if _param_count(previous) != 0 else previous()
            if inspect.isawaitable(res):
                await res

    try:
        page.on_app_lifecycle_state_change = _handler
    except Exception:  # pragma: no cover
        logger.debug("Could not hook app lifecycle", exc_info=True)
    else:
        return
    _LIFECYCLE_HOOKED.pop(id(page), None)


# --------------------------------------------------------------------------- #
# Banner / native ads
# --------------------------------------------------------------------------- #
_BANNER_SIZES = {
    BannerAdSize.BANNER: (320, 50),
    BannerAdSize.LARGE_BANNER: (320, 100),
    BannerAdSize.MEDIUM_RECTANGLE: (300, 250),
    BannerAdSize.FULL_BANNER: (468, 60),
    BannerAdSize.LEADERBOARD: (728, 90),
}
_LAYOUT_KEYS = (
    "margin", "expand", "visible", "opacity", "key", "data", "ref",
    "left", "top", "right", "bottom", "tooltip", "rotate", "scale", "offset",
)  # fmt: skip
_NEVER_FORWARD = ("on_click", "on_will_dismiss")  # no clicks on desktop


@ft.control
class DesktopTestBanner(ft.Container):
    """Stand-in used instead of banner / native ads on desktop."""


def _banner_size(kwargs: dict, page) -> tuple:
    width, height = kwargs.pop("width", None), kwargs.pop("height", None)
    template = kwargs.get("template_style")
    sizes = kwargs.get("sizes")
    if "template_style" in kwargs or "factory_id" in kwargs:  # native ad
        medium = (
            getattr(template, "template_type", NativeAdTemplateType.MEDIUM)
            == NativeAdTemplateType.MEDIUM
        )
        w, h = (360, 360) if medium else (360, 100)
    elif sizes:  # Ad Manager banner
        first = sizes[0]
        w, h = (
            (first.width, first.height)
            if isinstance(first, AdManagerBannerSize)
            else (320, 50)
        )
    elif kwargs.get("fluid"):
        w, h = 320, 100
    elif kwargs.get("adaptive") or kwargs.get("inline_adaptive"):
        pw = getattr(page, "width", None) or 360
        w, h = int(min(max(pw, 320), 728)), 60
    else:
        w, h = _BANNER_SIZES.get(kwargs.get("size"), (320, 50))
    return (width or w), (height or h)


def create_desktop_banner(cls_name: str, kwargs: dict) -> DesktopTestBanner:
    """Build the test banner returned instead of a real banner on desktop."""
    page = current_page()
    cfg = DesktopTestMode.config()
    kwargs = dict(kwargs)
    width, height = _banner_size(kwargs, page)
    creative = pick_creative(cfg)
    layers = _creative_layers(creative, cfg, label_size=8 if height < 80 else 11)
    layout = {k: kwargs.pop(k) for k in _LAYOUT_KEYS if k in kwargs}
    banner = DesktopTestBanner(
        content=ft.Stack(layers, width=width, height=height),
        width=width,
        height=height,
        clip_behavior=ft.ClipBehavior.HARD_EDGE,
        **layout,
    )
    for k in _NEVER_FORWARD:
        kwargs.pop(k, None)
    for k, v in kwargs.items():
        setattr(banner, k, v)
    banner._sim_page = page
    banner._sim_kind = cls_name

    async def _lifecycle():
        await asyncio.sleep(cfg.load_delay)
        await fire(banner, "load", page, response_id="desktop-test",
                   mediation_adapter=None)  # fmt: skip
        await fire(banner, "impression", page)
        await _fire_paid(banner, page, cfg)

    try:
        page.run_task(_lifecycle)
    except Exception:
        logger.debug("Could not schedule banner events", exc_info=True)
    return banner


def should_replace_banner() -> bool:
    return is_simulated(current_page())


# --------------------------------------------------------------------------- #
# Mixin for services (no registration with the client on desktop)
# --------------------------------------------------------------------------- #
class DesktopSimMixin:
    """
    Put before ``ft.Service`` / after it in the MRO of a service. On a desktop
    the service is *not* sent to the Flutter client (the client has no
    ``google_mobile_ads``); its methods are answered in Python instead.
    """

    def __post_init__(self, ref=None):
        page = current_page()
        self._sim_page = page if is_simulated(page) else None
        if self._sim_page is not None:
            # Never register with the page: the stock client has no AdMob
            # service. Newer Flet checks `_auto_register`; older Flet (0.8x)
            # registers inside `Service.init()`, so `init` is skipped too.
            self._auto_register = False
            self.init = lambda: None
        super().__post_init__(ref)
        if self._sim_page is not None:
            self.__dict__.pop("init", None)
            self._sim_created()

    def _sim_created(self) -> None:  # overridden by ad classes
        pass

    def _is_sim(self) -> bool:
        return _resolve_page(self) is not None


# --------------------------------------------------------------------------- #
# Simple services: consent, mobile ads, request configuration
# --------------------------------------------------------------------------- #
class _PreloadEntry:
    def __init__(self, unit_id: str, size: int):
        self.unit_id = unit_id
        self.size = max(int(size), 1)
        self.count = 0
        self.alive = True


class PreloaderSim:
    """Python implementation of ``AdPreloader`` for the simulation."""

    def __init__(self, service):
        self.service = service
        self.entries: dict = {}

    @property
    def page(self):
        return _resolve_page(self.service)

    async def _fill(self, key, entry: _PreloadEntry) -> None:
        cfg = DesktopTestMode.config()
        while entry.alive and entry.count < entry.size:
            await asyncio.sleep(cfg.load_delay)
            if not entry.alive:
                return
            entry.count += 1
            await fire(self.service, "preloaded", self.page, preload_id=key[0])

    def _spawn(self, key, entry) -> None:
        self.page.run_task(self._fill, key, entry)

    async def start(self, preload_id, ad_format, unit_id, buffer_size) -> None:
        key = (preload_id, ad_format.value)
        old = self.entries.get(key)
        if old:
            old.alive = False
        entry = _PreloadEntry(unit_id, buffer_size)
        self.entries[key] = entry
        self._spawn(key, entry)

    async def count(self, preload_id, ad_format) -> int:
        entry = self.entries.get((preload_id, ad_format.value))
        return entry.count if entry else 0

    async def show(self, preload_id, ad_format) -> None:
        key = (preload_id, ad_format.value)
        entry = self.entries.get(key)
        if entry is None or entry.count <= 0:
            raise RuntimeError("No preloaded ad is available.")
        page = self.page
        entry.count -= 1

        async def _after():
            if entry.count == 0:
                await fire(self.service, "exhausted", page, preload_id=preload_id)
            if entry.alive:
                self._spawn(key, entry)

        await _present(
            self.service,
            page,
            rewarded=ad_format.value == "rewarded",
            on_finished=_after,
        )

    async def destroy(self, preload_id, ad_format) -> None:
        entry = self.entries.pop((preload_id, ad_format.value), None)
        if entry:
            entry.alive = False
