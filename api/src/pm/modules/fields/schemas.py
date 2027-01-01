"""Request and response schemas of the field definitions (packet 084, spec 065 section f).

Requests refuse extra fields, so a caller cannot send a key, a tier, a state or a revision
(CF-04: the key is generated and immutable, AT-54). The type does not change in an edit (CF-10:
a conversion is a job, I3-19). The service checks the settings against the type (`registry`).
"""

from __future__ import annotations

import uuid
from typing import Annotated, Any

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from pm.common.text import StorableText
from pm.modules.fields.enums import (
    DISPLAY_ORDER_MAX,
    HELP_TEXT_MAX,
    LABEL_MAX,
    OPTION_ID_PATTERN,
    Cardinality,
    ChangeError,
    ChangeKind,
    ChangeState,
    FieldState,
    FieldType,
    RecordType,
    Tier,
)
from pm.modules.tasks.schemas import PersonRef, nonblank


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


Label = Annotated[StorableText, Field(min_length=1, max_length=LABEL_MAX), AfterValidator(nonblank)]
HelpText = Annotated[StorableText, Field(max_length=HELP_TEXT_MAX)]
DisplayOrder = Annotated[int, Field(ge=0, le=DISPLAY_ORDER_MAX)]


class FieldCreate(_Strict):
    """A new definition. No `project_id`: an organisation field (AC-23). A `project_id`: a project
    custom field of that project (AC-24). `settings` depends on the type (`registry.SETTINGS`)."""

    record_type: RecordType
    project_id: uuid.UUID | None = None
    label: Label
    help_text: HelpText | None = None
    type: FieldType
    settings: dict[str, Any] = {}
    required_on_create: bool = False
    show_on_cards: bool = False
    contributors_only: bool = False
    show_in_summary: bool = False

    @model_validator(mode="after")
    def _no_project_field_on_projects(self) -> FieldCreate:
        """CF-02 (C), packet 163: a project custom field targets tasks or risks/issues, never the
        project record (`ck_field_definition_project`)."""
        if self.project_id is not None and self.record_type is RecordType.PROJECT:
            raise ValueError("a project custom field cannot target the project record")
        return self


class FieldEdit(_Strict):
    """An edit with `If-Match`. Only the named attributes change. `help_text: null` clears it.
    In `settings`, only the named keys change. `options` is one key: its list replaces the
    stored list, and it must keep every existing option."""

    label: Label | None = None
    help_text: HelpText | None = None
    display_order: DisplayOrder | None = None
    settings: dict[str, Any] | None = None
    required_on_create: bool | None = None
    show_on_cards: bool | None = None
    contributors_only: bool | None = None
    show_in_summary: bool | None = None

    @model_validator(mode="after")
    def _no_null(self) -> FieldEdit:
        """Only `help_text` can be cleared. Every other named attribute needs a value."""
        for name in self.model_fields_set - {"help_text"}:
            if getattr(self, name) is None:
                raise ValueError(f"{name} must not be null")
        return self


class FieldChangeView(_Strict):
    """Packet 110 (spec 065 sections f and g): one CF-10 change of a field. `error` is a safe
    reason code of a failed change. No actor, label or value."""

    id: uuid.UUID
    kind: ChangeKind
    state: ChangeState
    error: ChangeError | None


class FieldConvert(_Strict):
    """Packet 110 (CF-10): the new type. `cardinality: multiple` with `type: person` converts a
    single person field to multiple people (CF-16)."""

    type: FieldType
    cardinality: Cardinality | None = None


class OptionRemoval(_Strict):
    """Packet 110 (CF-10): the option that takes the values of the removed option, or null for
    empty. The key is required, so the mapping is always explicit."""

    target_option_id: Annotated[str, Field(pattern=OPTION_ID_PATTERN)] | None


class FieldView(_Strict):
    """One definition (CF-04). `revision` is its `ETag`. Packet 110: `change` is the latest CF-10
    change that is active or failed, else null."""

    id: uuid.UUID
    key: str
    tier: Tier
    record_type: RecordType
    project_id: uuid.UUID | None
    label: str
    help_text: str | None
    type: FieldType
    settings: dict[str, Any]
    display_order: int
    state: FieldState
    revision: int
    required_on_create: bool
    show_on_cards: bool
    contributors_only: bool
    show_in_summary: bool
    change: FieldChangeView | None = None


class FieldList(_Strict):
    """Organisation fields first, then the project's custom fields, each in display order
    (CF-06, KX-07). `card_field_keys`: the project custom fields on the project board cards, for
    a request with a project, in the chosen order. Only active fields."""

    items: list[FieldView]
    card_field_keys: list[str] | None


class PromotionPreview(_Strict):
    """AC-24 rule 10 (C): the preview states that the label and the options become visible across
    the organisation. Stored values stay on their records. `limit_reached`: CF-11 refuses the
    promotion now. The promotion sends `field.revision` in `If-Match`."""

    field: FieldView
    statement: str
    active_organisation_fields: int
    limit_reached: bool


class CardFields(_Strict):
    """CF-06 (C): the project custom fields on the project board cards, in this order."""

    keys: Annotated[list[Annotated[str, Field(max_length=16)]], Field(max_length=100)]


class CardFieldsView(_Strict):
    project_id: uuid.UUID
    keys: list[str]


class PersonCandidate(_Strict):
    """Packet 094 (CF-16, AC-26 rule 9): one enabled user for a person field. The user ID, the
    name and the names of the person's teams that are not retired, and nothing else."""

    id: uuid.UUID
    name: str
    teams: list[str]


class PeoplePage(_Strict):
    """Packet 094: at most 20 people in name and ID order. No total (AC-26 rule 2: no counts)."""

    items: list[PersonCandidate]
    next_cursor: str | None


class RecordFieldValue(_Strict):
    """Packet 168 (spec 147 section f, CF-06, Decision 17 A): one readable active field of a
    project or a risk/issue, with its display data and its value. `value` is the stored value
    (ARCHITECTURE.md 5.2), or null when the key is absent (empty). Select values are option IDs,
    and `settings` holds the options with their current labels. A Portfolio viewer gets no help
    text: the value response embeds the label, the type and the option labels only."""

    field_id: uuid.UUID
    key: str
    tier: Tier
    label: str
    help_text: str | None
    type: FieldType
    settings: dict[str, Any]
    display_order: int
    required_on_create: bool
    value: Any
    people: list[PersonRef] | None = None
    change_state: ChangeState | None = None


class CustomValueChange(_Strict):
    """Packet 168 (CF-12): one changed custom value in a project or risk/issue history entry.
    `before` and `after` are the stored values, null for empty. Long text has `edited` and no
    values. `labels` holds the current label of each option ID and the current name of each
    person ID that the values name."""

    field_id: uuid.UUID
    key: str
    label: str
    type: FieldType
    edited: bool
    before: Any
    after: Any
    labels: dict[str, str]
