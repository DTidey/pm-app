"""The fields shown on board cards and their values (packet 102, spec 065 section f).

- C (CF-06, KX-02): a project board shows the organisation task fields with "show on cards" and
  the project custom fields in `project.card_field_keys`. A team board shows the organisation
  fields only (AC-24 rule 7).
- C (AC-25 rule 10, CF-09): a field that the actor cannot read, a retired field and a field that
  the board does not show are absent from the answer. On tasks, every reader of the task reads
  its fields (AC-25 rules 4 and 8), as in the task read of packet 086.
- C (CF-08, CF-16): a stored person shows with the current name, and as inactive when suspended.
  A stored person value of another form (for example after a type change) shows no person and
  never fails the board read, as the packet 097 filters treat it.

One query for the shown definitions and at most one query for the people of every card of the
answer. The card values come from the card rows. No query runs for each card.
"""

from __future__ import annotations

import uuid
from collections.abc import Iterable
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncConnection

from pm.modules.boards.schemas import CardField, CardValue
from pm.modules.fields.enums import FieldState, FieldType, RecordType, Tier
from pm.modules.fields.models import field_definition
from pm.modules.fields.task_values import people_refs
from pm.modules.fields.values import USER_ID_FORM
from pm.modules.tasks.schemas import PersonRef
from pm.policy.actions import Action, FieldRecord, ProjectRecord, authorize
from pm.policy.actor import Actor


async def shown_fields(connection: AsyncConnection, actor: Actor, project: Any | None) -> list[Any]:
    """The active definitions that the board shows on cards, organisation fields first, then the
    project custom fields, each in display order (KX-07 order). `project` is the visible project
    row of a project board, or None for a team board."""
    organisation = field_definition.c.tier == Tier.ORGANISATION.value
    shown = organisation & field_definition.c.show_on_cards.is_(True)
    if project is not None and project.card_field_keys:
        keys = sorted(project.card_field_keys)
        shown = shown | (
            (field_definition.c.tier == Tier.PROJECT.value)
            & (field_definition.c.project_id == project.id)
            & field_definition.c.key.in_(keys)
        )
    statement = (
        select(field_definition)
        .where(
            field_definition.c.record_type == RecordType.TASK.value,
            field_definition.c.state == FieldState.ACTIVE.value,
            shown,
        )
        .order_by(
            field_definition.c.tier != Tier.ORGANISATION.value,
            field_definition.c.display_order,
            field_definition.c.id,
        )
    )
    record = ProjectRecord.from_row(project) if project is not None else None
    return [
        row
        for row in await connection.execute(statement)
        if authorize(actor, Action.FIELD_READ, FieldRecord(record if row.project_id else None))
    ]


def card_field_views(shown: list[Any]) -> list[CardField]:
    return [
        CardField(
            field_id=row.id,
            key=row.key,
            tier=Tier(row.tier),
            label=row.label,
            type=FieldType(row.type),
            settings=row.settings,
            display_order=row.display_order,
        )
        for row in shown
    ]


def _person_ids(stored: Any) -> list[str]:
    """The user IDs of a stored person value, in value order. An element of another form names
    nobody."""
    if not isinstance(stored, list):
        return []
    return [
        str(uuid.UUID(item))
        for item in stored
        if isinstance(item, str) and USER_ID_FORM.fullmatch(item)
    ]


def _stored_people(shown: list[Any], rows: Iterable[Any]) -> set[str]:
    return {
        person
        for row in rows
        for definition in shown
        if definition.type == FieldType.PERSON.value
        for person in _person_ids(row.custom_values.get(definition.key))
    }


def _shown_people(
    definition: Any, stored: Any, people: dict[str, PersonRef]
) -> list[PersonRef] | None:
    """The stored people of a person field in value order. None for the other types."""
    if definition.type != FieldType.PERSON.value:
        return None
    return [people[person] for person in _person_ids(stored) if person in people]


async def card_values(
    connection: AsyncConnection, shown: list[Any], rows: list[Any]
) -> dict[uuid.UUID, list[CardValue]]:
    """The values of the shown fields on each card row, one entry for each shown field."""
    people = await people_refs(connection, _stored_people(shown, rows))
    return {
        row.id: [
            CardValue(
                key=definition.key,
                value=row.custom_values.get(definition.key),
                people=_shown_people(definition, row.custom_values.get(definition.key), people),
            )
            for definition in shown
        ]
        for row in rows
    }
