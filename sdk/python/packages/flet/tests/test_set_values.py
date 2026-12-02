"""Sets and frozensets in control fields: encoding, diffs and client values.

Sets travel as lists in a stable order, and their diff snapshots are kept with those
of lists, so an in-place change sends only the added and removed items.
"""

from dataclasses import field
from enum import Enum
from typing import Optional

import msgpack
import pytest

import flet as ft
from flet.messaging.protocol import MsgpackEncodeError
from flet.utils.from_dict import convert_value
from flet.utils.object_model import patch_dataclass
from flet.utils.sets import sorted_set_items

from .common import b_pack, make_diff


class Size(Enum):
    S = "s"
    M = "m"


@ft.control("Tags")
class Tags(ft.BaseControl):
    tags: set[str] = field(default_factory=set)
    ids: Optional[frozenset[int]] = None
    sizes: set[Size] = field(default_factory=set)
    names: list[str] = field(default_factory=list)
    data: dict = field(default_factory=dict)


def ops(control) -> list:
    """Return the operations of the next diff of `control`."""
    return make_diff(control, show_details=False)[0]


class TestSortedSetItems:
    """`sorted_set_items()` gives equal sets the same list."""

    def test_sorts_comparable_items(self):
        """Comparable items are sorted."""
        assert sorted_set_items({"c", "a", "b"}) == ["a", "b", "c"]

    def test_orders_mixed_items_by_type_and_repr(self):
        """Items that can't be compared get a stable order anyway."""
        items = sorted_set_items({2, "b", 1, "a"})
        assert items == [1, 2, "a", "b"]
        assert sorted_set_items({"a", 1, "b", 2}) == items


class TestEncode:
    """Sets are sent as sorted lists."""

    def test_sends_set_field_as_sorted_list(self):
        """A set field is sent as a sorted list."""
        data = msgpack.unpackb(b_pack(Tags(tags={"b", "c", "a"})))
        assert data["tags"] == ["a", "b", "c"]

    def test_omits_empty_structural_set(self):
        """An empty set with a `default_factory` isn't sent, as with lists."""
        assert "tags" not in msgpack.unpackb(b_pack(Tags()))

    def test_sends_frozenset_prop(self):
        """A frozenset in an optional field is sent as a sorted list."""
        assert msgpack.unpackb(b_pack(Tags(ids=frozenset({3, 1}))))["ids"] == [1, 3]

    def test_sends_sets_nested_in_containers(self):
        """A set inside a list or dict is sent as a sorted list too."""
        data = msgpack.unpackb(b_pack(Tags(data={"x": {"b", "a"}, "y": [{2, 1}]})))
        assert data["data"] == {"x": ["a", "b"], "y": [[1, 2]]}

    def test_refuses_control_in_set(self):
        """A control in a set would never be mounted, so it isn't sent."""
        with pytest.raises(MsgpackEncodeError, match="control in a set"):
            b_pack(Tags(data={"x": {ft.Text("a")}}))


class TestDiff:
    """A set field changes by item, like a list."""

    def test_in_place_change_sends_only_changed_items(self):
        """Adding and removing items sends one op per item."""
        tags = Tags(tags={"a", "b", "c"})
        b_pack(tags)
        tags.tags.discard("a")
        tags.tags.add("d")

        assert ops(tags) == [
            {"op": "remove", "path": ["tags", 0], "value": "a"},
            {"op": "add", "path": ["tags", 2], "value": "d"},
        ]

    def test_unchanged_set_sends_nothing(self):
        """A set with the same items, even a new object, produces no patch."""
        tags = Tags(tags={"a", "b"})
        b_pack(tags)
        tags.tags = {"b", "a"}

        assert ops(tags) == []

    def test_set_and_frozenset_with_same_items_send_nothing(self):
        """Switching between set and frozenset with the same items sends nothing."""
        tags = Tags(tags={"a"})
        b_pack(tags)
        tags.tags = frozenset({"a"})

        assert ops(tags) == []

    def test_optional_frozenset_replace_and_clear(self):
        """An optional frozenset is set, kept when equal, and cleared."""
        tags = Tags()
        b_pack(tags)

        tags.ids = frozenset({3, 1})
        assert ops(tags) == [{"op": "replace", "path": ["ids"], "value": [1, 3]}]
        tags.ids = frozenset({1, 3})
        assert ops(tags) == []
        tags.ids = None
        assert ops(tags) == [{"op": "replace", "path": ["ids"], "value": None}]

    def test_set_replaced_by_list_with_same_items_sends_nothing(self):
        """A set and a sorted list with the same items are sent alike."""
        tags = Tags(tags={"b", "a"})
        b_pack(tags)
        tags.tags = ["a", "b"]

        assert ops(tags) == []


class TestClientValues:
    """Values the client sends for set fields become sets."""

    def test_list_becomes_set(self):
        """The client's list for a set field is stored as a set."""
        tags = Tags()
        patch_dataclass(tags, {"tags": ["b", "a"]})
        assert tags.tags == {"a", "b"}
        assert isinstance(tags.tags, set)

    def test_list_becomes_frozenset_and_none_clears(self):
        """An optional frozenset field takes a list and `None`."""
        tags = Tags()
        patch_dataclass(tags, {"ids": [2, 1]})
        assert tags.ids == frozenset({1, 2})
        assert isinstance(tags.ids, frozenset)
        patch_dataclass(tags, {"ids": None})
        assert tags.ids is None

    def test_enum_items_are_converted(self):
        """Items of a set of enums become enum members."""
        tags = Tags()
        patch_dataclass(tags, {"sizes": ["s", "m"]})
        assert tags.sizes == {Size.S, Size.M}

    def test_unhashable_items_are_ignored(self):
        """A list with unhashable items doesn't replace the set."""
        tags = Tags(tags={"a"})
        patch_dataclass(tags, {"tags": [["x"]]})
        assert tags.tags == {"a"}

    @pytest.mark.parametrize(
        ("name", "start", "client"),
        [
            ("tags", {"a"}, ["a", "b"]),
            ("names", ["a"], ["a", "b"]),
            ("data", {"a": 1}, {"a": 1, "b": 2}),
        ],
    )
    def test_client_change_is_not_sent_back(self, name, start, client):
        """The next diff doesn't send the client's own change back to it."""
        tags = Tags(**{name: start})
        b_pack(tags)
        patch_dataclass(tags, {name: client})

        assert ops(tags) == []

    def test_python_change_after_client_change_is_sent(self):
        """A change Python makes after the client's change is sent as usual."""
        tags = Tags(names=["a"])
        b_pack(tags)
        patch_dataclass(tags, {"names": ["a", "b"]})
        tags.names.append("c")

        assert ops(tags) == [{"op": "add", "path": ["names", 2], "value": "c"}]


class TestConvertValue:
    """`convert_value()` builds sets from lists."""

    def test_set_of_enums(self):
        """A list becomes a set of enum members."""
        assert convert_value(set[Size], ["s"]) == {Size.S}

    def test_optional_set_union(self):
        """A list for `set[str] | None` becomes a set."""
        assert convert_value(Optional[set[str]], ["a"]) == {"a"}
        assert convert_value(Optional[set[str]], None) is None

    def test_bare_frozenset(self):
        """A bare `frozenset` annotation keeps the items as they are."""
        assert convert_value(frozenset, ["a"]) == ["a"]
        assert convert_value(frozenset[str], ["a"]) == frozenset({"a"})
