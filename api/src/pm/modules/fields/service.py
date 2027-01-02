"""Field definition writes (packet 084, spec 065 section f): create, edit, retire, restore,
promote and the project card fields.

Every write runs in `run_protected_write()` (AC-28) and takes its locks in the DEC-29.4 order:
`disclosure_revision`, the project row of a project custom field, the advisory lock of the
definition set (create, restore and promotion), then the definition row FOR NO KEY UPDATE.

- C (AC-25 rule 20): a `contributors_only` change, a retirement, a restoration and a promotion
  bump `disclosure_revision` and write `access.changed` in the same transaction. These writes
  take the revision row FOR UPDATE from the start (no lock upgrade).
- C (CF-12, AC-23 rule 7): every definition change writes an administrator audit row.
- C (CF-11): the limits count active fields only, under the advisory lock of the set, so two
  concurrent creates cannot both pass the limit. A restore and a promotion at the limit get
  409 `field_limit_reached`.
- Packet 163 (spec 147 section f, DEC-62.9): definitions on projects and risks/issues too. The
  organisation set is one set for each record type (50). The project set holds the project custom
  fields of one project on tasks and risks/issues together (30).
- A request that changes nothing writes nothing.
- Packet 102 (spec 065 section f, AC-29 rule 2): a change of the fields shown on cards is no
  access change. It writes `column.changed` without a task for the boards that it affects: every
  board for "show on cards" of an active organisation field (also a new field created with the
  flag on), and the one project board for a change of `card_field_keys`.
"""

from __future__ import annotations

import hashlib
import uuid
from collections.abc import Callable
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from pm.auth.bootstrap import api_operator_account, write_audit
from pm.common.problems import (
    FIELD_CHANGE_PENDING,
    FIELD_LIMIT_REACHED,
    FIELD_SETTINGS_NOT_VALID,
    OPTION_REMOVAL_NOT_ALLOWED,
    ConflictError,
    field_key_not_available,
)
from pm.live.outbox import card_fields_changed
from pm.modules.fields import enums
from pm.modules.fields.apply import has_active_change
from pm.modules.fields.enums import FieldState, FieldType, RecordType, Tier
from pm.modules.fields.models import field_definition
from pm.modules.fields.reading import (
    active_project_keys,
    check_promotable,
    count_active,
    in_set,
    record_of,
    view_from_row,
)
from pm.modules.fields.registry import (
    OptionRemovalError,
    SettingsError,
    changed_settings,
    new_settings,
    new_suffix,
)
from pm.modules.fields.schemas import CardFieldsView, FieldCreate, FieldEdit, FieldView
from pm.modules.projects.models import project
from pm.modules.tasks.errors import RevisionConflictError
from pm.policy.actions import Action, FieldRecord, authorize
from pm.policy.actor import Actor
from pm.policy.errors import ForbiddenError, NotFoundError
from pm.policy.write import (
    LockMode,
    WriteAuthority,
    bump_disclosure_revision,
    lock_projects,
    run_protected_write,
)

KEY_ATTEMPTS = 5  # ARCHITECTURE.md 5.2 (P): a key collision retries the generation
KEY_CONSTRAINT = "uq_field_definition_key"
LimitSet = tuple[Tier, RecordType, uuid.UUID | None]
EDITABLE = (
    "label",
    "help_text",
    "display_order",
    "settings",
    "required_on_create",
    "show_on_cards",
    "contributors_only",
    "show_in_summary",
)


def set_lock_key(limit_set: LimitSet) -> int:
    """A signed 64-bit key for pg_advisory_xact_lock(). The `pm.fields:` prefix keeps it apart
    from the `pm.board:` column keys (tasks/ranks.py). It never comes from caller text. Packet 163
    (DEC-62.9): one key for the project set of one project, whatever the record type."""
    tier, record_type, project_id = limit_set
    if tier is Tier.PROJECT:
        name = f"pm.fields:{tier.value}:{project_id}"
    else:
        name = f"pm.fields:{tier.value}:{record_type.value}:-"
    digest = hashlib.blake2b(name.encode("ascii"), digest_size=8).digest()
    return int.from_bytes(digest, "big", signed=True)


