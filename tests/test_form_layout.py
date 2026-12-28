# Copyright (c) 2026 MinchinWeb
"""The forms' order and sections: every field placed, and its text with it."""

from __future__ import annotations

import json
from pathlib import Path

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, section
from homeassistant.helpers import area_registry as ar
import pytest

from custom_components.house_structure.config_flow import (
    _DISTANCES,
    _POSITIONS,
    _SIZES,
    PLENUM,
    _fields,
)
from custom_components.house_structure.constants import DOMAIN
from custom_components.house_structure.form_layout import (
    HOUSE,
    LAYOUT,
    error_key,
    flat,
)
from tests.forms import nest, suggested

PKG = Path(__file__).parent.parent / "custom_components" / "house_structure"
STRINGS = json.loads((PKG / "strings.json").read_text(encoding="utf-8"))
PARTS = [kind for kind in LAYOUT if kind != HOUSE]


def _placed(kind: str) -> list[str]:
    return [field for _, fields in LAYOUT[kind] for field in fields]


def _steps(kind: str) -> dict:
    strings = STRINGS["config"] if kind == HOUSE else STRINGS["config_subentries"][kind]
    return {name: strings["step"][name] for name in ("user", "reconfigure")}


@pytest.mark.parametrize("kind", PARTS)
def test_every_field_is_placed_once(kind: str) -> None:
    """A field missing from the layout would not be on the form at all."""
    placed = _placed(kind)
    assert len(placed) == len(set(placed))
    assert set(placed) == {str(marker) for marker in _fields(kind, {}, [])}


@pytest.mark.parametrize("kind", LAYOUT)
def test_the_text_is_where_the_form_looks_for_it(kind: str) -> None:
    for name, step in _steps(kind).items():
        for group, fields in LAYOUT[kind]:
            text = step if group is None else step["sections"][group]
            for field in fields:
                if field == "sheet" and name == "user":
                    continue  # only on the Reconfigure form
                assert text["data"][field], (name, field)
            assert group is None or text["name"]
            # Home Assistant 2025.3 fills in no placeholders here
            assert group is None or "{" not in text.get("description", "")
        groups = {group for group, _ in LAYOUT[kind] if group}
        assert set(step.get("sections", {})) == groups
        assert not groups & set(_placed(kind))


# the fields refused for other reasons than a size that cannot be read
REFUSED = {
    HOUSE: (*PLENUM, "below_grade", "sky_sensor", "duct_sections"),
    "room": (
        *("floor", "volume", "wing_floor", "wing2_floor", "wing_face", "wing2_face"),
        *("room_type", "stairs_to", "above", "open"),
    ),
    "wall": ("r_imperial",),
    "roof": ("area_ids", "pitch", "floor", "r_imperial"),
    "window": ("area_id",),
    "door": ("r_imperial",),
    "internal_wall": ("other_area_id", "face"),
    "register": ("duct", "upstream"),
}


@pytest.mark.parametrize("kind", LAYOUT)
def test_every_refusal_has_its_text(kind: str) -> None:
    """Without it the form shows the error's code."""
    strings = STRINGS["config"] if kind == HOUSE else STRINGS["config_subentries"][kind]
    typed = [
        f for table in (_SIZES, _POSITIONS, _DISTANCES) for f in table.get(kind, ())
    ]
    for field in (*typed, *REFUSED[kind]):
        assert strings["error"][f"invalid_{field}"], field


def test_errors_are_shown_on_the_section() -> None:
    assert error_key("room", "wing_floor") == "wings"
    assert error_key("room", "area_id") == "area_id"
    assert flat({"a": 1, "size": {"floor": "2"}}) == {"a": 1, "floor": "2"}


async def _start(hass: HomeAssistant) -> str:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        nest(result, {"unit": "m", "sky_source": "sensor", "sky_sensor": "sensor.sun"}),
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    await hass.async_block_till_done()
    return result["result"].entry_id


def _open(result) -> set[str]:
    return {
        str(key)
        for key, value in result["data_schema"].schema.items()
        if isinstance(value, section) and not value.options["collapsed"]
    }


async def test_the_house_form_has_every_field(hass: HomeAssistant) -> None:
    entry_id = await _start(hass)
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_RECONFIGURE, "entry_id": entry_id}
    )
    shown = []
    for key, value in result["data_schema"].schema.items():
        if isinstance(value, section):
            shown += [str(field) for field in value.schema.schema]
        else:
            shown.append(str(key))
    assert shown == _placed(HOUSE)
    assert suggested(result)["sky_sensor"] == "sensor.sun"


async def test_sections_open_when_there_is_something_in_them(
    hass: HomeAssistant,
) -> None:
    entry_id = await _start(hass)
    den = ar.async_get(hass).async_create("Den")
    subentries = hass.config_entries.subentries

    result = await subentries.async_init(
        (entry_id, "room"), context={"source": SOURCE_USER}
    )
    assert _open(result) == {"size", "neighbours"}
    # an error opens its section, with what was typed still in it
    result = await subentries.async_configure(
        result["flow_id"], nest(result, {"area_id": den.id, "x": "far"})
    )
    assert result["errors"] == {"position": "invalid_x"}
    assert _open(result) == {"size", "neighbours", "position"}
    assert suggested(result)["x"] == "far"

    # a facing of 0 (north) is a value; an untouched default is not
    result = await subentries.async_init(
        (entry_id, "wall"), context={"source": SOURCE_USER}
    )
    assert _open(result) == set()
    result = await subentries.async_configure(
        result["flow_id"], nest(result, {"area_id": den.id, "face": "N", "facing": 0})
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    await hass.async_block_till_done()
    entry = hass.config_entries.async_get_entry(entry_id)
    wall = next(iter(entry.subentries.values()))
    result = await subentries.async_init(
        (entry_id, "wall"),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": wall.subentry_id},
    )
    assert _open(result) == {"details"}
    assert suggested(result)["facing"] == 0

    result = await subentries.async_init(
        (entry_id, "window"), context={"source": SOURCE_USER}
    )
    assert _open(result) == set()
