"""`GET /api/v1/search` (interactive, FND-01, AC-21), packet 037.

Thin route: the service applies the policy selectors (POL-01). No table import here
(import-linter, ARCHITECTURE.md 4.5).
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from fastapi.exceptions import RequestValidationError

from pm.common.field_query import refuse_field_params
from pm.common.pagination import DEFAULT_LIMIT, MAX_LIMIT
from pm.common.problems import INVALID_CURSOR_RESPONSE, UNAUTHENTICATED_RESPONSE
from pm.common.text import StorableText
from pm.modules.search import service
from pm.modules.search.schemas import SearchPage
from pm.modules.tasks.enums import ArchiveSwitch
from pm.policy.dependencies import InteractiveActor

router = APIRouter(prefix="/api/v1", tags=["search"])

TERM_MAX = 200  # FND-01: the 200-character query limit, on the trimmed term (as KX-03)


def _invalid(message: str) -> RequestValidationError:
    return RequestValidationError([{"type": "value_error", "loc": ("query", "q"), "msg": message}])


def search_term(q: Annotated[StorableText, Query()]) -> str:
    """The trimmed term. A blank term is refused: it would match every record."""
    term = q.strip()
    if not term:
        raise _invalid("must not be blank")
    if len(term) > TERM_MAX:
        raise _invalid(f"at most {TERM_MAX} characters")
    return term


@router.get("/search", responses={**UNAUTHENTICATED_RESPONSE, **INVALID_CURSOR_RESPONSE})
async def get_search(
    request: Request,
    actor: InteractiveActor,
    _no_fields: Annotated[None, Depends(refuse_field_params)],  # packet 097 (AT-97, CF-13)
    term: Annotated[str, Depends(search_term)],
    limit: Annotated[int, Query(ge=1, le=MAX_LIMIT)] = DEFAULT_LIMIT,
    cursor: str | None = None,
    archive_scope: ArchiveSwitch = ArchiveSwitch.UNARCHIVED_ONLY,  # packet 167 (DEC-62.5)
) -> SearchPage:
    return await service.search(request.app.state.engine, actor, term, limit, cursor, archive_scope)
