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


def test_size_outside_limits_raises():
    """A `size` below `min_size` raises."""
    with pytest.raises(ValueError, match="between min_size and max_size"):
        validate(shad.ResizablePanel(size=0.1, min_size=0.2, content=ft.Text("x")))
