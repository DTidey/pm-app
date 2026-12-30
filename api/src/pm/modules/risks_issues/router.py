"""The risk/issue routes (packet 159, spec 147 section b).

- `GET /api/v1/projects/{project_id}/risks-issues?kind=&status=`: the register, unresolved by
  default, 50 for each page, at most 200. `include_withdrawn=true`: administrators only (AC-20)
- `POST /api/v1/projects/{project_id}/risks-issues`: create (AC-11, DEC-10)
- `GET /api/v1/risks-issues/{risk_issue_id}`: one risk/issue
- `PATCH /api/v1/risks-issues/{risk_issue_id}` with `If-Match`: a correction or a managed edit
- `POST /api/v1/risks-issues/{risk_issue_id}/withdraw` with `If-Match` and `{reason}`
- `POST /api/v1/risks-issues/{risk_issue_id}/restore` with `{reason}`: administrators only
- `GET /api/v1/risks-issues/{risk_issue_id}/revisions`: administrators only
- `GET /api/v1/risks-issues/{risk_issue_id}/history`: the owner and administrators (CF-12)
- `GET /api/v1/projects/{project_id}/responsible-candidates?q=`: managers only (DEC-10).

Thin routes: the services apply the policy (POL-01, POL-02). No table import here (import-linter,
ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Header, Query, Request, Response, status

from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import (
    CORRECTION_WITH_MANAGED_EDIT,
    FORBIDDEN_RESPONSE,
    INVALID_CURSOR_RESPONSE,
    INVALID_REFERENCE_RESPONSE,
    NOT_FOUND_RESPONSE,
    RISK_ISSUE_NOT_WITHDRAWN,
    RISK_ISSUE_PATCH_RESPONSES,
    RISK_ISSUE_WRITE_RESPONSES,
    UNAUTHENTICATED_RESPONSE,
    WRITE_RESPONSES,
    ConflictError,
    conflict_response,
)
from pm.common.text import StorableText
from pm.modules.risks_issues import candidates, history, reading, service, withdrawal
from pm.modules.risks_issues.enums import Kind, Status
from pm.modules.risks_issues.schemas import (
    CandidatePage,
    HistoryPage,
    RevisionPage,
    RiskIssueCreate,
    RiskIssuePage,
    RiskIssuePatch,
    RiskIssueReason,
    RiskIssueView,
)
from pm.modules.tasks.router import expected_revision
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["risks and issues"])

Limit = Annotated[int, Query(ge=1, le=MAX_LIMIT)]
READ_RESPONSES = {**UNAUTHENTICATED_RESPONSE, **NOT_FOUND_RESPONSE, **INVALID_CURSOR_RESPONSE}
CANDIDATE_TEXT_MAX = 200  # as the people search of person fields (PEOPLE_TEXT_MAX)


def _set_etag(response: Response, record: RiskIssueView) -> RiskIssueView:
    response.headers["ETag"] = f'"{record.revision}"'
    return record


@router.get(
    "/projects/{project_id}/risks-issues", responses={**READ_RESPONSES, **FORBIDDEN_RESPONSE}
)
async def list_risks_issues(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    kind: Kind | None = None,
    status: Annotated[list[Status] | None, Query()] = None,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
    include_withdrawn: bool = False,
) -> RiskIssuePage:
    """DEC-10: Open and In Progress by default. A withdrawn risk/issue is not listed (PUB-01).
    `include_withdrawn=true` lists it with its reason, for administrators only (AC-20). Without
    a `status`, that list holds every status, so a withdrawn Closed record is found."""
    engine = request.app.state.engine
    filters = (kind, list(status or []), include_withdrawn)
    return await reading.risk_issue_page(engine, actor, project_id, (limit, cursor), filters)


@router.post(
    "/projects/{project_id}/risks-issues",
    status_code=status.HTTP_201_CREATED,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **INVALID_REFERENCE_RESPONSE},
)
async def create_risk_issue(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    body: RiskIssueCreate,
) -> RiskIssueView:
    """AC-11: the owner or an administrator, in the Open and Closed states (LIF-03)."""
    engine = request.app.state.engine
    created = await service.create_risk_issue(engine, actor, project_id, body)
    return _set_etag(response, created)


@router.get("/risks-issues/{risk_issue_id}", responses=READ_RESPONSES)
async def get_risk_issue(
    request: Request, response: Response, actor: InteractiveActor, risk_issue_id: uuid.UUID
) -> RiskIssueView:
    """AC-02, AC-04: every reader of the project, Portfolio viewers included."""
    found = await reading.get_risk_issue(request.app.state.engine, actor, risk_issue_id)
    return _set_etag(response, found)


@router.patch(
    "/risks-issues/{risk_issue_id}",
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **RISK_ISSUE_PATCH_RESPONSES},
)
async def patch_risk_issue(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    risk_issue_id: uuid.UUID,
    body: RiskIssuePatch,
    if_match: Annotated[str | None, Header()] = None,
) -> RiskIssueView:
    """Decision 2: text fields with a reason are a PUB-01 correction, managed fields without one
    are a managed edit (AC-11). Both in one body: 422 `correction_with_managed_edit`."""
    if body.text_fields and body.managed_fields:
        # ConflictError carries any fixed problem body, and its handler answers with the status of
        # the body: 422 here, as `rag_unchanged` of packet 154.
        raise ConflictError(CORRECTION_WITH_MANAGED_EDIT)
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    edited = await service.edit_risk_issue(engine, actor, risk_issue_id, expected, body)
    return _set_etag(response, edited)


@router.post(
    "/risks-issues/{risk_issue_id}/withdraw",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={**WRITE_RESPONSES, **NOT_FOUND_RESPONSE, **RISK_ISSUE_WRITE_RESPONSES},
)
async def withdraw_risk_issue(
    request: Request,
    actor: InteractiveActor,
    risk_issue_id: uuid.UUID,
    body: RiskIssueReason,
    if_match: Annotated[str | None, Header()] = None,
) -> None:
    """PUB-01: the owner or an administrator withdraws with a reason. No body in the answer: only
    administrators read withdrawn content (AC-20)."""
    expected = expected_revision(if_match)
    engine = request.app.state.engine
    await withdrawal.withdraw_risk_issue(engine, actor, risk_issue_id, expected, body.reason)


@router.post(
    "/risks-issues/{risk_issue_id}/restore",
    responses={
        **WRITE_RESPONSES,
        **NOT_FOUND_RESPONSE,
        **conflict_response(RISK_ISSUE_NOT_WITHDRAWN),
    },
)
async def restore_risk_issue(
    request: Request,
    response: Response,
    actor: InteractiveActor,
    risk_issue_id: uuid.UUID,
    body: RiskIssueReason,
) -> RiskIssueView:
    """AC-20, PUB-01: administrators restore with a reason."""
    engine = request.app.state.engine
    restored = await withdrawal.restore_risk_issue(engine, actor, risk_issue_id, body.reason)
    return _set_etag(response, restored)


@router.get(
    "/risks-issues/{risk_issue_id}/revisions", responses={**READ_RESPONSES, **FORBIDDEN_RESPONSE}
)
async def list_revisions(
    request: Request,
    actor: InteractiveActor,
    risk_issue_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> RevisionPage:
    """AC-20, PUB-01: administrators read every revision, oldest first."""
    engine = request.app.state.engine
    return await reading.revision_page(engine, actor, risk_issue_id, limit, cursor)


@router.get(
    "/risks-issues/{risk_issue_id}/history", responses={**READ_RESPONSES, **FORBIDDEN_RESPONSE}
)
async def list_history(
    request: Request,
    actor: InteractiveActor,
    risk_issue_id: uuid.UUID,
    limit: Limit = DEFAULT_LIMIT,
    cursor: str | None = None,
) -> HistoryPage:
    """CF-12, AC-10 note 6: the current owner and administrators, newest first."""
    engine = request.app.state.engine
    return await history.risk_issue_history(engine, actor, risk_issue_id, limit, cursor)


@router.get("/projects/{project_id}/responsible-candidates", responses=READ_RESPONSES)
async def list_candidates(
    request: Request,
    actor: InteractiveActor,
    project_id: uuid.UUID,
    q: Annotated[StorableText | None, Query(max_length=CANDIDATE_TEXT_MAX)] = None,
    cursor: str | None = None,
) -> CandidatePage:
    """DEC-10, Decision 10: managers only. Others get 404 (spec 147 section b)."""
    engine = request.app.state.engine
    return await candidates.candidate_page(engine, actor, project_id, q or None, cursor)
