"""The field type registry, as far as definitions need it (packet 084, spec 065 section f).

ARCHITECTURE.md 5.2 (P): one entry for each of the nine types (CF-03). Packet 084 builds the
`settings` of each type only. The value schemas, value limits, sort keys and filter operators
come with I3-12, I3-13 and I3-16.

- select types: `options`, each with a stable ID, a label, a palette colour and an order
- number: `decimal_places` (0 to 6) and an optional `unit` label (CF-04)
- person: `cardinality`, `single` or `multiple` (CF-16, DEC-28.3)
- the other types: no settings.
"""

from __future__ import annotations

import secrets
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError

from pm.common.text import StorableText
from pm.modules.fields.enums import (
    DECIMAL_PLACES_MAX,
    KEY_ALPHABET,
    OPTION_ID_PATTERN,
    OPTION_LABEL_MAX,
    OPTIONS_MAX,
    SELECT_TYPES,
    UNIT_MAX,
    Cardinality,
    FieldType,
    OptionColour,
)
from pm.modules.tasks.schemas import nonblank


class SettingsError(ValueError):
    """The settings do not fit the type, or an edit changes what only a CF-10 job changes."""


class OptionRemovalError(ValueError):
    """An edit leaves out an existing option. Removal needs a mapping (CF-10, I3-19)."""


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


OptionLabel = Annotated[
    StorableText, Field(min_length=1, max_length=OPTION_LABEL_MAX), AfterValidator(nonblank)
]


class OptionInput(_Strict):
    """One option of a request. A new option has no ID: the server gives it one."""

    id: Annotated[str, Field(pattern=OPTION_ID_PATTERN)] | None = None
    label: OptionLabel
    colour: OptionColour


class NoSettings(_Strict):
    pass


class NumberSettings(_Strict):
    decimal_places: Annotated[int, Field(ge=0, le=DECIMAL_PLACES_MAX)] = 0
    unit: Annotated[StorableText, Field(min_length=1, max_length=UNIT_MAX)] | None = None


class SelectSettings(_Strict):
    """CF-11 (C): at most 100 options. The list order is the option order (CF-15)."""

    options: Annotated[list[OptionInput], Field(max_length=OPTIONS_MAX)] = []


class PersonSettings(_Strict):
    cardinality: Cardinality = Cardinality.SINGLE


SETTINGS: dict[FieldType, type[_Strict]] = {
    FieldType.TEXT: NoSettings,
    FieldType.LONG_TEXT: NoSettings,
    FieldType.NUMBER: NumberSettings,
    FieldType.DATE: NoSettings,
    FieldType.SINGLE_SELECT: SelectSettings,
    FieldType.MULTI_SELECT: SelectSettings,
    FieldType.PERSON: PersonSettings,
    FieldType.CHECKBOX: NoSettings,
    FieldType.URL: NoSettings,
}


def new_suffix() -> str:
    """6 random characters of the key alphabet (ARCHITECTURE.md 5.2)."""
    return "".join(secrets.choice(KEY_ALPHABET) for _ in range(6))


def _parse(field_type: FieldType, raw: dict[str, Any]) -> _Strict:
    try:
        return SETTINGS[field_type].model_validate(raw)
    except ValidationError:
        raise SettingsError() from None


def _stored_options(options: list[OptionInput], ids: list[str]) -> list[dict[str, Any]]:
    return [
        {"id": option_id, "label": option.label, "colour": option.colour.value, "order": order}
        for order, (option, option_id) in enumerate(zip(options, ids, strict=True))
    ]


def _fresh_id(taken: set[str]) -> str:
    while True:
        option_id = f"opt_{new_suffix()}"
        if option_id not in taken:
            taken.add(option_id)
            return option_id


def new_settings(field_type: FieldType, raw: dict[str, Any]) -> dict[str, Any]:
    """The stored settings of a new field. A new option must not name an ID."""
    parsed = _parse(field_type, raw)
    if not isinstance(parsed, SelectSettings):
        return parsed.model_dump(mode="json")
    if any(option.id is not None for option in parsed.options):
        raise SettingsError()
    taken: set[str] = set()
    ids = [_fresh_id(taken) for _ in parsed.options]
    return {"options": _stored_options(parsed.options, ids)}


def changed_settings(
    field_type: FieldType, stored: dict[str, Any], raw: dict[str, Any]
) -> dict[str, Any]:
    """The stored settings after an edit (spec 065 section f).

    Packet 084 round 2: the keys that the edit names replace the stored keys. The other stored
    keys stay, so an edit of `unit` keeps `decimal_places`. `unit: null` clears the unit.
    Select options are one key: the list replaces the stored list. Options can be added,
    renamed, recoloured and reordered. Every existing option must stay, with its ID (CF-10:
    removal needs a mapping). The person cardinality does not change here: single to multiple
    is a CF-10 conversion (I3-19).
    """
    merged = raw if field_type in SELECT_TYPES else {**stored, **raw}
    parsed = _parse(field_type, merged)
    if isinstance(parsed, PersonSettings) and parsed.cardinality.value != stored["cardinality"]:
        raise SettingsError()
    if field_type not in SELECT_TYPES or not isinstance(parsed, SelectSettings):
        return parsed.model_dump(mode="json")
    old = [option["id"] for option in stored.get("options", [])]
    named = [option.id for option in parsed.options if option.id is not None]
    if len(named) != len(set(named)) or not set(named) <= set(old):
        raise SettingsError()
    if set(old) - set(named):
        raise OptionRemovalError()
    taken = set(old)
    ids = [option.id or _fresh_id(taken) for option in parsed.options]
    return {"options": _stored_options(parsed.options, ids)}
