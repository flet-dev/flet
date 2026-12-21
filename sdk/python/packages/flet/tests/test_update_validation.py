import asyncio
import gc
from dataclasses import dataclass, field
from typing import Any

import msgpack
import pytest

import flet as ft
from flet.controls.base_control import control
from flet.controls.context import _context_page
from flet.messaging.connection import Connection
from flet.messaging.protocol import MessageAction, configure_encode_object_for_msgpack
from flet.messaging.session import Session
from flet.pubsub.pubsub_hub import PubSubHub
from flet.utils.validation import validate


def _encode(message):
    """Encode a message, which also records the snapshots the next diff uses."""
    return msgpack.packb(
        message, default=configure_encode_object_for_msgpack(ft.BaseControl)
    )


class _RecordingConnection(Connection):
    """A connection that encodes messages like a real one and keeps them."""

    def __init__(self):
        """Start with no messages."""
        super().__init__()
        self.pubsubhub = PubSubHub()
        self.patches = []
        self.crashes = []
        """Messages of the `SESSION_CRASHED` messages sent, which cover the app."""
        self.fail = False
        """Whether sending raises before the message is encoded."""

    def send_message(self, message):
        """Encode a message and record the patch or crash report in it."""
        if self.fail:
            raise ConnectionError("connection lost")
        _encode([message.action, message.body])
        if hasattr(message.body, "patch"):
            self.patches.append(message.body.patch)
        if message.action == MessageAction.SESSION_CRASHED:
            self.crashes.append(message.body.message)

    def take_ops(self):
        """Return `(property or index, value)` of every operation sent so far."""
        ops = [op for patch in self.patches for op in patch[1:]]
        self.patches.clear()
        return [(op[2], getattr(op[3], "value", op[3])) for op in ops]


def _render(*controls) -> Session:
    """Return a session whose client already has `controls` on its page."""
    session = Session(_RecordingConnection())
    session.page.controls = list(controls)
    _encode(session.get_page_patch())
    return session


def _slider(value=5):
    """Return a slider that is invalid when `value` is above 10."""
    return ft.Slider(value=value, min=0, max=10)


@control("Tracked")
class _Tracked(ft.Control):
    """A control that records its lifecycle and can fail in `before_update()`."""

    fail: bool = False
    controls: list[ft.Control] = field(default_factory=list)
    log: Any = field(default_factory=list, metadata={"skip": True})

    def build(self):
        """Record the call."""
        self.log.append("build")

    def before_update(self):
        """Fail if asked to."""
        if self.fail:
            raise ValueError("tracked failed")

    def did_mount(self):
        """Record the call."""
        self.log.append("mount")

    def will_unmount(self):
        """Record the call."""
        self.log.append("unmount")


@control("Adopting")
class _Adopting(ft.Control):
    """A control whose `build()` moves another control into it."""

    controls: list[ft.Control] = field(default_factory=list)
    adopt: Any = field(default=None, metadata={"skip": True})

    def build(self):
        """Take the control to adopt."""
        self.controls.append(self.adopt)


