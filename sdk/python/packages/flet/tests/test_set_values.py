"""Sets and frozensets in control fields: encoding, diffs and client values.

A set travels as a sorted list. A changed set field is replaced as a whole, and
its diff snapshot is the list the client holds. The diff tests apply the emitted
operations to the client's copy of the control, as the Dart client does, and check
the result.
"""

import dataclasses
import itertools
from dataclasses import field
from enum import Enum
from typing import Optional

import msgpack
import pytest

import flet as ft
from flet.messaging.protocol import MsgpackEncodeError
from flet.utils.from_dict import convert_value
from flet.utils.object_model import patch_dataclass
from flet.utils.sets import same_items, sorted_set_items

from .common import b_pack, make_diff


class Size(Enum):
    S = "s"
    M = "m"


@dataclasses.dataclass(frozen=True)
class Point:
    x: int


@dataclasses.dataclass(unsafe_hash=True)
class Label:
    """A hashable dataclass that `from_dict()` can build."""

    text: str


@ft.control("Tags")
class Tags(ft.BaseControl):
    tags: Optional[set[str]] = field(default_factory=set)
    ids: Optional[frozenset[int]] = None
    sizes: set[Size] = field(default_factory=set)
    names: list[str] = field(default_factory=list)
    data: dict = field(default_factory=dict)
    pairs: set[tuple[int, int]] = field(default_factory=set)


@dataclasses.dataclass
class Holder:
    """Set fields whose items can be dataclasses or controls."""

    points: set[Point] = field(default_factory=set)
    tagged: set[tuple[int, Point]] = field(default_factory=set)
    optional: Optional[frozenset[Optional[Point]]] = None
    texts: set[ft.Text] = field(default_factory=set)
    mixed: set[str | Point] = field(default_factory=lambda: {"old"})


@dataclasses.dataclass
class Box:
    """A value with set fields, built from the client's dict when it is `None`."""

    labels: set[Label] = field(default_factory=set)
    names: set[str] = field(default_factory=set)


@dataclasses.dataclass
class Shelf:
    """Holds a `Box` that starts as `None`."""

    box: Optional[Box] = None


def send(control) -> dict:
    """Send `control` for the first time and return the client's copy of it."""
    return msgpack.unpackb(b_pack(control))


def update(control, client: dict) -> list:
    """Diff `control`, apply the operations to `client`, and return them.

    Values go through the encoder, as they do on the wire.
    """
    ops = make_diff(control, show_details=False)[0]
    for op in ops:
        if "value" in op:
            op["value"] = msgpack.unpackb(b_pack(op["value"]))
        *parent_path, last = op["path"]
        parent = client
        for part in parent_path:
            parent = parent[part]
        if op["op"] == "replace":
            parent[last] = op["value"]
        elif op["op"] == "add":
            if isinstance(parent, list):
                parent.insert(last, op["value"])
            else:
                parent[last] = op["value"]
        elif op["op"] == "remove":
            del parent[last]
        elif op["op"] == "move":
            *from_path, from_last = op["from"]
            source = client
            for part in from_path:
                source = source[part]
            parent.insert(last, source.pop(from_last))
    return ops


class TestSortedSetItems:
    """`sorted_set_items()` gives equal sets the same list."""

    def test_sorts_comparable_items(self):
        """Comparable items are sorted."""
        assert sorted_set_items({"c", "a", "b"}) == ["a", "b", "c"]

    def test_orders_mixed_items(self):
        """Items of different kinds get one order."""
        items = sorted_set_items({2, "b", 1, "a", None, Size.S})
        assert sorted_set_items({"a", Size.S, 1, None, "b", 2}) == items

    def test_orders_frozensets_and_nan(self):
        """Frozensets and NaN, which `<` doesn't order, get one order too."""
        a, b = frozenset({3}), frozenset({5})
        assert sorted_set_items({a, b}) == sorted_set_items({b, a})
        nan = float("nan")
        assert sorted_set_items({nan, 1.0, 0.5}) == [0.5, 1.0, nan]

    def test_same_items(self):
        """`same_items()` ignores order and compares items."""
        assert same_items(["b", "a"], ["a", "b"])
        assert not same_items(["a"], ["a", "b"])
        assert same_items([["x"]], [["x"]])