async def lock_set(connection: AsyncConnection, limit_set: LimitSet) -> None:
    """Spec 065 section f: the definition set of one tier, record type and project."""
    key = set_lock_key(limit_set)
    await connection.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})


def _limit(tier: Tier) -> int:
    if tier is Tier.ORGANISATION:
        return enums.ORGANISATION_FIELDS_MAX
    return enums.PROJECT_FIELDS_MAX


async def _check_limit(connection: AsyncConnection, limit_set: LimitSet) -> None:
    """CF-11 (C, AT-59): retired fields do not count."""
    if await count_active(connection, *limit_set) >= _limit(limit_set[0]):
        raise ConflictError(FIELD_LIMIT_REACHED)


async def _next_order(connection: AsyncConnection, limit_set: LimitSet) -> int:
    """A new member of a set goes to the end of its display order."""
    highest = select(func.max(field_definition.c.display_order)).where(in_set(*limit_set))
    found = await connection.scalar(highest)
    return 0 if found is None else min(int(found) + 1, enums.DISPLAY_ORDER_MAX)


def _audit_base(row: Any) -> dict[str, Any]:
    project_id = row.project_id
    return {
        "field_id": str(row.id),
        "key": row.key,
        "tier": row.tier,
        "record_type": row.record_type,
        "project_id": None if project_id is None else str(project_id),
    }


async def _audit(
    connection: AsyncConnection, actor: Actor, action: str, details: dict[str, Any]
) -> None:
    """Packet 086: the log line holds the action and the IDs only, no label or help text."""
    account = api_operator_account(actor.user_id)
    await write_audit(connection, action, account, None, details, log_details=False)


async def _bump(
    connection: AsyncConnection, authority: WriteAuthority, kind: str, row: Any = None
) -> None:
    """AC-25 rule 20. The payload names the change only. AC-25 rule 8: a task field mark has no
    read effect, so no field ID or project goes into `access.changed`. Packet 100 (AC-29 rule 2):
    a retirement or a restore names the field and its "show on cards" flag at the change, so the
    examination finds the views that showed it (`pm.live.field_affected`). Packet 170: so does
    the mark change of an active project or risk/issue field. Round 3: a retirement or a restore
    also carries the mark at the change, so a viewer gets no frame for a field it did not read."""
    change: dict[str, Any] = {"kind": kind}
    if row is not None:
        change |= {"field_id": str(row.id), "show_on_cards": bool(row.show_on_cards)}
    if row is not None and kind in (enums.RETIRED_ACTION, enums.RESTORED_ACTION):
        change["contributors_only"] = bool(row.contributors_only)
    await bump_disclosure_revision(connection, authority.events, change)


def _settings_error() -> ConflictError:
    return ConflictError(FIELD_SETTINGS_NOT_VALID)


def _check_flags(
    tier: Tier, record_type: RecordType, required_on_create: bool, show_on_cards: bool
) -> None:
    """CF-05 (C, DEC-52.11): no custom field on tasks is required at creation. Packet 163 (spec
    147 section f): an organisation field on projects or risks/issues can be. CF-06 (C): only
    organisation task fields have "show on cards". The project chooses its card fields."""
    organisation = tier is Tier.ORGANISATION
    if required_on_create and not (organisation and record_type is not RecordType.TASK):
        raise _settings_error()
    if show_on_cards and not (organisation and record_type is RecordType.TASK):
        raise _settings_error()


# ---- Create ----


async def _insert(connection: AsyncConnection, values: dict[str, Any]) -> uuid.UUID:
    """Insert with a new key. A key collision rolls back to the savepoint and retries."""
    field_id = uuid.uuid7()
    for _attempt in range(KEY_ATTEMPTS):
        key = f"f_{new_suffix()}"
        try:
            async with connection.begin_nested():
                insert = field_definition.insert().values(id=field_id, key=key, **values)
                await connection.execute(insert)
            return field_id
        except IntegrityError as error:
            diag = getattr(error.orig, "diag", None)
            if getattr(diag, "constraint_name", None) != KEY_CONSTRAINT:
                raise
    raise RuntimeError("no free field key after retries")