class TestHeldBackControl:
    """A control on the page that becomes invalid."""

    def test_is_left_out_of_the_update(self):
        """Valid changes are sent, the invalid control's once it's fixed."""
        text, slider = ft.Text("a"), _slider()
        session = _render(text, slider)
        sent = session.connection.take_ops

        text.value, slider.value = "b", 50
        with pytest.raises(ValueError, match="value \\(50\\) must be less"):
            session.page.update()
        assert sent() == [("value", "b")]

        slider.value = 7
        session.page.update()
        assert sent() == [("value", 7)]

    def test_error_is_raised_once(self):
        """While the control stays invalid, updates of the rest go through."""
        text, slider = ft.Text("a"), _slider(5)
        session = _render(text, slider)
        sent = session.connection.take_ops

        slider.value = 50
        with pytest.raises(ValueError):
            session.page.update()
        text.value = "b"
        session.page.update()
        assert sent() == [("value", "b")]

    def test_new_or_returning_error_is_raised(self):
        """A different error is raised, and so is the same one after a recovery."""
        slider = _slider()
        session = _render(slider)
        for value in (50, 60):
            slider.value = value
            with pytest.raises(ValueError, match=f"value \\({value}\\)"):
                session.page.update()
        slider.value = 7
        session.page.update()
        slider.value = 60
        with pytest.raises(ValueError, match="value \\(60\\)"):
            session.page.update()

    def test_error_is_raised_again_after_the_control_was_added_again(self):
        """A control fixed while it's off the page starts afresh."""
        slider = _slider()
        session = _render(ft.Text("a"), slider)
        slider.value = 50
        with pytest.raises(ValueError):
            session.page.update()
        session.page.remove(slider)
        slider.value = 5
        session.page.add(slider)
        slider.value = 50
        with pytest.raises(ValueError, match="value \\(50\\)"):
            session.page.update()

    def test_errors_of_several_controls_are_raised_together(self):
        """One error lists the controls that fail for the first time, no others."""
        sliders = [_slider(), _slider(), _slider()]
        session = _render(*sliders)
        sliders[0].value = 40
        with pytest.raises(ValueError, match="value \\(40\\)"):
            session.page.update()

        sliders[1].value, sliders[2].value = 50, 60
        with pytest.raises(ValueError) as error:
            session.page.update()
        assert "value (50)" in str(error.value)
        assert "value (60)" in str(error.value)
        assert "value (40)" not in str(error.value)
        assert error.value.__cause__ is not None

    def test_error_is_kept_when_the_update_is_dropped(self):
        """An error that another one replaced is raised by the next update."""
        slider, column = _slider(), ft.Column(controls=[ft.Text("x")])
        session = _render(slider, column)
        slider.value = 50
        column.controls.append(_slider(77))
        with pytest.raises(ValueError, match="value \\(77\\)"):
            session.page.update()
        column.controls.pop()
        with pytest.raises(ValueError, match="value \\(50\\)"):
            session.page.update()

    def test_event_handlers_keep_running(self):
        """A handler that updates twice runs to its end, and the error shows once."""
        text, slider, done = ft.Text("a"), _slider(), []
        session = _render(text, slider)

        def on_change(e):
            """Update while the slider is invalid."""
            text.value += "!"
            session.page.update()
            done.append(text.value)

        slider.on_change = on_change
        slider.value = 50
        trigger = session._Session__trigger_event
        for _ in range(3):
            asyncio.run(trigger(slider, "change", None))
        assert done == ["a!!", "a!!!"]
        assert len(session.connection.crashes) == 1

    @pytest.mark.parametrize("nested", [False, True])
    def test_child_moved_out_of_it_stays_mounted(self, nested):
        """The move waits for the control, so the child keeps its events."""
        child = _Tracked()
        held, other = _Tracked(controls=[child]), ft.Column(controls=[ft.Text("x")])
        session = _render(held, other)

        held.fail = True
        held.controls.remove(child)
        other.controls.append(ft.Row(controls=[child]) if nested else child)
        with pytest.raises(ValueError, match="tracked failed"):
            session.page.update()
        assert session.connection.take_ops() == []
        assert child.log == ["build", "mount"]

        held.fail = False
        session.page.update()
        assert session.index[child._i] is child
        assert "unmount" not in child.log

    def test_child_moved_by_build_stays_mounted(self):
        """A move that `build()` of an added control makes waits for the control."""
        child = _Tracked()
        held = _Tracked(controls=[child])
        session = _render(held)

        held.fail = True
        held.controls.remove(child)
        session.page.controls.append(_Adopting(adopt=child))
        with pytest.raises(ValueError, match="tracked failed"):
            session.page.update()
        assert session.connection.take_ops() == []
        assert child.parent is held

        held.fail = False
        session.page.update()
        assert session.index[child._i] is child
        assert "unmount" not in child.log

    @pytest.mark.parametrize("invalid_first", [True, False])
    def test_controls_given_to_update_are_all_sent(self, invalid_first):
        """`page.update(*controls)` sends the valid ones whatever their order."""
        text, slider = ft.Text("a"), _slider()
        session = _render(text, slider)
        text.value, slider.value = "changed", 50
        controls = (slider, text) if invalid_first else (text, slider)
        with pytest.raises(ValueError, match="value \\(50\\)"):
            session.page.update(*controls)
        assert session.connection.take_ops() == [("value", "changed")]

    @pytest.mark.parametrize("source_first", [True, False])
    def test_child_moved_to_another_target_waits(self, source_first):
        """`page.update(*controls)` holds back the move whole, like a page update."""
        child = _Tracked()
        held = _Tracked(controls=[child])
        other = ft.Column(controls=[ft.Text("x")])
        session = _render(held, other)

        held.fail = True
        held.controls.remove(child)
        other.controls.append(child)
        targets = (held, other) if source_first else (other, held)
        with pytest.raises(ValueError, match="tracked failed"):
            session.page.update(*targets)
        assert session.connection.take_ops() == []

        held.fail = False
        session.page.update()
        assert session.index[child._i] is child
        assert "unmount" not in child.log

    @pytest.mark.parametrize("source_first", [True, False])
    def test_child_moved_between_valid_targets_stays_mounted(self, source_first):
        """A move between two controls given to `page.update()` keeps the child."""
        child = _Tracked()
        source = ft.Column(controls=[child])
        target = ft.Column(controls=[ft.Text("x")])
        session = _render(source, target)

        source.controls.remove(child)
        target.controls.append(child)
        session.page.update(*((source, target) if source_first else (target, source)))
        assert session.index[child._i] is child
        assert "unmount" not in child.log

    @pytest.mark.parametrize("source_first", [True, False])
    def test_child_moved_from_target_that_adds_invalid_control_waits(
        self, source_first
    ):
        """A target that can't be sent at all holds back the other half too."""
        child = _Tracked()
        source = ft.Column(controls=[child])
        target = ft.Column(controls=[ft.Text("x")])
        session = _render(source, target)

        source.controls.remove(child)
        slider = _slider(50)
        source.controls.append(slider)
        target.controls.append(child)
        targets = (source, target) if source_first else (target, source)
        with pytest.raises(ValueError, match="value \\(50\\)"):
            session.page.update(*targets)
        assert session.connection.take_ops() == []

        slider.value = 5
        session.page.update(*targets)
        assert session.index[child._i] is child
        assert "unmount" not in child.log

    @pytest.mark.parametrize("first_target_first", [True, False])
    def test_chain_of_moves_waits_for_held_back_control(self, first_target_first):
        """A move held back holds back the moves that depend on it."""
        first, second = _Tracked(), _Tracked()
        a = _Tracked(controls=[first])
        b = ft.Column(controls=[second])
        c = ft.Column()
        session = _render(a, b, c)

        a.fail = True
        a.controls.remove(first)
        b.controls.remove(second)
        b.controls.append(first)
        c.controls.append(second)
        targets = (a, b, c) if first_target_first else (c, b, a)
        with pytest.raises(ValueError, match="tracked failed"):
            session.page.update(*targets)
        assert session.connection.take_ops() == []

        a.fail = False
        session.page.update(*targets)
        assert session.index[first._i] is first
        assert session.index[second._i] is second
        assert "unmount" not in first.log + second.log

    @pytest.mark.parametrize("left_first", [True, False])
    def test_errors_are_raised_when_moves_hold_back_every_patch(self, left_first):
        """Two controls whose moves wait for each other's invalid control still
        report both errors, once."""
        x, y = _Tracked(), _Tracked()
        a, b = _Tracked(controls=[x]), _Tracked(controls=[y])
        left, right = ft.Row([a]), ft.Row([b])
        session = _render(left, right)

        a.fail = b.fail = True
        a.controls.clear()
        b.controls.clear()
        left.controls.append(y)
        right.controls.append(x)
        targets = (left, right) if left_first else (right, left)
        with pytest.raises(ValueError, match="tracked failed") as raised:
            session.page.update(*targets)
        assert str(raised.value).count("tracked failed") == 2
        assert session.connection.take_ops() == []

        session.page.update(*targets)
        assert session.connection.take_ops() == []

    def test_child_moved_into_it_stays_mounted(self):
        """The move waits for the control, so the child isn't removed meanwhile."""
        child = _Tracked()
        held = _Tracked(controls=[_Tracked()])
        other = ft.Column(controls=[child, ft.Text("x")])
        session = _render(held, other)

        held.fail = True
        other.controls.remove(child)
        held.controls.append(child)
        with pytest.raises(ValueError, match="tracked failed"):
            session.page.update()
        held.fail = False
        session.page.update()
        assert session.index[child._i] is child
        assert "unmount" not in child.log


