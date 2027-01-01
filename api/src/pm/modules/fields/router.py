"""The field definition routes (packet 084, spec 065 section f).

- `GET /api/v1/fields?record_type=&project_id=&state=`: the definitions that the actor reads.
  Packet 163: `record_type` is `task`, `project` or `risk_issue`
- `POST /api/v1/fields`: create (AC-23 rule 1, AC-24 rule 1)
- `GET /api/v1/fields/{field_id}`: one definition and its `ETag`
- `PATCH /api/v1/fields/{field_id}` with `If-Match`: label, help text, display order, flags,
  number settings and select options (add, rename, colour, order)
- `POST /api/v1/fields/{field_id}/retire` and `.../restore` (CF-09)
- `GET /api/v1/fields/{field_id}/promotion` and `POST .../promote` with `If-Match` (CF-14)
- `PUT /api/v1/projects/{project_id}/card-fields` (CF-06, AC-24 rule 2)
- `POST /api/v1/fields/{field_id}/convert` and `POST .../options/{option_id}/remove` (packet 110,
  CF-10): each starts one CF-10 job and answers 202 with the change
- `GET /api/v1/people?field_id=&task_id=&q=&cursor=`, or `project_id` and `record_type=task` for
  a new task: the people search of a person field (packet 094, AC-26 rule 8). Packet 102:
  `record_type=task` alone for a new operational task. Packet 163: `project_id` alone for the
  project, `record_type=project` alone for a new project, `risk_issue_id` for a risk/issue, and
  `project_id` with `record_type=risk_issue` for a new risk/issue

Thin routes: the services apply the policy (POL-01, POL-02). No table import here (import-linter,
ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import APIRouter, Header, Path, Query, Request, Response, status
from fastapi.exceptions import RequestValidationError

from pm.common.problems import (
    FIELD_CHANGE_RESPONSES,
    FIELD_WRITE_RESPONSES,
    FORBIDDEN_RESPONSE,
    IF_MATCH_REQUIRED_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    NOT_FOUND_RESPONSE,
    PEOPLE_REQUEST_RESPONSE,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
)
from pm.common.text import StorableText
from pm.modules.fields import changes, people, reading, service
from pm.modules.fields.enums import OPTION_ID_PATTERN, FieldState, RecordType
from pm.modules.fields.schemas import (
    CardFields,
    CardFieldsView,
    FieldChangeView,
    FieldConvert,
    FieldCreate,
    FieldEdit,
    FieldList,
    FieldView,
    OptionRemoval,
    PeoplePage,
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
    fields. A Portfolio viewer gets no task field (AC-25 rule 4). Packet 163: a viewer gets the
    organisation fields on projects or risks/issues that are not "Contributors only"."""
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


JOB_RESPONSES = {**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **FIELD_CHANGE_RESPONSES}


@router.post(
    "/fields/{field_id}/convert", status_code=status.HTTP_202_ACCEPTED, responses=JOB_RESPONSES
)
async def convert_field(
    request: Request, actor: InteractiveActor, field_id: uuid.UUID, body: FieldConvert
) -> FieldChangeView:
    """CF-10 (C, AT-58, AT-122): text to long text, single-select to multi-select, number to
    text, date to text, single person to multiple people. Every other change: 422
    `field_type_change_not_allowed`. The worker applies it to every value in one transaction."""
    engine = request.app.state.engine
    return await changes.request_conversion(engine, actor, field_id, body)


@router.post(
    "/fields/{field_id}/options/{option_id}/remove",
    status_code=status.HTTP_202_ACCEPTED,
    responses=JOB_RESPONSES,
)
async def remove_option(
    request: Request,
    actor: InteractiveActor,
    field_id: uuid.UUID,
    option_id: Annotated[str, Path(max_length=16, pattern=OPTION_ID_PATTERN)],
    body: OptionRemoval,
) -> FieldChangeView:
    """CF-10 (C, AT-58): the values of the option map to `target_option_id`, or to empty."""
    engine = request.app.state.engine
    return await changes.request_option_removal(engine, actor, field_id, option_id, body)


PEOPLE_TEXT_MAX = 200  # as the board text filter (KX-03)


@dataclass(frozen=True)
class PeopleRecord:
    """The record parameters of `GET /api/v1/people` (AC-26 rule 8)."""

    task_id: uuid.UUID | None
    risk_issue_id: uuid.UUID | None
    project_id: uuid.UUID | None
    record_type: RecordType | None

    def valid(self) -> bool:
        """An existing task or risk/issue alone. The project alone. Or a record type for a new
        record: a task with or without a project, a project without one, a risk/issue with one."""
        if self.task_id is not None or self.risk_issue_id is not None:
            named = (self.task_id, self.risk_issue_id, self.project_id, self.record_type)
            return sum(part is not None for part in named) == 1
        if self.record_type is None:
            return self.project_id is not None
        if self.record_type is RecordType.PROJECT:
            return self.project_id is None
        return self.record_type is RecordType.TASK or self.project_id is not None

    def kind(self) -> RecordType:
        """The record type of a valid request. `project_id` alone names the project record."""
        if self.record_type is not None:
            return self.record_type
        if self.risk_issue_id is not None:
            return RecordType.RISK_ISSUE
        return RecordType.PROJECT if self.project_id is not None else RecordType.TASK


def _people_query(field_id: uuid.UUID, record: PeopleRecord, q: str | None) -> people.PeopleQuery:
    """AC-26 rule 8: a task, or a project with `record_type` for a new task. Packet 102:
    `record_type` alone for a new operational task. Packet 163: the project and risk/issue records
    of `PeopleRecord`. A blank text is no filter."""
    if not record.valid():
        error = {
            "type": "value_error",
            "loc": ("query", "task_id"),
            "msg": "name task_id, risk_issue_id or project_id, or record_type with or without"
            " project_id",
        }
        raise RequestValidationError([error])
    text = q.strip() if q is not None else ""
    return people.PeopleQuery(
        field_id,
        record.task_id,
        record.project_id,
        text or None,
        record.kind(),
        record.risk_issue_id,
    )


@router.get(
    "/people", responses={**READ_RESPONSES, **INVALID_CURSOR_RESPONSE, **PEOPLE_REQUEST_RESPONSE}
)
async def search_people(
    request: Request,
    actor: InteractiveActor,
    field_id: uuid.UUID,
    task_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
    record_type: RecordType | None = None,
    q: Annotated[StorableText | None, Query(max_length=PEOPLE_TEXT_MAX)] = None,
    cursor: str | None = None,
    risk_issue_id: uuid.UUID | None = None,
) -> PeoplePage:
    """Packet 094 (CF-08, CF-16, AC-26 rules 1, 8 and 9): 20 enabled people for each page, each
    with the user ID, the name and the team names only. Every denial is a 404."""
    record = PeopleRecord(task_id, risk_issue_id, project_id, record_type)
    query = _people_query(field_id, record, q)
    return await people.search_people(request.app.state.engine, actor, query, cursor)