async def _row(connection: AsyncConnection, field_id: uuid.UUID) -> Any:
    statement = select(field_definition).where(field_definition.c.id == field_id)
    return (await connection.execute(statement)).one()


async def create_field(engine: AsyncEngine, actor: Actor, body: FieldCreate) -> FieldView:
    """AC-23 rule 1, AC-24 rules 1 and 3. A project that the actor cannot read: 404 (AT-72)."""
    tier = Tier.ORGANISATION if body.project_id is None else Tier.PROJECT
    projects = {} if body.project_id is None else {body.project_id: LockMode.SHARE}

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> FieldView:
        fresh = authority.actor
        record = FieldRecord(authority.projects.get(body.project_id) if body.project_id else None)
        if not authorize(fresh, Action.FIELD_MANAGE, record):
            raise ForbiddenError()
        _check_flags(tier, body.record_type, body.required_on_create, body.show_on_cards)
        try:
            settings = new_settings(body.type, body.settings)
        except SettingsError:
            raise _settings_error() from None
        limit_set: LimitSet = (tier, body.record_type, body.project_id)
        await lock_set(connection, limit_set)
        await _check_limit(connection, limit_set)
        values = {
            "tier": tier.value,
            "record_type": body.record_type.value,
            "project_id": body.project_id,
            "label": body.label,
            "help_text": body.help_text,
            "type": body.type.value,
            "settings": settings,
            "display_order": await _next_order(connection, limit_set),
            "required_on_create": body.required_on_create,  # packet 163: CF-05
            "show_on_cards": body.show_on_cards,
            "contributors_only": body.contributors_only,
            "show_in_summary": body.show_in_summary,
            "created_by": fresh.user_id,
            "updated_by": fresh.user_id,
        }
        row = await _row(connection, await _insert(connection, values))
        created = {"label": row.label, "type": row.type, "settings": row.settings}
        await _audit(connection, fresh, enums.CREATED_ACTION, {**_audit_base(row), **created})
        if row.show_on_cards and row.tier == Tier.ORGANISATION.value:
            card_fields_changed(authority.events, team_boards=True)  # CF-06: a new card field
        return view_from_row(row)

    return await run_protected_write(engine, actor.user_id, projects, work)


# ---- The locked definition of an existing field ----


async def locked_field(
    connection: AsyncConnection,
    actor: Actor,
    field_id: uuid.UUID,
    mode: LockMode = LockMode.SHARE,
    limit_set_of: Callable[[Any], LimitSet] | None = None,
) -> tuple[Any, FieldRecord]:
    """The project row, then the advisory lock of a set, then the definition row FOR NO KEY
    UPDATE. 404 for a missing field and for a field that the actor cannot read (AT-72). A
    promotion that commits between the first read and the row lock gives 409 with the field.
    Packet 163: every record type."""
    seen = (await connection.execute(select(field_definition).where(
        field_definition.c.id == field_id
    ))).one_or_none()  # fmt: skip
    if seen is None:
        raise NotFoundError()
    projects = {}
    if seen.project_id is not None:
        projects = await lock_projects(connection, actor, {seen.project_id: mode})
    if limit_set_of is not None:
        await lock_set(connection, limit_set_of(seen))
    statement = (
        select(field_definition)
        .where(field_definition.c.id == field_id)
        .with_for_update(key_share=True)
    )
    row = (await connection.execute(statement)).one()
    record = record_of(row, projects.get(row.project_id))
    if not authorize(actor, Action.FIELD_READ, record):
        raise NotFoundError()
    if row.project_id != seen.project_id:
        raise RevisionConflictError(view_from_row(row))
    return row, record


async def refuse_when_pending(connection: AsyncConnection, field_id: uuid.UUID) -> None:
    """Packet 110 (spec 065 section f): while a CF-10 change is active, other changes of the
    field get 409 `field_change_pending`. The caller holds the definition row, so no change can
    start meanwhile."""
    if await has_active_change(connection, field_id):
        raise ConflictError(FIELD_CHANGE_PENDING)


def manage(actor: Actor, record: FieldRecord) -> None:
    if not authorize(actor, Action.FIELD_MANAGE, record):
        raise ForbiddenError()