@dataclass
class _Plain:
    """A dataclass whose changes are tracked by `__changes`."""

    a: int = 1
    b: int = 1


def _add_gradient_color(box, page):
    """Change a list of a value object in place."""
    box.gradient.colors.append(ft.Colors.GREEN)


def _replace_gradient(box, page):
    """Replace a value object."""
    box.gradient = ft.LinearGradient(colors=[ft.Colors.RED, ft.Colors.BLACK])


def _remove_gradient(box, page):
    """Remove a value object."""
    box.gradient = None


def _set_border(box, page):
    """Set a value object the client has no value for."""
    box.border_radius = ft.BorderRadius.all(3)


def _replace_shadow(box, page):
    """Replace a list of value objects."""
    box.shadow = [ft.BoxShadow(blur_radius=2), ft.BoxShadow(blur_radius=3)]


def _remove_shadow(box, page):
    """Remove a list of value objects."""
    box.shadow = None


def _change_fonts(box, page):
    """Change a dict in place."""
    page.fonts["b"] = "y.ttf"


def _remove_fonts(box, page):
    """Remove a dict."""
    page.fonts = None


class TestDroppedUpdate:
    """An update that fails as a whole, because of an invalid control it adds."""

    @pytest.mark.parametrize(
        "edit",
        [
            _add_gradient_color,
            _replace_gradient,
            _remove_gradient,
            _set_border,
            _replace_shadow,
            _remove_shadow,
            _change_fonts,
            _remove_fonts,
        ],
    )
    def test_retry_matches_an_update_that_never_failed(self, edit):
        """The failed update leaves no trace in the patch sent after it."""

        def run(invalid):
            """Return the operations sent for `edit`, after a failure if `invalid`."""
            box = ft.Container(
                gradient=ft.LinearGradient(colors=[ft.Colors.RED, ft.Colors.BLUE]),
                shadow=[ft.BoxShadow(blur_radius=1)],
                badge="1",
            )
            row = ft.Row(controls=[ft.Text("x"), ft.Text("y")])
            last = ft.Column(controls=[ft.Text("z")])
            session = _render(box, row, last)
            session.page.fonts = {"a": "x.ttf"}
            session.page.update()
            session.connection.patches.clear()

            edit(box, session.page)
            box.badge = None
            row.controls.reverse()
            row.spacing = 3
            last.controls.append(_slider(50 if invalid else 3))
            if invalid:
                for _ in range(2):
                    with pytest.raises(ValueError):
                        session.page.update()
                assert session.connection.patches == []
                last.controls[-1].value = 3
            session.page.update()
            # Controls are compared by type, as each run creates its own.
            return [
                [getattr(item, "_c", item) for item in op]
                for op in session.connection.patches[-1][1:]
            ]

        assert run(invalid=True) == run(invalid=False)

    def test_change_made_during_it_keeps_the_client_value(self):
        """Fields changed while the update fails are still sent later."""
        plain = _Plain()
        first, last = ft.Text("x", data=None), _Tracked()
        holder = ft.Container(content=first)
        holder._internals["plain"] = plain
        session = _render(holder, last, ft.Column(controls=[ft.Text("z")]))
        column = session.page.controls[-1]
        session.connection.patches.clear()

        def before_update():
            """Change fields after the diff has read them."""
            if plain.a == 2:
                plain.a, plain.b = 3, 4

        object.__setattr__(last, "before_update", before_update)
        plain.a = 2
        column.controls.append(_slider(50))
        with pytest.raises(ValueError):
            session.page.update()
        column.controls.pop()
        plain.a = 2
        object.__setattr__(last, "before_update", lambda: None)
        session.page.update()
        ops = session.connection.take_ops()
        assert ("a", 2) in ops
        assert ("b", 4) in ops

    def test_build_runs_once(self):
        """Controls built by a dropped update aren't built again by the next one."""
        column, added = ft.Column(controls=[ft.Text("x")]), _Tracked()
        session = _render(column)
        column.controls += [added, _slider(50)]
        for _ in range(2):
            with pytest.raises(ValueError):
                session.page.update()
        column.controls[-1].value = 3
        session.page.update()
        assert added.log == ["build", "mount"]

        column.controls.remove(added)
        session.page.update()
        column.controls.append(added)
        session.page.update()
        assert added.log == ["build", "mount", "unmount", "build", "mount"]


