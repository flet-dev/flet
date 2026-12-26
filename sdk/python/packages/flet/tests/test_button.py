import pytest

import flet as ft


class TestElevation:
    """The elevation of a button comes from its `elevation` or its `style`."""

    @pytest.mark.parametrize(
        ("props", "sent"),
        [
            ({"style": ft.ButtonStyle(elevation=5)}, 5),
            ({"style": ft.ButtonStyle(elevation=1)}, 1),
            ({"style": ft.ButtonStyle(elevation=5), "elevation": 3}, 3),
            ({"style": ft.ButtonStyle()}, None),
        ],
    )
    def test_property_overrides_style_only_when_set(self, props, sent):
        """The style's elevation applies unless `elevation` isn't its default."""
        button = ft.Button("Save", **props)
        button.before_update()
        assert button._internals["style"].elevation == sent