async def _update(
    connection: AsyncConnection, actor: Actor, field_id: uuid.UUID, values: dict[str, Any]
) -> Any:
    statement = (
        field_definition.update()
        .where(field_definition.c.id == field_id)
        .values(
            **values,
            revision=field_definition.c.revision + 1,
            updated_at=func.now(),
            updated_by=actor.user_id,
        )
    )
    await connection.execute(statement)
    return await _row(connection, field_id)


# ---- Edit ----


def _new_settings(row: Any, body: FieldEdit) -> dict[str, Any]:
    if body.settings is None:
        return dict(row.settings)
    try:
        return changed_settings(FieldType(row.type), row.settings, body.settings)
    except OptionRemovalError:
        raise ConflictError(OPTION_REMOVAL_NOT_ALLOWED) from None
    except SettingsError:
        raise _settings_error() from None


def _changes(row: Any, body: FieldEdit) -> dict[str, Any]:
    """The named attributes whose value differs from the stored one."""
    named = {name: getattr(body, name) for name in EDITABLE if name in body.model_fields_set}
    if "settings" in named:
        named["settings"] = _new_settings(row, body)
    flags = {**{name: getattr(row, name) for name in EDITABLE}, **named}
    tier, record_type = Tier(row.tier), RecordType(row.record_type)
    _check_flags(tier, record_type, flags["required_on_create"], flags["show_on_cards"])
    return {name: value for name, value in named.items() if getattr(row, name) != value}


async def edit_field(
    engine: AsyncEngine, actor: Actor, field_id: uuid.UUID, expected: int, body: FieldEdit
) -> FieldView:
    """CF-09: labels can change at any time. A stale `If-Match`: 409 `revision_conflict` with
    the current field (CON-01). AC-25 rule 20: a `contributors_only` change bumps the disclosure
    revision, so a request that names it takes the revision row FOR UPDATE from the start."""
    access_change = "contributors_only" in body.model_fields_set

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> FieldView:
        fresh = authority.actor
        row, record = await locked_field(connection, fresh, field_id)
        manage(fresh, record)
        await refuse_when_pending(connection, field_id)
        if row.revision != expected:
            raise RevisionConflictError(view_from_row(row))
        changes = _changes(row, body)
        if not changes:
            return view_from_row(row)
        updated = await _update(connection, fresh, field_id, changes)
        audited = {name: {"before": getattr(row, name), "after": changes[name]} for name in changes}
        details = {**_audit_base(row), "changes": audited}
        await _audit(connection, fresh, enums.CHANGED_ACTION, details)
        if "contributors_only" in changes:
            # AC-25 rule 8. Packet 170 round 2: no view shows a retired field, so it is not named
            shown = (
                row.record_type != RecordType.TASK.value and row.state == FieldState.ACTIVE.value
            )
            named = row if shown else None
            await _bump(connection, authority, "field.contributors_only_changed", named)
        if "show_on_cards" in changes and row.state == FieldState.ACTIVE.value:
            card_fields_changed(authority.events, team_boards=True)  # CF-06: every board
        return view_from_row(updated)

    return await run_protected_write(engine, actor.user_id, {}, work, access_change=access_change)


# ---- Retire and restore ----


def _own_set(row: Any) -> LimitSet:
    return Tier(row.tier), RecordType(row.record_type), row.project_id


async def set_state(
    engine: AsyncEngine, actor: Actor, field_id: uuid.UUID, state: FieldState
) -> FieldView:
    """CF-09 (C, AT-57): only `state` changes and the stored values stay. AC-23 rule 3, AC-24
    rule 1. AC-25 rule 20: each change bumps the disclosure revision. CF-11 (AT-59): a restore
    at the limit gets 409 `field_limit_reached`."""
    restore = state is FieldState.ACTIVE

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> FieldView:
        fresh = authority.actor
        limit_set_of = _own_set if restore else None
        row, record = await locked_field(connection, fresh, field_id, LockMode.SHARE, limit_set_of)
        manage(fresh, record)
        await refuse_when_pending(connection, field_id)
        if row.state == state.value:
            return view_from_row(row)
        if restore:
            await _check_limit(connection, _own_set(row))
        updated = await _update(connection, fresh, field_id, {"state": state.value})
        action = enums.RESTORED_ACTION if restore else enums.RETIRED_ACTION
        await _audit(connection, fresh, action, _audit_base(row))
        await _bump(connection, authority, action, row)
        return view_from_row(updated)

    return await run_protected_write(engine, actor.user_id, {}, work, access_change=True)