_clicks = []
"""The count `_counter` rendered last."""


@ft.component
def _counter():
    """A button that counts its clicks."""
    count, set_count = ft.use_state(0)
    _clicks[:] = [count]
    return ft.Button(str(count), on_click=lambda: set_count(count + 1))


class TestFailedRender:
    """A component that renders an invalid control again."""

    def test_child_component_keeps_its_state(self):
        """A child component still updates after its parent's render failed."""

        async def main():
            """Make the parent render an invalid slider, then click the child."""
            session = _render()
            _context_page.set(session.page)
            session.connection.loop = asyncio.get_running_loop()
            setters = []

            @ft.component
            def app():
                """A counter, then a slider."""
                value, set_value = ft.use_state(5)
                setters[:] = [set_value]
                return ft.Column([_counter(), _slider(value)])

            session.page.render(app)
            await asyncio.sleep(0.01)
            session.connection.take_ops()
            setters[0](50)
            await asyncio.sleep(0.01)
            gc.collect()
            assert session.connection.take_ops() == []

            counter = next(
                c
                for c in session.index.values()
                if isinstance(c, ft.Component) and c.fn is _counter.__wrapped__
            )
            assert not counter._stale
            assert all(hook.component is counter for hook in counter._state.hooks)

            button = next(c for c in session.index.values() if isinstance(c, ft.Button))
            await session._Session__trigger_event(button, "click", None)
            await asyncio.sleep(0.01)
            assert _clicks == [1]
            assert session.connection.take_ops() == [("content", "1")]
            session._Session__updates_task.cancel()

        asyncio.run(main())

    @pytest.mark.parametrize("read_by", ["argument", "use_state", "use_context"])
    def test_child_component_keeps_observable_subscription(self, read_by):
        """A child component still follows its observable after a failed render,
        whether it gets the observable as an argument or from a hook."""

        class Model(ft.Observable):
            """An observable with one value."""

            def __init__(self):
                """Start at 1."""
                super().__init__()
                self.value = 1

        model = Model()
        model_context = ft.create_context(model)

        @ft.component
        def show(m=None):
            """Show the model's value, read the way the test is about."""
            if read_by == "use_state":
                m, _ = ft.use_state(lambda: model)
            elif read_by == "use_context":
                m = ft.use_context(model_context)
            return ft.Text(str(m.value))

        async def main():
            """Make the parent render an invalid slider, then change the model."""
            session = _render()
            _context_page.set(session.page)
            session.connection.loop = asyncio.get_running_loop()
            setters = []

            @ft.component
            def app():
                """The model's value, then a slider."""
                value, set_value = ft.use_state(5)
                setters[:] = [set_value]
                child = show(model) if read_by == "argument" else show()
                return model_context(model, lambda: ft.Column([child, _slider(value)]))

            session.page.render(app)
            await asyncio.sleep(0.01)
            session.connection.take_ops()
            model.value = 2
            await asyncio.sleep(0.01)
            assert session.connection.take_ops() == [("value", "2")]

            setters[0](50)
            await asyncio.sleep(0.01)
            gc.collect()
            assert session.connection.take_ops() == []

            mounted = next(
                c
                for c in session.index.values()
                if isinstance(c, ft.Component) and c.fn is show.__wrapped__
            )
            subscriptions = mounted._state.observable_subscriptions
            assert len(subscriptions) == 1
            assert subscriptions[0].component is mounted

            model.value = 3
            await asyncio.sleep(0.01)
            assert session.connection.take_ops() == [("value", "3")]
            session._Session__updates_task.cancel()

        asyncio.run(main())

    @pytest.mark.parametrize("effect_in", ["child", "parent"])
    def test_effect_follows_the_last_successful_render(self, effect_in):
        """A failed render leaves the effect of the last successful render active,
        and the render that recovers replaces it once."""
        log = []

        def use_name_effect(name):
            """Log the setup and cleanup of an effect that depends on `name`."""

            def setup():
                """Log the setup and return the cleanup."""
                log.append(f"setup {name}")
                return lambda: log.append(f"cleanup {name}")

            ft.use_effect(setup, [name])

        @ft.component
        def profile(name):
            """Show `name`, with the effect if the test puts it here."""
            if effect_in == "child":
                use_name_effect(name)
            return ft.Text(name)

        async def main():
            """Change the name with an invalid slider, then fix only the slider."""
            session = _render()
            _context_page.set(session.page)
            session.connection.loop = asyncio.get_running_loop()
            setters = []

            @ft.component
            def app():
                """A profile, then a slider."""
                name, set_name = ft.use_state("Alice")
                value, set_value = ft.use_state(5)
                setters[:] = [set_name, set_value]
                if effect_in == "parent":
                    use_name_effect(name)
                return ft.Column([profile(name), _slider(value)])

            session.page.render(app)
            await asyncio.sleep(0.01)
            assert log == ["setup Alice"]

            setters[0]("Bob")
            setters[1](50)
            await asyncio.sleep(0.01)
            assert log == ["setup Alice"]

            setters[1](5)
            await asyncio.sleep(0.01)
            assert log == ["setup Alice", "cleanup Alice", "setup Bob"]
            session._Session__updates_task.cancel()

        asyncio.run(main())


