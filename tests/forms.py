# Copyright (c) 2026 MinchinWeb
"""Fill in forms with sections as Home Assistant's frontend does."""

from __future__ import annotations

from typing import Any

from homeassistant.data_entry_flow import section


def nest(result: Any, form: dict) -> dict:
    """The fields of ``form``, each in the section the shown form has it in.

    The frontend sends every section, so an empty one is sent as ``{}``.
    """
    form = dict(form)
    out: dict = {}
    for key, value in result["data_schema"].schema.items():
        if isinstance(value, section):
            names = {str(field) for field in value.schema.schema}
            out[str(key)] = {name: form.pop(name) for name in names & set(form)}
    return {**out, **form}


def suggested(result: Any) -> dict:
    """What a form is filled in with, its sections' fields included."""
    out: dict = {}
    for key, value in result["data_schema"].schema.items():
        if isinstance(value, section):
            out.update(suggested({"data_schema": value.schema}))
        elif key.description:
            out[str(key)] = key.description.get("suggested_value")
    return out
