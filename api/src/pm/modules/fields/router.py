"""The field definition routes (packet 084, spec 065 section f).

- `GET /api/v1/fields?record_type=task&project_id=&state=`: the definitions that the actor reads
- `POST /api/v1/fields`: create (AC-23 rule 1, AC-24 rule 1)
- `GET /api/v1/fields/{field_id}`: one definition and its `ETag`
- `PATCH /api/v1/fields/{field_id}` with `If-Match`: label, help text, display order, flags,
  number settings and select options (add, rename, colour, order)
- `POST /api/v1/fields/{field_id}/retire` and `.../restore` (CF-09)
- `GET /api/v1/fields/{field_id}/promotion` and `POST .../promote` with `If-Match` (CF-14)
- `PUT /api/v1/projects/{project_id}/card-fields` (CF-06, AC-24 rule 2)

Thin routes: the services apply the policy (POL-01, POL-02). No table import here (import-linter,
ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Request, Response, status

from pm.common.problems import (
    FIELD_WRITE_RESPONSES,
    FORBIDDEN_RESPONSE,
    IF_MATCH_REQUIRED_RESPONSE,
    NOT_FOUND_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
)
from pm.modules.fields import reading, service
from pm.modules.fields.enums import FieldState, RecordType
from pm.modules.fields.schemas import (
    CardFields,
    CardFieldsView,
    FieldCreate,
    FieldEdit,
    FieldList,
    FieldView,
    PromotionPreview,
)
from pm.modules.tasks.router import expected_revision
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["fields"])

READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE}
CHANGE_RESPONSES = {**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **FIELD_WRITE_RESPONSES}


def _set_etag(response: Response, field: FieldView) -> FieldView:
    response.headers["ETag"] = f'"{field.revision}"'
    return field


@router.get("/fields", responses={**READ_RESPONSES, **FIELD_WRITE_RESPONSES})
async def list_fields(
    request: Request,
    actor: InteractiveActor,
    record_type: RecordType,
    project_id: uuid.UUID | None = None,
    state: FieldState = FieldState.ACTIVE,
) -> FieldList:
    """AC-23 rule 9, AC-24 rules 4 and 6. Organisation fields first, then the project's custom
    fields. A Portfolio viewer gets no task field (AC-25 rule 4)."""
    engine = request.app.state.engine
    return await reading.list_fields(engine, actor, record_type, project_id, state)


@router.post("/fields", status_code=status.HTTP_201_CREATED, responses=CHANGE_RESPONSES)
async def create_field(
    request: Request, response: Response, actor: InteractiveActor, body: FieldCreate
) -> FieldView:
    """AC-23 rule 1, AC-24 rules 1 and 3. The server generates the key (CF-04)."""
    engine = request.app.state.engine
    return _set_etag(response, await service.create_field(engine, actor, body))


@router.get("/fields/{field_id}", responses=READ_RESPONSES)
async def read_field(
    request: Request, response: Response, actor: InteractiveActor, field_id: uuid.UUID
) -> FieldView:
    engine = request.app.state.engine
    return _set_etag(response, await reading.read_field(engine, actor, field_id))


@router.patch("/fields/{field_id}", responses={**CHANGE_RESPONSES, **IF_MATCH_REQUIRED_RESPONSE})
async def edit_field(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    field_id: uuid.UUID,
    body: FieldEdit,
    if_match: Annotated[str | None, Header()] = None,
) -> FieldView:
    """CF-09: labels change at any time. AC-25 rule 20: a `contributors_only` change bumps the
    disclosure revision."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    edited = await service.edit_field(engine, actor, field_id, expected, body)
    return _set_etag(response, edited)


@router.post("/fields/{field_id}/retire", responses=CHANGE_RESPONSES)
async def retire_field(
    request: Request, response: Response, actor: InteractiveActor, field_id: uuid.UUID
) -> FieldView:
    """CF-09 (AT-57): hidden from forms, cards and filters. The stored values stay."""
    engine = request.app.state.engine
    retired = await service.set_state(engine, actor, field_id, FieldState.RETIRED)
    return _set_etag(response, retired)


@router.post("/fields/{field_id}/restore", responses=CHANGE_RESPONSES)
async def restore_field(
    request: Request, response: Response, actor: InteractiveActor, field_id: uuid.UUID
) -> FieldView:
    """CF-09, CF-11 (AT-59): 409 `field_limit_reached` at the limit."""
    engine = request.app.state.engine
    restored = await service.set_state(engine, actor, field_id, FieldState.ACTIVE)
    return _set_etag(response, restored)


@router.get(
    "/fields/{field_id}/promotion",
    responses={**READ_RESPONSES, **FORBIDDEN_RESPONSE, **FIELD_WRITE_RESPONSES},
)
async def promotion_preview(
    request: Request, actor: InteractiveActor, field_id: uuid.UUID
) -> PromotionPreview:
    """AC-24 rule 10: the label and the options become visible across the organisation."""
    engine = request.app.state.engine
    return await reading.promotion_preview(engine, actor, field_id)


@router.post(
    "/fields/{field_id}/promote", responses={**CHANGE_RESPONSES, **IF_MATCH_REQUIRED_RESPONSE}
)
async def promote_field(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    field_id: uuid.UUID,
    if_match: Annotated[str | None, Header()] = None,
) -> FieldView:
    """CF-14, AC-23 rule 4: `If-Match` holds the field revision of the preview."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    promoted = await service.promote_field(engine, actor, field_id, expected)
    return _set_etag(response, promoted)


@router.put("/projects/{project_id}/card-fields", responses=CHANGE_RESPONSES)
async def set_card_fields(
    request: Request, actor: InteractiveActor, project_id: uuid.UUID, body: CardFields
) -> CardFieldsView:
    """CF-06, AC-24 rule 2: the project custom fields on the project board cards, in order."""
    engine = request.app.state.engine
    return await service.set_card_fields(engine, actor, project_id, body.keys)