class TestFailedSend:
    """An update whose patch can't be sent."""

    def test_changes_are_sent_again(self):
        """The changes stay pending, so the next update sends them."""
        text = ft.Text("a")
        session = _render(text)
        text.value = "b"
        session.connection.fail = True
        with pytest.raises(ConnectionError):
            session.page.update()
        session.connection.fail = False
        session.page.update()
        assert session.connection.take_ops() == [("value", "b")]

    def test_inserted_control_is_taken_back(self):
        """The control isn't on the page, and nothing is removed from the client."""
        text, added = ft.Text("a"), ft.Text("b")
        session = _render(text)
        session.connection.fail = True
        with pytest.raises(ConnectionError):
            session.page.insert(0, added)
        assert session.page.controls == [text]
        assert added.parent is None

        session.connection.fail = False
        session.page.update()
        assert session.connection.take_ops() == []
        session.page.insert(0, added)
        assert session.connection.take_ops() == [(0, "b")]

    @pytest.mark.parametrize("error", ["encoding", "connection"])
    @pytest.mark.parametrize(
        "before_retry", ["nothing", "deleted", "moved on", "moved on and sent"]
    )
    def test_control_moved_by_a_partly_sent_update(self, error, before_retry):
        """A control whose addition was sent before the update failed is moved, not
        mounted again, and its removal sent later unmounts it only if it was deleted
        meanwhile, even when it was moved on and that move was sent first."""
        child = _Tracked()
        source, destination = ft.Column([child]), ft.Column([ft.Text("x")])
        third = ft.Column()
        session = _render(source, destination, third)
        child.log.clear()
        send = session.connection.send_message

        def fail_second_send(message):
            """Send this message, and fail to send the next one."""
            send(message)
            session.connection.fail = True

        source.controls.remove(child)
        destination.controls.append(child)
        if error == "encoding":
            source.spacing = 2**80
        else:
            session.connection.send_message = fail_second_send
        with pytest.raises((OverflowError, ConnectionError)):
            session.page.update(destination, source)
        session.connection.send_message = send
        session.connection.fail = False
        source.spacing = 10

        if before_retry != "nothing":
            destination.controls.remove(child)
        if before_retry.startswith("moved on"):
            third.controls.append(child)
        if before_retry == "moved on and sent":
            session.page.update(destination, third)
        session.page.update()
        lifecycle = [call for call in child.log if call != "build"]
        if before_retry == "deleted":
            assert child._i not in session.index
            assert lifecycle == ["unmount"]
        else:
            assert session.index[child._i] is child
            assert lifecycle == []


