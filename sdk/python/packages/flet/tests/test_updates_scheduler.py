"""Tests for the order of scheduled updates and for errors raised in them."""

import asyncio
import logging

import pytest

import flet as ft
from flet.controls.context import _context_page
from flet.messaging.connection import Connection
from flet.messaging.protocol import MessageAction
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub


class RecordingConnection(Connection):
    """Connection on the running event loop that keeps outbound messages."""

    def __init__(self):
        super().__init__()
        self.loop = asyncio.get_running_loop()
        self.pubsubhub = PubSubHub(loop=self.loop)
        self.messages = []

    def send_message(self, message):
        self.messages.append(message)

    def crashes(self) -> list[str]:
        """The errors reported to the client."""
        return [
            m.body.message
            for m in self.messages
            if m.action == MessageAction.SESSION_CRASHED
        ]


async def flush(turns: int = 10):
    """Lets the scheduler drain its queues."""
    for _ in range(turns):
        await asyncio.sleep(0)


async def render(component) -> tuple[Session, RecordingConnection]:
    """Renders a component as a new session's page."""
    conn = RecordingConnection()
    session = Session(conn)
    _context_page.set(session.page)
    session.page.render(component)
    session.get_page_patch()
    await flush()
    return session, conn


def texts(session: Session) -> set[str]:
    """The values of the page's `Text` controls."""
    return {c.value for c in session.index.values() if isinstance(c, ft.Text)}


@ft.observable
class Account:
    def __init__(self):
        self.user = "ada"


@pytest.mark.asyncio
async def test_parent_updates_before_the_child_it_removes():
    """A child whose parent stops showing it isn't rendered with the state that
    removed it, whatever order the two were scheduled in."""
    # The order used to be a set's, so it differed from run to run.
    for _ in range(50):
        account = Account()

        @ft.component
        def Profile(account):
            return ft.Text(account.user.upper())

        @ft.component
        def App(account=account, profile=Profile):
            state, _ = ft.use_state(account)
            return ft.Text("Sign in") if state.user is None else profile(state)

        session, conn = await render(App)
        assert texts(session) == {"ADA"}

        account.user = None
        await flush()

        assert conn.crashes() == []
        assert texts(session) == {"Sign in"}


@pytest.mark.asyncio
async def test_updates_run_from_the_top_of_the_tree_down():
    """Scheduled controls update in the order of their depth."""
    conn = RecordingConnection()
    session = Session(conn)
    updated = []

    class Probe(ft.Column):
        def update(self):
            updated.append(self.data)

    inner = Probe(data="inner")
    middle = Probe(data="middle", controls=[inner])
    outer = Probe(data="outer", controls=[middle])
    session.page.controls = [outer]
    session.get_page_patch()

    for control in (inner, outer, middle):
        session.schedule_update(control)
    await flush()

    assert updated == ["outer", "middle", "inner"]


@pytest.mark.asyncio
async def test_failed_update_is_reported_and_the_rest_still_run(caplog):
    """An update that raises is logged and reported to the client. The others in
    its batch, the effects and later updates still run."""
    setters = {}
    effects = []

    @ft.component
    def Bad():
        broken, setters["bad"] = ft.use_state(False)
        if broken:
            raise ValueError("render failed")
        return ft.Text("bad")

    @ft.component
    def Good(name):
        n, setters[name] = ft.use_state(0)
        ft.use_effect(lambda: effects.append((name, n)), [n])
        return ft.Text(f"{name} {n}")

    @ft.component
    def App():
        return ft.Column([Good("first"), Bad(), Good("last")])

    session, conn = await render(App)
    effects.clear()

    with caplog.at_level(logging.ERROR, logger="flet"):
        setters["first"](1)
        setters["bad"](True)
        setters["last"](1)
        await flush()

    [message] = conn.crashes()
    assert message.startswith("render failed\n")
    assert "ValueError" in message
    [record] = [r for r in caplog.records if r.name == "flet"]
    assert "Bad" in record.getMessage()
    assert {"first 1", "last 1"} <= texts(session)
    assert sorted(effects) == [("first", 1), ("last", 1)]

    setters["first"](2)
    await flush()
    assert "first 2" in texts(session)
