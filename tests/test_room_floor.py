# Copyright (c) 2026 MinchinWeb
"""A room's floor area: as typed, or from its width and depth with its wings."""

from __future__ import annotations

import pytest

from custom_components.house_structure.constants import ROOM, WALL
from custom_components.house_structure.geometry import FEET_INCHES
from custom_components.house_structure.model import Raw, _room_floor, build


def test_a_typed_floor_is_used_as_it_is():
    assert _room_floor({"floor_m2": 20.0, "width_m": 4.0, "depth_m": 3.0}) == 20.0


def test_width_and_depth_give_the_floor():
    assert _room_floor({"width_m": 4.0, "depth_m": 3.0}) == pytest.approx(12.0)


def test_wings_are_added_to_the_main_rectangle():
    room = {
        "width_m": 4.0,
        "depth_m": 3.0,
        "wing_floor_m2": 2.0,
        "wing2_width_m": 1.5,
        "wing2_depth_m": 2.0,
    }
    assert _room_floor(room) == pytest.approx(12.0 + 2.0 + 3.0)


def test_one_side_alone_gives_no_floor():
    assert _room_floor({"width_m": 4.0}) is None


def test_a_room_with_width_depth_and_height_has_its_floor_and_volume():
    raw = Raw(
        "room-kitchen",
        ROOM,
        "Kitchen",
        {"area_id": "kitchen", "width_m": 4.0, "depth_m": 3.0, "height_m": 2.44},
    )
    elements, _ = build({"unit": FEET_INCHES, "rotation": 0.0}, [raw])
    room = elements["room-kitchen"]
    assert room.floor_m2 == pytest.approx(12.0)
    assert room.volume_m3 == pytest.approx(12.0 * 2.44)


def _walls_of(room_data: dict, walls: list[dict]) -> dict:
    raws = [
        Raw("room-kitchen", ROOM, "Kitchen", {"area_id": "kitchen", **room_data}),
        *[
            Raw(f"wall-{i}", WALL, f"Wall {i}", {"area_id": "kitchen", **wall})
            for i, wall in enumerate(walls)
        ],
    ]
    elements, _ = build({"unit": FEET_INCHES, "rotation": 0.0}, raws)
    return elements


def test_a_wall_takes_its_area_from_the_room_width_or_depth_and_height():
    room = {"width_m": 4.0, "depth_m": 3.0, "height_m": 2.5}
    elements = _walls_of(room, [{"face": "N"}, {"face": "E"}])
    assert elements["wall-0"].size_m2 == pytest.approx(4.0 * 2.5)
    assert elements["wall-1"].size_m2 == pytest.approx(3.0 * 2.5)


def test_a_wall_with_no_room_height_has_no_size():
    room = {"width_m": 4.0, "depth_m": 3.0}
    elements = _walls_of(room, [{"face": "S"}])
    assert elements["wall-0"].size_m2 is None
