"""Validation of the sizes of `ResizablePanel` and `ResizablePanelGroup`."""

import warnings

import pytest

import flet as ft
from flet.utils.validation import validate

shad = pytest.importorskip("flet_shadcn_ui")


def _validate_group(*panel_kwargs):
    """Builds a group from one dict of keyword arguments per panel and validates
    every panel, then the group."""
    panels = [shad.ResizablePanel(content=ft.Text("x"), **kw) for kw in panel_kwargs]
    for panel in panels:
        validate(panel)
    validate(shad.ResizablePanelGroup(panels=panels))


def test_size_alone_is_valid_without_warning():
    """Panels that set only `size` pass and don't warn."""
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        _validate_group({"size": 0.5}, {"size": 0.5})


def test_default_size_still_works_with_a_warning():
    """Panels that set only `default_size` pass, with a deprecation warning."""
    with pytest.warns(DeprecationWarning, match="default_size"):
        _validate_group({"default_size": 0.5}, {"default_size": 0.5})


def test_panel_without_a_size_raises():
    """A panel that sets neither `size` nor `default_size` raises."""
    with pytest.raises(ValueError, match="size must be set"):
        validate(shad.ResizablePanel(content=ft.Text("x")))


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_size_wins_over_default_size():
    """When a panel sets both, `size` counts and `default_size` is ignored."""
    _validate_group({"size": 0.5, "default_size": 0.3}, {"size": 0.5})


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_sum_counts_size_and_default_size():
    """The sum rule uses `size`, or `default_size` where `size` isn't set."""
    _validate_group({"size": 0.5}, {"default_size": 0.5})
    with pytest.raises(ValueError, match="must add up to 1"):
        _validate_group({"size": 0.5}, {"default_size": 0.3})


@pytest.mark.parametrize("name", ["size", "default_size", "min_size", "max_size"])
@pytest.mark.parametrize("value", [-0.01, 1.01])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_fraction_outside_0_and_1_raises(name, value):
    """Every size property rejects values below `0` and above `1`.

    A negative `max_size` is below the default `min_size` of `0`, so the
    `min_size` rule may report it first."""
    kwargs = {"size": 0.5, "min_size": 0.0, "max_size": 1.0, name: value}
    message = rf"{name} must be between 0 and 1|less than or equal to {name}"
    with pytest.raises(ValueError, match=message):
        validate(shad.ResizablePanel(content=ft.Text("x"), **kwargs))


@pytest.mark.parametrize("value", [0.0, 1.0])
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_fraction_at_0_and_1_is_valid(value):
    """`0` and `1` are valid for every size property."""
    validate(shad.ResizablePanel(size=value, content=ft.Text("x")))
    validate(shad.ResizablePanel(default_size=value, content=ft.Text("x")))
    validate(
        shad.ResizablePanel(
            size=value, min_size=value, max_size=value, content=ft.Text("x")
        )
    )


@pytest.mark.parametrize("name", ["size", "default_size"])
@pytest.mark.parametrize(
    "value, valid",
    [(0.19, False), (0.2, True), (0.5, True), (0.8, True), (0.81, False)],
)
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_size_within_min_and_max(name, value, valid):
    """`size`, or `default_size` when `size` isn't set, must be within
    `min_size` and `max_size`, inclusive."""
    panel = shad.ResizablePanel(
        min_size=0.2, max_size=0.8, content=ft.Text("x"), **{name: value}
    )
    if valid:
        validate(panel)
    else:
        with pytest.raises(ValueError, match="between min_size and max_size"):
            validate(panel)


@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_limits_check_size_not_default_size():
    """When both are set, only `size` is checked against the limits."""
    validate(
        shad.ResizablePanel(
            size=0.5, default_size=0.9, max_size=0.8, content=ft.Text("x")
        )
    )
    with pytest.raises(ValueError, match="between min_size and max_size"):
        validate(
            shad.ResizablePanel(
                size=0.9, default_size=0.5, max_size=0.8, content=ft.Text("x")
            )
        )


def test_min_size_above_max_size_raises():
    """`min_size` may equal `max_size` but not exceed it."""
    validate(
        shad.ResizablePanel(size=0.5, min_size=0.5, max_size=0.5, content=ft.Text("x"))
    )
    with pytest.raises(ValueError, match="min_size .* less than or equal to max_size"):
        validate(
            shad.ResizablePanel(
                size=0.5, min_size=0.6, max_size=0.4, content=ft.Text("x")
            )
        )


@pytest.mark.parametrize("name", ["size", "default_size"])
@pytest.mark.parametrize(
    "second, valid",
    [(0.489, False), (0.491, True), (0.5, True), (0.509, True), (0.511, False)],
)
@pytest.mark.filterwarnings("ignore::DeprecationWarning")
def test_sum_tolerance(name, second, valid):
    """The sizes may add up to anything within `0.01` of `1`, whether the
    second panel sets `size` or `default_size`."""
    panels = ({"size": 0.5}, {name: second})
    if valid:
        _validate_group(*panels)
    else:
        with pytest.raises(ValueError, match="must add up to 1"):
            _validate_group(*panels)


def test_group_without_panels_is_valid():
    """An empty group passes the sum rule."""
    validate(shad.ResizablePanelGroup())