class TestEncode:
    """Sets are sent as sorted lists."""

    def test_sends_set_field_as_sorted_list(self):
        """A set field is sent as a sorted list."""
        assert send(Tags(tags={"b", "c", "a"}))["tags"] == ["a", "b", "c"]

    def test_omits_empty_structural_set(self):
        """An empty set with a `default_factory` isn't sent, as with lists."""
        assert "tags" not in send(Tags())

    def test_sends_frozenset_prop(self):
        """A frozenset in an optional field is sent as a sorted list."""
        assert send(Tags(ids=frozenset({3, 1})))["ids"] == [1, 3]

    def test_sends_sets_nested_in_containers(self):
        """A set inside a list or dict is sent as a sorted list too."""
        data = send(Tags(data={"x": {"b", "a"}, "y": [{2, 1}]}))["data"]
        assert data == {"x": ["a", "b"], "y": [[1, 2]]}

    @pytest.mark.parametrize(
        "item",
        [ft.Text("a"), Point(1), (1, Point(2)), frozenset({Point(3)})],
        ids=["control", "dataclass", "in tuple", "in frozenset"],
    )
    def test_refuses_dataclass_in_set(self, item):
        """A dataclass or control in a set, even nested, isn't sent."""
        with pytest.raises(MsgpackEncodeError, match="dataclass or control in a set"):
            send(Tags(data={"x": {item}}))


class TestDiff:
    """A changed set field is replaced as a whole."""

    def test_in_place_change_replaces_the_set(self):
        """Adding and removing items sends the new sorted list once."""
        tags = Tags(tags={"a", "b", "c"})
        client = send(tags)
        tags.tags.discard("a")
        tags.tags.add("d")

        assert update(tags, client) == [
            {"op": "replace", "path": ["tags"], "value": ["b", "c", "d"]}
        ]
        assert update(tags, client) == []

    @pytest.mark.parametrize(
        "new",
        [{"b", "a"}, frozenset({"a", "b"}), ["a", "b"]],
        ids=["equal set", "frozenset", "list"],
    )
    def test_same_items_send_nothing(self, new):
        """A new set, a frozenset or a sorted list with the same items sends nothing."""
        tags = Tags(tags={"a", "b"})
        client = send(tags)
        tags.tags = new

        assert update(tags, client) == []

    def test_optional_frozenset_set_cleared_and_emptied(self):
        """An optional frozenset is set, kept when equal, cleared and set empty."""
        tags = Tags()
        client = send(tags)

        for value, on_client in [
            (frozenset({3, 1}), [1, 3]),
            (frozenset({1, 3}), [1, 3]),
            (None, None),
            (frozenset(), []),
        ]:
            tags.ids = value
            update(tags, client)
            assert client.get("ids") == on_client
            assert update(tags, client) == []

    def test_structural_set_restored_empty(self):
        """A set field set to `None`, then to an empty set, sends the empty set."""
        tags = Tags(tags={"a"})
        client = send(tags)
        tags.tags = None
        update(tags, client)
        assert client["tags"] is None
        tags.tags = set()
        update(tags, client)
        assert client["tags"] == []

    def test_dict_key_named_like_a_field_leaves_that_field_alone(self):
        """A set under a dict key named like a set field doesn't change its snapshot."""
        tags = Tags(tags={"a", "b"}, data={"tags": {"x"}})
        client = send(tags)
        tags.data["tags"] = {"c", "d", "e"}

        update(tags, client)
        assert client["data"]["tags"] == ["c", "d", "e"]
        assert update(tags, client) == []
        assert client["tags"] == ["a", "b"]

    @pytest.mark.parametrize(
        "item", [ft.Text("child"), Point(1), (1, Point(2))], ids=lambda i: str(i)
    )
    def test_refuses_dataclass_added_after_send(self, item):
        """A dataclass or control added to a sent set isn't sent, as at first send."""
        tags = Tags(tags={"a"})
        client = send(tags)
        tags.tags.add(item)

        with pytest.raises(MsgpackEncodeError, match="dataclass or control in a set"):
            update(tags, client)
        tags.tags.discard(item)
        assert update(tags, client) == []
        assert client["tags"] == ["a"]

    @pytest.mark.parametrize(
        ("data", "change", "path", "expected"),
        [
            ({"x": {"a"}}, lambda d: d["x"].add("b"), ["x"], ["a", "b"]),
            ({"x": [{1}]}, lambda d: d["x"][0].discard(1), ["x", 0], []),
            ({"x": {"y": {1}}}, lambda d: d["x"]["y"].add(2), ["x", "y"], [1, 2]),
            ({"x": ({"a"},)}, lambda d: d["x"][0].add("b"), ["x", 0], ["a", "b"]),
        ],
        ids=["in dict", "in list", "in nested dict", "in tuple"],
    )
    def test_nested_set_changed_in_place(self, data, change, path, expected):
        """A set inside a list, dict or tuple, changed in place, reaches the client."""
        tags = Tags(data=data)
        client = send(tags)
        change(tags.data)

        update(tags, client)
        value = client["data"]
        for part in path:
            value = value[part]
        assert value == expected
        assert update(tags, client) == []

    def test_every_change_between_subsets(self):
        """Any subset to any subset leaves the client with the same items."""
        subsets = [
            set(items)
            for size in range(5)
            for items in itertools.combinations("abcd", size)
        ]
        for start, end in itertools.product(subsets, repeat=2):
            tags = Tags(tags=set(start))
            client = send(tags)
            tags.tags = set(end)
            update(tags, client)
            assert set(client.get("tags") or []) == end
            assert update(tags, client) == []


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

    def test_client_change_is_not_sent_back(self):
        """The next diff doesn't send the client's own set change back to it."""
        tags = Tags(tags={"a"})
        client = send(tags)
        client["tags"] = ["b", "a"]
        patch_dataclass(tags, {"tags": ["b", "a"]})

        assert update(tags, client) == []

    def test_python_change_after_client_order(self):
        """A Python change to a set the client sent in its own order is applied."""
        tags = Tags(tags={"2"})
        client = send(tags)
        client["tags"] = ["2", "1"]
        patch_dataclass(tags, {"tags": ["2", "1"]})
        tags.tags.discard("1")

        update(tags, client)
        assert client["tags"] == ["2"]

    def test_list_assigned_after_client_order(self):
        """A list assigned after the client sent its own order leaves its items."""
        tags = Tags(tags={"a"})
        client = send(tags)
        client["tags"] = ["b", "a"]
        patch_dataclass(tags, {"tags": ["b", "a"]})
        tags.tags = ["b"]

        update(tags, client)
        assert client["tags"] == ["b"]
        assert update(tags, client) == []

    def test_tuple_items_round_trip(self):
        """Tuples in a set arrive as lists and become tuples again."""
        tags = Tags(pairs={(1, 2)})
        client = send(tags)
        assert client["pairs"] == [[1, 2]]

        client["pairs"] = [[3, 4], [1, 2]]
        patch_dataclass(tags, {"pairs": [[3, 4], [1, 2]]})
        assert tags.pairs == {(1, 2), (3, 4)}
        assert update(tags, client) == []

        tags.pairs.discard((3, 4))
        update(tags, client)
        assert client["pairs"] == [[1, 2]]

    @pytest.mark.parametrize("name", ["points", "tagged", "optional", "texts", "mixed"])
    def test_dataclass_items_are_ignored(self, name):
        """A client list doesn't build dataclasses or controls for a set field."""
        holder = Holder()
        before = getattr(holder, name)
        patch_dataclass(holder, {name: [{"x": 1}, [1, {"x": 2}], {"value": "a"}]})
        patch_dataclass(holder, {name: [{"x": 1}]})
        assert getattr(holder, name) == before

    def test_union_with_a_dataclass_takes_other_items(self):
        """A set of `str | Point` takes strings from the client."""
        holder = Holder()
        patch_dataclass(holder, {"mixed": ["new"]})
        assert holder.mixed == {"new"}

    def test_value_built_from_the_client_has_no_dataclass_in_a_set(self, monkeypatch):
        """A value the client's dict builds doesn't get dataclasses in its sets.

        The refused dataclass isn't constructed either.
        """
        built = []
        label_init = Label.__init__

        def init(self, *args, **kwargs):
            """Record each `Label` built, then build it."""
            built.append((args, kwargs))
            label_init(self, *args, **kwargs)

        monkeypatch.setattr(Label, "__init__", init)
        shelf = Shelf()
        patch_dataclass(shelf, {"box": {"labels": [{"text": "a"}]}})
        assert shelf.box is None
        assert built == []

        patch_dataclass(shelf, {"box": {"names": ["b", "a"]}})
        assert shelf.box == Box(names={"a", "b"})


