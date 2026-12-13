"""Tests for the desktop test-ad simulation (no Flet client needed)."""

import asyncio
import unittest

import flet as ft
import flet_ads as fta
from flet.controls.context import _context_page


class _Registry:
    """Records services registered with the page (must stay empty on desktop)."""

    def __init__(self):
        self.registered = []

    def register_service(self, service):
        self.registered.append(service)


class FakePage:
    web = False
    width = 800

    def __init__(self, platform=ft.PagePlatform.WINDOWS):
        self.platform = platform
        self.overlay = []
        self._services = _Registry()
        self.on_app_lifecycle_state_change = None

    def update(self):
        pass

    def run_task(self, handler, *args, **kwargs):
        return asyncio.ensure_future(handler(*args, **kwargs))


def x_button(page):
    stack = page.overlay[0].content
    box = [
        c
        for c in stack.controls
        if isinstance(c, ft.Container) and isinstance(c.content, ft.IconButton)
    ][0]
    return box.content


def run(coro_fn, platform=ft.PagePlatform.WINDOWS):
    async def wrapper():
        page = FakePage(platform)
        _context_page.set(page)
        fta.DesktopTestMode.reset()
        fta.DesktopTestMode.configure(load_delay=0.01)
        await coro_fn(page)

    asyncio.run(wrapper())


def check_positions(ctrl, parent_is_stack_or_overlay):
    """left/top/right/bottom are legal only directly inside a Stack/overlay."""
    pos = [getattr(ctrl, k, None) for k in ("left", "top", "right", "bottom")]
    if any(v is not None for v in pos):
        assert (
            parent_is_stack_or_overlay
        ), f"{type(ctrl).__name__} positioned outside Stack"
    kids = []
    for name in ("content", "controls"):
        v = getattr(ctrl, name, None)
        if isinstance(v, list):
            kids += v
        elif isinstance(v, ft.Control):
            kids.append(v)
    for k in kids:
        check_positions(k, isinstance(ctrl, ft.Stack))


class DesktopTestModeTests(unittest.TestCase):
    def test_positioning_is_legal(self):
        async def t(page):
            ad = fta.InterstitialAd(unit_id="x")
            await asyncio.sleep(0.1)
            await ad.show()
            check_positions(page.overlay[0], True)  # overlay root may be positioned
            b = fta.BannerAd(unit_id="x")
            check_positions(b, False)

        run(t)

    def test_banner_is_replaced_on_desktop(self):
        async def t(page):
            b = fta.BannerAd(unit_id="x", size=fta.BannerAdSize.LARGE_BANNER)
            self.assertIsInstance(b, ft.Container)
            self.assertEqual((b.width, b.height), (320, 100))

        run(t)

    def test_banner_untouched_on_mobile(self):
        async def t(page):
            b = fta.BannerAd(unit_id="x")
            self.assertIsInstance(b, fta.BannerAd)

        run(t, ft.PagePlatform.ANDROID)

    def test_interstitial_untimed_flow(self):
        async def t(page):
            log = []

            async def loaded(e):
                log.append("load")
                await ad.show()

            ad = fta.InterstitialAd(
                unit_id="x",
                on_load=loaded,
                on_open=lambda e: log.append("open"),
                on_impression=lambda e: log.append("impression"),
                on_close=lambda e: log.append("close"),
            )
            await asyncio.sleep(0.1)
            self.assertEqual(len(page.overlay), 1)
            await x_button(page).on_click(None)
            self.assertEqual(len(page.overlay), 0)
            self.assertEqual(log, ["load", "open", "impression", "close"])
            with self.assertRaises(RuntimeError):
                await ad.show()

        run(t)

    def test_rewarded_timed_reward_and_early_close(self):
        async def t(page):
            fta.DesktopTestMode.configure(timed=True, duration=0.3)
            log = []
            r = fta.RewardedAd(
                unit_id="x",
                on_reward=lambda e: log.append(("reward", e.type, e.amount)),
                on_close=lambda e: log.append("close"),
            )
            await asyncio.sleep(0.1)
            await r.show()
            await asyncio.sleep(0.6)
            self.assertEqual(log, [("reward", "test_reward", 1), "close"])

            log.clear()
            r2 = fta.RewardedAd(
                unit_id="x",
                on_reward=lambda e: log.append("reward"),
                on_close=lambda e: log.append("close"),
            )
            await asyncio.sleep(0.1)
            await r2.show()
            await x_button(page).on_click(None)  # early close: no reward
            self.assertEqual(log, ["close"])

        run(t)

    def test_rewarded_untimed_x_grants_reward(self):
        async def t(page):
            log = []
            r = fta.RewardedAd(unit_id="x", on_reward=lambda e: log.append("reward"))
            await asyncio.sleep(0.1)
            await r.show()
            await x_button(page).on_click(None)
            self.assertEqual(log, ["reward"])

        run(t)

    def test_gray_placeholder_without_images(self):
        async def t(page):
            fta.DesktopTestMode.configure(use_images=False)
            ad = fta.InterstitialAd(unit_id="x")
            await asyncio.sleep(0.1)
            await ad.show()
            layers = page.overlay[0].content.controls
            self.assertFalse(
                any(
                    isinstance(c.content, ft.Image)
                    for c in layers
                    if isinstance(c, ft.Container)
                )
            )
            texts = [
                c.content.value
                for c in layers
                if isinstance(c, ft.Container) and isinstance(c.content, ft.Text)
            ]
            self.assertIn("Test ads for PC", texts)

        run(t)

    def test_services_are_not_sent_to_the_client(self):
        async def t(page):
            fta.InterstitialAd(unit_id="x")
            fta.RewardedAd(unit_id="x")
            fta.ConsentManager()
            fta.AdPreloader()
            self.assertEqual(page._services.registered, [])

        run(t)

    def test_support_services(self):
        async def t(page):
            cm = fta.ConsentManager()
            self.assertTrue(await cm.can_request_ads())
            self.assertEqual(
                await cm.get_consent_status(), fta.ConsentStatus.NOT_REQUIRED
            )
            await fta.RequestConfiguration().apply()
            self.assertEqual(await fta.MobileAds().get_version(), "desktop-test")

        run(t)

    def test_preloader(self):
        async def t(page):
            log = []
            pl = fta.AdPreloader(
                on_reward=lambda e: log.append("reward"),
                on_close=lambda e: log.append("close"),
            )
            fmt = fta.PreloadAdFormat.REWARDED
            await pl.start("p", fmt, "x", buffer_size=1)
            await asyncio.sleep(0.1)
            self.assertEqual(await pl.count("p", fmt), 1)
            await pl.show("p", fmt)
            await x_button(page).on_click(None)
            self.assertEqual(log, ["reward", "close"])

        run(t)


if __name__ == "__main__":
    unittest.main()
