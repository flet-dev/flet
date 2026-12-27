import pytest

import flet as ft


def _validate(**kwargs):
    """Validates a selectable group of the buttons `a` and `b`, changed by `kwargs`."""
    defaults = {
        "selectable": True,
        "selected": {"a"},
        "items": [
            ft.ButtonGroupItem("A", value="a"),
            ft.ButtonGroupItem("B", value="b"),
        ],
    }
    ft.ButtonGroup(**{**defaults, **kwargs})._before_update_safe()


class TestSelection:
    """`ButtonGroup.selected` follows the group's selection rules."""

    def test_empty(self):
        """An empty selection needs `allow_empty_selection`."""
        with pytest.raises(ValueError, match="allow_empty_selection"):
            _validate(selected=set())
        _validate(selected=set(), allow_empty_selection=True)

    def test_multiple(self):
        """Two selected buttons need `allow_multiple_selection`."""
        with pytest.raises(ValueError, match="allow_multiple_selection"):
            _validate(selected={"a", "b"})
        _validate(selected={"a", "b"}, allow_multiple_selection=True)

    def test_not_selectable(self):
        """A group that isn't selectable has no selection rules."""
        _validate(selectable=False, selected=set())


class TestItemValues:
    """The buttons of a selectable group have their own values."""

    @pytest.mark.parametrize("value", [None, "a"])
    def test_missing_or_repeated(self, value):
        """A missing or repeated value raises an error in a selectable group only."""
        items = [
            ft.ButtonGroupItem("A", value="a"),
            ft.ButtonGroupItem("B", value=value),
        ]
        with pytest.raises(ValueError, match="its own value"):
            _validate(items=items)
        _validate(items=items, selectable=False)


class TestContentOrIcon:
    """A button needs a visible content or icon."""

    @pytest.mark.parametrize("button", [ft.ButtonGroupItem, ft.SplitButton])
    def test_neither(self, button):
        """A button with neither a content nor an icon raises an error."""
        with pytest.raises(ValueError, match="icon or content"):
            button()._before_update_safe()
        with pytest.raises(ValueError, match="icon or content"):
            button(content=ft.Text("A", visible=False))._before_update_safe()
        button(icon=ft.Icons.ADD)._before_update_safe()