# ---- Promotion ----


def _organisation_set(row: Any) -> LimitSet:
    """CF-11, CF-14. Packet 163: the organisation set of the field's own record type."""
    return Tier.ORGANISATION, RecordType(row.record_type), None


async def promote_field(
    engine: AsyncEngine, actor: Actor, field_id: uuid.UUID, expected: int
) -> FieldView:
    """CF-14 (C), AC-23 rule 4, AC-24 rule 10. The key and the stored values stay. `If-Match`
    holds the revision of the preview: a later change gives 409 `revision_conflict`. CF-11: the
    organisation limit applies. AC-25 rule 20: the promotion bumps the disclosure revision. New:
    the key leaves `card_field_keys`, and "show on cards" starts off."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> FieldView:
        fresh = authority.actor
        row, record = await locked_field(
            connection, fresh, field_id, LockMode.UPDATE, _organisation_set
        )
        check_promotable(fresh, record, row)
        await refuse_when_pending(connection, field_id)
        if row.revision != expected:
            raise RevisionConflictError(view_from_row(row))
        await _check_limit(connection, _organisation_set(row))
        values = {
            "tier": Tier.ORGANISATION.value,
            "project_id": None,
            "show_on_cards": False,
            "display_order": await _next_order(connection, _organisation_set(row)),
        }
        updated = await _update(connection, fresh, field_id, values)
        statement = select(project.c.card_field_keys).where(project.c.id == row.project_id)
        if row.key in (await connection.scalar(statement) or []):
            card_fields_changed(authority.events, project_id=row.project_id)
        await connection.execute(
            project.update()
            .where(project.c.id == row.project_id)
            .values(card_field_keys=func.array_remove(project.c.card_field_keys, row.key))
        )
        await _audit(connection, fresh, enums.PROMOTED_ACTION, _audit_base(row))
        await _bump(connection, authority, enums.PROMOTED_ACTION)
        return view_from_row(updated)

    return await run_protected_write(engine, actor.user_id, {}, work, access_change=True)


# ---- Card fields ----


def _check_keys(keys: list[str], active: list[str]) -> None:
    """AC-25 rule 17 (C): an unknown key, a retired key and a key of another project get the same
    answer, which names the sent key. A repeated key is not valid."""
    if len(set(keys)) != len(keys):
        raise _settings_error()
    for key in keys:
        if key not in active:
            raise ConflictError(field_key_not_available(key))


async def set_card_fields(
    engine: AsyncEngine, actor: Actor, project_id: uuid.UUID, keys: list[str]
) -> CardFieldsView:
    """CF-06 (C), AC-24 rule 2: the owner or an administrator chooses the project custom fields on
    the project board cards. No access change. AC-24 rule 9: not on an archived project."""

    async def work(connection: AsyncConnection, authority: WriteAuthority) -> CardFieldsView:
        fresh = authority.actor
        manage(fresh, FieldRecord(authority.projects[project_id]))
        _check_keys(keys, await active_project_keys(connection, project_id))
        statement = select(project.c.card_field_keys).where(project.c.id == project_id)
        before = list(await connection.scalar(statement) or [])
        if before != keys:
            await connection.execute(
                project.update().where(project.c.id == project_id).values(card_field_keys=keys)
            )
            details = {"project_id": str(project_id), "before": before, "after": keys}
            await _audit(connection, fresh, enums.CARD_FIELDS_ACTION, details)
            card_fields_changed(authority.events, project_id=project_id)  # this board only
        return CardFieldsView(project_id=project_id, keys=keys)

    projects = {project_id: LockMode.UPDATE}
    return await run_protected_write(engine, actor.user_id, projects, work)