class TestConvertValue:
    """`convert_value()` builds sets from lists."""

    def test_set_of_enums(self):
        """A list becomes a set of enum members."""
        assert convert_value(set[Size], ["s"]) == {Size.S}

    def test_optional_set_union(self):
        """A list for `set[str] | None` becomes a set."""
        assert convert_value(Optional[set[str]], ["a"]) == {"a"}
        assert convert_value(Optional[set[str]], None) is None

    def test_tuples(self):
        """Lists become tuples of the annotated item types."""
        assert convert_value(tuple[int, Size], [1, "s"]) == (1, Size.S)
        assert convert_value(tuple[Size, ...], ["s", "m"]) == (Size.S, Size.M)
        assert convert_value(set[tuple[int, int]], [[1, 2]]) == {(1, 2)}

    def test_tuple_of_wrong_length(self):
        """A list of another length than a fixed tuple type is refused."""
        with pytest.raises(ValueError, match="Expected 2 items"):
            convert_value(tuple[int, int], [1, 2, 3])

    def test_set_of_dataclasses_is_refused(self):
        """A set can't hold the dataclasses its items would become."""
        with pytest.raises(ValueError, match="can't hold a dataclass"):
            convert_value(set[Label], [{"text": "a"}])
        with pytest.raises(ValueError, match="can't hold a dataclass"):
            convert_value(frozenset[tuple[int, Label]], [[1, {"text": "b"}]])

    def test_bare_frozenset(self):
        """A bare `frozenset` annotation keeps the items as they are."""
        assert convert_value(frozenset, ["a"]) == ["a"]
        assert convert_value(frozenset[str], ["a"]) == frozenset({"a"})