class TestFailedAddition:
    """Page methods given an invalid control."""

    @pytest.mark.parametrize("method", ["add", "insert"])
    def test_controls_are_not_added(self, method):
        """None of them stays in the page, and later updates go through."""
        text = ft.Text("a")
        session = _render(text)
        page = session.page
        args = (_slider(50), ft.Text("b"))
        with pytest.raises(ValueError):
            page.add(*args) if method == "add" else page.insert(0, *args)
        assert page.controls == [text]
        assert all(control.parent is None for control in args)
        page.add(ft.Text("fallback"))
        assert session.connection.take_ops() == [(1, "fallback")]

    def test_controls_already_on_the_page_stay(self):
        """A control given again keeps the place it had."""
        first, last = ft.Text("a"), ft.Text("z")
        session = _render(first, last)
        with pytest.raises(ValueError):
            session.page.add(first, _slider(50))
        assert session.page.controls == [first, last]

    def test_controls_are_added_when_another_one_is_invalid(self):
        """The error of a control on the page doesn't undo the addition."""
        slider = _slider()
        session = _render(slider)
        slider.value = 50
        with pytest.raises(ValueError):
            session.page.add(ft.Text("b"))
        assert len(session.page.controls) == 2
        assert session.connection.take_ops() == [(1, "b")]

    def test_dialog_can_be_fixed_and_shown(self):
        """It isn't left open, so it can be shown again, like any other dialog."""
        dialog = ft.AlertDialog(on_dismiss=lambda e: None)
        handler = dialog.on_dismiss
        session = _render(ft.Text("a"))
        with pytest.raises(ValueError):
            session.page.show_dialog(dialog)
        assert not dialog.open
        assert dialog.on_dismiss is handler
        assert dialog.parent is None

        session.page.show_dialog(ft.SnackBar("hi"))
        dialog.title = "Fixed"
        session.page.show_dialog(dialog)
        assert len(session.connection.patches) == 2

    @pytest.mark.parametrize("closed_first", [True, False])
    def test_use_dialog_drops_it(self, closed_first, caplog):
        """A dialog that never opened doesn't stop the hook's later ones."""

        async def main():
            """Render an invalid dialog, then a valid one of another type."""
            session = _render()
            _context_page.set(session.page)
            session.connection.loop = asyncio.get_running_loop()
            dialogs = [None, ft.AlertDialog()]
            if closed_first:
                dialogs.append(None)
            dialogs.append(ft.SnackBar("ok"))
            select = []

            @ft.component
            def app():
                """Show the selected dialog."""
                index, set_index = ft.use_state(0)
                select[:] = [set_index]
                ft.use_dialog(dialogs[index])
                return ft.Text(str(index))

            session.page.render(app)
            for index in range(1, len(dialogs)):
                await asyncio.sleep(0.01)
                select[0](index)
            await asyncio.sleep(0.01)
            assert session.connection.crashes == []
            assert len(caplog.records) == 1
            assert session.page._dialogs.controls == [dialogs[-1]]
            assert dialogs[-1]._i in session.index
            session._Session__updates_task.cancel()

        asyncio.run(main())

    def test_controls_stay_when_they_were_sent(self):
        """An error raised after the patch was sent doesn't remove them."""
        session = _render(ft.Text("a"))
        added = _Tracked()
        object.__setattr__(added, "did_mount", lambda: 1 / 0)
        with pytest.raises(ZeroDivisionError):
            session.page.add(added)
        assert session.page.controls[-1] is added


