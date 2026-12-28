# Copyright (c) 2026 MinchinWeb
"""Where each field goes on its form: the order, and the sections.

A form reads from what is needed to what is optional: what the part is and
where it goes, its size, then sections of related fields. A new field is put
with the fields it belongs to, not at the end; a test checks that every field
is in here. Standard library only.
"""

from __future__ import annotations

from .constants import DOOR, INTERNAL_WALL, REGISTER, ROOF, ROOM, WALL, WINDOW

HOUSE = "house"

# Each form's groups of fields, in order: the section's name (``None`` for fields
# outside any section) and its fields. A section's name must not be a field's.
LAYOUT: dict[str, tuple[tuple[str | None, tuple[str, ...]], ...]] = {
    HOUSE: (
        (None, ("unit", "rotation", "preview", "below_grade")),
        ("sky", ("sky_source", "sky_sensor", "shade_below")),
        ("heating", ("plenum_x", "plenum_y", "plenum_z", "duct_sections")),
        (None, ("sheet",)),
    ),
    ROOM: (
        (None, ("area_id", "name", "room_type")),
        ("size", ("floor", "height", "width", "depth", "volume")),
        ("neighbours", ("beside", "open", "above", "stairs_to")),
        ("basement", ("below_ground", "below_grade")),
        (
            "wings",
            (
                "wing_face",
                "wing_floor",
                "wing_width",
                "wing_depth",
                "wing2_face",
                "wing2_floor",
                "wing2_width",
                "wing2_depth",
            ),
        ),
        ("position", ("x", "y", "level")),
    ),
    WALL: (
        (None, ("area_id", "name", "face", "length", "height")),
        ("details", ("facing", "shade_below", "r_imperial")),
    ),
    ROOF: (
        (
            None,
            (
                "area_ids",
                "name",
                "face",
                "pitch",
                "floor",
                "length",
                "slope",
                "eave",
            ),
        ),
        ("details", ("facing", "shade_below", "r_imperial")),
    ),
    WINDOW: (
        (
            None,
            ("host", "area_id", "name", "width", "height", "from_left", "sensor"),
        ),
        ("glass", ("glazing", "frame", "transmittance")),
        ("shading", ("blind", "blind_closed")),
    ),
    DOOR: (
        (
            None,
            ("host", "name", "width", "height", "from_left", "sensor", "r_imperial"),
        ),
    ),
    INTERNAL_WALL: (
        (
            None,
            (
                "area_id",
                "other_area_id",
                "name",
                "face",
                "open",
                "length",
                "height",
                "thickness",
                "overlap",
            ),
        ),
    ),
    REGISTER: (
        (None, ("area_id", "name", "climate", "fan")),
        ("airflow", ("flow_cfm", "free_area_in2", "duct", "upstream")),
        ("outlet", ("at_x", "at_y", "at_z")),
    ),
}

# The sections shown open even when nothing in them is filled in.
OPEN_SECTIONS = ("sky", "size", "neighbours")


def error_key(kind: str, field: str) -> str:
    """Where a field's error is shown: on its section, if it is in one.

    Home Assistant's forms do not show the error of a field inside a section.
    """
    for section, fields in LAYOUT[kind]:
        if section and field in fields:
            return section
    return field


def flat(form: dict) -> dict:
    """A submitted form with the fields of its sections beside the others."""
    out: dict = {}
    for key, value in form.items():
        if isinstance(value, dict):
            out.update(value)
        else:
            out[key] = value
    return out