class TestBackgroundUpdate:
    """An update that the updates scheduler runs, such as a component's."""

    def test_invalid_control_is_logged_and_the_app_kept(self, caplog):
        """The app isn't covered with the error screen, and later updates run."""

        async def main():
            """Schedule an invalid change, then a valid one."""
            text, slider = ft.Text("a"), _slider()
            session = _render(text, slider)
            session.connection.loop = asyncio.get_running_loop()
            session.start_updates_scheduler()
            task = session._Session__updates_task
            slider.value = 50
            session.schedule_update(slider)
            await asyncio.sleep(0.01)
            text.value = "b"
            session.schedule_update(text)
            await asyncio.sleep(0.01)
            assert session.connection.crashes == []
            assert [r.exc_info[0] for r in caplog.records] == [ValueError]
            assert session.connection.take_ops() == [("value", "b")]
            assert not task.done()
            task.cancel()

        asyncio.run(main())

    def test_error_of_a_validated_part_is_logged(self, caplog):
        """A control that validates its own parts in `before_update()` is held back."""

        async def main():
            """Make a part invalid, then fix it."""
            part = _slider()
            holder = _Tracked()
            object.__setattr__(holder, "before_update", lambda: validate(part))
            session = _render(holder)
            session.connection.loop = asyncio.get_running_loop()
            session.start_updates_scheduler()
            task = session._Session__updates_task
            part.value = 50
            holder.fail = True
            session.schedule_update(holder)
            await asyncio.sleep(0.01)
            assert session.connection.crashes == []
            assert [r.exc_info[0] for r in caplog.records] == [ValueError]
            part.value = 7
            session.schedule_update(holder)
            await asyncio.sleep(0.01)
            assert session.connection.take_ops() == [("fail", True)]
            task.cancel()

        asyncio.run(main())

    @pytest.mark.parametrize("error", [ZeroDivisionError, ValueError])
    def test_other_error_is_reported(self, error):
        """An error that isn't a failed validation shows the error screen."""

        def fail():
            """Raise the error, as the app's own code would."""
            raise error("app error")

        async def main():
            """Schedule an update of a control that can't be updated."""
            text = _Tracked()
            session = _render(text)
            session.connection.loop = asyncio.get_running_loop()
            session.start_updates_scheduler()
            task = session._Session__updates_task
            object.__setattr__(text, "before_update", fail)
            text.fail = True
            session.schedule_update(text)
            await asyncio.sleep(0.01)
            assert len(session.connection.crashes) == 1
            assert not task.done()
            task.cancel()

        asyncio.run(main())


def test_frozen_marker_survives_a_failure():
    """`_before_update_safe()` puts `_frozen` back when validation raises."""
    slider = _slider(50)
    slider._frozen = True
    with pytest.raises(ValueError):
        slider._before_update_safe()
    assert slider._frozen is True
